// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: both migrated executions are held independently.
 * No enqueue races with a join. Both queues and all storage remain alive. */
#include <linux/module.h>
#include <linux/workqueue.h>
#include <linux/completion.h>
#include <linux/kthread.h>
#include <linux/sched/task.h>
#include <linux/ktime.h>

struct sample {
 struct work_struct item;
 struct workqueue_struct *source, *destination;
 struct completion entered[2], release[2], done[2], api_started, api_done;
 atomic_t entries, active, peak, errors;
 unsigned int policy, tag, before_tag[2], after_tag[2], pid[2];
 int nice[2], api_rc, api_return_active, api_return_busy;
 u64 api_start_ns, api_end_ns;
};
static struct sample s;

static void body(struct work_struct *work)
{
 unsigned int ordinal = atomic_inc_return(&s.entries), slot;
 int active = atomic_inc_return(&s.active), peak;
 do {
  peak = atomic_read(&s.peak);
  if (active <= peak) break;
 } while (atomic_cmpxchg(&s.peak, peak, active) != peak);
 if (ordinal > 2) {
  atomic_inc(&s.errors);
  atomic_dec(&s.active);
  return;
 }
 slot = ordinal - 1;
 s.pid[slot] = current->pid;
 s.nice[slot] = task_nice(current);
 s.before_tag[slot] = READ_ONCE(s.tag);
 complete(&s.entered[slot]);
 wait_for_completion(&s.release[slot]);
 s.after_tag[slot] = READ_ONCE(s.tag);
 atomic_dec(&s.active);
 complete(&s.done[slot]);
}
static int joiner(void *unused)
{
 s.api_start_ns = ktime_get_ns();
 complete(&s.api_started);
 if (s.policy == 0) s.api_rc = cancel_work_sync(&s.item);
 else {
  flush_workqueue(s.policy == 1 ? s.destination : s.source);
  s.api_rc = -1; /* Queue flush is void. */
 }
 s.api_end_ns = ktime_get_ns();
 s.api_return_active = atomic_read(&s.active);
 s.api_return_busy = work_busy(&s.item);
 complete(&s.api_done);
 return 0;
}

static int run_case(unsigned int index, unsigned int policy)
{
 struct task_struct *task = NULL;
 unsigned int slot;
 int initial_entries, initial_active, initial_busy;
 int first_returned, post_new_returned, new_done_active;
 int middle_active, middle_entries, middle_busy, after_destination_active;
 unsigned int final_entries, final_active, final_pending;
 u64 start, first_observe_ns, post_new_observe_ns;
 u64 new_release_ns, old_release_ns, destination_flush_ns, final_join_ns;
 s64 api_vs_new_release_ns, api_vs_old_release_ns;
 int error = 0;
 memset(&s, 0, sizeof(s));
 for (slot = 0; slot < 2; slot++) {
  init_completion(&s.entered[slot]);
  init_completion(&s.release[slot]);
  init_completion(&s.done[slot]);
 }
 init_completion(&s.api_started);
 init_completion(&s.api_done);
 atomic_set(&s.entries, 0);
 atomic_set(&s.active, 0);
 atomic_set(&s.peak, 0);
 atomic_set(&s.errors, 0);
 s.policy = policy;
 s.tag = 0xcdef0000 + index;
 INIT_WORK(&s.item, body);
 s.source = alloc_workqueue("px1-join-source", WQ_UNBOUND, 4);
 if (!s.source) return -ENOMEM;
 s.destination = alloc_workqueue("px1-join-destination", WQ_UNBOUND | WQ_HIGHPRI, 4);
 if (!s.destination) {
  destroy_workqueue(s.source);
  return -ENOMEM;
 }
 if (!queue_work(s.source, &s.item) ||
     !wait_for_completion_timeout(&s.entered[0], msecs_to_jiffies(1000)) ||
     !queue_work(s.destination, &s.item) ||
     !wait_for_completion_timeout(&s.entered[1], msecs_to_jiffies(1000))) {
  error = -ETIMEDOUT;
  goto cleanup;
 }
 initial_entries = atomic_read(&s.entries);
 initial_active = atomic_read(&s.active);
 initial_busy = work_busy(&s.item);
 task = kthread_create(joiner, NULL, "px1-scope-join");
 if (IS_ERR(task)) {
  error = PTR_ERR(task);
  task = NULL;
  goto cleanup;
 }
 get_task_struct(task);
 wake_up_process(task);
 if (!wait_for_completion_timeout(&s.api_started, msecs_to_jiffies(1000))) {
  error = -ETIMEDOUT;
  goto cleanup;
 }
 start = ktime_get_ns();
 first_returned = !!wait_for_completion_timeout(&s.api_done, msecs_to_jiffies(30));
 first_observe_ns = ktime_get_ns() - start;
 if (first_returned) {
  error = -EINVAL;
  goto cleanup;
 }
 new_release_ns = ktime_get_ns();
 complete_all(&s.release[1]);
 if (!wait_for_completion_timeout(&s.done[1], msecs_to_jiffies(1000))) {
  error = -ETIMEDOUT;
  goto cleanup;
 }
 new_done_active = atomic_read(&s.active);
 start = ktime_get_ns();
 post_new_returned = !!wait_for_completion_timeout(&s.api_done,
  msecs_to_jiffies(policy == 2 ? 30 : 1000));
 post_new_observe_ns = ktime_get_ns() - start;
 middle_active = atomic_read(&s.active);
 middle_entries = atomic_read(&s.entries);
 middle_busy = work_busy(&s.item);
 if (post_new_returned != (policy != 2)) {
  error = -EINVAL;
  goto cleanup;
 }
 if (policy == 2) {
  old_release_ns = ktime_get_ns();
  complete_all(&s.release[0]);
  if (!wait_for_completion_timeout(&s.api_done, msecs_to_jiffies(1000))) {
   error = -ETIMEDOUT;
   goto cleanup;
  }
 }
 /* Destination flush must be a real callback-return join even if an earlier
  * body marker/cancellation has already completed. It does not join source. */
 start = ktime_get_ns();
 flush_workqueue(s.destination);
 destination_flush_ns = ktime_get_ns() - start;
 after_destination_active = atomic_read(&s.active);
 start = ktime_get_ns();
 if (policy != 2) {
  old_release_ns = start;
  complete_all(&s.release[0]);
 }
 flush_workqueue(s.source);
 flush_workqueue(s.destination);
 final_join_ns = ktime_get_ns() - start;
cleanup:
 complete_all(&s.release[0]);
 complete_all(&s.release[1]);
 if (task) kthread_stop_put(task);
 flush_workqueue(s.source);
 flush_workqueue(s.destination);
 cancel_work_sync(&s.item);
 final_entries = atomic_read(&s.entries);
 final_active = atomic_read(&s.active);
 final_pending = work_pending(&s.item);
 destroy_workqueue(s.destination);
 destroy_workqueue(s.source);
 if (error) return error;
 api_vs_new_release_ns = (s64)s.api_end_ns - (s64)new_release_ns;
 api_vs_old_release_ns = (s64)s.api_end_ns - (s64)old_release_ns;
 if (initial_entries != 2 || initial_active != 2 || initial_busy != WORK_BUSY_RUNNING ||
     first_returned || new_done_active != 1 || middle_active != 1 || middle_entries != 2 ||
     s.api_return_active != (policy != 2) || after_destination_active != (policy != 2) ||
     api_vs_new_release_ns < 0 || (policy == 2 ? api_vs_old_release_ns < 0 : api_vs_old_release_ns >= 0) ||
     atomic_read(&s.peak) != 2 || atomic_read(&s.errors) ||
     final_entries != 2 || final_active || final_pending || s.pid[0] == s.pid[1] ||
     s.before_tag[0] != s.tag || s.after_tag[0] != s.tag ||
     s.before_tag[1] != s.tag || s.after_tag[1] != s.tag) return -EINVAL;
 pr_info("PX1_ROW index=%u policy=%u tag=%u initial_entries=%d initial_active=%d initial_busy=%d old_pid=%u new_pid=%u old_nice=%d new_nice=%d peak=%d first_returned=%d first_observe_ns=%llu new_done_active=%d post_new_returned=%d post_new_observe_ns=%llu middle_active=%d middle_entries=%d middle_busy=%d api_rc=%d api_ns=%llu api_return_active=%d api_return_busy=%d api_vs_new_release_ns=%lld api_vs_old_release_ns=%lld destination_flush_ns=%llu after_destination_active=%d final_join_ns=%llu final_entries=%u final_active=%u final_pending=%u old_tag_before=%u old_tag_after=%u new_tag_before=%u new_tag_after=%u\n",
  index, policy, s.tag, initial_entries, initial_active, initial_busy,
  s.pid[0], s.pid[1], s.nice[0], s.nice[1], atomic_read(&s.peak),
  first_returned, first_observe_ns, new_done_active, post_new_returned, post_new_observe_ns,
  middle_active, middle_entries, middle_busy, s.api_rc, s.api_end_ns - s.api_start_ns,
  s.api_return_active, s.api_return_busy, api_vs_new_release_ns, api_vs_old_release_ns,
  destination_flush_ns, after_destination_active, final_join_ns,
  final_entries, final_active, final_pending,
  s.before_tag[0], s.after_tag[0], s.before_tag[1], s.after_tag[1]);
 return 0;
}
static int __init probe_init(void)
{
 unsigned int policy, repeat, index = 0;
 int error;
 for (policy = 0; policy < 3; policy++) {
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
MODULE_DESCRIPTION("Native item and workqueue join scope with two held executions");
