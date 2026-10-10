// SPDX-License-Identifier: GPL-2.0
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
#include <linux/slab.h>
#include <asm/apic.h>
#include <asm/nmi.h>
#include "abi.h"
#include "frame_layout.h"
#define CREATE_TRACE_POINTS
#include "px3_trace.h"
static DEFINE_MUTEX(control_lock);
static struct bpf_prog *programs[2];
static struct px3_request *measurement;
static bool armed;

__bpf_kfunc_start_defs();
__bpf_kfunc void px3_subnmi_fire(void)
{
 unsigned int spins;
 if (!measurement || in_nmi()) return;
 measurement->fires++;
 WRITE_ONCE(armed, true);
 apic->send_IPI(smp_processor_id(), NMI_VECTOR);
 for (spins = 0; spins < 1000000 && READ_ONCE(armed); spins++) cpu_relax();
 if (READ_ONCE(armed)) { measurement->timeouts++; WRITE_ONCE(armed, false); }
}
__bpf_kfunc_end_defs();
BTF_KFUNCS_START(px3_subnmi_ids)
BTF_ID_FLAGS(func, px3_subnmi_fire)
BTF_KFUNCS_END(px3_subnmi_ids)
static const struct btf_kfunc_id_set px3_subnmi_set = {.owner = THIS_MODULE, .set = &px3_subnmi_ids};

static noinline __attribute__((__noclone__)) void native_child(u64 seed, unsigned int kind, volatile u64 *parent)
{
 volatile u64 scratch[16];
 unsigned int i, bad = 0, parent_bad = 0;
 for (i = 0; i < 16; i++) scratch[i] = seed + 0x100 + i;
 if (!kind) px3_subnmi_fire();
 for (i = 0; i < 16; i++) {
  bad |= scratch[i] != seed + 0x100 + i;
  parent_bad |= parent[i] != seed + i;
 }
 measurement->native.child_calls[kind]++;
 measurement->native.child_errors[kind] += bad != 0;
 measurement->native.parent_errors[kind] += parent_bad != 0;
}
static noinline __attribute__((__noclone__)) void native_call(u64 seed, unsigned int kind)
{
 volatile u64 scratch[16];
 unsigned int i, bad = 0;
 for (i = 0; i < 16; i++) scratch[i] = seed + i;
 native_child(seed, kind, scratch);
 for (i = 0; i < 16; i++) bad |= scratch[i] != seed + i;
 measurement->native.calls[kind]++;
 measurement->native.errors[kind] += bad != 0;
}
static void invoke_entry(u64 seed, unsigned int kind)
{
 if (!measurement->mode) native_call(seed, kind);
 else if (!kind) trace_px3_subnmi_task_tp(seed, kind);
 else trace_px3_subnmi_entry_tp(seed, kind);
}
static int nmi_callback(unsigned int type, struct pt_regs *regs)
{
 bool irq;
 unsigned int pc;
 int nesting;
 if (!READ_ONCE(armed) || !measurement || smp_processor_id() != measurement->cpu) return NMI_DONE;
 irq = irqs_disabled(); pc = preempt_count(); nesting = rcu_preempt_depth();
 measurement->not_nmi += !in_nmi(); measurement->irq_enabled += !irq;
 measurement->missing_regs += !regs;
 measurement->outer_live += READ_ONCE(armed);
 invoke_entry(0x5a5a0000ULL + measurement->nmi_attempts, 1);
 measurement->changed_state += irq != irqs_disabled() || pc != preempt_count() || nesting != rcu_preempt_depth();
 measurement->nmi_attempts++;
 WRITE_ONCE(armed, false);
 return NMI_HANDLED;
}
static long invoke(struct file *file, unsigned int cmd, unsigned long arg)
{
 struct px3_request *r;
 void *frame_storage[2][2] = {};
 unsigned int i;
 unsigned long flags;
 bool irq;
 unsigned int pc;
 int nesting;
 u64 start;
 long err = 0;
 if (cmd != PX3_RUN) { pr_info("PX3_SUBNMI_DIAG cmd=%u expected=%u\n", cmd, (unsigned int)PX3_RUN); return -EINVAL; }
 r = kzalloc(sizeof(*r), GFP_KERNEL);
 if (!r) return -ENOMEM;
 if (copy_from_user(r, (void __user *)arg, sizeof(*r))) { err = -EFAULT; goto free; }
 if (r->mode > 2) { err = -EINVAL; goto free; }
 memset((char *)r + offsetof(struct px3_request, cpu), 0, sizeof(*r) - offsetof(struct px3_request, cpu));
 mutex_lock(&control_lock);
 if (r->mode) {
  for (i = 0; i < 2; i++) {
   programs[i] = bpf_prog_get_type(r->fd[i], BPF_PROG_TYPE_RAW_TRACEPOINT);
   if (IS_ERR(programs[i])) { pr_info("PX3_SUBNMI_DIAG instance=%u fd=%d status=%ld\n", i, r->fd[i], PTR_ERR(programs[i])); err = PTR_ERR(programs[i]); programs[i] = NULL; goto release; }
  }
  for (i = 0; i < 2; i++) {
   unsigned int j;
   /* Observation only: live headers differ from the boot image member layout. */
   void *aux;
   struct bpf_prog **frames;
   memcpy(&aux, (char *)programs[i] + IMAGE_PROG_AUX, sizeof(aux));
   memcpy(&r->func_count[i], (char *)aux + IMAGE_AUX_FUNC_CNT, sizeof(r->func_count[i]));
   memcpy(&frames, (char *)aux + IMAGE_AUX_FUNC, sizeof(frames));
   if (r->func_count[i] != 2 || !frames) { err = -EINVAL; goto release; }
   for (j = 0; j < 2; j++) {
    void *frame_aux, *storage;
    memcpy(&frame_aux, (char *)frames[j] + IMAGE_PROG_AUX, sizeof(frame_aux));
    memcpy(&r->frame_depth[i][j], (char *)frame_aux + IMAGE_AUX_STACK_DEPTH, sizeof(r->frame_depth[i][j]));
    memcpy(&storage, (char *)frame_aux + IMAGE_AUX_PRIV_STACK_PTR, sizeof(storage));
    r->frame_private[i][j] = storage != NULL;
    frame_storage[i][j] = storage;
   }
   r->distinct_frames[i] = frame_storage[i][0] != frame_storage[i][1];
  }
  r->distinct_instances = 1;
  for (i = 0; i < 2; i++) {
   unsigned int j;
   for (j = 0; j < 2; j++)
    r->distinct_instances &= frame_storage[0][i] != frame_storage[1][j];
  }
  r->stack_depth = r->frame_depth[0][0];
  r->private_outer = r->frame_private[0][0];
  r->private_inner = r->frame_private[1][0];
 }
 measurement = r;
 rcu_read_lock(); preempt_disable(); local_irq_save(flags);
 r->cpu = smp_processor_id();
 irq = irqs_disabled(); pc = preempt_count(); nesting = rcu_preempt_depth();
 start = ktime_get_ns();
 for (i = 0; i < PX3_CALLS; i++) {
  invoke_entry(0x10000000ULL + i, 0); r->task_attempts++;
  r->changed_state += irq != irqs_disabled() || pc != preempt_count() || nesting != rcu_preempt_depth();
 }
 r->elapsed_ns = ktime_get_ns() - start;
 local_irq_restore(flags); preempt_enable(); rcu_read_unlock();
 measurement = NULL;
 if (copy_to_user((void __user *)arg, r, sizeof(*r))) err = -EFAULT;
release:
 for (i = 0; i < 2; i++) { if (programs[i]) bpf_prog_put(programs[i]); programs[i] = NULL; }
 mutex_unlock(&control_lock);
free:
 kfree(r); return err;
}
static const struct file_operations operations = {.owner = THIS_MODULE, .unlocked_ioctl = invoke};
static struct miscdevice device = {.minor = MISC_DYNAMIC_MINOR, .name = "px3-subprogram-nmi", .fops = &operations};
static int __init start(void)
{
 int err = register_btf_kfunc_id_set(BPF_PROG_TYPE_RAW_TRACEPOINT, &px3_subnmi_set);
 if (err) return err;
 err = register_nmi_handler(NMI_LOCAL, nmi_callback, NMI_FLAG_FIRST, "px3-subprogram-nmi");
 if (err) return err;
 err = misc_register(&device);
 if (err) unregister_nmi_handler(NMI_LOCAL, "px3-subprogram-nmi");
 return err;
}
static void __exit stop(void) { misc_deregister(&device); unregister_nmi_handler(NMI_LOCAL, "px3-subprogram-nmi"); }
module_init(start); module_exit(stop); MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: stock BPF caller/callee private frames across NMI entry");
