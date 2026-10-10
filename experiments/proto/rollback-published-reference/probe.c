// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: rollback of one RCU owner does not revoke a saved ref. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/sched/task.h>
#include <linux/completion.h>
#include <linux/refcount.h>
#include <linux/rcupdate.h>
#include <linux/slab.h>
#include <linux/ktime.h>
#include <linux/delay.h>

struct object { refcount_t refs; unsigned generation, value; };
struct sample {
 struct object __rcu *owner;
 struct completion acquire_gate, acquired, use_gate, used, done;
 atomic_t abort, errors, freed[2];
 unsigned method, hold_ms, acquired_gen, used_gen, before, after, free_value[2];
 u64 acquired_ns, use_begin_ns, use_end_ns, release_ns, done_ns, free_ns[2];
};
static struct sample s;

static void put_object(struct object *obj)
{
 if (refcount_dec_and_test(&obj->refs)) {
  unsigned slot = obj->generation-1;
  s.free_value[slot] = obj->value;
  s.free_ns[slot] = ktime_get_ns();
  atomic_inc(&s.freed[slot]);
  kfree(obj);
 }
}
static struct object *get_owner(void)
{
 struct object *obj;
 rcu_read_lock();
 obj = rcu_dereference(s.owner);
 if (obj && !refcount_inc_not_zero(&obj->refs)) obj = NULL;
 rcu_read_unlock();
 return obj;
}
static int reader(void *arg)
{
 struct object *saved = NULL, *used = NULL;
 wait_for_completion(&s.acquire_gate);
 if (atomic_read(&s.abort)) goto acquired;
 if (s.method) {
  saved = get_owner();
  if (!saved) { atomic_inc(&s.errors); goto acquired; }
  s.acquired_gen = saved->generation;
 } else {
  /* Observe at acquisition, but retain no pointer beyond this RCU scope. */
  rcu_read_lock();
  used = rcu_dereference(s.owner);
  if (used) s.acquired_gen = used->generation;
  else atomic_inc(&s.errors);
  rcu_read_unlock();
  used = NULL;
 }
 s.acquired_ns = ktime_get_ns();
acquired:
 complete(&s.acquired);
 wait_for_completion(&s.use_gate);
 if (atomic_read(&s.abort)) goto release;
 used = s.method ? saved : get_owner();
 if (!used) { atomic_inc(&s.errors); goto release; }
 s.use_begin_ns = ktime_get_ns();
 s.used_gen = used->generation;
 s.before = used->value;
 s.after = ++used->value;
 s.use_end_ns = ktime_get_ns();
 complete(&s.used);
 /* Native sleeping holder, outside RCU, with an owning reference. */
 usleep_range(s.hold_ms*1000, s.hold_ms*1000+100);
release:
 s.release_ns = ktime_get_ns();
 if (used) put_object(used);
 else if (saved) put_object(saved);
 s.done_ns = ktime_get_ns();
 complete(&s.done);
 return 0;
}
static int acquire_reader(void)
{
 complete(&s.acquire_gate);
 return wait_for_completion_timeout(&s.acquired, HZ) ? 0 : -ETIMEDOUT;
}
static int run_case(unsigned index, unsigned method, unsigned phase, unsigned hold_ms, unsigned repeat)
{
 struct object *old = NULL, *candidate = NULL;
 struct task_struct *task = NULL;
 unsigned owner_gen = 0, owner_value = 0, old_refs = 0, new_refs = 0;
 unsigned new_freed_after_drop = 0, new_refs_after_drop = 0, old_final = 0, old_refs_final = 0;
 u64 publish_ns = 0, rollback_ns = 0, grace_begin_ns = 0, grace_end_ns = 0;
 u64 drop_begin_ns = 0, drop_end_ns = 0;
 bool candidate_base = false;
 int error = 0;
 memset(&s, 0, sizeof(s));
 s.method = method; s.hold_ms = hold_ms;
 init_completion(&s.acquire_gate); init_completion(&s.acquired);
 init_completion(&s.use_gate); init_completion(&s.used); init_completion(&s.done);
 atomic_set(&s.abort, 0); atomic_set(&s.errors, 0);
 atomic_set(&s.freed[0], 0); atomic_set(&s.freed[1], 0);
 old = kzalloc(sizeof(*old), GFP_KERNEL);
 candidate = kzalloc(sizeof(*candidate), GFP_KERNEL);
 if (!old || !candidate) { kfree(old); kfree(candidate); return -ENOMEM; }
 refcount_set(&old->refs, 1); old->generation = 1; old->value = 100;
 refcount_set(&candidate->refs, 1); candidate->generation = 2;
 candidate->value = old->value; candidate_base = true;
 rcu_assign_pointer(s.owner, old);
 task = kthread_create(reader, NULL, "px1-rollback-ref");
 if (IS_ERR(task)) { error = PTR_ERR(task); task = NULL; goto cleanup; }
 get_task_struct(task); wake_up_process(task);
 if (phase == 0 && (error = acquire_reader())) goto cleanup;
 rcu_assign_pointer(s.owner, candidate); publish_ns = ktime_get_ns();
 if (phase == 1 && (error = acquire_reader())) goto cleanup;
 /* Inject failure after publication; only the owner's pointer is restored. */
 rcu_assign_pointer(s.owner, old); rollback_ns = ktime_get_ns();
 grace_begin_ns = ktime_get_ns(); synchronize_rcu(); grace_end_ns = ktime_get_ns();
 if (phase == 2 && (error = acquire_reader())) goto cleanup;
 owner_gen = rcu_access_pointer(s.owner)->generation;
 owner_value = old->value;
 old_refs = refcount_read(&old->refs); new_refs = refcount_read(&candidate->refs);
 drop_begin_ns = ktime_get_ns(); put_object(candidate); candidate_base = false;
 drop_end_ns = ktime_get_ns();
 new_freed_after_drop = atomic_read(&s.freed[1]);
 /* Reader is still gated; dereference only if its owning ref keeps this live. */
 if (!new_freed_after_drop) new_refs_after_drop = refcount_read(&candidate->refs);
 complete(&s.use_gate);
 if (!wait_for_completion_timeout(&s.used, HZ) ||
     !wait_for_completion_timeout(&s.done, HZ)) { error = -ETIMEDOUT; goto cleanup; }
 old_final = old->value; old_refs_final = refcount_read(&old->refs);
cleanup:
 atomic_set(&s.abort, 1);
 complete_all(&s.acquire_gate); complete_all(&s.use_gate);
 if (task) kthread_stop_put(task);
 RCU_INIT_POINTER(s.owner, NULL); synchronize_rcu();
 if (candidate_base) put_object(candidate);
 put_object(old);
 if (error) return error;
 if (s.acquired_gen != (phase == 1 ? 2 : 1) || owner_gen != 1 || owner_value != 100 ||
     old_refs != 1+(method && phase != 1) || new_refs != 1+(method && phase == 1) ||
     new_freed_after_drop != !(method && phase == 1) || new_refs_after_drop != (method && phase == 1) ||
     s.used_gen != (method && phase == 1 ? 2 : 1) || s.before != 100 || s.after != 101 ||
     old_final != (method && phase == 1 ? 100 : 101) || old_refs_final != 1 ||
     s.free_value[0] != old_final || s.free_value[1] != (method && phase == 1 ? 101 : 100) ||
     atomic_read(&s.freed[0]) != 1 || atomic_read(&s.freed[1]) != 1 || atomic_read(&s.errors)) return -EINVAL;
 pr_info("PX1_ROW index=%u method=%u phase=%u hold_ms=%u repeat=%u acquired_gen=%u owner_gen=%u owner_value=%u old_refs=%u new_refs=%u new_freed_after_drop=%u new_refs_after_drop=%u used_gen=%u before=%u after=%u old_final=%u old_refs_final=%u old_free_value=%u new_free_value=%u old_freed=%d new_freed=%d errors=%d acquired_ns=%llu publish_ns=%llu rollback_ns=%llu grace_begin_ns=%llu grace_end_ns=%llu grace_ns=%llu drop_begin_ns=%llu drop_end_ns=%llu use_begin_ns=%llu use_end_ns=%llu release_ns=%llu done_ns=%llu old_free_ns=%llu new_free_ns=%llu candidate_retention_ns=%llu\n",
  index, method, phase, hold_ms, repeat, s.acquired_gen, owner_gen, owner_value, old_refs, new_refs,
  new_freed_after_drop, new_refs_after_drop, s.used_gen, s.before, s.after, old_final, old_refs_final,
  s.free_value[0], s.free_value[1], atomic_read(&s.freed[0]), atomic_read(&s.freed[1]), atomic_read(&s.errors),
  s.acquired_ns, publish_ns, rollback_ns, grace_begin_ns, grace_end_ns, grace_end_ns-grace_begin_ns,
  drop_begin_ns, drop_end_ns, s.use_begin_ns, s.use_end_ns, s.release_ns, s.done_ns,
  s.free_ns[0], s.free_ns[1], s.free_ns[1]-drop_begin_ns);
 return 0;
}
static int __init probe_init(void)
{
 unsigned method, phase, delay, repeat, index = 0;
 int error;
 for (method = 0; method < 2; method++) for (phase = 0; phase < 3; phase++)
  for (delay = 0; delay < 2; delay++) for (repeat = 0; repeat < 4; repeat++, index++) {
   error = run_case(index, method, phase, delay ? 20 : 3, repeat);
   if (error) { pr_err("PX1_FAIL index=%u error=%d\n", index, error); return error; }
  }
 pr_info("PX1_RESULT cases=%u status=pass\n", index);
 return 0;
}
static void __exit probe_exit(void) {}
module_init(probe_init); module_exit(probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("RCU owner rollback and saved reference lifetime");
