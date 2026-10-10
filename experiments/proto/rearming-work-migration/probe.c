// SPDX-License-Identifier: GPL-2.0
/* Native Linux diagnostic only; no compiler or product runtime changes. */
#include <linux/module.h>
#include <linux/workqueue.h>
#include <linux/kthread.h>
#include <linux/sched/task.h>
#include <linux/completion.h>
#include <linux/ktime.h>

struct old_state { u64 id, count, flags; };
struct new_state { u64 flags, id, count; };
static union { struct old_state old; struct new_state new; } state;
static struct workqueue_struct *queue;
static struct work_struct work;
static void (*entry)(void);
static DECLARE_COMPLETION(first_entered);
static DECLARE_COMPLETION(second_entered);
static DECLARE_COMPLETION(release_first);
static DECLARE_COMPLETION(release_second);
static DECLARE_COMPLETION(operation_entered);
static DECLARE_COMPLETION(operation_done);
static DECLARE_COMPLETION(helper_exit);
static DECLARE_COMPLETION(chain_done);
static bool disable_mode, aborted, old_requeue, cancel_result;
static unsigned int old_calls, new_calls, requeues, rejected;
static u64 operation_ns;

static noinline void old_body(void)
{
 unsigned int call = ++old_calls;
 ++state.old.count;
 if (call == 1) {
  complete(&first_entered);
  wait_for_completion(&release_first);
  if (!READ_ONCE(aborted)) {
   old_requeue = queue_work(queue, &work);
   if (old_requeue) ++requeues;
   else ++rejected;
  }
 } else {
  complete(&second_entered);
  wait_for_completion(&release_second);
 }
}
static noinline void new_body(void)
{
 ++new_calls;
 ++state.new.count;
 if (new_calls < 64) {
  if (queue_work(queue, &work)) ++requeues;
  else { ++rejected; complete(&chain_done); }
 } else {
  complete(&chain_done);
 }
}
static void work_entry(struct work_struct *unused)
{
 void (*saved)(void) = READ_ONCE(entry);
 saved();
}
static int wait_operation(void *unused)
{
 u64 start;
 complete(&operation_entered);
 start = ktime_get_ns();
 if (disable_mode) cancel_result = disable_work_sync(&work);
 else flush_workqueue(queue);
 operation_ns = ktime_get_ns() - start;
 complete(&operation_done);
 /* Keep the task alive until the controller has read its state and results. */
 wait_for_completion(&helper_exit);
 return 0;
}
static bool await(struct completion *done)
{
 return wait_for_completion_timeout(done, msecs_to_jiffies(2000)) != 0;
}
static int run_case(unsigned int index, bool disable)
{
 struct task_struct *helper = NULL;
 u64 deadline, migration_ns = 0, resume_ns = 0, begin;
 unsigned int busy_at_return = 0, old_at_return = 0;
 bool external_accepted = false;
 int err = 0;
 disable_mode = disable;
 aborted = old_requeue = cancel_result = false;
 old_calls = new_calls = requeues = rejected = 0;
 operation_ns = 0;
 state.old = (struct old_state){ .id = 900000 + index, .count = 0, .flags = 21930 };
 WRITE_ONCE(entry, old_body);
 reinit_completion(&first_entered);
 reinit_completion(&second_entered);
 reinit_completion(&release_first);
 reinit_completion(&release_second);
 reinit_completion(&operation_entered);
 reinit_completion(&operation_done);
 reinit_completion(&helper_exit);
 reinit_completion(&chain_done);
 INIT_WORK(&work, work_entry);
 queue = alloc_ordered_workqueue("px1-rearm", 0);
 if (!queue) return -ENOMEM;
 if (!queue_work(queue, &work) || !await(&first_entered)) {
  err = -ETIMEDOUT;
  goto out;
 }
 helper = kthread_create(wait_operation, NULL, "px1-rearm-switch");
 if (IS_ERR(helper)) { err = PTR_ERR(helper); helper = NULL; goto out; }
 get_task_struct(helper);
 wake_up_process(helper);
 if (!await(&operation_entered)) { err = -ETIMEDOUT; goto out; }
 /* This private helper has no other blocking operation before the API wait.
  * The held callback prevents that operation from returning yet. */
 deadline = ktime_get_ns() + 2000000000ULL;
 while (!(READ_ONCE(helper->__state) & TASK_UNINTERRUPTIBLE)) {
  if (ktime_get_ns() >= deadline) { err = -ETIMEDOUT; goto out; }
  cond_resched();
 }
 /* Deliberately keep the in-flight body alive another 10 ms. */
 deadline = ktime_get_ns() + 10000000ULL;
 while (ktime_get_ns() < deadline) cond_resched();
 complete(&release_first);
 if (!await(&operation_done)) { err = -ETIMEDOUT; goto out; }
 if (!disable && !await(&second_entered)) { err = -ETIMEDOUT; goto out; }
 busy_at_return = work_busy(&work);
 old_at_return = old_calls;
 if (!disable) {
  if (old_at_return != 2 || !old_requeue || !busy_at_return ||
      state.old.count != 2 || rejected) err = -EINVAL;
 } else {
  /* A disabled item rejects both its own tail enqueue and an external one. */
  external_accepted = queue_work(queue, &work);
  if (old_at_return != 1 || old_requeue || busy_at_return || external_accepted ||
      state.old.count != 1 || rejected != 1) { err = -EINVAL; goto out; }
  begin = ktime_get_ns();
  {
   const struct old_state saved = state.old;
   state.new = (struct new_state){ saved.flags, saved.id, saved.count };
   WRITE_ONCE(entry, new_body);
  }
  migration_ns = ktime_get_ns() - begin;
  begin = ktime_get_ns();
  if (!enable_work(&work) || !queue_work(queue, &work) || !await(&chain_done)) {
   err = -ETIMEDOUT;
   goto out;
  }
  /* The final body does not requeue, so this flush finishes the chain. */
  flush_workqueue(queue);
  resume_ns = ktime_get_ns() - begin;
  if (old_calls != 1 || new_calls != 64 || state.new.count != 65 ||
      state.new.id != 900000 + index || state.new.flags != 21930 ||
      requeues != 63 || rejected != 1 || work_busy(&work)) err = -EINVAL;
 }
 pr_info("PX1_REARM index=%u disable=%u wait_ns=%llu busy_at_return=%u old_at_return=%u old_requeue=%u external_accepted=%u old_calls=%u new_calls=%u requeues=%u rejected=%u final_count=%llu migrate_ns=%llu resume_ns=%llu entry_ref_before_cleanup=%u error=%d\n",
  index, disable, operation_ns, busy_at_return, old_at_return, old_requeue,
  external_accepted, old_calls, new_calls, requeues, rejected,
  disable ? state.new.count : state.old.count, migration_ns, resume_ns,
  !!READ_ONCE(entry), err);
out:
 WRITE_ONCE(aborted, true);
 complete_all(&release_first);
 complete_all(&release_second);
 if (helper) {
  complete_all(&helper_exit);
  kthread_stop_put(helper);
 }
 disable_work_sync(&work);
 WRITE_ONCE(entry, NULL);
 /* Disabled and drained containers can now drop their callback addresses. */
 work.func = NULL;
 destroy_workqueue(queue);
 queue = NULL;
 return err;
}
static int __init start(void)
{
 unsigned int index, cases = 0;
 int err = 0;
 for (index = 0; index < 9; ++index) {
  err = run_case(index, index != 0);
  if (err) break;
  ++cases;
 }
 pr_info("PX1_RESULT cases=%u negative_controls=%u migrated_chains=%u entry_ref=%u work_code_ref=%u queue_ref=%u error=%d\n",
  cases, cases > 0, cases > 0 ? cases - 1 : 0, !!READ_ONCE(entry),
  !!work.func, !!queue, err);
 return err;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("PX1 native self-rearming work and layout migration diagnostic");
