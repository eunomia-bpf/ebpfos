// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: a saved completion pointer after exact state copying. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/sched/task.h>
#include <linux/completion.h>
#include <linux/ktime.h>
#include <linux/delay.h>
#include <linux/limits.h>

struct sample {
 struct completion old, replacement, producer_ready, go, producer_done, enrolled, consumer_done;
 struct completion *active;
 struct task_struct *producer, *consumer;
 unsigned method, all, abort, captured_old, target_old, target_active, before_signal, target_waiters;
 unsigned first_try, after_wait, post_try1, post_try2, consumer_state;
 unsigned long timeout, remaining;
 u64 wait_begin, wait_end, signal_begin, signal_end;
};
static struct sample s;
static unsigned waiters(struct completion *c)
{
 unsigned count = 0;
 unsigned long flags;
 struct list_head *node;
 raw_spin_lock_irqsave(&c->wait.lock, flags);
 list_for_each(node, &c->wait.task_list) count++;
 raw_spin_unlock_irqrestore(&c->wait.lock, flags);
 return count;
}
static int producer(void *arg)
{
 struct completion *saved = smp_load_acquire(&s.active), *target;
 s.captured_old = saved == &s.old;
 complete(&s.producer_ready);
 wait_for_completion(&s.go);
 if (!READ_ONCE(s.abort)) {
  target = s.method == 2 ? smp_load_acquire(&s.active) : saved;
  s.target_old = target == &s.old;
  s.target_active = target == smp_load_acquire(&s.active);
  s.before_signal = READ_ONCE(target->done);
  s.target_waiters = waiters(target);
  s.signal_begin = ktime_get_ns();
  if (s.all) complete_all(target); else complete(target);
  s.signal_end = ktime_get_ns();
 }
 complete(&s.producer_done);
 return 0;
}
static int consumer(void *arg)
{
 struct completion *active = smp_load_acquire(&s.active);
 s.first_try = try_wait_for_completion(active);
 complete(&s.enrolled);
 s.wait_begin = ktime_get_ns();
 s.remaining = wait_for_completion_timeout(active, s.timeout);
 s.wait_end = ktime_get_ns();
 s.after_wait = READ_ONCE(active->done);
 s.consumer_state = READ_ONCE(current->__state);
 s.post_try1 = try_wait_for_completion(active);
 s.post_try2 = try_wait_for_completion(active);
 complete(&s.consumer_done);
 return 0;
}
static int run_case(unsigned index, unsigned method, unsigned initial, unsigned all,
                    unsigned timeout_ms, unsigned repeat)
{
 unsigned long flags, flags2;
 unsigned copied, old_final, new_final, empty_old, empty_new, queued = 0, state = 0, on_cpu = 1;
 unsigned errors = 0, stage = 1, delivered = method != 1;
 u64 transfer_begin, transfer_end, release_ns, deadline;
 int error = 0;
 memset(&s, 0, sizeof(s));
 s.method = method; s.all = all; s.timeout = msecs_to_jiffies(timeout_ms);
 init_completion(&s.old); init_completion(&s.replacement);
 init_completion(&s.producer_ready); init_completion(&s.go); init_completion(&s.producer_done);
 init_completion(&s.enrolled); init_completion(&s.consumer_done);
 if (initial) complete(&s.old);
 smp_store_release(&s.active, &s.old);
 s.producer = kthread_create(producer, NULL, "px1-old-producer");
 if (IS_ERR(s.producer)) return PTR_ERR(s.producer);
 get_task_struct(s.producer); wake_up_process(s.producer);
 stage = 2;
 if (!wait_for_completion_timeout(&s.producer_ready, HZ)) { error = -ETIMEDOUT; goto cleanup; }
 transfer_begin = ktime_get_ns();
 if (method) {
  /* Producer is on go; both studied completion queues have no waiters.
   * Preserve the new object's initialized lock/list and copy only done. */
  raw_spin_lock_irqsave(&s.old.wait.lock, flags);
  raw_spin_lock_irqsave(&s.replacement.wait.lock, flags2);
  s.replacement.done = s.old.done;
  smp_store_release(&s.active, &s.replacement);
  raw_spin_unlock_irqrestore(&s.replacement.wait.lock, flags2);
  raw_spin_unlock_irqrestore(&s.old.wait.lock, flags);
 }
 transfer_end = ktime_get_ns(); copied = READ_ONCE(s.active->done);
 stage = 3;
 s.consumer = kthread_create(consumer, NULL, "px1-new-consumer");
 if (IS_ERR(s.consumer)) { error = PTR_ERR(s.consumer); s.consumer = NULL; goto cleanup; }
 get_task_struct(s.consumer); wake_up_process(s.consumer);
 stage = 4;
 if (!wait_for_completion_timeout(&s.enrolled, HZ)) { error = -ETIMEDOUT; goto cleanup; }
 stage = 5; deadline = ktime_get_ns()+1000000000ULL;
 for (;;) {
  queued = waiters(s.active);
  state = READ_ONCE(s.consumer->__state); on_cpu = READ_ONCE(s.consumer->on_cpu);
  if (queued == 1 && state == TASK_UNINTERRUPTIBLE && !on_cpu) break;
  if (ktime_get_ns() >= deadline || completion_done(&s.consumer_done)) { error = -ETIMEDOUT; goto cleanup; }
  usleep_range(50,100);
 }
 release_ns = ktime_get_ns(); complete(&s.go);
 stage = 6;
 if (!wait_for_completion_timeout(&s.producer_done, HZ)) { error = -ETIMEDOUT; goto cleanup; }
 stage = 7;
 if (!wait_for_completion_timeout(&s.consumer_done, HZ)) { error = -ETIMEDOUT; goto cleanup; }
cleanup:
 WRITE_ONCE(s.abort, 1); complete_all(&s.go);
 kthread_stop_put(s.producer);
 if (s.consumer) kthread_stop_put(s.consumer);
 if (error) { pr_err("PX1_SETUP_FAIL index=%u stage=%u error=%d\n", index, stage, error); return error; }
 old_final = READ_ONCE(s.old.done); new_final = READ_ONCE(s.replacement.done);
 empty_old = !waiters(&s.old); empty_new = !waiters(&s.replacement);
 errors += !s.captured_old || copied != initial || s.first_try != initial;
 errors += s.target_old != (method != 2) || s.target_active != delivered;
 errors += s.before_signal != (method == 1 ? initial : 0) || s.target_waiters != delivered;
 errors += queued != 1 || state != TASK_UNINTERRUPTIBLE || on_cpu;
 errors += !!s.remaining != delivered || s.remaining > s.timeout || s.consumer_state != TASK_RUNNING;
 errors += s.after_wait != (delivered && all ? UINT_MAX : 0);
 errors += s.post_try1 != (delivered && all) || s.post_try2 != (delivered && all);
 errors += old_final != (method == 1 ? (all ? UINT_MAX : initial+1) : method == 2 ? initial : all ? UINT_MAX : 0);
 errors += new_final != (method && delivered && all ? UINT_MAX : 0);
 errors += !empty_old || !empty_new;
 pr_info("PX1_ROW index=%u method=%u initial=%u all=%u timeout_ms=%u repeat=%u timeout_jiffies=%lu copied=%u captured_old=%u first_try=%u target_old=%u target_active=%u before_signal=%u target_waiters=%u queued=%u parked_state=%u parked_on_cpu=%u remaining=%lu delivered=%u expired=%u after_wait=%u post_try1=%u post_try2=%u consumer_state=%u old_final=%u new_final=%u empty_old=%u empty_new=%u errors=%u transfer_begin_ns=%llu transfer_end_ns=%llu transfer_ns=%llu release_ns=%llu signal_begin_ns=%llu signal_end_ns=%llu signal_ns=%llu wait_begin_ns=%llu wait_end_ns=%llu wait_ns=%llu\n",
  index, method, initial, all, timeout_ms, repeat, s.timeout, copied, s.captured_old, s.first_try,
  s.target_old, s.target_active, s.before_signal, s.target_waiters, queued, state, on_cpu, s.remaining,
  !!s.remaining, !s.remaining, s.after_wait, s.post_try1, s.post_try2, s.consumer_state,
  old_final, new_final, empty_old, empty_new, errors, transfer_begin, transfer_end,
  transfer_end-transfer_begin, release_ns, s.signal_begin, s.signal_end, s.signal_end-s.signal_begin,
  s.wait_begin, s.wait_end, s.wait_end-s.wait_begin);
 return errors ? -EINVAL : 0;
}
static int __init probe_init(void)
{
 unsigned method, initial, all, delay, repeat, index = 0;
 int error;
 for (method = 0; method < 3; method++) for (initial = 0; initial < 2; initial++)
  for (all = 0; all < 2; all++) for (delay = 0; delay < 2; delay++)
   for (repeat = 0; repeat < 2; repeat++, index++) {
    error = run_case(index, method, initial, all, delay ? 100 : 40, repeat);
    if (error) { pr_err("PX1_FAIL index=%u error=%d\n", index, error); return error; }
   }
 pr_info("PX1_RESULT cases=%u status=pass\n", index);
 return 0;
}
static void __exit probe_exit(void) {}
module_init(probe_init); module_exit(probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Saved completion producer after exact state copy and publication");
