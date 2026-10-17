// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: reconcile counters after a replacement was published. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/sched/task.h>
#include <linux/completion.h>
#include <linux/refcount.h>
#include <linux/rcupdate.h>
#include <linux/slab.h>
#include <linux/ktime.h>

struct object { refcount_t refs; unsigned generation; atomic64_t value; };
struct sample {
 struct object __rcu *owner;
 struct completion acquire[2], acquired[2], update[2], updated[2], release;
 atomic_t abort, errors, freed[2];
 unsigned delta[2], generation[2];
 s64 returned[2], free_value[2];
 u64 update_ns[2];
};
static struct sample s;

static void put_object(struct object *obj)
{
 if (refcount_dec_and_test(&obj->refs)) {
  unsigned slot = obj->generation-1;
  s.free_value[slot] = atomic64_read(&obj->value);
  atomic_inc(&s.freed[slot]);
  kfree(obj);
 }
}
static int writer(void *arg)
{
 unsigned slot = (unsigned long)arg;
 struct object *obj = NULL;
 wait_for_completion(&s.acquire[slot]);
 if (!atomic_read(&s.abort)) {
  rcu_read_lock();
  obj = rcu_dereference(s.owner);
  if (obj && !refcount_inc_not_zero(&obj->refs)) obj = NULL;
  rcu_read_unlock();
  if (obj) s.generation[slot] = obj->generation;
  else atomic_inc(&s.errors);
 }
 complete(&s.acquired[slot]);
 wait_for_completion(&s.update[slot]);
 if (!atomic_read(&s.abort) && obj) {
  s.returned[slot] = atomic64_add_return(s.delta[slot], &obj->value);
  s.update_ns[slot] = ktime_get_ns();
 }
 complete(&s.updated[slot]);
 wait_for_completion(&s.release);
 if (obj) put_object(obj);
 return 0;
}
static int gate_and_wait(struct completion *gate, struct completion *ack)
{
 complete(gate);
 return wait_for_completion_timeout(ack, HZ) ? 0 : -ETIMEDOUT;
}
static int run_case(unsigned index, unsigned method, unsigned phase, unsigned old_delta, unsigned new_delta, unsigned repeat)
{
 struct object *old = NULL, *candidate = NULL;
 struct task_struct *tasks[2] = {NULL,NULL};
 atomic64_t oracle;
 s64 snap_old = 0, snap_new = 0, merge_seen = 0, merge_result = 0, final = 0;
 s64 oracle_new, oracle_old, oracle_final;
 unsigned i, owner_gen = 0, old_refs = 0, new_refs = 0, new_refs_after_drop = 0;
 unsigned new_freed_after_drop = 0, old_refs_final = 0;
 u64 publish_ns = 0, snapshot_ns = 0, merge_begin_ns = 0, merge_end_ns = 0;
 u64 rollback_ns = 0, grace_begin_ns = 0, grace_end_ns = 0;
 bool candidate_base = false;
 int error = 0;
 memset(&s, 0, sizeof(s));
 atomic_set(&s.abort, 0); atomic_set(&s.errors, 0);
 init_completion(&s.release);
 for (i = 0; i < 2; i++) {
  init_completion(&s.acquire[i]); init_completion(&s.acquired[i]);
  init_completion(&s.update[i]); init_completion(&s.updated[i]);
  atomic_set(&s.freed[i], 0);
 }
 s.delta[0] = old_delta; s.delta[1] = new_delta;
 old = kzalloc(sizeof(*old), GFP_KERNEL);
 candidate = kzalloc(sizeof(*candidate), GFP_KERNEL);
 if (!old || !candidate) { kfree(old); kfree(candidate); return -ENOMEM; }
 refcount_set(&old->refs, 1); old->generation = 1; atomic64_set(&old->value, 100);
 refcount_set(&candidate->refs, 1); candidate->generation = 2;
 atomic64_set(&candidate->value, atomic64_read(&old->value)); candidate_base = true;
 /* Separate native single-counter replay: candidate addition then old addition. */
 atomic64_set(&oracle, 100);
 oracle_new = atomic64_add_return(new_delta, &oracle);
 oracle_old = atomic64_add_return(old_delta, &oracle);
 oracle_final = atomic64_read(&oracle);
 rcu_assign_pointer(s.owner, old);
 for (i = 0; i < 2; i++) {
  tasks[i] = kthread_create(writer, (void *)(unsigned long)i, "px1-copyback-%u", i);
  if (IS_ERR(tasks[i])) { error = PTR_ERR(tasks[i]); tasks[i] = NULL; goto cleanup; }
  get_task_struct(tasks[i]); wake_up_process(tasks[i]);
 }
 error = gate_and_wait(&s.acquire[0], &s.acquired[0]); if (error) goto cleanup;
 rcu_assign_pointer(s.owner, candidate); publish_ns = ktime_get_ns();
 error = gate_and_wait(&s.acquire[1], &s.acquired[1]); if (error) goto cleanup;
 error = gate_and_wait(&s.update[1], &s.updated[1]); if (error) goto cleanup;
 if (phase == 0) {
  error = gate_and_wait(&s.update[0], &s.updated[0]); if (error) goto cleanup;
 }
 snap_old = atomic64_read(&old->value); snap_new = atomic64_read(&candidate->value);
 snapshot_ns = ktime_get_ns();
 if (phase == 1) {
  error = gate_and_wait(&s.update[0], &s.updated[0]); if (error) goto cleanup;
 }
 merge_seen = atomic64_read(&old->value);
 merge_begin_ns = ktime_get_ns();
 if (method == 1) atomic64_set(&old->value, snap_new);
 else if (method == 2) atomic64_set(&old->value, snap_old+(snap_new-100));
 else if (method == 3) atomic64_add(snap_new-100, &old->value);
 /* Method 0 deliberately leaves old state alone. */
 merge_end_ns = ktime_get_ns(); merge_result = atomic64_read(&old->value);
 if (phase == 2) {
  error = gate_and_wait(&s.update[0], &s.updated[0]); if (error) goto cleanup;
 }
 rcu_assign_pointer(s.owner, old); rollback_ns = ktime_get_ns();
 grace_begin_ns = ktime_get_ns(); synchronize_rcu(); grace_end_ns = ktime_get_ns();
 owner_gen = rcu_access_pointer(s.owner)->generation; final = atomic64_read(&old->value);
 old_refs = refcount_read(&old->refs); new_refs = refcount_read(&candidate->refs);
 put_object(candidate); candidate_base = false;
 new_freed_after_drop = atomic_read(&s.freed[1]);
 if (!new_freed_after_drop) new_refs_after_drop = refcount_read(&candidate->refs);
cleanup:
 atomic_set(&s.abort, 1);
 for (i = 0; i < 2; i++) { complete_all(&s.acquire[i]); complete_all(&s.update[i]); }
 complete_all(&s.release);
 for (i = 0; i < 2; i++) if (tasks[i]) kthread_stop_put(tasks[i]);
 old_refs_final = refcount_read(&old->refs);
 RCU_INIT_POINTER(s.owner, NULL); synchronize_rcu();
 if (candidate_base) put_object(candidate);
 put_object(old);
 if (error) return error;
 if (s.generation[0] != 1 || s.generation[1] != 2 || owner_gen != 1 ||
     old_refs != 2 || new_refs != 2 || new_refs_after_drop != 1 || new_freed_after_drop ||
     old_refs_final != 1 || atomic_read(&s.freed[0]) != 1 || atomic_read(&s.freed[1]) != 1 ||
     atomic_read(&s.errors) || s.free_value[0] != final || s.free_value[1] != 100+new_delta) return -EINVAL;
 pr_info("PX1_ROW index=%u method=%u phase=%u old_delta=%u new_delta=%u repeat=%u old_gen=%u new_gen=%u owner_gen=%u old_return=%lld new_return=%lld snap_old=%lld snap_new=%lld merge_seen=%lld merge_result=%lld final=%lld oracle_new_return=%lld oracle_old_return=%lld oracle_final=%lld final_match=%u old_return_match=%u new_return_match=%u missing=%lld old_refs=%u new_refs=%u new_refs_after_drop=%u new_freed_after_drop=%u old_refs_final=%u old_free_value=%lld new_free_value=%lld old_freed=%d new_freed=%d errors=%d publish_ns=%llu new_update_ns=%llu old_update_ns=%llu snapshot_ns=%llu merge_begin_ns=%llu merge_end_ns=%llu merge_ns=%llu rollback_ns=%llu grace_begin_ns=%llu grace_end_ns=%llu grace_ns=%llu\n",
  index, method, phase, old_delta, new_delta, repeat, s.generation[0], s.generation[1], owner_gen,
  s.returned[0], s.returned[1], snap_old, snap_new, merge_seen, merge_result, final,
  oracle_new, oracle_old, oracle_final, final == oracle_final, s.returned[0] == oracle_old,
  s.returned[1] == oracle_new, oracle_final-final, old_refs, new_refs, new_refs_after_drop,
  new_freed_after_drop, old_refs_final, s.free_value[0], s.free_value[1],
  atomic_read(&s.freed[0]), atomic_read(&s.freed[1]), atomic_read(&s.errors), publish_ns,
  s.update_ns[1], s.update_ns[0], snapshot_ns, merge_begin_ns, merge_end_ns,
  merge_end_ns-merge_begin_ns, rollback_ns, grace_begin_ns, grace_end_ns, grace_end_ns-grace_begin_ns);
 return 0;
}
static int __init probe_init(void)
{
 unsigned method, phase, old_slot, new_slot, repeat, index = 0;
 int error;
 for (method = 0; method < 4; method++) for (phase = 0; phase < 3; phase++)
  for (old_slot = 0; old_slot < 2; old_slot++) for (new_slot = 0; new_slot < 2; new_slot++)
   for (repeat = 0; repeat < 2; repeat++, index++) {
    error = run_case(index, method, phase, old_slot ? 19 : 7, new_slot ? 11 : 3, repeat);
    if (error) { pr_err("PX1_FAIL index=%u error=%d\n", index, error); return error; }
   }
 pr_info("PX1_RESULT cases=%u status=pass\n", index);
 return 0;
}
static void __exit probe_exit(void) {}
module_init(probe_init); module_exit(probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Atomic counter copyback after visible replacement rollback");
