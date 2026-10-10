// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic of admission/drain dependencies. No code is retired. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/sched/task.h>
#include <linux/completion.h>
#include <linux/wait.h>
#include <linux/spinlock.h>
#include <linux/ktime.h>
#include <linux/delay.h>

struct permit { unsigned generation; struct task_struct *owner; };
struct sample {
 spinlock_t lock;
 wait_queue_head_t entries, drain;
 struct completion root_entered, trigger, child_request, child_done;
 struct completion closed, nested_attempt, nested_blocked, nested_admitted, late_blocked;
 struct completion root_done, manager_done, late_done;
 unsigned policy, path, generation, active, peak, waiting[3], rescue, shutting;
 unsigned root_gen, nested_gen, late_gen, nested_returned, root_returned, late_returned, published;
 unsigned publish_active, errors;
 bool gate_closed;
 struct permit *child_permit;
 u64 close_ns, nested_begin_ns, nested_end_ns, publish_ns, reopen_ns;
};
static struct sample s;

static int enter(unsigned role, struct permit *permit, unsigned *generation)
{
 DEFINE_WAIT(wait);
 unsigned long flags;
 bool announced = false, allowed;
 if (role == 1) { s.nested_begin_ns = ktime_get_ns(); complete(&s.nested_attempt); }
 for (;;) {
  prepare_to_wait(&s.entries, &wait, TASK_UNINTERRUPTIBLE);
  spin_lock_irqsave(&s.lock, flags);
  if (s.shutting) { spin_unlock_irqrestore(&s.lock, flags); finish_wait(&s.entries, &wait); return -ECANCELED; }
  allowed = role == 1 && permit && (s.rescue || s.policy == 2 ||
    (s.policy == 1 && current == permit->owner));
  if (!s.gate_closed || allowed) {
   *generation = allowed ? permit->generation : s.generation;
   s.active++; if (s.active > s.peak) s.peak = s.active;
   s.waiting[role] = 0;
   spin_unlock_irqrestore(&s.lock, flags);
   finish_wait(&s.entries, &wait);
   if (role == 1) { s.nested_end_ns = ktime_get_ns(); complete(&s.nested_admitted); }
   return 0;
  }
  s.waiting[role] = 1;
  spin_unlock_irqrestore(&s.lock, flags);
  if (!announced) {
   if (role == 1) complete(&s.nested_blocked);
   else if (role == 2) complete(&s.late_blocked);
   announced = true;
  }
  schedule();
 }
}
static void leave(void)
{
 unsigned long flags;
 spin_lock_irqsave(&s.lock, flags);
 if (!s.active) s.errors++;
 else s.active--;
 spin_unlock_irqrestore(&s.lock, flags);
 wake_up_all(&s.drain);
}
static void nested_call(struct permit *permit)
{
 if (!enter(1, permit, &s.nested_gen)) {
  WRITE_ONCE(s.nested_returned, 1);
  leave();
 }
}
static int delegated(void *arg)
{
 wait_for_completion(&s.child_request);
 if (!READ_ONCE(s.shutting)) nested_call(s.child_permit);
 complete(&s.child_done);
 return 0;
}
static int root_call(void *arg)
{
 struct permit permit;
 if (enter(0, NULL, &s.root_gen)) { complete(&s.root_entered); goto done; }
 permit = (struct permit){s.root_gen, current};
 complete(&s.root_entered);
 wait_for_completion(&s.trigger);
 if (!READ_ONCE(s.shutting)) {
  if (s.path) {
   s.child_permit = &permit;
   complete(&s.child_request);
   wait_for_completion(&s.child_done);
  } else nested_call(&permit);
 }
 leave();
done:
 WRITE_ONCE(s.root_returned, 1);
 complete(&s.root_done);
 return 0;
}
static int manager(void *arg)
{
 unsigned long flags;
 spin_lock_irqsave(&s.lock, flags);
 s.gate_closed = true; s.close_ns = ktime_get_ns();
 spin_unlock_irqrestore(&s.lock, flags);
 complete(&s.closed);
 wait_event(s.drain, !READ_ONCE(s.active) || READ_ONCE(s.shutting));
 spin_lock_irqsave(&s.lock, flags);
 if (!s.shutting) {
  s.publish_active = s.active;
  if (s.active) s.errors++;
  s.generation = 2; s.publish_ns = ktime_get_ns(); s.published = 1;
 }
 spin_unlock_irqrestore(&s.lock, flags);
 complete(&s.manager_done);
 return 0;
}
static int late_call(void *arg)
{
 if (!enter(2, NULL, &s.late_gen)) leave();
 WRITE_ONCE(s.late_returned, 1);
 complete(&s.late_done);
 return 0;
}
static struct task_struct *start_task(int (*fn)(void *), const char *name)
{
 struct task_struct *task = kthread_create(fn, NULL, "%s", name);
 if (!IS_ERR(task)) { get_task_struct(task); wake_up_process(task); }
 return task;
}
static int await(struct completion *ack)
{
 return wait_for_completion_timeout(ack, HZ) ? 0 : -ETIMEDOUT;
}
static int run_case(unsigned index, unsigned policy, unsigned path, unsigned hold_ms, unsigned repeat)
{
 struct task_struct *tasks[4] = {NULL,NULL,NULL,NULL};
 struct wait_queue_entry *entry;
 unsigned long flags;
 unsigned i, blocked = policy == 0 || (policy == 1 && path);
 unsigned observed_active = 0, observed_nested_wait = 0, observed_late_wait = 0;
 unsigned observed_root_done = 0, observed_published = 0, observed_closed = 0, wait_entries = 0;
 u64 observe_begin_ns = 0, observe_end_ns = 0, rescue_ns = 0;
 int error = 0;
 memset(&s, 0, sizeof(s));
 s.policy = policy; s.path = path; s.generation = 1;
 spin_lock_init(&s.lock); init_waitqueue_head(&s.entries); init_waitqueue_head(&s.drain);
 init_completion(&s.root_entered); init_completion(&s.trigger); init_completion(&s.child_request); init_completion(&s.child_done);
 init_completion(&s.closed); init_completion(&s.nested_attempt); init_completion(&s.nested_blocked); init_completion(&s.nested_admitted);
 init_completion(&s.late_blocked); init_completion(&s.root_done); init_completion(&s.manager_done); init_completion(&s.late_done);
 if (path) {
  tasks[3] = start_task(delegated, "px1-drain-child");
  if (IS_ERR(tasks[3])) { error = PTR_ERR(tasks[3]); tasks[3] = NULL; goto cleanup; }
 }
 tasks[0] = start_task(root_call, "px1-drain-root");
 if (IS_ERR(tasks[0])) { error = PTR_ERR(tasks[0]); tasks[0] = NULL; goto cleanup; }
 if ((error = await(&s.root_entered))) goto cleanup;
 tasks[1] = start_task(manager, "px1-drain-manager");
 if (IS_ERR(tasks[1])) { error = PTR_ERR(tasks[1]); tasks[1] = NULL; goto cleanup; }
 if ((error = await(&s.closed))) goto cleanup;
 tasks[2] = start_task(late_call, "px1-drain-late");
 if (IS_ERR(tasks[2])) { error = PTR_ERR(tasks[2]); tasks[2] = NULL; goto cleanup; }
 if ((error = await(&s.late_blocked))) goto cleanup;
 complete(&s.trigger);
 if ((error = await(&s.nested_attempt))) goto cleanup;
 if ((error = await(blocked ? &s.nested_blocked : &s.nested_admitted))) goto cleanup;
 if (!blocked && ((error = await(&s.root_done)) || (error = await(&s.manager_done)))) goto cleanup;
 observe_begin_ns = ktime_get_ns(); usleep_range(hold_ms*1000, hold_ms*1000+100); observe_end_ns = ktime_get_ns();
 spin_lock_irqsave(&s.entries.lock, flags);
 list_for_each_entry(entry, &s.entries.head, entry) wait_entries++;
 spin_unlock_irqrestore(&s.entries.lock, flags);
 spin_lock_irqsave(&s.lock, flags);
 observed_active = s.active; observed_nested_wait = s.waiting[1]; observed_late_wait = s.waiting[2];
 observed_root_done = s.root_returned; observed_published = s.published; observed_closed = s.gate_closed;
 if (blocked) { s.rescue = 1; rescue_ns = ktime_get_ns(); }
 spin_unlock_irqrestore(&s.lock, flags);
 if (blocked) {
  /* Diagnostic escape after observation: permit only this old descendant.
   * The unrelated late entry remains closed until generation 2 is published. */
  wake_up_all(&s.entries);
  if ((error = await(&s.root_done)) || (error = await(&s.manager_done))) goto cleanup;
 }
 spin_lock_irqsave(&s.lock, flags);
 s.gate_closed = false; s.reopen_ns = ktime_get_ns();
 spin_unlock_irqrestore(&s.lock, flags);
 wake_up_all(&s.entries);
 if ((error = await(&s.late_done))) goto cleanup;
cleanup:
 spin_lock_irqsave(&s.lock, flags); s.shutting = 1; s.gate_closed = false; spin_unlock_irqrestore(&s.lock, flags);
 complete_all(&s.trigger); complete_all(&s.child_request);
 wake_up_all(&s.entries); wake_up_all(&s.drain);
 for (i = 0; i < 4; i++) if (tasks[i]) kthread_stop_put(tasks[i]);
 if (error) return error;
 if (observed_active != blocked || observed_nested_wait != blocked || observed_late_wait != 1 ||
     observed_root_done != !blocked || observed_published != !blocked || !observed_closed || wait_entries != 1+blocked ||
     s.root_gen != 1 || s.nested_gen != 1 || s.late_gen != 2 || s.publish_active || s.active || s.peak != 2 ||
     s.nested_returned != 1 || s.root_returned != 1 || s.late_returned != 1 || !s.published || s.errors ||
     waitqueue_active(&s.entries)) return -EINVAL;
 pr_info("PX1_ROW index=%u policy=%u path=%u hold_ms=%u repeat=%u blocked=%u observed_active=%u observed_nested_wait=%u observed_late_wait=%u observed_root_done=%u observed_published=%u observed_closed=%u wait_entries=%u rescued=%u root_gen=%u nested_gen=%u late_gen=%u publish_active=%u final_active=%u peak=%u nested_returned=%u root_returned=%u late_returned=%u published=%u errors=%u close_ns=%llu nested_begin_ns=%llu nested_end_ns=%llu nested_wait_ns=%llu observe_begin_ns=%llu observe_end_ns=%llu observe_ns=%llu rescue_ns=%llu publish_ns=%llu drain_ns=%llu reopen_ns=%llu\n",
  index, policy, path, hold_ms, repeat, blocked, observed_active, observed_nested_wait, observed_late_wait,
  observed_root_done, observed_published, observed_closed, wait_entries, s.rescue, s.root_gen, s.nested_gen, s.late_gen,
  s.publish_active, s.active, s.peak, s.nested_returned, s.root_returned, s.late_returned, s.published, s.errors,
  s.close_ns, s.nested_begin_ns, s.nested_end_ns, s.nested_end_ns-s.nested_begin_ns, observe_begin_ns, observe_end_ns,
  observe_end_ns-observe_begin_ns, rescue_ns, s.publish_ns, s.publish_ns-s.close_ns, s.reopen_ns);
 return 0;
}
static int __init probe_init(void)
{
 unsigned policy, path, delay, repeat, index = 0;
 int error;
 for (policy = 0; policy < 3; policy++) for (path = 0; path < 2; path++)
  for (delay = 0; delay < 2; delay++) for (repeat = 0; repeat < 4; repeat++, index++) {
   error = run_case(index, policy, path, delay ? 20 : 3, repeat);
   if (error) { pr_err("PX1_FAIL index=%u error=%d\n", index, error); return error; }
  }
 pr_info("PX1_RESULT cases=%u status=pass\n", index);
 return 0;
}
static void __exit probe_exit(void) {}
module_init(probe_init); module_exit(probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Closed admission and nested drain dependencies");
