// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: wake delivery versus the ownership of result fields. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/sched/task.h>
#include <linux/completion.h>
#include <linux/ktime.h>
#include <linux/delay.h>
#include <linux/limits.h>

struct request { struct completion done; u64 value; unsigned sequence; int status; };
struct sample {
 struct request old, replacement, *active;
 struct completion ready, go, producer_done, enrolled, consumer_done;
 struct task_struct *producer, *consumer;
 unsigned method, all, abort, captured_old, write_old, signal_old, same_owner, target_waiters;
 unsigned observed_sequence, observed_old_sequence, post_try1, post_try2, consumer_state;
 int outcome, observed_status, observed_old_status;
 u64 expected_value, observed_value, observed_old_value;
 unsigned long timeout, remaining;
 u64 write_begin, write_end, signal_begin, signal_end, wait_begin, wait_end, read_end;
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
 struct request *saved = smp_load_acquire(&s.active), *writer, *signaled;
 s.captured_old = saved == &s.old;
 complete(&s.ready);
 wait_for_completion(&s.go);
 if (!READ_ONCE(s.abort)) {
  writer = s.method == 2 ? smp_load_acquire(&s.active) : saved;
  signaled = s.method == 1 ? smp_load_acquire(&s.active) : writer;
  s.write_old = writer == &s.old; s.signal_old = signaled == &s.old;
  s.same_owner = writer == signaled;
  s.target_waiters = waiters(&signaled->done);
  s.write_begin = ktime_get_ns();
  WRITE_ONCE(writer->value, s.expected_value);
  WRITE_ONCE(writer->sequence, 24);
  WRITE_ONCE(writer->status, s.outcome);
  s.write_end = ktime_get_ns();
  s.signal_begin = ktime_get_ns();
  if (s.all) complete_all(&signaled->done); else complete(&signaled->done);
  s.signal_end = ktime_get_ns();
 }
 complete(&s.producer_done);
 return 0;
}
static int consumer(void *arg)
{
 struct request *active = smp_load_acquire(&s.active);
 complete(&s.enrolled);
 s.wait_begin = ktime_get_ns();
 s.remaining = wait_for_completion_timeout(&active->done, s.timeout);
 s.wait_end = ktime_get_ns();
 s.observed_value = READ_ONCE(active->value);
 s.observed_sequence = READ_ONCE(active->sequence);
 s.observed_status = READ_ONCE(active->status);
 s.observed_old_value = READ_ONCE(s.old.value);
 s.observed_old_sequence = READ_ONCE(s.old.sequence);
 s.observed_old_status = READ_ONCE(s.old.status);
 s.read_end = ktime_get_ns();
 s.consumer_state = READ_ONCE(current->__state);
 s.post_try1 = try_wait_for_completion(&active->done);
 s.post_try2 = try_wait_for_completion(&active->done);
 complete(&s.consumer_done);
 return 0;
}
static int run_case(unsigned index, unsigned method, unsigned seed, unsigned failed, unsigned all, unsigned repeat)
{
 unsigned long flags, flags2;
 u64 initial_value = seed ? 4294967301ULL : 11ULL;
 u64 transfer_begin, transfer_end, release_ns, deadline;
 unsigned old_done, new_done, empty_old, empty_new, queued = 0, state = 0, on_cpu = 1;
 unsigned errors = 0, stage = 1, stale;
 int error = 0;
 memset(&s, 0, sizeof(s));
 s.method = method; s.all = all; s.outcome = failed ? -EIO : 0;
 s.expected_value = initial_value+7; s.timeout = msecs_to_jiffies(100);
 init_completion(&s.old.done); init_completion(&s.replacement.done);
 s.old.value = initial_value; s.old.sequence = 23; s.old.status = -EINPROGRESS;
 init_completion(&s.ready); init_completion(&s.go); init_completion(&s.producer_done);
 init_completion(&s.enrolled); init_completion(&s.consumer_done);
 smp_store_release(&s.active, &s.old);
 s.producer = kthread_create(producer, NULL, "px1-result-producer");
 if (IS_ERR(s.producer)) return PTR_ERR(s.producer);
 get_task_struct(s.producer); wake_up_process(s.producer);
 stage = 2;
 if (!wait_for_completion_timeout(&s.ready, HZ)) { error = -ETIMEDOUT; goto cleanup; }
 transfer_begin = ktime_get_ns();
 if (method) {
  /* Producer is gated; preserve initialized replacement locks and queue. */
  raw_spin_lock_irqsave(&s.old.done.wait.lock, flags);
  raw_spin_lock_irqsave(&s.replacement.done.wait.lock, flags2);
  s.replacement.done.done = s.old.done.done;
  s.replacement.value = s.old.value;
  s.replacement.sequence = s.old.sequence;
  s.replacement.status = s.old.status;
  smp_store_release(&s.active, &s.replacement);
  raw_spin_unlock_irqrestore(&s.replacement.done.wait.lock, flags2);
  raw_spin_unlock_irqrestore(&s.old.done.wait.lock, flags);
 }
 transfer_end = ktime_get_ns();
 stage = 3;
 s.consumer = kthread_create(consumer, NULL, "px1-result-consumer");
 if (IS_ERR(s.consumer)) { error = PTR_ERR(s.consumer); s.consumer = NULL; goto cleanup; }
 get_task_struct(s.consumer); wake_up_process(s.consumer);
 stage = 4;
 if (!wait_for_completion_timeout(&s.enrolled, HZ)) { error = -ETIMEDOUT; goto cleanup; }
 stage = 5; deadline = ktime_get_ns()+1000000000ULL;
 for (;;) {
  queued = waiters(&s.active->done);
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
 old_done = READ_ONCE(s.old.done.done); new_done = READ_ONCE(s.replacement.done.done);
 empty_old = !waiters(&s.old.done); empty_new = !waiters(&s.replacement.done);
 stale = s.observed_value != s.expected_value || s.observed_sequence != 24 || s.observed_status != s.outcome;
 errors += !s.captured_old || s.write_old != (method != 2) || s.signal_old != (method == 0) || s.same_owner != (method != 1);
 errors += s.target_waiters != 1 || queued != 1 || state != TASK_UNINTERRUPTIBLE || on_cpu;
 errors += !s.remaining || s.remaining > s.timeout || s.consumer_state != TASK_RUNNING;
 errors += stale != (method == 1);
 errors += s.observed_value != (method == 1 ? initial_value : s.expected_value);
 errors += s.observed_sequence != (method == 1 ? 23 : 24) || s.observed_status != (method == 1 ? -EINPROGRESS : s.outcome);
 errors += s.observed_old_value != (method == 2 ? initial_value : s.expected_value);
 errors += s.observed_old_sequence != (method == 2 ? 23 : 24) || s.observed_old_status != (method == 2 ? -EINPROGRESS : s.outcome);
 errors += s.post_try1 != all || s.post_try2 != all;
 errors += old_done != (method == 0 && all ? UINT_MAX : 0) || new_done != (method && all ? UINT_MAX : 0);
 errors += !empty_old || !empty_new;
 pr_info("PX1_ROW index=%u method=%u seed=%u failed=%u all=%u repeat=%u timeout_jiffies=%lu initial_value=%llu expected_value=%llu expected_sequence=24 expected_status=%d captured_old=%u write_old=%u signal_old=%u same_owner=%u target_waiters=%u queued=%u parked_state=%u parked_on_cpu=%u remaining=%lu delivered=%u stale=%u observed_value=%llu observed_sequence=%u observed_status=%d observed_old_value=%llu observed_old_sequence=%u observed_old_status=%d post_try1=%u post_try2=%u consumer_state=%u old_done=%u new_done=%u empty_old=%u empty_new=%u errors=%u transfer_begin_ns=%llu transfer_end_ns=%llu transfer_ns=%llu release_ns=%llu write_begin_ns=%llu write_end_ns=%llu write_ns=%llu signal_begin_ns=%llu signal_end_ns=%llu signal_ns=%llu wait_begin_ns=%llu wait_end_ns=%llu wait_ns=%llu read_end_ns=%llu\n",
  index, method, seed, failed, all, repeat, s.timeout, initial_value, s.expected_value, s.outcome,
  s.captured_old, s.write_old, s.signal_old, s.same_owner, s.target_waiters, queued, state, on_cpu,
  s.remaining, !!s.remaining, stale, s.observed_value, s.observed_sequence, s.observed_status,
  s.observed_old_value, s.observed_old_sequence, s.observed_old_status, s.post_try1, s.post_try2,
  s.consumer_state, old_done, new_done, empty_old, empty_new, errors,
  transfer_begin, transfer_end, transfer_end-transfer_begin, release_ns, s.write_begin, s.write_end,
  s.write_end-s.write_begin, s.signal_begin, s.signal_end, s.signal_end-s.signal_begin,
  s.wait_begin, s.wait_end, s.wait_end-s.wait_begin, s.read_end);
 return errors ? -EINVAL : 0;
}
static int __init probe_init(void)
{
 unsigned method, seed, failed, all, repeat, index = 0;
 int error;
 for (method = 0; method < 3; method++) for (seed = 0; seed < 2; seed++)
  for (failed = 0; failed < 2; failed++) for (all = 0; all < 2; all++)
   for (repeat = 0; repeat < 2; repeat++, index++) {
    error = run_case(index, method, seed, failed, all, repeat);
    if (error) { pr_err("PX1_FAIL index=%u error=%d\n", index, error); return error; }
   }
 pr_info("PX1_RESULT cases=%u status=pass\n", index);
 return 0;
}
static void __exit probe_exit(void) {}
module_init(probe_init); module_exit(probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Result fields and completion signaling after request object replacement");
