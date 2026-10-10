// SPDX-License-Identifier: GPL-2.0
/* Native workqueue/state-version diagnostic; never part of the compiler. */
#include <linux/module.h>
#include <linux/workqueue.h>
#include <linux/completion.h>
#include <linux/rcupdate.h>
#include <linux/ktime.h>
#include <linux/slab.h>

#define JOBS 2000
struct old_state { u64 id, count, flags; };
struct new_state { u64 flags, id, count; };
struct job;
struct implementation {
 unsigned int version;
 void (*execute)(struct job *);
};
struct job {
 struct work_struct work;
 union { struct old_state old; struct new_state new; } state;
 const struct implementation *registered;
 unsigned int state_version, used_version;
 u64 expected_id, expected_count, expected_flags;
 u64 observed_id, observed_count, observed_flags;
};
static noinline void old_execute(struct job *j)
{
 struct old_state *o = &j->state.old;
 j->observed_id = o->id;
 j->observed_count = ++o->count;
 j->observed_flags = o->flags;
}
static noinline void new_execute(struct job *j)
{
 struct new_state *o = &j->state.new;
 j->observed_id = o->id;
 j->observed_count = ++o->count;
 j->observed_flags = o->flags;
}
static const struct implementation old_impl = { 1, old_execute };
static const struct implementation new_impl = { 2, new_execute };
static const struct implementation __rcu *entry;
static atomic_t references[2], calls[2];
static unsigned int policy;
static DECLARE_COMPLETION(blocker_started);
static DECLARE_COMPLETION(release_blocker);
static struct work_struct blocker;
static void block_queue(struct work_struct *unused)
{
 complete(&blocker_started);
 wait_for_completion(&release_blocker);
}
static void dispatch(struct work_struct *work)
{
 struct job *j = container_of(work, struct job, work);
 const struct implementation *impl;
 rcu_read_lock();
 /* Policy 1 retains the registration; 0/2 follow the published entry. */
 impl = READ_ONCE(policy) == 1 ? j->registered : rcu_dereference(entry);
 j->used_version = impl->version;
 impl->execute(j);
 atomic_inc(&calls[impl->version-1]);
 rcu_read_unlock();
 /* The queued effect's code reference ends when this callback completes. */
 atomic_dec(&references[j->registered->version-1]);
 j->registered = NULL;
}
static int run_case(struct workqueue_struct *queue, unsigned int mode)
{
 struct job *jobs;
 unsigned int i, bad = 0, layout_bad = 0, migrated = 0, pointer_refs = 0;
 unsigned int old_refs_at_grace, new_refs_at_grace, callbacks_at_grace;
 u64 before, publication_ns, migration_ns = 0, grace_ns, drain_ns;
 int err = 0;
 jobs = kcalloc(JOBS, sizeof(*jobs), GFP_KERNEL);
 if (!jobs) return -ENOMEM;
 for (i = 0; i < 2; ++i) {
  atomic_set(&references[i], 0);
  atomic_set(&calls[i], 0);
 }
 WRITE_ONCE(policy, mode);
 RCU_INIT_POINTER(entry, &old_impl);
 reinit_completion(&blocker_started);
 reinit_completion(&release_blocker);
 INIT_WORK(&blocker, block_queue);
 queue_work(queue, &blocker);
 if (!wait_for_completion_timeout(&blocker_started, msecs_to_jiffies(1000))) {
  err = -ETIMEDOUT;
  goto release;
 }
 for (i = 0; i < JOBS; ++i) {
  struct job *j = &jobs[i];
  j->expected_id = 900000+i;
  j->expected_count = 100+i;
  j->expected_flags = 0x55aa ^ i;
  j->state.old = (struct old_state){j->expected_id, j->expected_count, j->expected_flags};
  j->state_version = 1;
  j->registered = &old_impl;
  atomic_inc(&references[0]);
  INIT_WORK(&j->work, dispatch);
  if (!queue_work(queue, &j->work)) { err = -EINVAL; goto release; }
 }
 if (mode == 2) {
  /* All jobs are blocked: convert their private state and transfer ownership. */
  before = ktime_get_ns();
  for (i = 0; i < JOBS; ++i) {
   struct job *j = &jobs[i];
   const struct old_state old = j->state.old;
   j->state.new = (struct new_state){old.flags, old.id, old.count};
   j->state_version = 2;
   atomic_inc(&references[1]);
   j->registered = &new_impl;
   atomic_dec(&references[0]);
   ++migrated;
  }
  migration_ns = ktime_get_ns()-before;
 }
 before = ktime_get_ns();
 rcu_assign_pointer(entry, &new_impl);
 publication_ns = ktime_get_ns()-before;
 before = ktime_get_ns();
 synchronize_rcu();
 grace_ns = ktime_get_ns()-before;
 old_refs_at_grace = atomic_read(&references[0]);
 new_refs_at_grace = atomic_read(&references[1]);
 callbacks_at_grace = atomic_read(&calls[0])+atomic_read(&calls[1]);
 before = ktime_get_ns();
 complete(&release_blocker);
 flush_workqueue(queue);
 drain_ns = ktime_get_ns()-before;
 for (i = 0; i < JOBS; ++i) {
  const struct job *j = &jobs[i];
  bad += j->observed_id != j->expected_id || j->observed_count != j->expected_count+1 ||
         j->observed_flags != j->expected_flags;
  layout_bad += j->used_version != j->state_version;
  pointer_refs += !!j->registered;
 }
 pr_info("PX1_QUEUE mode=%u jobs=%u migrated=%u callbacks_at_grace=%u old_refs_at_grace=%u new_refs_at_grace=%u old_calls_after_grace=%d new_calls_after_grace=%d bad_values=%u layout_mismatches=%u pointer_refs_after_drain=%u publish_ns=%llu migrate_ns=%llu grace_ns=%llu drain_ns=%llu\n",
  mode, JOBS, migrated, callbacks_at_grace, old_refs_at_grace, new_refs_at_grace,
  atomic_read(&calls[0]), atomic_read(&calls[1]), bad, layout_bad, pointer_refs,
  publication_ns, migration_ns, grace_ns, drain_ns);
 pr_info("PX1_SAMPLE mode=%u expected_id=%llu observed_id=%llu expected_count=%llu observed_count=%llu expected_flags=%llu observed_flags=%llu\n",
  mode, jobs[0].expected_id, jobs[0].observed_id, jobs[0].expected_count+1,
  jobs[0].observed_count, jobs[0].expected_flags, jobs[0].observed_flags);
 if (callbacks_at_grace || pointer_refs || atomic_read(&references[0]) ||
     atomic_read(&references[1])) err = -EINVAL;
 if (mode == 0) {
  if (bad != JOBS || layout_bad != JOBS || old_refs_at_grace != JOBS ||
      atomic_read(&calls[1]) != JOBS) err = -EINVAL;
 } else if (mode == 1) {
  if (bad || layout_bad || old_refs_at_grace != JOBS ||
      atomic_read(&calls[0]) != JOBS) err = -EINVAL;
 } else {
  if (bad || layout_bad || old_refs_at_grace || new_refs_at_grace != JOBS ||
      migrated != JOBS || atomic_read(&calls[1]) != JOBS) err = -EINVAL;
 }
release:
 complete_all(&release_blocker);
 flush_workqueue(queue);
 kfree(jobs);
 return err;
}
static int __init start(void)
{
 struct workqueue_struct *queue;
 unsigned int mode, completed = 0;
 int err = 0;
 BUILD_BUG_ON(sizeof(struct old_state) != sizeof(struct new_state));
 queue = alloc_ordered_workqueue("px1-layout-work", 0);
 if (!queue) return -ENOMEM;
 for (mode = 0; mode < 3; ++mode) {
  err = run_case(queue, mode);
  if (err) break;
  ++completed;
 }
 destroy_workqueue(queue);
 RCU_INIT_POINTER(entry, NULL);
 pr_info("PX1_RESULT cases=%u jobs_per_case=%u state_bytes=%zu old_refs=%d new_refs=%d entry_code_ref=%u error=%d\n",
  completed, JOBS, sizeof(struct old_state), atomic_read(&references[0]),
  atomic_read(&references[1]), !!rcu_access_pointer(entry), err);
 return err;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("PX1 queued callback state layout and registration lifetime diagnostic");
