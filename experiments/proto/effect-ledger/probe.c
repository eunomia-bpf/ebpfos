// SPDX-License-Identifier: GPL-2.0
#include <linux/module.h>
#include <linux/timer.h>
#include <linux/workqueue.h>
#include <linux/wait.h>
#include <linux/kthread.h>
#include <linux/delay.h>
#include <linux/ktime.h>
#include <linux/completion.h>

static struct timer_list timer;
static struct work_struct work;
static wait_queue_head_t queue;
static wait_queue_entry_t waiter;
static struct task_struct *waker;
static atomic64_t timer_calls, work_calls, wait_calls;
static bool closing;
static DECLARE_COMPLETION(work_started);

static void work_fn(struct work_struct *unused)
{
 atomic64_inc(&work_calls);
 complete(&work_started);
 msleep(10);
}
static void timer_fn(struct timer_list *unused)
{
 atomic64_inc(&timer_calls);
 schedule_work(&work);
 if (!READ_ONCE(closing)) mod_timer(&timer, jiffies + 1);
}
static int wait_fn(wait_queue_entry_t *unused, unsigned int mode, int sync, void *key)
{
 atomic64_inc(&wait_calls);
 return 0;
}
static int wake_fn(void *unused)
{
 while (!kthread_should_stop()) {
  wake_up_all(&queue);
  msleep(1);
 }
 return 0;
}
enum effect_kind { TIMER, WORK, WAIT };
struct effect { enum effect_kind kind; bool live; };
static struct effect ledger[] = { {TIMER, true}, {WORK, true}, {WAIT, true} };
static void undo(struct effect *e)
{
 switch (e->kind) {
 case TIMER: timer_shutdown_sync(&timer); break;
 case WORK: cancel_work_sync(&work); break;
 case WAIT: remove_wait_queue(&queue, &waiter); break;
 }
 e->live = false;
}
static int __init start(void)
{
 u64 begin, duration, before, after;
 unsigned int i, refs, active = 0;
 init_waitqueue_head(&queue);
 init_waitqueue_func_entry(&waiter, wait_fn);
 add_wait_queue(&queue, &waiter);
 INIT_WORK(&work, work_fn);
 timer_setup(&timer, timer_fn, 0);
 /* Deterministic control: cancelling work alone cannot undo its producer. */
 cancel_work_sync(&work);
 WRITE_ONCE(closing, true);
 mod_timer(&timer, jiffies + 1);
 if (!wait_for_completion_timeout(&work_started, msecs_to_jiffies(1000))) {
  timer_shutdown_sync(&timer); cancel_work_sync(&work); remove_wait_queue(&queue, &waiter);
  return -ETIMEDOUT;
 }
 pr_info("PX1_CONTROL work_calls_after_cancel=%lld\n", atomic64_read(&work_calls));
 cancel_work_sync(&work);
 WRITE_ONCE(closing, false);
 mod_timer(&timer, jiffies + 1);
 waker = kthread_run(wake_fn, NULL, "px1-ledger-wake");
 if (IS_ERR(waker)) {
  for (i = 0; i < ARRAY_SIZE(ledger); ++i) undo(&ledger[i]);
  return PTR_ERR(waker);
 }
 msleep(50);
 begin = ktime_get_ns();
 WRITE_ONCE(closing, true);
 /* Producer before consumer: reverse registration order is insufficient. */
 for (i = 0; i < ARRAY_SIZE(ledger); ++i) undo(&ledger[i]);
 duration = ktime_get_ns() - begin;
 refs = !!timer.function + !!work.func + !!waiter.func;
 pr_info("PX1_POINTERS inactive_raw_code_refs=%u\n", refs);
 /* Test containers remain allocated: release their stale code addresses. */
 timer.function = NULL; work.func = NULL; waiter.func = NULL;
 before = atomic64_read(&timer_calls)+atomic64_read(&work_calls)+atomic64_read(&wait_calls);
 msleep(30);
 after = atomic64_read(&timer_calls)+atomic64_read(&work_calls)+atomic64_read(&wait_calls);
 kthread_stop(waker);
 for (i = 0; i < ARRAY_SIZE(ledger); ++i) active += ledger[i].live;
 refs = !!timer.function + !!work.func + !!waiter.func;
 pr_info("PX1_RESULT timer_calls=%lld work_calls=%lld wait_calls=%lld remove_ns=%llu late=%llu ledger_live=%u raw_refs=%u timer_pending=%u work_busy=%u wait_linked=%u\n",
  atomic64_read(&timer_calls), atomic64_read(&work_calls), atomic64_read(&wait_calls),
  duration, after-before, active, refs, timer_pending(&timer), work_busy(&work), waitqueue_active(&queue));
 return (after != before || active || refs || timer_pending(&timer) || work_busy(&work) ||
         waitqueue_active(&queue)) ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("PX1 native effect removal diagnostic");
