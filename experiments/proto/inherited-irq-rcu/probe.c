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
#include "abi.h"

static struct bpf_prog *programs[PX3_VARIANTS];
static struct px3_results results;
static struct hrtimer timer;
static DEFINE_MUTEX(control_lock);
static unsigned int ticks;
static int started, done;

static void measure(unsigned int variant, struct px3_measure *m, u32 value)
{
 struct sk_buff skb = {};
 bool irq = irqs_disabled();
 int depth = rcu_preempt_depth();
 unsigned int pc = preempt_count();
 u64 start, elapsed;
 u32 out;

 skb.len = value;
 if (!m->calls || depth < m->rcu_min)
  m->rcu_min = depth;
 if (!m->calls || depth > m->rcu_max)
  m->rcu_max = depth;
 m->hard += in_hardirq() != 0;
 m->irq_disabled += irq;
 m->watching += rcu_is_watching();
 start = ktime_get_ns();
 out = bpf_prog_run(programs[variant], &skb);
 elapsed = ktime_get_ns() - start;
 m->total_ns += elapsed;
 if (elapsed > m->max_ns)
  m->max_ns = elapsed;
 m->wrong_value += out != (((value * 33) ^ 7) & 0x7fffffff);
 m->changed_irq += irq != irqs_disabled();
 m->changed_rcu += depth != rcu_preempt_depth();
 m->changed_preempt += pc != preempt_count();
 m->calls++;
}

static enum hrtimer_restart callback(struct hrtimer *unused)
{
 unsigned int i, v;
 for (i = 0; i < PX3_TICK_CALLS; i++)
  for (v = 0; v < PX3_VARIANTS; v++)
   measure(v, &results.timer[v], ticks * PX3_TICK_CALLS + i);
 if (++ticks == PX3_TIMER_TICKS) {
  smp_store_release(&done, 1);
  return HRTIMER_NORESTART;
 }
 hrtimer_forward_now(&timer, ns_to_ktime(1000000));
 return HRTIMER_RESTART;
}

static long invoke(struct file *file, unsigned int cmd, unsigned long arg)
{
 struct px3_bind bind;
 long err = 0;
 unsigned int v, i;
 mutex_lock(&control_lock);
 if (cmd == PX3_BIND) {
  if (started) { err = -EBUSY; goto out; }
  if (copy_from_user(&bind, (void __user *)arg, sizeof(bind))) {
   err = -EFAULT; goto out;
  }
  for (v = 0; v < PX3_VARIANTS; v++) {
   programs[v] = bpf_prog_get_type(bind.fd[v], BPF_PROG_TYPE_SOCKET_FILTER);
   if (IS_ERR(programs[v])) {
    err = PTR_ERR(programs[v]); programs[v] = NULL; goto release;
   }
   if (!programs[v]->jited) { err = -EINVAL; goto release; }
  }
  started = 1;
  /* Non-sleepable BPF's implicit RCU guarantee is the caller's obligation.
   * Provide it explicitly in this native task carrier. Hard IRQ entry has
   * the interrupt-side guarantee; it can also interrupt an outer RCU read.
   */
  for (i = 0; i < PX3_TASK_CALLS; i++) {
   rcu_read_lock();
   preempt_disable();
   for (v = 0; v < PX3_VARIANTS; v++)
    measure(v, &results.task[v], i);
   preempt_enable();
   rcu_read_unlock();
  }
  hrtimer_start(&timer, ns_to_ktime(1000000), HRTIMER_MODE_REL_PINNED_HARD);
 } else if (cmd == PX3_RESULTS) {
  if (!smp_load_acquire(&done)) { err = -EAGAIN; goto out; }
  if (copy_to_user((void __user *)arg, &results, sizeof(results)))
   err = -EFAULT;
 } else {
  err = -EINVAL;
 }
 goto out;
release:
 for (v = 0; v < PX3_VARIANTS; v++) {
  if (programs[v]) bpf_prog_put(programs[v]);
  programs[v] = NULL;
 }
out:
 mutex_unlock(&control_lock);
 return err;
}
static const struct file_operations operations = {
 .owner = THIS_MODULE, .unlocked_ioctl = invoke,
};
static struct miscdevice device = {
 .minor = MISC_DYNAMIC_MINOR, .name = "px3-inherited", .fops = &operations,
};
static int __init start(void)
{
 hrtimer_setup(&timer, callback, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 return misc_register(&device);
}
static void __exit stop(void)
{
 unsigned int v;
 misc_deregister(&device);
 hrtimer_cancel(&timer);
 for (v = 0; v < PX3_VARIANTS; v++)
  if (programs[v]) bpf_prog_put(programs[v]);
}
module_init(start); module_exit(stop);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: inherited IRQ/RCU state and owned BPF scopes");
