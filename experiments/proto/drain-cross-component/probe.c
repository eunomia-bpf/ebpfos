// SPDX-License-Identifier: GPL-2.0
/* Native gate diagnostic. Generation tags only; no code or data is retired. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/sched/task.h>
#include <linux/completion.h>
#include <linux/wait.h>
#include <linux/spinlock.h>
#include <linux/ktime.h>
#include <linux/delay.h>

struct permit { unsigned origin, generation[2]; };
struct gate {
 wait_queue_head_t entries;
 unsigned generation, active, peak, closed, published, cross_wait, late_wait, publish_active;
 u64 close_ns, publish_ns, reopen_ns;
};
struct sample {
 spinlock_t lock;
 wait_queue_head_t drain;
 struct gate gate[2];
 struct completion entered[2], trigger[2], closed[2], cross_blocked[2], root_done[2], manager_done[2];
 struct completion late_blocked[2], late_done[2];
 unsigned policy, rescue, shutting, errors;
 unsigned root_gen[2], local_gen[2], cross_gen[2], late_gen[2], old_after_publish[2], root_returned[2];
 u64 cross_begin_ns[2], cross_end_ns[2];
};
static struct sample s;
static int enter(unsigned component, unsigned role, struct permit *permit, unsigned *generation)
{
 struct gate *g = &s.gate[component];
 DEFINE_WAIT(wait);
 unsigned long flags;
 bool announced = false, allowed;
 for (;;) {
  prepare_to_wait(&g->entries, &wait, TASK_UNINTERRUPTIBLE);
  spin_lock_irqsave(&s.lock, flags);
  if (s.shutting) { spin_unlock_irqrestore(&s.lock, flags); finish_wait(&g->entries, &wait); return -ECANCELED; }
  allowed = permit && (permit->origin == component || s.policy != 0 || s.rescue);
  if (!g->closed || allowed) {
   *generation = allowed ? permit->generation[component] : g->generation;
   g->active++; if (g->active > g->peak) g->peak = g->active;
   if (role == 2) {
    g->cross_wait = 0;
    s.old_after_publish[permit->origin] = g->published && *generation == 1;
   } else if (role == 3) g->late_wait = 0;
   spin_unlock_irqrestore(&s.lock, flags);
   finish_wait(&g->entries, &wait);
   return 0;
  }
  if (role == 2) g->cross_wait = 1;
  else if (role == 3) g->late_wait = 1;
  spin_unlock_irqrestore(&s.lock, flags);
  if (!announced) {
   if (role == 2) complete(&s.cross_blocked[permit->origin]);
   else if (role == 3) complete(&s.late_blocked[component]);
   announced = true;
  }
  schedule();
 }
}
static void leave(unsigned component)
{
 unsigned long flags;
 spin_lock_irqsave(&s.lock, flags);
 if (!s.gate[component].active) s.errors++;
 else s.gate[component].active--;
 spin_unlock_irqrestore(&s.lock, flags);
 wake_up_all(&s.drain);
}
static int root_call(void *arg)
{
 unsigned i = (unsigned long)arg;
 struct permit permit;
 unsigned long flags;
 if (enter(i, 0, NULL, &s.root_gen[i])) { complete(&s.entered[i]); goto done; }
 spin_lock_irqsave(&s.lock, flags);
 permit = (struct permit){i, {s.gate[0].generation, s.gate[1].generation}};
 spin_unlock_irqrestore(&s.lock, flags);
 complete(&s.entered[i]);
 wait_for_completion(&s.trigger[i]);
 if (!READ_ONCE(s.shutting)) {
  /* Same-component descent succeeds even under the local-only policy. */
  if (!enter(i, 1, &permit, &s.local_gen[i])) leave(i);
  s.cross_begin_ns[i] = ktime_get_ns();
  if (!enter(1-i, 2, &permit, &s.cross_gen[i])) {
   s.cross_end_ns[i] = ktime_get_ns();
   leave(1-i);
  }
 }
 leave(i);
done:
 WRITE_ONCE(s.root_returned[i], 1);
 complete(&s.root_done[i]);
 return 0;
}
static bool drained(unsigned component)
{
 unsigned long flags;
 bool result;
 spin_lock_irqsave(&s.lock, flags);
 result = s.shutting || ((s.policy == 2 || s.rescue) ?
   !s.gate[0].active && !s.gate[1].active : !s.gate[component].active);
 spin_unlock_irqrestore(&s.lock, flags);
 return result;
}
static int manager(void *arg)
{
 unsigned i = (unsigned long)arg;
 unsigned long flags;
 struct gate *g = &s.gate[i];
 spin_lock_irqsave(&s.lock, flags);
 g->closed = 1; g->close_ns = ktime_get_ns();
 spin_unlock_irqrestore(&s.lock, flags);
 complete(&s.closed[i]);
 wait_event(s.drain, drained(i));
 spin_lock_irqsave(&s.lock, flags);
 if (!s.shutting) {
  g->publish_active = g->active;
  if (g->active) s.errors++;
  g->generation = 2; g->published = 1; g->publish_ns = ktime_get_ns();
 }
 spin_unlock_irqrestore(&s.lock, flags);
 complete(&s.manager_done[i]);
 return 0;
}
static int late_call(void *arg)
{
 unsigned i = (unsigned long)arg;
 if (!enter(i, 3, NULL, &s.late_gen[i])) leave(i);
 complete(&s.late_done[i]);
 return 0;
}
static struct task_struct *start_task(int (*fn)(void *), unsigned i, const char *name)
{
 struct task_struct *task = kthread_create(fn, (void *)(unsigned long)i, "%s-%u", name, i);
 if (!IS_ERR(task)) { get_task_struct(task); wake_up_process(task); }
 return task;
}
static int await(struct completion *ack)
{
 return wait_for_completion_timeout(ack, HZ) ? 0 : -ETIMEDOUT;
}
static int run_case(unsigned index, unsigned policy, unsigned close_first, unsigned call_first, unsigned hold_ms, unsigned repeat)
{
 struct task_struct *tasks[6] = {NULL,NULL,NULL,NULL,NULL,NULL};
 unsigned middle_active[2] = {0,0}, middle_published[2] = {0,0};
 unsigned observed_active[2] = {0,0}, observed_cross_wait[2] = {0,0}, observed_late_wait[2] = {0,0};
 unsigned observed_published[2] = {0,0}, observed_closed[2] = {0,0}, wait_entries[2] = {0,0};
 unsigned observed_root_done[2] = {0,0}, i, order, blocked = policy == 0;
 struct wait_queue_entry *entry;
 unsigned long flags;
 u64 middle_ns = 0, observe_begin_ns = 0, observe_end_ns = 0, rescue_ns = 0;
 int error = 0;
 memset(&s, 0, sizeof(s)); s.policy = policy;
 spin_lock_init(&s.lock); init_waitqueue_head(&s.drain);
 for (i = 0; i < 2; i++) {
  s.gate[i].generation = 1; init_waitqueue_head(&s.gate[i].entries);
  init_completion(&s.entered[i]); init_completion(&s.trigger[i]); init_completion(&s.closed[i]);
  init_completion(&s.cross_blocked[i]); init_completion(&s.root_done[i]); init_completion(&s.manager_done[i]);
  init_completion(&s.late_blocked[i]); init_completion(&s.late_done[i]);
 }
 for (i = 0; i < 2; i++) {
  tasks[i] = start_task(root_call, i, "px1-cross-root");
  if (IS_ERR(tasks[i])) { error = PTR_ERR(tasks[i]); tasks[i] = NULL; goto cleanup; }
  if ((error = await(&s.entered[i]))) goto cleanup;
 }
 for (order = 0; order < 2; order++) {
  i = close_first ^ order;
  tasks[2+i] = start_task(manager, i, "px1-cross-manager");
  if (IS_ERR(tasks[2+i])) { error = PTR_ERR(tasks[2+i]); tasks[2+i] = NULL; goto cleanup; }
  if ((error = await(&s.closed[i]))) goto cleanup;
 }
 for (i = 0; i < 2; i++) {
  tasks[4+i] = start_task(late_call, i, "px1-cross-late");
  if (IS_ERR(tasks[4+i])) { error = PTR_ERR(tasks[4+i]); tasks[4+i] = NULL; goto cleanup; }
  if ((error = await(&s.late_blocked[i]))) goto cleanup;
 }
 complete(&s.trigger[call_first]);
 if ((error = await(blocked ? &s.cross_blocked[call_first] : &s.root_done[call_first]))) goto cleanup;
 if (policy == 1 && (error = await(&s.manager_done[call_first]))) goto cleanup;
 spin_lock_irqsave(&s.lock, flags);
 for (i = 0; i < 2; i++) { middle_active[i] = s.gate[i].active; middle_published[i] = s.gate[i].published; }
 middle_ns = ktime_get_ns();
 spin_unlock_irqrestore(&s.lock, flags);
 complete(&s.trigger[1-call_first]);
 if ((error = await(blocked ? &s.cross_blocked[1-call_first] : &s.root_done[1-call_first]))) goto cleanup;
 if (policy == 1) {
  if ((error = await(&s.manager_done[1-call_first]))) goto cleanup;
 } else if (policy == 2) {
  for (i = 0; i < 2; i++) if ((error = await(&s.manager_done[i]))) goto cleanup;
 }
 observe_begin_ns = ktime_get_ns(); usleep_range(hold_ms*1000, hold_ms*1000+100); observe_end_ns = ktime_get_ns();
 for (i = 0; i < 2; i++) {
  spin_lock_irqsave(&s.gate[i].entries.lock, flags);
  list_for_each_entry(entry, &s.gate[i].entries.head, entry) wait_entries[i]++;
  spin_unlock_irqrestore(&s.gate[i].entries.lock, flags);
 }
 spin_lock_irqsave(&s.lock, flags);
 for (i = 0; i < 2; i++) {
  observed_active[i] = s.gate[i].active; observed_cross_wait[i] = s.gate[i].cross_wait;
  observed_late_wait[i] = s.gate[i].late_wait; observed_published[i] = s.gate[i].published;
  observed_closed[i] = s.gate[i].closed; observed_root_done[i] = s.root_returned[i];
 }
 if (blocked) { s.rescue = 1; rescue_ns = ktime_get_ns(); }
 spin_unlock_irqrestore(&s.lock, flags);
 if (blocked) {
  /* Teardown control: permit descendants and wait for the whole pair.
   * No ordinary late entry is admitted by this override. */
  for (i = 0; i < 2; i++) wake_up_all(&s.gate[i].entries);
  wake_up_all(&s.drain);
  for (i = 0; i < 2; i++) if ((error = await(&s.root_done[i])) || (error = await(&s.manager_done[i]))) goto cleanup;
 }
 spin_lock_irqsave(&s.lock, flags);
 for (i = 0; i < 2; i++) { s.gate[i].closed = 0; s.gate[i].reopen_ns = ktime_get_ns(); }
 spin_unlock_irqrestore(&s.lock, flags);
 for (i = 0; i < 2; i++) {
  wake_up_all(&s.gate[i].entries);
  if ((error = await(&s.late_done[i]))) goto cleanup;
 }
cleanup:
 spin_lock_irqsave(&s.lock, flags); s.shutting = 1;
 for (i = 0; i < 2; i++) s.gate[i].closed = 0;
 spin_unlock_irqrestore(&s.lock, flags);
 for (i = 0; i < 2; i++) { complete_all(&s.trigger[i]); wake_up_all(&s.gate[i].entries); }
 wake_up_all(&s.drain);
 for (i = 0; i < 6; i++) if (tasks[i]) kthread_stop_put(tasks[i]);
 if (error) return error;
 for (i = 0; i < 2; i++) {
  struct gate *g = &s.gate[i];
  if (middle_active[i] != (blocked || i != call_first) || middle_published[i] != (policy == 1 && i == call_first) ||
      observed_active[i] != blocked || observed_cross_wait[i] != blocked || observed_late_wait[i] != 1 ||
      observed_published[i] != !blocked || !observed_closed[i] || observed_root_done[i] != !blocked || wait_entries[i] != 1+blocked ||
      s.root_gen[i] != 1 || s.local_gen[i] != 1 || s.cross_gen[i] != 1 || s.late_gen[i] != 2 ||
      s.old_after_publish[i] != (policy == 1 && i != call_first) || g->publish_active || g->active || g->peak != 2 ||
      !g->published || s.errors || waitqueue_active(&g->entries)) return -EINVAL;
  pr_info("PX1_ROW index=%u component=%u destination=%u policy=%u close_first=%u call_first=%u hold_ms=%u repeat=%u blocked=%u rescued=%u middle_active=%u middle_published=%u observed_active=%u observed_cross_wait=%u observed_late_wait=%u observed_published=%u observed_closed=%u observed_root_done=%u wait_entries=%u root_gen=%u local_gen=%u cross_gen=%u late_gen=%u old_after_publish=%u publish_active=%u final_active=%u peak=%u published=%u errors=%u close_ns=%llu cross_begin_ns=%llu cross_end_ns=%llu cross_wait_ns=%llu middle_ns=%llu observe_begin_ns=%llu observe_end_ns=%llu observe_ns=%llu rescue_ns=%llu publish_ns=%llu drain_ns=%llu reopen_ns=%llu\n",
   index, i, 1-i, policy, close_first, call_first, hold_ms, repeat, blocked, s.rescue,
   middle_active[i], middle_published[i], observed_active[i], observed_cross_wait[i], observed_late_wait[i],
   observed_published[i], observed_closed[i], observed_root_done[i], wait_entries[i],
   s.root_gen[i], s.local_gen[i], s.cross_gen[i], s.late_gen[i], s.old_after_publish[i], g->publish_active, g->active,
   g->peak, g->published, s.errors, g->close_ns, s.cross_begin_ns[i], s.cross_end_ns[i], s.cross_end_ns[i]-s.cross_begin_ns[i],
   middle_ns, observe_begin_ns, observe_end_ns, observe_end_ns-observe_begin_ns, rescue_ns,
   g->publish_ns, g->publish_ns-g->close_ns, g->reopen_ns);
 }
 return 0;
}
static int __init probe_init(void)
{
 unsigned policy, close_first, call_first, delay, repeat, index = 0;
 int error;
 for (policy = 0; policy < 3; policy++) for (close_first = 0; close_first < 2; close_first++)
  for (call_first = 0; call_first < 2; call_first++) for (delay = 0; delay < 2; delay++)
   for (repeat = 0; repeat < 2; repeat++, index++) {
    error = run_case(index, policy, close_first, call_first, delay ? 20 : 3, repeat);
    if (error) { pr_err("PX1_FAIL index=%u error=%d\n", index, error); return error; }
   }
 pr_info("PX1_RESULT cases=%u status=pass\n", index);
 return 0;
}
static void __exit probe_exit(void) {}
module_init(probe_init); module_exit(probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Cross-component admission and drain domains");
