// SPDX-License-Identifier: GPL-2.0
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/bpf.h>
#include <linux/filter.h>
#include <linux/skbuff.h>
#include <linux/hrtimer.h>
#include <linux/interrupt.h>
#include <linux/ktime.h>
#include <linux/rcupdate.h>
#include <linux/uaccess.h>
#include <linux/mutex.h>
#include <linux/slab.h>
#include <asm/irq_regs.h>
#include "abi.h"

static DEFINE_MUTEX(control_lock);
static struct bpf_prog *programs[4];
static struct hrtimer timer;
static struct px3_nested *nested;
static bool compiled;
static unsigned int variant;
static u64 native_shared;
extern char px3_loop_begin[], px3_loop_end[];

static noinline __attribute__((__noclone__)) u32 native_long(u32 seed, bool shared)
{
 u64 local = seed;
 u64 *word = shared ? &native_shared : &local;
 unsigned int i;
 WRITE_ONCE(*word, seed);
 /* These symbols locate the live-word loop in the native instruction stream. */
 asm volatile(".globl px3_loop_begin\npx3_loop_begin:" ::: "memory");
 for (i = 0; i < 256; i++)
  asm volatile("lock; orq $0, %0" : "+m"(*word) : : "cc", "memory");
 asm volatile(".globl px3_loop_end\npx3_loop_end:" ::: "memory");
 return READ_ONCE(*word);
}
static noinline u32 native_short(u32 seed, unsigned int which)
{
 u64 local = seed;
 if (!which)
  asm volatile("lock; orq $0, %0" : "+m"(local) : : "cc", "memory");
 else
  smp_mb();
 return READ_ONCE(local);
}
static u32 call(unsigned int which, u32 seed)
{
 struct sk_buff skb = {};
 if (!compiled)
  return which < 2 ? native_short(seed, which) : native_long(seed, which == 3);
 skb.len = seed;
 return bpf_prog_run(programs[which], &skb);
}
static enum hrtimer_restart callback(struct hrtimer *unused)
{
 struct pt_regs *regs = get_irq_regs();
 unsigned long begin = compiled ? (unsigned long)programs[variant]->bpf_func : (unsigned long)px3_loop_begin;
 unsigned long end = compiled ? begin + programs[variant]->jited_len : (unsigned long)px3_loop_end;
 unsigned long ip = regs ? instruction_pointer(regs) : 0;
 u32 seed = 0x5a5a0000u + (nested->timer_calls & 0xffff);
 bool irq = irqs_disabled();
 unsigned int pc = preempt_count();
 int depth = rcu_preempt_depth();
 nested->not_hard += !in_hardirq();
 nested->irq_enabled += !irq;
 nested->missing_regs += !regs;
 if (ip >= begin && ip < end) {
  nested->text_hits++;
  if (ip - begin < PX3_HIST) nested->offsets[ip - begin]++;
 }
 nested->timer_errors += call(variant, seed) != seed;
 nested->changed_state += irq != irqs_disabled() || pc != preempt_count() || depth != rcu_preempt_depth();
 nested->timer_calls++;
 hrtimer_forward_now(&timer, ns_to_ktime(100000));
 return HRTIMER_RESTART;
}
static void experiment(struct px3_request *r)
{
 unsigned int round, pos, i, n = 0;
 compiled = r->compiled;
 for (round = 0; round < PX3_ROUNDS; round++) {
  for (pos = 0; pos < 2; pos++) {
   struct px3_sample *s = &r->samples[n++];
   u64 start;
   unsigned int which = (round + pos) & 1;
   s->variant = which; s->round = round;
   rcu_read_lock(); preempt_disable();
   start = ktime_get_ns();
   for (i = 0; i < PX3_CALLS; i++) s->errors += call(which, i) != i;
   s->elapsed_ns = ktime_get_ns() - start;
   preempt_enable(); rcu_read_unlock();
  }
 }
 for (variant = 2; variant < 4; variant++) {
  nested = &r->nested[variant - 2];
  rcu_read_lock(); preempt_disable();
  nested->cpu = smp_processor_id();
  nested->text_bytes = compiled ? programs[variant]->jited_len : px3_loop_end - px3_loop_begin;
  hrtimer_start(&timer, ns_to_ktime(100000), HRTIMER_MODE_REL_PINNED_HARD);
  for (i = 0; i < PX3_CALLS; i++) {
   u32 seed = 0x10000000u ^ i;
   nested->task_errors += call(variant, seed) != seed;
   nested->task_calls++;
  }
  hrtimer_cancel(&timer);
  preempt_enable(); rcu_read_unlock();
 }
}
static long invoke(struct file *file, unsigned int cmd, unsigned long arg)
{
 struct px3_request *r;
 long err = 0;
 unsigned int i;
 if (cmd != PX3_RUN) return -EINVAL;
 r = kzalloc(sizeof(*r), GFP_KERNEL);
 if (!r) return -ENOMEM;
 if (copy_from_user(r, (void __user *)arg, sizeof(*r))) { err = -EFAULT; goto free; }
 if (r->compiled > 1) { err = -EINVAL; goto free; }
 memset(r->samples, 0, sizeof(r->samples)); memset(r->nested, 0, sizeof(r->nested));
 mutex_lock(&control_lock);
 for (i = 0; i < 4; i++) {
  programs[i] = bpf_prog_get_type(r->fd[i], BPF_PROG_TYPE_SOCKET_FILTER);
  if (IS_ERR(programs[i])) { err = PTR_ERR(programs[i]); programs[i] = NULL; goto release; }
  if (!programs[i]->jited) { err = -EINVAL; goto release; }
 }
 experiment(r);
 if (copy_to_user((void __user *)arg, r, sizeof(*r))) err = -EFAULT;
release:
 for (i = 0; i < 4; i++) { if (programs[i]) bpf_prog_put(programs[i]); programs[i] = NULL; }
 mutex_unlock(&control_lock);
free:
 kfree(r); return err;
}
static const struct file_operations operations = {.owner = THIS_MODULE, .unlocked_ioctl = invoke};
static struct miscdevice device = {.minor = MISC_DYNAMIC_MINOR, .name = "px3-stack", .fops = &operations};
static int __init start(void)
{
 hrtimer_setup(&timer, callback, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 return misc_register(&device);
}
static void __exit stop(void) { misc_deregister(&device); }
module_init(start); module_exit(stop); MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: stack barrier retention and nested hard entry");
