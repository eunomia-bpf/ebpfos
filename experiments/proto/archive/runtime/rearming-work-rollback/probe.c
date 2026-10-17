// SPDX-License-Identifier: GPL-2.0
/* Native Linux rollback diagnostic, confined to this prototype. */
#include <linux/module.h>
#include <linux/workqueue.h>
#include <linux/kthread.h>
#include <linux/sched/task.h>
#include <linux/completion.h>
#include <linux/ktime.h>
#include <linux/slab.h>

#define STEPS 64
struct old_state { u64 next, count, flags; };
struct new_state { u64 flags, next, count; };
static struct old_state state;
static struct workqueue_struct *queue;
static struct work_struct work;
static void (*entry)(void);
/* Observable effects live outside the state being migrated or restored. */
static unsigned int effects[STEPS], calls, rejected, bounds_errors;
static bool aborted;
static DECLARE_COMPLETION(entered);
static DECLARE_COMPLETION(release_body);
static DECLARE_COMPLETION(disable_started);
static DECLARE_COMPLETION(disable_done);
static DECLARE_COMPLETION(helper_exit);
static DECLARE_COMPLETION(chain_done);
static u64 drain_ns;

static noinline void old_body(void)
{
 ++calls;
 if (calls == 1) {
  /* The controller's snapshot precedes this body's completed effect. */
  complete(&entered);
  wait_for_completion(&release_body);
 }
 if (READ_ONCE(aborted)) return;
 if (state.next >= STEPS) {
  ++bounds_errors;
  complete(&chain_done);
  return;
 }
 ++effects[state.next];
 ++state.next;
 ++state.count;
 if (state.next < STEPS) {
  if (!queue_work(queue, &work)) ++rejected;
 } else {
  complete(&chain_done);
 }
}
static void work_entry(struct work_struct *unused)
{
 void (*saved)(void) = READ_ONCE(entry);
 saved();
}
static int disable_item(void *unused)
{
 u64 begin;
 complete(&disable_started);
 begin = ktime_get_ns();
 disable_work_sync(&work);
 drain_ns = ktime_get_ns() - begin;
 complete(&disable_done);
 wait_for_completion(&helper_exit);
 return 0;
}
static bool await(struct completion *done)
{
 return wait_for_completion_timeout(done, msecs_to_jiffies(2000)) != 0;
}
static noinline int migrate_until_failure(struct new_state *target, unsigned int fields)
{
 target->flags = state.flags;
 if (fields == 1) return -EIO;
 target->next = state.next;
 if (fields == 2) return -EIO;
 target->count = state.count;
 return -EIO; /* Fail before publication, including after the last field. */
}
enum policy { RESTORE_EARLY_SNAPSHOT, OMIT_RESUMPTION, KEEP_CURRENT_AND_RESUME };
static int run_case(unsigned int index, enum policy policy, unsigned int fields)
{
 struct old_state early, drained;
 struct new_state *shadow = NULL;
 struct task_struct *helper = NULL;
 u64 begin, deadline, abort_ns = 0, resume_ns = 0;
 unsigned int i, duplicates = 0, missing = 0, total = 0, busy = 0;
 bool current_preserved = false, binding_preserved = false, resumed = false;
 int err = 0, migration_error = 0;
 memset(effects, 0, sizeof(effects));
 calls = rejected = bounds_errors = 0;
 aborted = false;
 drain_ns = 0;
 state = (struct old_state){ .next = 0, .count = 0, .flags = 21930 + index };
 early = state;
 WRITE_ONCE(entry, old_body);
 reinit_completion(&entered);
 reinit_completion(&release_body);
 reinit_completion(&disable_started);
 reinit_completion(&disable_done);
 reinit_completion(&helper_exit);
 reinit_completion(&chain_done);
 INIT_WORK(&work, work_entry);
 queue = alloc_ordered_workqueue("px1-rollback", 0);
 if (!queue) return -ENOMEM;
 shadow = kzalloc(sizeof(*shadow), GFP_KERNEL);
 if (!shadow) { err = -ENOMEM; goto out; }
 if (!queue_work(queue, &work) || !await(&entered)) { err = -ETIMEDOUT; goto out; }
 helper = kthread_create(disable_item, NULL, "px1-rollback-drain");
 if (IS_ERR(helper)) { err = PTR_ERR(helper); helper = NULL; goto out; }
 get_task_struct(helper);
 wake_up_process(helper);
 if (!await(&disable_started)) { err = -ETIMEDOUT; goto out; }
 /* No other blocking operation precedes this private helper's drain wait. */
 deadline = ktime_get_ns() + 2000000000ULL;
 while (!(READ_ONCE(helper->__state) & TASK_UNINTERRUPTIBLE)) {
  if (ktime_get_ns() >= deadline) { err = -ETIMEDOUT; goto out; }
  cond_resched();
 }
 deadline = ktime_get_ns() + 5000000ULL;
 while (ktime_get_ns() < deadline) cond_resched();
 complete(&release_body);
 if (!await(&disable_done)) { err = -ETIMEDOUT; goto out; }
 drained = state;
 if (state.next != 1 || state.count != 1 || calls != 1 || effects[0] != 1 ||
     rejected != 1 || work_busy(&work)) { err = -EINVAL; goto out; }
 begin = ktime_get_ns();
 migration_error = migrate_until_failure(shadow, fields);
 if (migration_error != -EIO || shadow->flags != drained.flags ||
     shadow->next != (fields >= 2 ? drained.next : 0) ||
     shadow->count != (fields >= 3 ? drained.count : 0) ||
     memcmp(&state, &drained, sizeof(state))) { err = -EINVAL; goto out; }
 kfree(shadow);
 shadow = NULL;
 if (policy == RESTORE_EARLY_SNAPSHOT) state = early;
 current_preserved = !memcmp(&state, &drained, sizeof(state));
 binding_preserved = READ_ONCE(entry) == old_body;
 abort_ns = ktime_get_ns() - begin;
 begin = ktime_get_ns();
 if (!enable_work(&work)) { err = -EINVAL; goto out; }
 if (policy != OMIT_RESUMPTION) {
  resumed = queue_work(queue, &work);
  if (!resumed || !await(&chain_done)) { err = -ETIMEDOUT; goto out; }
 }
 /* No more tail enqueues after the terminal callback. With no resumption,
  * this private queue is already empty and has no external producers. */
 flush_workqueue(queue);
 resume_ns = ktime_get_ns() - begin;
 busy = work_busy(&work);
 for (i = 0; i < STEPS; ++i) {
  total += effects[i];
  missing += effects[i] == 0;
  duplicates += effects[i] > 0 ? effects[i] - 1 : 0;
 }
 if (!binding_preserved || bounds_errors || busy || rejected != 1 ||
     state.flags != early.flags) err = -EINVAL;
 if (policy == RESTORE_EARLY_SNAPSHOT) {
  if (current_preserved || duplicates != 1 || missing || total != 65 || calls != 65 ||
      state.count != 64 || state.next != 64) err = -EINVAL;
 } else if (policy == OMIT_RESUMPTION) {
  if (!current_preserved || duplicates || missing != 63 || total != 1 || calls != 1 ||
      state.count != 1 || state.next != 1 || resumed) err = -EINVAL;
 } else {
  if (!current_preserved || duplicates || missing || total != 64 || calls != 64 ||
      state.count != 64 || state.next != 64 || !resumed) err = -EINVAL;
 }
 pr_info("PX1_ABORT index=%u policy=%u fields=%u migration_error=%d drain_ns=%llu abort_ns=%llu resume_ns=%llu drained_count=%llu current_preserved=%u binding_preserved=%u resumed=%u callbacks=%u rejected_tail=%u effect_total=%u duplicates=%u missing=%u final_count=%llu final_next=%llu busy=%u error=%d\n",
  index, policy, fields, migration_error, drain_ns, abort_ns, resume_ns,
  drained.count, current_preserved, binding_preserved, resumed, calls, rejected,
  total, duplicates, missing, state.count, state.next, busy, err);
out:
 WRITE_ONCE(aborted, true);
 complete_all(&release_body);
 if (helper) {
  complete_all(&helper_exit);
  kthread_stop_put(helper);
 }
 disable_work_sync(&work);
 WRITE_ONCE(entry, NULL);
 work.func = NULL;
 destroy_workqueue(queue);
 queue = NULL;
 kfree(shadow);
 return err;
}
static int __init start(void)
{
 unsigned int index, cases = 0;
 int err = 0;
 for (index = 0; index < 11; ++index) {
  err = run_case(index, index < 2 ? index : KEEP_CURRENT_AND_RESUME,
                 index < 2 ? 2 : 1 + (index - 2) % 3);
  if (err) break;
  ++cases;
 }
 pr_info("PX1_RESULT cases=%u expected_negative_controls=%u correct_rollbacks=%u entry_ref=%u work_code_ref=%u queue_ref=%u error=%d\n",
  cases, min(cases, 2U), cases > 2 ? cases - 2 : 0,
  !!READ_ONCE(entry), !!work.func, !!queue, err);
 return err;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("PX1 native rollback and pending callback resumption diagnostic");
