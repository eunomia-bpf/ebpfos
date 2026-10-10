// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic; queue, timer, state and code remain live until joined. */
#include <linux/module.h>
#include <linux/workqueue.h>
#include <linux/completion.h>
#include <linux/kthread.h>
#include <linux/sched/task.h>
#include <linux/ktime.h>

struct sample {
 struct delayed_work delayed;
 struct work_struct blocker;
 struct workqueue_struct *queue;
 struct completion blocked, release, producer_ready, modify_request;
 struct completion producer_done, body_done;
 atomic_t entries;
 unsigned int tag, seen_tag, modify_rc;
 unsigned long delay;
 u64 modify_start_ns, modify_ns, callback_ns;
};
static struct sample s;

static void old_body(struct work_struct *work)
{
 atomic_inc(&s.entries);
 s.callback_ns = ktime_get_ns();
 s.seen_tag = READ_ONCE(s.tag);
 complete(&s.body_done);
}

static void blocker(struct work_struct *work)
{
 complete(&s.blocked);
 wait_for_completion(&s.release);
}

static int producer(void *unused)
{
 struct workqueue_struct *queue = s.queue;
 struct delayed_work *delayed = &s.delayed;
 complete(&s.producer_ready);
 wait_for_completion(&s.modify_request);
 s.modify_start_ns = ktime_get_ns();
 s.modify_rc = mod_delayed_work(queue, delayed, s.delay);
 s.modify_ns = ktime_get_ns() - s.modify_start_ns;
 complete(&s.producer_done);
 return 0;
}

static int run_case(unsigned int index, unsigned int policy)
{
 struct task_struct *task;
 unsigned int state = policy / 2, zero = !(policy & 1);
 unsigned int pending_before, timer_before, pending_after, timer_after;
 unsigned int entries_after, observed, before_resume, resumed = 0;
 unsigned int final_entries, final_pending, final_timer;
 int remove_rc = -1, enable_rc = -1, resume_rc = -1, cleanup_rc, error = 0;
 long remaining_before = -1, remaining_after = -1;
 u64 start, observe_ns, resume_ns = 0, callback_delay_ns;
 memset(&s, 0, sizeof(s));
 init_completion(&s.blocked);
 init_completion(&s.release);
 init_completion(&s.producer_ready);
 init_completion(&s.modify_request);
 init_completion(&s.producer_done);
 init_completion(&s.body_done);
 atomic_set(&s.entries, 0);
 s.tag = 0x89ab0000 + index;
 s.delay = zero ? 0 : msecs_to_jiffies(50);
 INIT_DELAYED_WORK(&s.delayed, old_body);
 INIT_WORK(&s.blocker, blocker);
 s.queue = alloc_ordered_workqueue("px1-delayed-modify", 0);
 if (!s.queue) return -ENOMEM;
 task = kthread_create(producer, NULL, "px1-mod-producer");
 if (IS_ERR(task)) {
  destroy_workqueue(s.queue);
  return PTR_ERR(task);
 }
 get_task_struct(task);
 wake_up_process(task);
 queue_work(s.queue, &s.blocker);
 if (!wait_for_completion_timeout(&s.blocked, msecs_to_jiffies(1000)) ||
     !wait_for_completion_timeout(&s.producer_ready, msecs_to_jiffies(1000))) {
  error = -ETIMEDOUT;
  goto cleanup;
 }
 if (state) {
  if (!queue_delayed_work(s.queue, &s.delayed, msecs_to_jiffies(500)) ||
      !timer_pending(&s.delayed.timer)) {
   error = -EAGAIN;
   goto cleanup;
  }
  if (state == 1) remove_rc = cancel_delayed_work_sync(&s.delayed);
  if (state == 2) remove_rc = disable_delayed_work_sync(&s.delayed);
 }
 pending_before = delayed_work_pending(&s.delayed);
 timer_before = timer_pending(&s.delayed.timer);
 if (timer_before) remaining_before = (long)(s.delayed.timer.expires - jiffies);
 complete(&s.modify_request);
 if (!wait_for_completion_timeout(&s.producer_done, msecs_to_jiffies(1000))) {
  error = -ETIMEDOUT;
  goto cleanup;
 }
 kthread_stop_put(task);
 task = NULL;
 pending_after = delayed_work_pending(&s.delayed);
 timer_after = timer_pending(&s.delayed.timer);
 if (timer_after) remaining_after = (long)(s.delayed.timer.expires - jiffies);
 entries_after = atomic_read(&s.entries);
 complete_all(&s.release);
 start = ktime_get_ns();
 observed = !!wait_for_completion_timeout(&s.body_done, msecs_to_jiffies(120));
 observe_ns = ktime_get_ns() - start;
 /* Completion precedes final return: synchronous cancellation supplies the join. */
 cancel_delayed_work_sync(&s.delayed);
 before_resume = atomic_read(&s.entries);
 if (state == 2) {
  start = ktime_get_ns();
  enable_rc = enable_delayed_work(&s.delayed);
  resume_rc = mod_delayed_work(s.queue, &s.delayed, 0);
  resumed = !!wait_for_completion_timeout(&s.body_done, msecs_to_jiffies(200));
  resume_ns = ktime_get_ns() - start;
 }
cleanup:
 complete_all(&s.modify_request);
 complete_all(&s.release);
 if (task) kthread_stop_put(task);
 cleanup_rc = cancel_delayed_work_sync(&s.delayed);
 final_entries = atomic_read(&s.entries);
 final_pending = delayed_work_pending(&s.delayed);
 final_timer = timer_pending(&s.delayed.timer);
 destroy_workqueue(s.queue);
 if (error) return error;
 callback_delay_ns = s.callback_ns - s.modify_start_ns;
 if (pending_before != (state == 3) || timer_before != (state == 3) ||
     s.modify_rc != (state == 3) || pending_after != (state != 2) || entries_after ||
     (zero && timer_after) || (state == 2 && timer_after) ||
     observed != (state != 2) || before_resume != observed ||
     ((state == 1 || state == 2) && remove_rc != 1) ||
     (state == 2 && (enable_rc != 1 || resume_rc || !resumed)) ||
     final_entries != 1 || final_pending || final_timer || s.seen_tag != s.tag)
  return -EINVAL;
 pr_info("PX1_ROW index=%u policy=%u state=%u zero=%u tag=%u delay_jiffies=%lu remove_rc=%d pending_before=%u timer_before=%u remaining_before=%ld modify_rc=%u modify_ns=%llu pending_after=%u timer_after=%u remaining_after=%ld entries_after=%u observed=%u observe_ns=%llu before_resume=%u enable_rc=%d resume_rc=%d resumed=%u resume_ns=%llu callback_delay_ns=%llu seen_tag=%u final_entries=%u final_pending=%u final_timer=%u cleanup_rc=%d\n",
  index, policy, state, zero, s.tag, s.delay, remove_rc, pending_before,
  timer_before, remaining_before, s.modify_rc, s.modify_ns, pending_after,
  timer_after, remaining_after, entries_after, observed, observe_ns,
  before_resume, enable_rc, resume_rc, resumed, resume_ns, callback_delay_ns,
  s.seen_tag, final_entries, final_pending, final_timer, cleanup_rc);
 return 0;
}

static int __init probe_init(void)
{
 unsigned int policy, repeat, index = 0;
 int error;
 for (policy = 0; policy < 8; policy++) {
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
MODULE_DESCRIPTION("Native delayed-work modification and disable diagnostic");
