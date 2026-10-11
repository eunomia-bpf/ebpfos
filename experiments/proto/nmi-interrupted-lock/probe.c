// SPDX-License-Identifier: GPL-2.0-only
/* Test-only entry and NMI transport; all gate work stays in the measured body. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/bpf.h>
#include <linux/btf_ids.h>
#include <linux/interrupt.h>
#include <linux/rcupdate.h>
#include <linux/uaccess.h>
#include <linux/mutex.h>
#include <asm/apic.h>
#include <asm/nmi.h>
#include <asm/cmpxchg.h>
#include "abi.h"
#define CREATE_TRACE_POINTS
#include "gate_trace.h"
static DEFINE_MUTEX(control_lock);
static struct gate_request measurement;
static unsigned phase;
static bool armed,task_live;
__bpf_kfunc_start_defs();
__bpf_kfunc void gate_fire(unsigned next_phase){
 unsigned spins;
 if(in_nmi()||!READ_ONCE(task_live))return;
 WRITE_ONCE(phase,next_phase);measurement.fires++;WRITE_ONCE(armed,true);
 apic->send_IPI(raw_smp_processor_id(),NMI_VECTOR);
 for(spins=0;spins<10000000&&READ_ONCE(armed);spins++)cpu_relax();
 if(READ_ONCE(armed)){measurement.timeouts++;WRITE_ONCE(armed,false);}
}
__bpf_kfunc_end_defs();
BTF_KFUNCS_START(gate_ids)
BTF_ID_FLAGS(func,gate_fire)
BTF_KFUNCS_END(gate_ids)
static const struct btf_kfunc_id_set gate_set={.owner=THIS_MODULE,.set=&gate_ids};
static struct gate_stats *body_stats(void){return &measurement.native;}
static u64 gate_cas(u64 *word,u64 expected,u64 value){return cmpxchg(word,expected,value);}
#define BODY_NOINLINE noinline
#define BODY_UNROLL
#include "body.h"
static int callback(unsigned int type,struct pt_regs *regs){
 unsigned pc;int nesting,pf;bool irq;struct gate_request *r=&measurement;
 if(!READ_ONCE(armed)||raw_smp_processor_id()!=r->cpu)return NMI_DONE;
 irq=irqs_disabled();pc=preempt_count();nesting=rcu_preempt_depth();pf=current->pagefault_disabled;
 r->not_nmi+=!in_nmi();r->irq_enabled+=!irq;r->missing_regs+=!regs;r->outer_live+=READ_ONCE(task_live);
 if(r->compiled)trace_nmi_gate_entry_tp(r->seed,r->budget_index,READ_ONCE(phase));
 else gate_inner(r->seed,r->budget_index,READ_ONCE(phase));
 r->changed_state+=irq!=irqs_disabled()||pc!=preempt_count()||nesting!=rcu_preempt_depth()||pf!=current->pagefault_disabled;
 r->delivered++;WRITE_ONCE(armed,false);return NMI_HANDLED;
}
static long invoke(struct file *file,unsigned cmd,unsigned long arg){
 struct gate_request input;unsigned i;unsigned long flags;long err=0;
 if(cmd!=GATE_RUN)return -EINVAL;
 if(copy_from_user(&input,(void __user *)arg,sizeof(input)))return -EFAULT;
 if(input.compiled>1||input.budget_index>2)return -EINVAL;
 mutex_lock(&control_lock);memset(&measurement,0,sizeof(measurement));
 measurement.compiled=input.compiled;measurement.budget_index=input.budget_index;
 rcu_read_lock();preempt_disable();local_irq_save(flags);measurement.cpu=raw_smp_processor_id();
 for(i=0;i<GATE_CALLS;i++){
  measurement.seed=0x12340000ULL+i;WRITE_ONCE(task_live,true);
  if(measurement.compiled)trace_nmi_gate_task_tp(measurement.seed,measurement.budget_index);
  else measurement.outer_errors+=gate_outer(measurement.seed);
  WRITE_ONCE(task_live,false);
 }
 local_irq_restore(flags);preempt_enable();rcu_read_unlock();
 if(copy_to_user((void __user *)arg,&measurement,sizeof(measurement)))err=-EFAULT;
 mutex_unlock(&control_lock);return err;
}
static const struct file_operations operations={.owner=THIS_MODULE,.unlocked_ioctl=invoke};
static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="nmi-interrupted-lock",.fops=&operations};
static int __init start(void){
 int e=register_btf_kfunc_id_set(BPF_PROG_TYPE_RAW_TRACEPOINT,&gate_set);if(e)return e;
 e=register_nmi_handler(NMI_LOCAL,callback,NMI_FLAG_FIRST,"nmi-interrupted-lock");if(e)return e;
 e=misc_register(&device);if(e)unregister_nmi_handler(NMI_LOCAL,"nmi-interrupted-lock");return e;
}
static void __exit stop(void){misc_deregister(&device);unregister_nmi_handler(NMI_LOCAL,"nmi-interrupted-lock");}
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: NMI nonblocking acquisition across interrupted ownership");
