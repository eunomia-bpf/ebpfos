// SPDX-License-Identifier: GPL-2.0
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/bpf.h>
#include <linux/filter.h>
#include <linux/hrtimer.h>
#include <linux/interrupt.h>
#include <linux/ktime.h>
#include <linux/rcupdate.h>
#include <linux/uaccess.h>
#include <linux/mutex.h>
#include <linux/slab.h>
#include <asm/irq_regs.h>
#include "abi.h"
#define CREATE_TRACE_POINTS
#include "px3_trace.h"

static DEFINE_MUTEX(control_lock);
static struct hrtimer timer;
static struct bpf_prog *programs[2];
static struct px3_request *measurement;
extern char px3_native_begin[], px3_native_end[];

static noinline __attribute__((__noclone__)) void native_call(u64 seed, unsigned int kind)
{
 volatile u64 scratch[8];
 unsigned int i, bad = 0;
 for (i = 0; i < 8; i++) scratch[i] = seed + i;
 asm volatile(".globl px3_native_begin\npx3_native_begin:" ::: "memory");
 for (i = 0; i < 256; i++)
  asm volatile("lock; orq $0, %0" : "+m"(scratch[0]) : : "cc", "memory");
 asm volatile(".globl px3_native_end\npx3_native_end:" ::: "memory");
 for (i = 0; i < 8; i++) bad |= scratch[i] != seed + i;
 measurement->native.calls[kind]++;
 measurement->native.errors[kind] += bad != 0;
}
static void invoke_entry(u64 seed, unsigned int kind)
{
 if (!measurement->mode) {
  native_call(seed, kind);
 } else if (measurement->mode == 3) {
  u64 args[2] = {seed, kind};
  /* Intentional invalid-entry diagnostic: omit the raw-tracepoint recursion
   * guard. This is confined to a guest and to scalar scratch, never product.
   */
  bpf_prog_run(programs[0], args);
 } else if (!kind) {
  trace_px3_private_task_tp(seed, kind);
 } else {
  trace_px3_private_timer_tp(seed, kind);
 }
}
static enum hrtimer_restart callback(struct hrtimer *unused)
{
 struct pt_regs *regs = get_irq_regs();
 unsigned long begin = measurement->mode ? (unsigned long)programs[0]->bpf_func : (unsigned long)px3_native_begin;
 unsigned long end = measurement->mode ? begin + programs[0]->jited_len : (unsigned long)px3_native_end;
 unsigned long ip = regs ? instruction_pointer(regs) : 0;
 bool irq = irqs_disabled();
 unsigned int pc = preempt_count();
 int depth = rcu_preempt_depth();
 measurement->not_hard += !in_hardirq(); measurement->irq_enabled += !irq;
 measurement->missing_regs += !regs;
 if (ip >= begin && ip < end) {
  measurement->text_hits++;
  if (ip - begin < PX3_HIST) measurement->offsets[ip - begin]++;
 }
 invoke_entry(0x5a5a0000ULL + measurement->timer_attempts, 1);
 measurement->changed_state += irq != irqs_disabled() || pc != preempt_count() || depth != rcu_preempt_depth();
 measurement->timer_attempts++;
 hrtimer_forward_now(&timer, ns_to_ktime(100000)); return HRTIMER_RESTART;
}
static long invoke(struct file *file, unsigned int cmd, unsigned long arg)
{
 struct px3_request *r;
 unsigned int i;
 u64 start;
 long err = 0;
 if (cmd != PX3_RUN) return -EINVAL;
 r = kzalloc(sizeof(*r), GFP_KERNEL);
 if (!r) return -ENOMEM;
 if (copy_from_user(r, (void __user *)arg, sizeof(*r))) { err = -EFAULT; goto free; }
 if (r->mode > 3) { err = -EINVAL; goto free; }
 memset((char *)r + offsetof(struct px3_request, cpu), 0,
        sizeof(*r) - offsetof(struct px3_request, cpu));
 mutex_lock(&control_lock);
 if (r->mode) {
  for (i = 0; i < 2; i++) {
   programs[i] = bpf_prog_get_type(r->fd[i], BPF_PROG_TYPE_RAW_TRACEPOINT);
   if (IS_ERR(programs[i])) { err = PTR_ERR(programs[i]); programs[i] = NULL; goto release; }
   if (!programs[i]->jited) { err = -EINVAL; goto release; }
  }
 }
 measurement = r;
 rcu_read_lock(); preempt_disable();
 r->cpu = smp_processor_id();
 r->text_bytes = r->mode ? programs[0]->jited_len : px3_native_end - px3_native_begin;
 start = ktime_get_ns();
 hrtimer_start(&timer, ns_to_ktime(100000), HRTIMER_MODE_REL_PINNED_HARD);
 for (i = 0; i < PX3_CALLS; i++) {
  invoke_entry(0x10000000ULL + i, 0); r->task_attempts++;
 }
 hrtimer_cancel(&timer);
 r->elapsed_ns = ktime_get_ns() - start;
 preempt_enable(); rcu_read_unlock();
 measurement = NULL;
 if (copy_to_user((void __user *)arg, r, sizeof(*r))) err = -EFAULT;
release:
 for (i = 0; i < 2; i++) { if (programs[i]) bpf_prog_put(programs[i]); programs[i] = NULL; }
 mutex_unlock(&control_lock);
free:
 kfree(r); return err;
}
static const struct file_operations operations = {.owner = THIS_MODULE, .unlocked_ioctl = invoke};
static struct miscdevice device = {.minor = MISC_DYNAMIC_MINOR, .name = "px3-private", .fops = &operations};
static int __init start(void)
{
 hrtimer_setup(&timer, callback, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 return misc_register(&device);
}
static void __exit stop(void) { misc_deregister(&device); }
module_init(start); module_exit(stop); MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: raw-tracepoint private stack and entry nesting");
