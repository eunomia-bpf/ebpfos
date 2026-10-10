// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: bottom-half masking is not actual softirq execution. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/completion.h>
#include <linux/hrtimer.h>
#include <linux/interrupt.h>
#include <linux/ktime.h>

#define ROUNDS 32
#define HOLD_NS (3ULL * NSEC_PER_MSEC)
#define WAIT_NS NSEC_PER_SEC
struct context {
 unsigned int cpu, pc, irq, soft, serving, task, hard, level;
};
struct observation {
 struct context start, inside, inner, timer, tasklet;
 unsigned int queued, callbacks, pending;
 unsigned int middle_queued, middle_callbacks, middle_pending;
 unsigned int after_release_callbacks, state_changed, timeout;
 u64 hold_ns;
};
static struct observation result;
static struct task_struct *reader_task;
static struct hrtimer timer;
static struct tasklet_struct tasklet;
static DECLARE_COMPLETION(reader_start);
static DECLARE_COMPLETION(reader_done);
static DECLARE_COMPLETION(tasklet_done);
static unsigned int mode, round_id, stopping, queued, callbacks;

static void observe(struct context *c)
{
 c->cpu = raw_smp_processor_id();
 c->pc = preempt_count();
 c->irq = irqs_disabled();
 c->soft = in_softirq() ? 1 : 0;
 c->serving = in_serving_softirq() ? 1 : 0;
 c->task = in_task() ? 1 : 0;
 c->hard = in_hardirq() ? 1 : 0;
 c->level = interrupt_context_level();
}

static void deferred(struct tasklet_struct *unused)
{
 observe(&result.tasklet);
 WRITE_ONCE(callbacks, READ_ONCE(callbacks) + 1);
 complete(&tasklet_done);
}

static enum hrtimer_restart tick(struct hrtimer *unused)
{
 observe(&result.timer);
 tasklet_schedule(&tasklet);
 smp_store_release(&queued, 1);
 return HRTIMER_NORESTART;
}

static void await_queue(void)
{
 u64 start = ktime_get_ns();
 while (!smp_load_acquire(&queued)) {
  if (ktime_get_ns() - start > WAIT_NS) {
   result.timeout = 1;
   break;
  }
  cpu_relax();
 }
}

static unsigned int pending(void)
{
 return !!(local_softirq_pending() & BIT(TASKLET_SOFTIRQ));
}

static void read_context(void)
{
 unsigned int pc = preempt_count();
 bool irq = irqs_disabled();
 unsigned long flags = 0;
 u64 start;
 preempt_disable(); /* Keep all selections and pending bits on CPU 1. */
 if (mode == 1 || mode == 2)
  local_bh_disable();
 if (mode == 2)
  local_bh_disable();
 if (mode == 3)
  local_irq_save(flags);
 observe(&result.start);
 start = ktime_get_ns();
 hrtimer_start(&timer, ns_to_ktime(500000), HRTIMER_MODE_REL_PINNED_HARD);
 if (mode != 3)
  await_queue();
 while (ktime_get_ns() - start < HOLD_NS)
  cpu_relax();
 if (mode == 2) {
  local_bh_enable(); /* The outer disable is still held. */
  observe(&result.inner);
  result.middle_queued = smp_load_acquire(&queued);
  result.middle_callbacks = READ_ONCE(callbacks);
  result.middle_pending = pending();
 }
 observe(&result.inside);
 result.queued = smp_load_acquire(&queued);
 result.callbacks = READ_ONCE(callbacks);
 result.pending = pending();
 if (mode == 1 || mode == 2)
  local_bh_enable();
 if (mode == 3) {
  local_irq_restore(flags);
  await_queue();
 }
 result.after_release_callbacks = READ_ONCE(callbacks);
 result.hold_ns = ktime_get_ns() - start;
 preempt_enable();
 hrtimer_cancel(&timer);
 if (!wait_for_completion_timeout(&tasklet_done, 2 * HZ))
  result.timeout = 1;
 tasklet_kill(&tasklet); /* Join the callback, not merely its completion store. */
 result.state_changed = preempt_count() != pc || irqs_disabled() != irq;
}

static int reader(void *unused)
{
 for (;;) {
  wait_for_completion(&reader_start);
  if (READ_ONCE(stopping))
   return 0;
  read_context();
  complete(&reader_done);
 }
}

static void report(unsigned int stage, const struct context *c)
{
 pr_info("PX3_SOFT_CONTEXT mode=%u round=%u stage=%u cpu=%u pc=%u irq=%u soft=%u serving=%u task=%u hard=%u level=%u\n",
         mode, round_id, stage, c->cpu, c->pc, c->irq, c->soft,
         c->serving, c->task, c->hard, c->level);
}

static int __init start(void)
{
 unsigned int cases = 0, failures = 0;
 if (num_online_cpus() != 4)
  return -ENODEV;
 tasklet_setup(&tasklet, deferred);
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 reader_task = kthread_create_on_cpu(reader, NULL, 1, "px3-softirq/%u");
 if (IS_ERR(reader_task))
  return PTR_ERR(reader_task);
 wake_up_process(reader_task);
 for (mode = 0; mode < 4; ++mode)
  for (round_id = 0; round_id < ROUNDS; ++round_id) {
   unsigned int bad, bh = mode == 1 || mode == 2;
   memset(&result, 0, sizeof(result));
   queued = callbacks = 0;
   complete(&reader_start);
   wait_for_completion(&reader_done);
   bad = result.start.cpu != 1 || result.inside.cpu != 1 ||
         result.start.pc != 1 + (mode == 2 ? 1024 : bh ? 512 : 0) ||
         result.inside.pc != 1 + (bh ? 512 : 0) ||
         result.start.irq != (mode == 3) || result.inside.irq != (mode == 3) ||
         result.start.soft != bh || result.inside.soft != bh ||
         result.start.serving || result.inside.serving ||
         !result.start.task || !result.inside.task ||
         result.start.hard || result.inside.hard ||
         result.start.level || result.inside.level ||
         result.queued != (mode != 3) ||
         (bh && (result.callbacks || !result.pending)) ||
         (mode == 3 && result.callbacks) ||
         (mode == 2 && (result.inner.pc != 513 || !result.inner.task ||
                       !result.inner.soft || result.inner.serving ||
                       result.middle_queued != 1 || result.middle_callbacks ||
                       result.middle_pending != 1)) ||
         queued != 1 || callbacks != 1 || result.timer.cpu != 1 ||
         !result.timer.hard || !result.timer.irq || result.timer.task ||
         result.timer.level != 2 || result.tasklet.cpu != 1 ||
         !result.tasklet.soft || !result.tasklet.serving || result.tasklet.task ||
         result.tasklet.hard || result.tasklet.irq || result.tasklet.level != 1 ||
         result.timeout || result.state_changed;
   pr_info("PX3_SOFT_CASE mode=%u round=%u queued=%u callbacks=%u pending=%u middle_queued=%u middle_callbacks=%u middle_pending=%u after_release_callbacks=%u hold_ns=%llu state_changed=%u timeout=%u bad=%u\n",
           mode, round_id, result.queued, result.callbacks, result.pending,
           result.middle_queued, result.middle_callbacks, result.middle_pending,
           result.after_release_callbacks, result.hold_ns, result.state_changed,
           result.timeout, bad);
   report(0, &result.start);
   report(1, &result.inside);
   if (mode == 2)
    report(2, &result.inner);
   report(3, &result.timer);
   report(4, &result.tasklet);
   ++cases;
   failures += bad;
  }
 WRITE_ONCE(stopping, 1);
 complete(&reader_start);
 kthread_stop(reader_task);
 hrtimer_cancel(&timer);
 tasklet_kill(&tasklet);
 pr_info("PX3_SOFT_RESULT cases=%u hard_timers=%u tasklets=%u failures=%u error=0\n",
         cases, cases, cases, failures);
 return failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: softirq entry versus bottom-half and IRQ masking");
