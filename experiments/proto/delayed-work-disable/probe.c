// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic. All callback, producer, timer and queue storage stays live. */
#include <linux/module.h>
#include <linux/workqueue.h>
#include <linux/completion.h>
#include <linux/kthread.h>
#include <linux/sched/task.h>
#include <linux/ktime.h>
#include <linux/delay.h>

struct sample {
 struct delayed_work delayed;
 struct workqueue_struct *queue;
 struct completion entered, release, release_request, producer_ready;
 struct completion late_request, producer_done, late_done, resumed_done;
 atomic_t entries, active, errors;
 bool running, resuming;
 unsigned int tag, before[2], after[2], late_rc;
 u64 late_ns;
};
static struct sample s;

static void old_body(struct work_struct *work)
{
 unsigned int ordinal = atomic_inc_return(&s.entries);
 atomic_inc(&s.active);
 if (ordinal > 2) {
  atomic_inc(&s.errors);
  atomic_dec(&s.active);
  return;
 }
 s.before[ordinal - 1] = READ_ONCE(s.tag);
 if (s.running && ordinal == 1) {
  complete(&s.entered);
  wait_for_completion(&s.release);
 }
 s.after[ordinal - 1] = READ_ONCE(s.tag);
 atomic_dec(&s.active);
 if (!(s.running && ordinal == 1)) {
  if (READ_ONCE(s.resuming)) complete(&s.resumed_done);
  else complete(&s.late_done);
 }
}

static int producer(void *unused)
{
 /* Capture references before removal; join this task before freeing the queue. */
 struct workqueue_struct *queue = s.queue;
 struct delayed_work *delayed = &s.delayed;
 u64 start;
 complete(&s.producer_ready);
 if (s.running) {
  wait_for_completion(&s.release_request);
  msleep(10);
  complete_all(&s.release);
 }
 wait_for_completion(&s.late_request);
 start = ktime_get_ns();
 s.late_rc = queue_delayed_work(queue, delayed, msecs_to_jiffies(50));
 s.late_ns = ktime_get_ns() - start;
 complete(&s.producer_done);
 return 0;
}

static int run_case(unsigned int index, unsigned int policy)
{
 struct task_struct *task;
 unsigned int mode = policy % 3, pending_after, active_after, entries_after;
 unsigned int late_pending, late_observed, after_late_entries, resumed = 0;
 unsigned int final_entries, final_pending, final_timer, final_active;
 int api_rc, second_rc = -1, nested_cancel_rc = -1, first_enable = -1;
 int partial_rc = -1, final_enable = -1, resume_rc = -1, cleanup_rc, error = 0;
 u64 start, api_ns, observe_ns, resume_ns = 0;
 memset(&s, 0, sizeof(s));
 init_completion(&s.entered);
 init_completion(&s.release);
 init_completion(&s.release_request);
 init_completion(&s.producer_ready);
 init_completion(&s.late_request);
 init_completion(&s.producer_done);
 init_completion(&s.late_done);
 init_completion(&s.resumed_done);
 atomic_set(&s.entries, 0);
 atomic_set(&s.active, 0);
 atomic_set(&s.errors, 0);
 s.running = policy >= 3;
 s.tag = 0x789a0000 + index;
 INIT_DELAYED_WORK(&s.delayed, old_body);
 s.queue = alloc_ordered_workqueue("px1-delayed-disable", 0);
 if (!s.queue) return -ENOMEM;
 task = kthread_create(producer, NULL, "px1-late-producer");
 if (IS_ERR(task)) {
  destroy_workqueue(s.queue);
  return PTR_ERR(task);
 }
 get_task_struct(task);
 wake_up_process(task);
 if (!wait_for_completion_timeout(&s.producer_ready, msecs_to_jiffies(1000))) {
  error = -ETIMEDOUT;
  goto cleanup;
 }
 if (!queue_delayed_work(s.queue, &s.delayed,
                         s.running ? 0 : msecs_to_jiffies(500))) {
  error = -EINVAL;
  goto cleanup;
 }
 if (s.running) {
  if (!wait_for_completion_timeout(&s.entered, msecs_to_jiffies(1000))) {
   error = -ETIMEDOUT;
   goto cleanup;
  }
  complete(&s.release_request);
 } else if (!timer_pending(&s.delayed.timer) || atomic_read(&s.entries)) {
  error = -EAGAIN;
  goto cleanup;
 }
 start = ktime_get_ns();
 api_rc = mode ? disable_delayed_work_sync(&s.delayed) :
                 cancel_delayed_work_sync(&s.delayed);
 api_ns = ktime_get_ns() - start;
 if (mode == 2) second_rc = disable_delayed_work_sync(&s.delayed);
 pending_after = delayed_work_pending(&s.delayed);
 active_after = atomic_read(&s.active);
 entries_after = atomic_read(&s.entries);
 complete(&s.late_request);
 if (!wait_for_completion_timeout(&s.producer_done, msecs_to_jiffies(1000))) {
  error = -ETIMEDOUT;
  goto cleanup;
 }
 kthread_stop_put(task);
 task = NULL;
 late_pending = timer_pending(&s.delayed.timer);
 start = ktime_get_ns();
 late_observed = !!wait_for_completion_timeout(&s.late_done, msecs_to_jiffies(120));
 observe_ns = ktime_get_ns() - start;
 /* Join even after the callback's body completion, before inspecting tags. */
 cancel_delayed_work_sync(&s.delayed);
 after_late_entries = atomic_read(&s.entries);
 if (mode) {
  if (mode == 2) {
   nested_cancel_rc = cancel_delayed_work_sync(&s.delayed);
   /* A partial release must still reject scheduling under the second hold. */
   first_enable = enable_delayed_work(&s.delayed);
   partial_rc = queue_delayed_work(s.queue, &s.delayed, msecs_to_jiffies(20));
  }
  WRITE_ONCE(s.resuming, true);
  start = ktime_get_ns();
  final_enable = enable_delayed_work(&s.delayed);
  resume_rc = queue_delayed_work(s.queue, &s.delayed, msecs_to_jiffies(20));
  resumed = !!wait_for_completion_timeout(&s.resumed_done, msecs_to_jiffies(200));
  resume_ns = ktime_get_ns() - start;
 }
cleanup:
 complete_all(&s.release_request);
 complete_all(&s.release);
 complete_all(&s.late_request);
 if (task) kthread_stop_put(task);
 cleanup_rc = cancel_delayed_work_sync(&s.delayed);
 final_entries = atomic_read(&s.entries);
 final_pending = delayed_work_pending(&s.delayed);
 final_timer = timer_pending(&s.delayed.timer);
 final_active = atomic_read(&s.active);
 destroy_workqueue(s.queue);
 if (error) return error;
 if (api_rc != !s.running || pending_after || active_after ||
     entries_after != s.running || s.late_rc != !mode || late_observed != !mode ||
     after_late_entries != s.running + !mode || final_entries != s.running + 1 ||
     final_pending || final_timer || final_active || atomic_read(&s.errors) ||
     (mode && (final_enable != 1 || resume_rc != 1 || !resumed)) ||
     (mode == 2 && (second_rc || nested_cancel_rc || first_enable || partial_rc)))
  return -EINVAL;
 if (s.before[0] != s.tag || s.after[0] != s.tag ||
     (s.running && (s.before[1] != s.tag || s.after[1] != s.tag))) return -EINVAL;
 pr_info("PX1_ROW index=%u policy=%u running=%u mode=%u tag=%u api_rc=%d api_ns=%llu second_rc=%d nested_cancel_rc=%d pending_after=%u active_after=%u entries_after=%u late_rc=%u late_ns=%llu late_pending=%u late_observed=%u observe_ns=%llu after_late_entries=%u first_enable=%d partial_rc=%d final_enable=%d resume_rc=%d resumed=%u resume_ns=%llu final_entries=%u first_before=%u first_after=%u last_before=%u last_after=%u final_pending=%u final_timer=%u final_active=%u cleanup_rc=%d\n",
  index, policy, s.running, mode, s.tag, api_rc, api_ns, second_rc,
  nested_cancel_rc, pending_after, active_after, entries_after, s.late_rc,
  s.late_ns, late_pending, late_observed, observe_ns, after_late_entries,
  first_enable, partial_rc, final_enable, resume_rc, resumed, resume_ns,
  final_entries, s.before[0], s.after[0], s.before[final_entries - 1],
  s.after[final_entries - 1], final_pending, final_timer, final_active, cleanup_rc);
 return 0;
}

static int __init probe_init(void)
{
 unsigned int policy, repeat, index = 0;
 int error;
 for (policy = 0; policy < 6; policy++) {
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
MODULE_DESCRIPTION("Native delayed work cancellation versus disabling");
