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
#define CREATE_TRACE_POINTS
#include "px3_trace.h"
static DEFINE_MUTEX(control_lock);
static struct bpf_prog *programs[2];
static struct px3_request *measurement;
static bool armed;

__bpf_kfunc_start_defs();
__bpf_kfunc void px3_nmi_fire(void)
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
BTF_KFUNCS_START(px3_nmi_ids)
BTF_ID_FLAGS(func, px3_nmi_fire)
BTF_KFUNCS_END(px3_nmi_ids)
static const struct btf_kfunc_id_set px3_nmi_set = {.owner = THIS_MODULE, .set = &px3_nmi_ids};

static noinline __attribute__((__noclone__)) void native_call(u64 seed, unsigned int kind)
{
 volatile u64 scratch[16];
 unsigned int i, bad = 0;
 for (i = 0; i < 16; i++) scratch[i] = seed + i;
 if (!kind) px3_nmi_fire();
 for (i = 0; i < 16; i++) bad |= scratch[i] != seed + i;
 measurement->native.calls[kind]++;
 measurement->native.errors[kind] += bad != 0;
}
static void invoke_entry(u64 seed, unsigned int kind)
{
 if (!measurement->mode) native_call(seed, kind);
 else if (!kind) trace_px3_nmi_task_tp(seed, kind);
 else trace_px3_nmi_entry_tp(seed, kind);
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
 unsigned int i;
 unsigned long flags;
 bool irq;
 unsigned int pc;
 int nesting;
 u64 start;
 long err = 0;
 if (cmd != PX3_RUN) return -EINVAL;
 r = kzalloc(sizeof(*r), GFP_KERNEL);
 if (!r) return -ENOMEM;
 if (copy_from_user(r, (void __user *)arg, sizeof(*r))) { err = -EFAULT; goto free; }
 if (r->mode > 2) { err = -EINVAL; goto free; }
 memset((char *)r + offsetof(struct px3_request, cpu), 0, sizeof(*r) - offsetof(struct px3_request, cpu));
 mutex_lock(&control_lock);
 if (r->mode) {
  for (i = 0; i < 2; i++) {
   programs[i] = bpf_prog_get_type(r->fd[i], BPF_PROG_TYPE_RAW_TRACEPOINT);
   if (IS_ERR(programs[i])) { err = PTR_ERR(programs[i]); programs[i] = NULL; goto release; }
  }
  r->stack_depth = programs[0]->aux->stack_depth;
  r->private_outer = programs[0]->aux->priv_stack_ptr != NULL;
  r->private_inner = programs[1]->aux->priv_stack_ptr != NULL;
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
static struct miscdevice device = {.minor = MISC_DYNAMIC_MINOR, .name = "px3-private-nmi", .fops = &operations};
static int __init start(void)
{
 int err = register_btf_kfunc_id_set(BPF_PROG_TYPE_RAW_TRACEPOINT, &px3_nmi_set);
 if (err) return err;
 err = register_nmi_handler(NMI_LOCAL, nmi_callback, NMI_FLAG_FIRST, "px3-private-nmi");
 if (err) return err;
 err = misc_register(&device);
 if (err) unregister_nmi_handler(NMI_LOCAL, "px3-private-nmi");
 return err;
}
static void __exit stop(void) { misc_deregister(&device); unregister_nmi_handler(NMI_LOCAL, "px3-private-nmi"); }
module_init(start); module_exit(stop); MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: stock BPF private-stack entry from a self-NMI");
