// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic. Direct rebinding intentionally breaks the documented
 * unchanged-function condition; every version and object remains allocated. */
#include <linux/module.h>
#include <linux/workqueue.h>
#include <linux/completion.h>
#include <linux/kthread.h>
#include <linux/sched/task.h>
#include <linux/ktime.h>
#include <linux/delay.h>

struct sample {
 struct delayed_work delayed;
 struct work_struct witness;
 struct workqueue_struct *queue;
 work_func_t entry;
 struct completion old_entered, old_release, new_entered, new_done;
 struct completion witness_done, release_request;
 atomic_t entries, active, peak, errors;
 unsigned int tag, before_tag[2], after_tag[2], before_version[2], after_version[2];
 unsigned int pid[2], witness_pid, witness_active, new_saw_other;
 u64 entry_ns[2], finish_ns[2];
};
static struct sample s;

static void body(unsigned int version)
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
 s.entry_ns[slot] = ktime_get_ns();
 s.before_version[slot] = version;
 s.before_tag[slot] = READ_ONCE(s.tag);
 if (ordinal == 1) {
  complete(&s.old_entered);
  wait_for_completion(&s.old_release);
 } else {
  s.new_saw_other = active - 1;
  complete(&s.new_entered);
 }
 s.after_version[slot] = version;
 s.after_tag[slot] = READ_ONCE(s.tag);
 s.finish_ns[slot] = ktime_get_ns();
 atomic_dec(&s.active);
 if (ordinal == 2) complete(&s.new_done);
}
static void old_entry(struct work_struct *work) { body(1); }
static void new_entry(struct work_struct *work) { body(2); }
static void stable_entry(struct work_struct *work)
{
 work_func_t entry = READ_ONCE(s.entry);
 entry(work); /* One snapshot governs the entire entered version body. */
}
static void witness(struct work_struct *work)
{
 s.witness_pid = current->pid;
 s.witness_active = atomic_read(&s.active);
 complete(&s.witness_done);
}
static int releaser(void *unused)
{
 wait_for_completion(&s.release_request);
 msleep(10);
 complete_all(&s.old_release);
 return 0;
}

static int run_case(unsigned int index, unsigned int policy)
{
 struct task_struct *task = NULL;
 int initial_busy, after_bind_busy, held_entries, held_active, queued;
 int drain_rc = -1, early_rc = -1, early_active = -1, before_new_active;
 unsigned int observed_held = 0, final_entries, final_active, final_pending, final_timer;
 u64 start, bind_ns, drain_ns = 0, early_ns = 0, observe_ns = 0, final_join_ns;
 s64 new_vs_old_finish_ns;
 int error = 0;
 memset(&s, 0, sizeof(s));
 init_completion(&s.old_entered);
 init_completion(&s.old_release);
 init_completion(&s.new_entered);
 init_completion(&s.new_done);
 init_completion(&s.witness_done);
 init_completion(&s.release_request);
 atomic_set(&s.entries, 0);
 atomic_set(&s.active, 0);
 atomic_set(&s.peak, 0);
 atomic_set(&s.errors, 0);
 s.tag = 0xabcd0000 + index;
 s.entry = old_entry;
 INIT_DELAYED_WORK(&s.delayed, policy == 1 ? stable_entry : old_entry);
 INIT_WORK(&s.witness, witness);
 s.queue = alloc_workqueue("px1-callback-identity", WQ_UNBOUND, 4);
 if (!s.queue) return -ENOMEM;
 if (!queue_delayed_work(s.queue, &s.delayed, 0) ||
     !wait_for_completion_timeout(&s.old_entered, msecs_to_jiffies(1000))) {
  error = -ETIMEDOUT;
  goto cleanup;
 }
 initial_busy = work_busy(&s.delayed.work);
 if (!queue_work(s.queue, &s.witness) ||
     !wait_for_completion_timeout(&s.witness_done, msecs_to_jiffies(1000))) {
  error = -ETIMEDOUT;
  goto cleanup;
 }
 if (policy == 2) {
  task = kthread_create(releaser, NULL, "px1-identity-release");
  if (IS_ERR(task)) {
   error = PTR_ERR(task);
   task = NULL;
   goto cleanup;
  }
  get_task_struct(task);
  wake_up_process(task);
  complete(&s.release_request);
  start = ktime_get_ns();
  drain_rc = cancel_delayed_work_sync(&s.delayed);
  drain_ns = ktime_get_ns() - start;
 }
 start = ktime_get_ns();
 if (policy == 1) WRITE_ONCE(s.entry, new_entry);
 else WRITE_ONCE(s.delayed.work.func, new_entry);
 bind_ns = ktime_get_ns() - start;
 after_bind_busy = work_busy(&s.delayed.work);
 before_new_active = atomic_read(&s.active);
 queued = queue_delayed_work(s.queue, &s.delayed, 0);
 if (!queued) {
  error = -EINVAL;
  goto cleanup;
 }
 if (policy == 0) {
  /* Both bodies stay allocated; this intentionally observes overlap safely. */
  if (!wait_for_completion_timeout(&s.new_entered, msecs_to_jiffies(1000)) ||
      !wait_for_completion_timeout(&s.new_done, msecs_to_jiffies(1000))) {
   error = -ETIMEDOUT;
   goto cleanup;
  }
  observed_held = 1;
  start = ktime_get_ns();
  early_rc = cancel_delayed_work_sync(&s.delayed);
  early_ns = ktime_get_ns() - start;
  early_active = atomic_read(&s.active);
 } else if (policy == 1) {
  start = ktime_get_ns();
  observed_held = !!wait_for_completion_timeout(&s.new_entered, msecs_to_jiffies(30));
  observe_ns = ktime_get_ns() - start;
 }
 held_entries = atomic_read(&s.entries);
 held_active = atomic_read(&s.active);
 start = ktime_get_ns();
 complete_all(&s.old_release);
 if (policy != 0 && !wait_for_completion_timeout(&s.new_done, msecs_to_jiffies(1000))) {
  error = -ETIMEDOUT;
  goto cleanup;
 }
 flush_workqueue(s.queue);
 final_join_ns = ktime_get_ns() - start;
cleanup:
 complete_all(&s.release_request);
 complete_all(&s.old_release);
 if (task) kthread_stop_put(task);
 /* Item cancellation can miss a changed-function body; queue flush joins both. */
 flush_workqueue(s.queue);
 cancel_delayed_work_sync(&s.delayed);
 final_entries = atomic_read(&s.entries);
 final_active = atomic_read(&s.active);
 final_pending = delayed_work_pending(&s.delayed);
 final_timer = timer_pending(&s.delayed.timer);
 destroy_workqueue(s.queue);
 if (error) return error;
 new_vs_old_finish_ns = (s64)s.entry_ns[1] - (s64)s.finish_ns[0];
 if (initial_busy != WORK_BUSY_RUNNING || s.witness_active != 1 ||
     s.witness_pid == s.pid[0] || after_bind_busy != (policy == 1 ? WORK_BUSY_RUNNING : 0) ||
     before_new_active != (policy != 2) || final_entries != 2 || final_active ||
     final_pending || final_timer || atomic_read(&s.errors) ||
     atomic_read(&s.peak) != (policy == 0 ? 2 : 1) ||
     s.new_saw_other != (policy == 0) ||
     (policy == 0 && (early_rc || early_active != 1 || held_entries != 2 || held_active != 1 || new_vs_old_finish_ns >= 0)) ||
     (policy == 1 && (observed_held || held_entries != 1 || held_active != 1 || new_vs_old_finish_ns < 0)) ||
     (policy == 2 && (drain_rc || new_vs_old_finish_ns < 0)) ||
     s.before_version[0] != 1 || s.after_version[0] != 1 ||
     s.before_version[1] != 2 || s.after_version[1] != 2 ||
     s.before_tag[0] != s.tag || s.after_tag[0] != s.tag ||
     s.before_tag[1] != s.tag || s.after_tag[1] != s.tag) return -EINVAL;
 pr_info("PX1_ROW index=%u policy=%u tag=%u initial_busy=%d witness_pid=%u witness_active=%u drain_rc=%d drain_ns=%llu bind_ns=%llu after_bind_busy=%d before_new_active=%d queued=%d observed_held=%u observe_ns=%llu held_entries=%d held_active=%d early_rc=%d early_ns=%llu early_active=%d final_join_ns=%llu old_pid=%u new_pid=%u new_saw_other=%u peak=%d new_vs_old_finish_ns=%lld old_before=%u old_after=%u new_before=%u new_after=%u old_tag_before=%u old_tag_after=%u new_tag_before=%u new_tag_after=%u final_entries=%u final_active=%u final_pending=%u final_timer=%u\n",
  index, policy, s.tag, initial_busy, s.witness_pid, s.witness_active,
  drain_rc, drain_ns, bind_ns, after_bind_busy, before_new_active, queued,
  observed_held, observe_ns, held_entries, held_active, early_rc, early_ns,
  early_active, final_join_ns, s.pid[0], s.pid[1], s.new_saw_other,
  atomic_read(&s.peak), new_vs_old_finish_ns, s.before_version[0], s.after_version[0],
  s.before_version[1], s.after_version[1], s.before_tag[0], s.after_tag[0],
  s.before_tag[1], s.after_tag[1], final_entries, final_active, final_pending, final_timer);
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
MODULE_DESCRIPTION("Native work callback identity and stable entry diagnostic");
