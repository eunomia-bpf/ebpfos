// SPDX-License-Identifier: GPL-2.0-only
/* Native Linux entry/synchronization carrier, confined to this prototype. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/bpf.h>
#include <linux/btf.h>
#include <linux/btf_ids.h>
#include <linux/filter.h>
#include <linux/interrupt.h>
#include <linux/ktime.h>
#include <linux/rcupdate.h>
#include <linux/uaccess.h>
#include <linux/mutex.h>
#include <asm/apic.h>
#include <asm/nmi.h>
#include "abi.h"
#include "frame_layout.h"
#define CREATE_TRACE_POINTS
#include "frames_trace.h"
static DEFINE_MUTEX(control_lock);
static struct frame_request measurement;
static unsigned entered[4],done[4],sequence;
static bool armed,released,task_live;
/* A finite diagnostic wait; timeout is a failed case, never successful work. */
#define SPIN_LIMIT 100000000
static bool all_flags(unsigned *flags) {
 for (unsigned cpu=0;cpu<4;cpu++)
  if (cpu!=measurement.task_cpu && !smp_load_acquire(&flags[cpu])) return false;
 return true;
}
__bpf_kfunc_start_defs();
__bpf_kfunc void cross_frame_sync(unsigned phase) {
 unsigned cpu=raw_smp_processor_id(),spins;
 if (phase==0 && !in_nmi() && cpu==measurement.task_cpu) {
  for (unsigned c=0;c<4;c++) {WRITE_ONCE(entered[c],0);WRITE_ONCE(done[c],0);}
  WRITE_ONCE(released,false);WRITE_ONCE(task_live,true);
  smp_store_release(&armed,true);measurement.fires++;
  for (unsigned c=0;c<4;c++) if (c!=cpu) apic->send_IPI(c,NMI_VECTOR);
  for (spins=0;spins<SPIN_LIMIT && !all_flags(entered);spins++) cpu_relax();
  if (!all_flags(entered)) measurement.timeouts[cpu]++;
 } else if (phase==1 && in_nmi() && cpu!=measurement.task_cpu) {
  smp_store_release(&entered[cpu],1);
  for (spins=0;spins<SPIN_LIMIT && !smp_load_acquire(&released);spins++) cpu_relax();
  if (!smp_load_acquire(&released)) measurement.timeouts[cpu]++;
  measurement.overlap[cpu]+=all_flags(entered) && READ_ONCE(task_live);
 } else if (phase==2 && !in_nmi() && cpu==measurement.task_cpu) {
  measurement.overlap[cpu]+=all_flags(entered) && READ_ONCE(task_live);
  smp_store_release(&released,true);
  for (spins=0;spins<SPIN_LIMIT && !all_flags(done);spins++) cpu_relax();
  if (!all_flags(done)) measurement.timeouts[cpu]++;
  WRITE_ONCE(task_live,false);smp_store_release(&armed,false);
 }
}
__bpf_kfunc_end_defs();
BTF_KFUNCS_START(cross_frame_ids)
BTF_ID_FLAGS(func,cross_frame_sync)
BTF_KFUNCS_END(cross_frame_ids)
static const struct btf_kfunc_id_set cross_frame_set={.owner=THIS_MODULE,.set=&cross_frame_ids};
static struct frame_cell *body_cell(void) {return &measurement.native.cpu[raw_smp_processor_id()];}
#define BODY_NOINLINE noinline __attribute__((__noclone__))
#define BODY_UNROLL
#include "body.h"
static void invoke_entry(u64 seed,unsigned kind) {
 if (!measurement.compiled) frame_body(seed,kind);
 else if (!kind) trace_cross_frame_task_tp(seed,kind);
 else trace_cross_frame_nmi_tp(seed,kind);
}
static int nmi_callback(unsigned type,struct pt_regs *regs) {
 unsigned cpu=raw_smp_processor_id(),pc;int nesting;bool irq;
 if (!smp_load_acquire(&armed) || cpu>=4 || cpu==measurement.task_cpu) return NMI_DONE;
 irq=irqs_disabled();pc=preempt_count();nesting=rcu_preempt_depth();
 measurement.not_nmi[cpu]+=!in_nmi();measurement.irq_enabled[cpu]+=!irq;
 measurement.missing_regs[cpu]+=!regs;
 invoke_entry(0x50000000ULL+cpu*0x100000+sequence*0x1000,1);
 measurement.changed_state[cpu]+=irq!=irqs_disabled() || pc!=preempt_count() || nesting!=rcu_preempt_depth();
 measurement.delivered[cpu]++;smp_store_release(&done[cpu],1);
 return NMI_HANDLED;
}
static int observe(struct bpf_prog *program) {
 void *aux,*storage[2];struct bpf_prog **frames;unsigned count;
 memcpy(&aux,(char *)program+IMAGE_PROG_AUX,sizeof(aux));
 memcpy(&count,(char *)aux+IMAGE_AUX_FUNC_CNT,sizeof(count));
 memcpy(&frames,(char *)aux+IMAGE_AUX_FUNC,sizeof(frames));
 if (count!=3 || !frames) return -EINVAL;
 /* Frame 0 is the small entry; frames 1/2 are the live caller/callee. */
 for (unsigned f=0;f<2;f++) {
  void *frame_aux;
  memcpy(&frame_aux,(char *)frames[f+1]+IMAGE_PROG_AUX,sizeof(frame_aux));
  memcpy(&measurement.frame_depth[f],(char *)frame_aux+IMAGE_AUX_STACK_DEPTH,sizeof(unsigned));
  memcpy(&storage[f],(char *)frame_aux+IMAGE_AUX_PRIV_STACK_PTR,sizeof(storage[f]));
  measurement.frame_private[f]=storage[f]!=NULL;
  if (storage[f]) {
   measurement.distinct_cpu_bases[f]=1;
   for (unsigned a=0;a<4;a++) for (unsigned b=a+1;b<4;b++)
    measurement.distinct_cpu_bases[f]&=per_cpu_ptr(storage[f],a)!=per_cpu_ptr(storage[f],b);
  }
 }
 measurement.distinct_frames=storage[0]!=storage[1];
 return 0;
}
static long invoke(struct file *file,unsigned cmd,unsigned long arg) {
 struct frame_request input;struct bpf_prog *program=NULL;unsigned long flags;long error=0;
 bool irq;unsigned pc;int nesting;
 if (cmd!=FRAME_RUN || copy_from_user(&input,(void __user *)arg,sizeof(input))) return -EINVAL;
 if (input.compiled>1 || input.task_cpu>3 || raw_smp_processor_id()!=input.task_cpu) return -EINVAL;
 mutex_lock(&control_lock);memset(&measurement,0,sizeof(measurement));
 measurement.fd=input.fd;measurement.compiled=input.compiled;measurement.task_cpu=input.task_cpu;
 if (input.compiled) {
  program=bpf_prog_get_type(input.fd,BPF_PROG_TYPE_RAW_TRACEPOINT);
  if (IS_ERR(program)) {error=PTR_ERR(program);program=NULL;goto out;}
  error=observe(program);if (error) goto out;
 }
 rcu_read_lock();preempt_disable();local_irq_save(flags);
 irq=irqs_disabled();pc=preempt_count();nesting=rcu_preempt_depth();
 for (sequence=0;sequence<FRAME_ROUNDS;sequence++) {
  invoke_entry(0x10000000ULL+input.task_cpu*0x100000+sequence*0x1000,0);
  measurement.attempts++;
  measurement.changed_state[input.task_cpu]+=irq!=irqs_disabled() || pc!=preempt_count() || nesting!=rcu_preempt_depth();
  if (measurement.timeouts[0] || measurement.timeouts[1] || measurement.timeouts[2] || measurement.timeouts[3]) {error=-ETIMEDOUT;break;}
 }
 local_irq_restore(flags);preempt_enable();rcu_read_unlock();
 if (copy_to_user((void __user *)arg,&measurement,sizeof(measurement))) error=-EFAULT;
out:
 if (program) bpf_prog_put(program);
 mutex_unlock(&control_lock);return error;
}
static const struct file_operations operations={.owner=THIS_MODULE,.unlocked_ioctl=invoke};
static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="cross-cpu-frames",.fops=&operations};
static int __init start(void) {
 int error=register_btf_kfunc_id_set(BPF_PROG_TYPE_RAW_TRACEPOINT,&cross_frame_set);
 if (error) return error;
 error=register_nmi_handler(NMI_LOCAL,nmi_callback,NMI_FLAG_FIRST,"cross-cpu-frames");
 if (error) return error;
 error=misc_register(&device);if (error) unregister_nmi_handler(NMI_LOCAL,"cross-cpu-frames");return error;
}
static void __exit stop(void) {misc_deregister(&device);unregister_nmi_handler(NMI_LOCAL,"cross-cpu-frames");}
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: one compiled caller/callee instance on four simultaneous CPUs");
