// SPDX-License-Identifier: GPL-2.0-only
// Native Linux RCU/link-phase diagnostic. Only private nodes are modified.
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/rculist.h>
#include <linux/completion.h>
#include <linux/delay.h>
#include <linux/ktime.h>
#include <linux/slab.h>
#include <linux/sched.h>

struct item { struct list_head list; struct hlist_node hash; };
struct trial {
 struct list_head head;
 struct hlist_head hhead;
 struct item nodes[4];
 struct rcu_head retire;
 struct completion ready, observed, callback;
 unsigned int family, operation, early, go, grace, callback_release;
 unsigned int reader_cpu, reader_preempt, context_bad;
 int error, held[3];
 unsigned long back;
};
// Negative/end codes describe addresses before any dereference. This is
// diagnostic confinement for intentionally wrong private-node reinitialization.
static int identity(struct trial *t, void *p)
{
 unsigned int i;
 if (!p) return -1;
 if (p == &t->head) return -2;
 if (p == LIST_POISON1 || p == LIST_POISON2) return -3;
 for (i = 0; i < 4; ++i)
  if (p == (t->family ? (void *)&t->nodes[i].hash : (void *)&t->nodes[i].list)) return i;
 return -4;
}
static void *first(struct trial *t)
{
 return t->family ? (void *)rcu_dereference_raw(hlist_first_rcu(&t->hhead)) :
                    (void *)rcu_dereference_raw(list_next_rcu(&t->head));
}
static void *next(struct trial *t, void *p)
{
 if (identity(t, p) < 0) return NULL;
 return t->family ? (void *)rcu_dereference_raw(hlist_next_rcu((struct hlist_node *)p)) :
                    (void *)rcu_dereference_raw(list_next_rcu((struct list_head *)p));
}
static bool wait_go(struct trial *t, unsigned int value)
{
 u64 deadline = ktime_get_mono_fast_ns() + 5ULL * NSEC_PER_SEC;
 while (smp_load_acquire(&t->go) < value) {
  if (ktime_get_mono_fast_ns() > deadline) { t->error = -ETIMEDOUT; return false; }
  cpu_relax();
 }
 return true;
}
static int reader(void *data)
{
 struct trial *t = data;
 void *saved;
 unsigned int i;
 preempt_disable();
 rcu_read_lock();
 t->reader_cpu = smp_processor_id(); t->reader_preempt = preempt_count();
 saved = next(t, first(t)); // Retain the middle node before unlink/publication.
 if (identity(t, saved) != 1) t->error = -EINVAL;
 complete(&t->ready);
 if (!t->error && wait_go(t, 1)) {
  void *p = saved;
  for (i = 0; i < 3; ++i) { t->held[i] = identity(t, p); p = next(t, p); }
  t->back = t->family ? (unsigned long)READ_ONCE(((struct hlist_node *)saved)->pprev) :
                       (unsigned long)READ_ONCE(((struct list_head *)saved)->prev);
 }
 complete(&t->observed);
 wait_go(t, 2);
 t->context_bad = t->reader_cpu != smp_processor_id() || t->reader_preempt != preempt_count();
 rcu_read_unlock();
 preempt_enable();
 return t->error;
}
static void retired(struct rcu_head *head)
{
 struct trial *t = container_of(head, struct trial, retire);
 t->callback_release = READ_ONCE(t->go);
 WRITE_ONCE(t->grace, 1);
 complete(&t->callback); // Deliberately keep allocation live for inspection.
}
static void reset_old(struct trial *t)
{
 if (t->family) INIT_HLIST_NODE(&t->nodes[1].hash);
 else INIT_LIST_HEAD(&t->nodes[1].list);
}
static int run_one(unsigned int family, unsigned int operation, unsigned int early, unsigned int repeat)
{
 struct trial *t = kzalloc(sizeof(*t), GFP_KERNEL);
 struct task_struct *task;
 void *p;
 unsigned int i, new_count = 0, callback_held = 0, bad = 0;
 int published[4] = {-9,-9,-9,-9}, held_expected[3], joined = -999;
 bool queued_callback = false;
 unsigned long post_next, post_back;
 if (!t) return 1;
 t->family = family; t->operation = operation; t->early = early;
 for (i = 0; i < 3; ++i) t->held[i] = -9;
 init_completion(&t->ready); init_completion(&t->observed); init_completion(&t->callback);
 INIT_LIST_HEAD(&t->head); INIT_HLIST_HEAD(&t->hhead);
 for (i = 0; i < 4; ++i) { INIT_LIST_HEAD(&t->nodes[i].list); INIT_HLIST_NODE(&t->nodes[i].hash); }
 if (family) for (i = 3; i > 0; --i) hlist_add_head_rcu(&t->nodes[i-1].hash, &t->hhead);
 else for (i = 0; i < 3; ++i) list_add_tail_rcu(&t->nodes[i].list, &t->head);
 task = kthread_create(reader, t, "px-rcu-node");
 if (IS_ERR(task)) { kfree(t); return 1; }
 kthread_bind(task, 0); wake_up_process(task);
 if (!wait_for_completion_timeout(&t->ready, 5 * HZ) || t->error) { bad = 1; goto release; }
 if (family) {
  if (operation) hlist_replace_rcu(&t->nodes[1].hash, &t->nodes[3].hash);
  else hlist_del_rcu(&t->nodes[1].hash);
 } else {
  if (operation) list_replace_rcu(&t->nodes[1].list, &t->nodes[3].list);
  else list_del_rcu(&t->nodes[1].list);
 }
 if (early) reset_old(t); // Wrong reuse policy, confined to allocated test nodes.
 call_rcu(&t->retire, retired); queued_callback = true;
 rcu_read_lock();
 p = first(t);
 for (i = 0; i < 4; ++i) {
  published[i] = identity(t, p);
  if (published[i] < 0) break;
  ++new_count; p = next(t, p);
 }
 rcu_read_unlock();
 smp_store_release(&t->go, 1);
 if (!wait_for_completion_timeout(&t->observed, 5 * HZ)) { bad = 1; goto release; }
 // A held-reader observation window, not a grace-period timing benchmark.
 msleep(5); callback_held = READ_ONCE(t->grace);
release:
 smp_store_release(&t->go, 2);
 joined = kthread_stop(task);
 if (queued_callback) {
  if (!wait_for_completion_timeout(&t->callback, 5 * HZ)) { bad = 1; rcu_barrier(); }
 } else bad = 1;
 held_expected[0] = 1;
 held_expected[1] = early ? (family ? -1 : 1) : 2;
 held_expected[2] = early ? (family ? -1 : 1) : (family ? -1 : -2);
 bad += joined != 0 || t->error != 0 || callback_held != 0 || t->grace != 1 || t->callback_release != 2;
 bad += t->reader_cpu != 0 || t->context_bad != 0;
 bad += memcmp(t->held, held_expected, sizeof(held_expected)) != 0;
 bad += new_count != (operation ? 3 : 2) || published[0] != 0 || published[1] != (operation ? 3 : 2);
 bad += published[operation ? 3 : 2] != (family ? -1 : -2);
 if (operation) bad += published[2] != 2;
 bad += !early && t->back != (unsigned long)LIST_POISON2;
 bad += early && t->back != (family ? 0 : (unsigned long)&t->nodes[1].list);
 reset_old(t); // After callback and reader join, reconstruction has no old readers.
 post_next = family ? (unsigned long)t->nodes[1].hash.next : (unsigned long)t->nodes[1].list.next;
 post_back = family ? (unsigned long)t->nodes[1].hash.pprev : (unsigned long)t->nodes[1].list.prev;
 bad += family ? (post_next != 0 || post_back != 0) :
  (post_next != (unsigned long)&t->nodes[1].list || post_back != (unsigned long)&t->nodes[1].list);
 pr_info("PX_RCU_NODE family=%u operation=%u early=%u repeat=%u updater_cpu=%u reader_cpu=%u reader_preempt=%u held0=%d held1=%d held2=%d new0=%d new1=%d new2=%d new3=%d new_count=%u back_poison=%u back_null=%u back_self=%u callback_held=%u callback_final=%u callback_release=%u joined=%d context_bad=%u error=%d post_next_null=%u post_back_null=%u post_next_self=%u post_back_self=%u bad=%u\n",
  family, operation, early, repeat, smp_processor_id(), t->reader_cpu, t->reader_preempt,
  t->held[0], t->held[1], t->held[2], published[0], published[1], published[2], published[3], new_count,
  t->back == (unsigned long)LIST_POISON2, t->back == 0, t->back == (unsigned long)&t->nodes[1].list,
  callback_held, t->grace, t->callback_release, joined, t->context_bad, t->error,
  post_next == 0, post_back == 0, post_next == (unsigned long)&t->nodes[1].list, post_back == (unsigned long)&t->nodes[1].list, bad);
 kfree(t);
 return bad;
}
static int __init start(void)
{
 struct cpumask *saved;
 unsigned int family, operation, early, repeat, cases = 0, failures = 0;
 int restore, rc;
 if (!cpu_online(0) || !cpu_online(2)) return -EINVAL;
 saved = kmalloc(cpumask_size(), GFP_KERNEL); if (!saved) return -ENOMEM;
 cpumask_copy(saved, current->cpus_ptr);
 rc = set_cpus_allowed_ptr(current, cpumask_of(2)); if (rc) { kfree(saved); return rc; }
 for (family = 0; family < 2; ++family)
  for (operation = 0; operation < 2; ++operation)
   for (early = 0; early < 2; ++early)
    for (repeat = 0; repeat < 8; ++repeat) {
     failures += run_one(family, operation, early, repeat); ++cases;
    }
 restore = set_cpus_allowed_ptr(current, saved); kfree(saved); failures += restore != 0;
 pr_info("PX_RCU_NODE_RESULT cases=%u failures=%u affinity_restore=%d\n", cases, failures, restore);
 return failures ? -EINVAL : 0;
}
static void __exit stop(void) { rcu_barrier(); }
module_init(start); module_exit(stop);
MODULE_LICENSE("GPL"); MODULE_DESCRIPTION("Native RCU detached-link reader phases");
