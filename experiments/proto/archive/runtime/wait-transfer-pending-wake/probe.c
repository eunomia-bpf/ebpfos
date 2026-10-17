// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: an early notification carried by WQ_FLAG_WOKEN. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/sched/task.h>
#include <linux/completion.h>
#include <linux/wait.h>
#include <linux/ktime.h>
#include <linux/delay.h>

struct registration { wait_queue_entry_t entry; unsigned replacement; };
struct sample {
 wait_queue_head_t old_queue, new_queue;
 struct registration old, replacement, *active;
 wait_queue_head_t *active_queue;
 struct completion enrolled, go, done;
 struct task_struct *task;
 unsigned abort, calls, old_calls, new_calls, target_state, after_state, after_flags;
 int callback_return;
 long timeout, remaining;
 u64 wait_begin_ns, wait_end_ns;
};
static struct sample s;
static int counted_woken(wait_queue_entry_t *entry, unsigned mode, int flags, void *key)
{
 struct registration *r = container_of(entry, struct registration, entry);
 s.calls++;
 if (r->replacement) s.new_calls++; else s.old_calls++;
 s.target_state = READ_ONCE(s.task->__state);
 s.callback_return = woken_wake_function(entry, mode, flags, key);
 return s.callback_return;
}
static void init_registration(struct registration *r, unsigned replacement)
{
 r->replacement = replacement;
 init_waitqueue_func_entry(&r->entry, counted_woken);
 INIT_LIST_HEAD(&r->entry.entry);
 r->entry.private = s.task;
}
static int sleeper(void *arg)
{
 struct registration *r;
 wait_queue_head_t *queue;
 add_wait_queue(&s.old_queue, &s.old.entry);
 complete(&s.enrolled);
 /* An unrelated native completion parks the task in a different sleep mode.
  * The tested TASK_INTERRUPTIBLE notification cannot wake this gate. */
 wait_for_completion(&s.go);
 r = smp_load_acquire(&s.active);
 queue = READ_ONCE(s.active_queue);
 if (!READ_ONCE(s.abort)) {
  s.wait_begin_ns = ktime_get_ns();
  s.remaining = wait_woken(&r->entry, TASK_INTERRUPTIBLE, s.timeout);
  s.wait_end_ns = ktime_get_ns();
  s.after_state = READ_ONCE(current->__state);
  s.after_flags = READ_ONCE(r->entry.flags);
 }
 remove_wait_queue(queue, &r->entry);
 complete(&s.done);
 return 0;
}
static int run_case(unsigned index, unsigned method, unsigned event, unsigned timeout_ms, unsigned repeat)
{
 unsigned long flags, flags2;
 unsigned parked_state = 0, parked_on_cpu = 1, before_flags = 0, transferred_flags = 0;
 unsigned old_members = 0, new_members = 0, same_callback = 0, same_task = 0;
 unsigned empty_old, empty_new, old_self_linked;
 u64 deadline, migrate_begin_ns = 0, migrate_end_ns = 0;
 int wake_result = 0, error = 0;
 memset(&s, 0, sizeof(s));
 s.callback_return = -1; s.target_state = ~0U;
 s.timeout = msecs_to_jiffies(timeout_ms);
 init_waitqueue_head(&s.old_queue); init_waitqueue_head(&s.new_queue);
 init_completion(&s.enrolled); init_completion(&s.go); init_completion(&s.done);
 s.task = kthread_create(sleeper, NULL, "px1-pending-wake");
 if (IS_ERR(s.task)) return PTR_ERR(s.task);
 get_task_struct(s.task);
 init_registration(&s.old, 0); init_registration(&s.replacement, 1);
 s.active_queue = &s.old_queue; smp_store_release(&s.active, &s.old);
 wake_up_process(s.task);
 if (!wait_for_completion_timeout(&s.enrolled, HZ)) { error = -ETIMEDOUT; goto cleanup; }
 deadline = ktime_get_ns()+1000000000ULL;
 while (READ_ONCE(s.task->__state) != TASK_UNINTERRUPTIBLE || READ_ONCE(s.task->on_cpu)) {
  if (ktime_get_ns() >= deadline) { error = -ETIMEDOUT; goto cleanup; }
  usleep_range(50,100);
 }
 parked_state = READ_ONCE(s.task->__state); parked_on_cpu = READ_ONCE(s.task->on_cpu);
 if (event) wake_result = __wake_up(&s.old_queue, TASK_INTERRUPTIBLE, 0, NULL);
 before_flags = READ_ONCE(s.old.entry.flags);
 migrate_begin_ns = ktime_get_ns();
 if (method) {
  /* No concurrent waker or waiter transition: sleeper is still on go.
   * Initialize the new container outside the timed locked transfer. */
  spin_lock_irqsave(&s.old_queue.lock, flags);
  spin_lock_irqsave(&s.new_queue.lock, flags2);
  if (method == 2) s.replacement.entry.flags = s.old.entry.flags;
  list_del_init(&s.old.entry.entry);
  list_add_tail(&s.replacement.entry.entry, &s.new_queue.head);
  WRITE_ONCE(s.active_queue, &s.new_queue);
  smp_store_release(&s.active, &s.replacement);
  spin_unlock_irqrestore(&s.new_queue.lock, flags2);
  spin_unlock_irqrestore(&s.old_queue.lock, flags);
 }
 migrate_end_ns = ktime_get_ns();
 transferred_flags = READ_ONCE(s.active->entry.flags);
 old_members = !list_empty(&s.old_queue.head); new_members = !list_empty(&s.new_queue.head);
 same_callback = s.active->entry.func == s.old.entry.func;
 same_task = s.active->entry.private == s.old.entry.private;
 complete(&s.go);
 if (!wait_for_completion_timeout(&s.done, HZ)) { error = -ETIMEDOUT; goto cleanup; }
cleanup:
 WRITE_ONCE(s.abort, 1); complete_all(&s.go);
 kthread_stop_put(s.task);
 empty_old = !waitqueue_active(&s.old_queue); empty_new = !waitqueue_active(&s.new_queue);
 old_self_linked = list_empty(&s.old.entry.entry);
 s.old.entry.func = s.replacement.entry.func = NULL;
 s.old.entry.private = s.replacement.entry.private = NULL;
 if (error) return error;
 pr_info("PX1_ROW index=%u method=%u event=%u timeout_ms=%u repeat=%u timeout_jiffies=%ld parked_state=%u parked_on_cpu=%u before_flags=%u transferred_flags=%u old_members=%u new_members=%u same_callback=%u same_task=%u wake_result=%d calls=%u old_calls=%u new_calls=%u callback_return=%d target_state=%u remaining=%ld pending_consumed=%u expired=%u after_flags=%u after_state=%u empty_old=%u empty_new=%u old_self_linked=%u migrate_begin_ns=%llu migrate_end_ns=%llu migrate_ns=%llu wait_begin_ns=%llu wait_end_ns=%llu wait_ns=%llu\n",
  index, method, event, timeout_ms, repeat, s.timeout, parked_state, parked_on_cpu, before_flags, transferred_flags,
  old_members, new_members, same_callback, same_task, wake_result, s.calls, s.old_calls, s.new_calls,
  s.callback_return, s.target_state, s.remaining, !!s.remaining, !s.remaining, s.after_flags, s.after_state,
  empty_old, empty_new, old_self_linked, migrate_begin_ns, migrate_end_ns, migrate_end_ns-migrate_begin_ns,
  s.wait_begin_ns, s.wait_end_ns, s.wait_end_ns-s.wait_begin_ns);
 if (parked_state != TASK_UNINTERRUPTIBLE || parked_on_cpu || before_flags != (event ? WQ_FLAG_WOKEN : 0) ||
     transferred_flags != (event && method != 1 ? WQ_FLAG_WOKEN : 0) ||
     old_members != !method || new_members != !!method || !same_callback || !same_task ||
     s.calls != event || s.old_calls != event || s.new_calls || wake_result ||
     s.callback_return != (event ? 0 : -1) || (event && s.target_state != TASK_UNINTERRUPTIBLE) ||
     s.remaining != (event && method != 1 ? s.timeout : 0) || s.after_flags || s.after_state != TASK_RUNNING ||
     !empty_old || !empty_new || old_self_linked != !!method) return -EINVAL;
 return 0;
}
static int __init probe_init(void)
{
 unsigned method, event, delay, repeat, index = 0;
 int error;
 for (method = 0; method < 3; method++) for (event = 0; event < 2; event++)
  for (delay = 0; delay < 2; delay++) for (repeat = 0; repeat < 4; repeat++, index++) {
   error = run_case(index, method, event, delay ? 60 : 20, repeat);
   if (error) { pr_err("PX1_FAIL index=%u error=%d\n", index, error); return error; }
  }
 pr_info("PX1_RESULT cases=%u status=pass\n", index);
 return 0;
}
static void __exit probe_exit(void) {}
module_init(probe_init); module_exit(probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Pending native wake bit during wait queue entry transfer");
