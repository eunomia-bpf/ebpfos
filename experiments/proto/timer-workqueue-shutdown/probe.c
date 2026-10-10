// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic; all old code/state remains live until final cleanup. */
#include <linux/module.h>
#include <linux/timer.h>
#include <linux/workqueue.h>
#include <linux/completion.h>
#include <linux/kthread.h>
#include <linux/sched/task.h>
#include <linux/ktime.h>
#include <linux/delay.h>

struct sample {
 struct timer_list timer;
 struct work_struct work, blocker;
 struct workqueue_struct *queue;
 struct completion timer_done, entered, blocked, release, release_request;
 struct completion work_done, future_done;
 atomic_t timers, work_entries, active;
 unsigned int tag, before_tag, after_tag, future_tag, queue_rc, rearm_pending;
 int rearm_rc;
 u64 finish_ns;
};
static struct sample s;

static void old_work(struct work_struct *work)
{
 atomic_inc(&s.work_entries);
 atomic_inc(&s.active);
 s.before_tag = READ_ONCE(s.tag);
 complete(&s.entered);
 wait_for_completion(&s.release);
 s.after_tag = READ_ONCE(s.tag);
 s.rearm_rc = mod_timer(&s.timer, jiffies + msecs_to_jiffies(100));
 s.rearm_pending = timer_pending(&s.timer);
 atomic_dec(&s.active);
 s.finish_ns = ktime_get_ns();
 complete(&s.work_done);
}

static void blocker(struct work_struct *work)
{
 complete(&s.blocked);
 wait_for_completion(&s.release);
}

static void timer_entry(struct timer_list *timer)
{
 if (atomic_inc_return(&s.timers) == 1) {
  s.queue_rc = queue_work(s.queue, &s.work);
  complete(&s.timer_done);
 } else {
  /* Observe the restarted timer without producing another work generation. */
  s.future_tag = READ_ONCE(s.tag);
  complete(&s.future_done);
 }
}

static int releaser(void *unused)
{
 wait_for_completion(&s.release_request);
 msleep(10);
 complete_all(&s.release);
 return 0;
}

static int run_case(unsigned int index, unsigned int policy)
{
 struct task_struct *task;
 bool shutdown = policy & 1, queued = policy < 2;
 unsigned int pending_after, active_after, entries_after, timer_after, fn_after;
 unsigned int future, final_timers, final_work, final_active, final_pending;
 u64 start, api_end, api_ns, drain_ns, observe_ns;
 int api_rc, error = 0;
 memset(&s, 0, sizeof(s));
 init_completion(&s.timer_done);
 init_completion(&s.entered);
 init_completion(&s.blocked);
 init_completion(&s.release);
 init_completion(&s.release_request);
 init_completion(&s.work_done);
 init_completion(&s.future_done);
 atomic_set(&s.timers, 0);
 atomic_set(&s.work_entries, 0);
 atomic_set(&s.active, 0);
 s.tag = 0x56780000 + index;
 INIT_WORK(&s.work, old_work);
 INIT_WORK(&s.blocker, blocker);
 timer_setup(&s.timer, timer_entry, 0);
 s.queue = alloc_ordered_workqueue("px1-timer-cycle", 0);
 if (!s.queue) return -ENOMEM;
 task = kthread_create(releaser, NULL, "px1-cycle-release");
 if (IS_ERR(task)) {
  destroy_workqueue(s.queue);
  return PTR_ERR(task);
 }
 get_task_struct(task);
 wake_up_process(task);
 if (queued) {
  queue_work(s.queue, &s.blocker);
  if (!wait_for_completion_timeout(&s.blocked, msecs_to_jiffies(1000))) {
   error = -ETIMEDOUT;
   goto cleanup;
  }
 }
 s.timer.expires = jiffies + 1;
 add_timer(&s.timer);
 if (!wait_for_completion_timeout(&s.timer_done, msecs_to_jiffies(1000)) ||
     (!queued && !wait_for_completion_timeout(&s.entered, msecs_to_jiffies(1000)))) {
  error = -ETIMEDOUT;
  goto cleanup;
 }
 start = ktime_get_ns();
 api_rc = shutdown ? timer_shutdown_sync(&s.timer) : timer_delete_sync(&s.timer);
 api_end = ktime_get_ns();
 api_ns = api_end - start;
 pending_after = work_pending(&s.work);
 active_after = atomic_read(&s.active);
 entries_after = atomic_read(&s.work_entries);
 timer_after = timer_pending(&s.timer);
 fn_after = !!READ_ONCE(s.timer.function);
 /* The work/blocker cannot proceed until the separate releaser opens its gate. */
 start = ktime_get_ns();
 complete(&s.release_request);
 flush_workqueue(s.queue);
 drain_ns = ktime_get_ns() - start;
 start = ktime_get_ns();
 future = !!wait_for_completion_timeout(&s.future_done, msecs_to_jiffies(150));
 observe_ns = ktime_get_ns() - start;
cleanup:
 complete_all(&s.release_request);
 complete_all(&s.release);
 /* No timer producer can reach queue storage during or after destruction. */
 timer_shutdown_sync(&s.timer);
 destroy_workqueue(s.queue);
 kthread_stop_put(task);
 if (error) return error;
 final_timers = atomic_read(&s.timers);
 final_work = atomic_read(&s.work_entries);
 final_active = atomic_read(&s.active);
 final_pending = timer_pending(&s.timer);
 if (s.queue_rc != 1 || pending_after != queued || active_after != !queued ||
     entries_after != !queued || timer_after || fn_after != !shutdown ||
     s.before_tag != s.tag || s.after_tag != s.tag ||
     s.rearm_rc || s.rearm_pending != !shutdown || future != !shutdown ||
     (future && s.future_tag != s.tag) || final_timers != 1 + !shutdown ||
     final_work != 1 || final_active || final_pending || s.timer.function ||
     !completion_done(&s.work_done)) return -EINVAL;
 pr_info("PX1_ROW index=%u policy=%u queued=%u shutdown=%u tag=%u queue_rc=%u api_rc=%d api_ns=%llu pending_after=%u active_after=%u entries_after=%u timer_after=%u fn_after=%u before_tag=%u after_tag=%u rearm_rc=%d rearm_pending=%u finish_after_api_ns=%llu drain_ns=%llu future=%u future_tag=%u observe_ns=%llu final_timers=%u final_work=%u final_active=%u final_pending=%u final_fn=%u\n",
  index, policy, queued, shutdown, s.tag, s.queue_rc, api_rc, api_ns,
  pending_after, active_after, entries_after, timer_after, fn_after,
  s.before_tag, s.after_tag, s.rearm_rc, s.rearm_pending,
  s.finish_ns - api_end, drain_ns, future, s.future_tag, observe_ns,
  final_timers, final_work, final_active, final_pending, !!s.timer.function);
 return 0;
}

static int __init probe_init(void)
{
 unsigned int policy, repeat, index = 0;
 int error;
 for (policy = 0; policy < 4; policy++) {
  for (repeat = 0; repeat < 6; repeat++, index++) {
   error = run_case(index, policy);
   if (error) {
    pr_err("PX1_FAIL index=%u policy=%u error=%d\n", index, policy, error);
    return error;
   }
  }
 }
 pr_info("PX1_RESULT cases=%u status=pass\n", index);
 return 0;
}
static void __exit probe_exit(void) {}
module_init(probe_init);
module_exit(probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Native timer and workqueue shutdown diagnostic");
