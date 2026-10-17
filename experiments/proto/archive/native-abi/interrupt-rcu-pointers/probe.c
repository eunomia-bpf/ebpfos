// SPDX-License-Identifier: GPL-2.0
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/hrtimer.h>
#include <linux/interrupt.h>
#include <linux/ktime.h>
#include <linux/rcupdate.h>
#include <linux/uaccess.h>
#include <linux/mutex.h>
#include <linux/slab.h>
#include "abi.h"
#define CREATE_TRACE_POINTS
#include "px3_trace.h"

static DEFINE_MUTEX(control_lock);
static struct hrtimer timer;
static struct px3_request *measurement;
static unsigned phase, ticks;
static int done;

static void measure(unsigned kind, unsigned seed)
{
 struct px3_native_cell *cell = &measurement->cell[kind][phase];
 struct task_struct *parent = rcu_dereference(current->real_parent);
 int depth = rcu_preempt_depth();
 unsigned pc = preempt_count();
 bool irq = irqs_disabled();
 unsigned expected = (seed ^ (current->tgid * 33) ^ parent->tgid) & 0x7fffffff;
 if (!cell->calls) cell->depth_min = cell->depth_max = depth;
 if (depth < cell->depth_min) cell->depth_min = depth;
 if (depth > cell->depth_max) cell->depth_max = depth;
 cell->hard += in_hardirq() != 0;
 cell->irq_disabled += irq;
 cell->watching += rcu_is_watching();
 trace_px3_rcu_entry_tp(seed, kind, phase, expected, depth);
 cell->changed_irq += irq != irqs_disabled();
 cell->changed_rcu += depth != rcu_preempt_depth();
 cell->changed_preempt += pc != preempt_count();
 cell->calls++;
}

static enum hrtimer_restart callback(struct hrtimer *unused)
{
 measure(1, 0x10000 + ticks);
 if (++ticks == PX3_CALLS) {
  smp_store_release(&done, 1);
  return HRTIMER_NORESTART;
 }
 hrtimer_forward_now(&timer, ns_to_ktime(100000));
 return HRTIMER_RESTART;
}

static long invoke(struct file *file, unsigned cmd, unsigned long arg)
{
 struct px3_request *r;
 unsigned i, j;
 long err = 0;
 u64 deadline;
 if (cmd != PX3_RUN) return -EINVAL;
 r = kzalloc(sizeof(*r), GFP_KERNEL);
 if (!r) return -ENOMEM;
 mutex_lock(&control_lock);
 measurement = r;
 for (phase = 0; phase < PX3_PHASES; phase++) {
  /* Task entries explicitly supply the non-sleepable RCU guarantee. */
  for (j = 0; j <= phase; j++) rcu_read_lock();
  preempt_disable();
  r->cpu = smp_processor_id();
  for (i = 0; i < PX3_CALLS; i++) measure(0, i);
  preempt_enable();
  for (j = 0; j <= phase; j++) rcu_read_unlock();

  /* The timer is armed only after task entries finish: no program recursion.
   * Its actual hard IRQ interrupts this native scope at nesting 0, 1 or 2. */
  for (j = 0; j < phase; j++) rcu_read_lock();
  preempt_disable();
  ticks = 0;
  WRITE_ONCE(done, 0);
  deadline = ktime_get_ns() + 2000000000ULL;
  hrtimer_start(&timer, ns_to_ktime(100000), HRTIMER_MODE_REL_PINNED_HARD);
  while (!smp_load_acquire(&done) && ktime_get_ns() < deadline) cpu_relax();
  r->timeout += !smp_load_acquire(&done);
  preempt_enable();
  for (j = 0; j < phase; j++) rcu_read_unlock();
  hrtimer_cancel(&timer);
  if (r->timeout) break;
 }
 measurement = NULL;
 if (copy_to_user((void __user *)arg, r, sizeof(*r))) err = -EFAULT;
 mutex_unlock(&control_lock);
 kfree(r);
 return err;
}

static const struct file_operations operations = {
 .owner = THIS_MODULE, .unlocked_ioctl = invoke,
};
static struct miscdevice device = {
 .minor = MISC_DYNAMIC_MINOR, .name = "px3-rcu-pointer", .fops = &operations,
};
static int __init start(void)
{
 hrtimer_setup(&timer, callback, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 return misc_register(&device);
}
static void __exit stop(void)
{
 misc_deregister(&device);
 hrtimer_cancel(&timer);
}
module_init(start); module_exit(stop);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: protected pointers under inherited interrupt RCU scopes");
