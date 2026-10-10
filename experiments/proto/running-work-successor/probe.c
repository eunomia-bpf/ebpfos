// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic. Do not change callback, item or queue while it executes. */
#include <linux/module.h>
#include <linux/workqueue.h>
#include <linux/completion.h>
#include <linux/ktime.h>
#include <linux/delay.h>
#include <linux/sched.h>

struct sample {
 struct delayed_work delayed;
 struct work_struct witness;
 struct workqueue_struct *queue;
 struct completion entered, release, successor_done, witness_done;
 atomic_t entries, active, peak, errors;
 unsigned int tag, before[2], after[2], pid[2];
 unsigned int witness_pid, witness_entries, witness_active;
 u64 entry_ns[2], finish_ns[2];
};
static struct sample s;

static void old_body(struct work_struct *work)
{
 unsigned int ordinal = atomic_inc_return(&s.entries), slot;
 int active = atomic_inc_return(&s.active), peak;
 do {
  peak = atomic_read(&s.peak);
  if (active <= peak) break;
 } while (atomic_cmpxchg(&s.peak, peak, active) != peak);
 if (ordinal > 2) {
  atomic_inc(&s.errors);
  atomic_dec(&s.active);
  return;
 }
 slot = ordinal - 1;
 s.entry_ns[slot] = ktime_get_ns();
 s.pid[slot] = current->pid;
 s.before[slot] = READ_ONCE(s.tag);
 if (ordinal == 1) {
  complete(&s.entered);
  wait_for_completion(&s.release);
 }
 s.after[slot] = READ_ONCE(s.tag);
 s.finish_ns[slot] = ktime_get_ns();
 atomic_dec(&s.active);
 if (ordinal == 2) complete(&s.successor_done);
}

static void witness(struct work_struct *work)
{
 s.witness_pid = current->pid;
 s.witness_entries = atomic_read(&s.entries);
 s.witness_active = atomic_read(&s.active);
 complete(&s.witness_done);
}

static int run_case(unsigned int index, unsigned int policy)
{
 unsigned long first_delay = (policy / 3) ? msecs_to_jiffies(50) : 0;
 unsigned int second = policy % 3; /* absent, zero, 50 ms */
 unsigned long second_delay = second == 2 ? msecs_to_jiffies(50) : 0;
 unsigned long deadline;
 unsigned int initial_pending, initial_busy, after_pending, after_timer;
 unsigned int held_pending, held_timer, held_busy, held_entries, held_active;
 unsigned int final_entries, final_pending, final_timer, final_active;
 int first_rc, second_rc = -1, cleanup_rc, error = 0;
 u64 start, first_ns, second_ns = 0, timer_wait_ns, release_ns;
 u64 release_start, hold_ns, successor_gap_ns;
 memset(&s, 0, sizeof(s));
 init_completion(&s.entered);
 init_completion(&s.release);
 init_completion(&s.successor_done);
 init_completion(&s.witness_done);
 atomic_set(&s.entries, 0);
 atomic_set(&s.active, 0);
 atomic_set(&s.peak, 0);
 atomic_set(&s.errors, 0);
 s.tag = 0x9abc0000 + index;
 INIT_DELAYED_WORK(&s.delayed, old_body);
 INIT_WORK(&s.witness, witness);
 /* Several workers may execute different items; this is not an ordered queue. */
 s.queue = alloc_workqueue("px1-running-successor", WQ_UNBOUND, 4);
 if (!s.queue) return -ENOMEM;
 if (!queue_delayed_work(s.queue, &s.delayed, 0) ||
     !wait_for_completion_timeout(&s.entered, msecs_to_jiffies(1000))) {
  error = -ETIMEDOUT;
  goto cleanup;
 }
 initial_pending = delayed_work_pending(&s.delayed);
 initial_busy = work_busy(&s.delayed.work);
 start = ktime_get_ns();
 first_rc = mod_delayed_work(s.queue, &s.delayed, first_delay);
 first_ns = ktime_get_ns() - start;
 if (second) {
  start = ktime_get_ns();
  second_rc = mod_delayed_work(s.queue, &s.delayed, second_delay);
  second_ns = ktime_get_ns() - start;
 }
 after_pending = delayed_work_pending(&s.delayed);
 after_timer = timer_pending(&s.delayed.timer);
 /* Observe the timer stage ending while the first work body is still held. */
 start = ktime_get_ns();
 deadline = jiffies + msecs_to_jiffies(1000);
 while (timer_pending(&s.delayed.timer)) {
  if (time_after_eq(jiffies, deadline)) {
   error = -ETIMEDOUT;
   goto cleanup;
  }
  msleep(1);
 }
 timer_wait_ns = ktime_get_ns() - start;
 if (!queue_work(s.queue, &s.witness) ||
     !wait_for_completion_timeout(&s.witness_done, msecs_to_jiffies(1000))) {
  error = -ETIMEDOUT;
  goto cleanup;
 }
 held_pending = delayed_work_pending(&s.delayed);
 held_timer = timer_pending(&s.delayed.timer);
 held_busy = work_busy(&s.delayed.work);
 held_entries = atomic_read(&s.entries);
 held_active = atomic_read(&s.active);
 release_start = ktime_get_ns();
 complete_all(&s.release);
 if (!wait_for_completion_timeout(&s.successor_done, msecs_to_jiffies(1000))) {
  error = -ETIMEDOUT;
  goto cleanup;
 }
 /* Join full worker returns, rather than treating body completion as the join. */
 flush_workqueue(s.queue);
 release_ns = ktime_get_ns() - release_start;
cleanup:
 complete_all(&s.release);
 cleanup_rc = cancel_delayed_work_sync(&s.delayed);
 final_entries = atomic_read(&s.entries);
 final_pending = delayed_work_pending(&s.delayed);
 final_timer = timer_pending(&s.delayed.timer);
 final_active = atomic_read(&s.active);
 destroy_workqueue(s.queue);
 if (error) return error;
 hold_ns = release_start - s.entry_ns[0];
 successor_gap_ns = s.entry_ns[1] - s.finish_ns[0];
 if (initial_pending || initial_busy != WORK_BUSY_RUNNING || first_rc ||
     (second && second_rc != 1) || !after_pending || !held_pending || held_timer ||
     held_busy != (WORK_BUSY_RUNNING | WORK_BUSY_PENDING) || held_entries != 1 ||
     held_active != 1 || s.witness_entries != 1 || s.witness_active != 1 ||
     s.witness_pid == s.pid[0] || final_entries != 2 || final_pending ||
     final_timer || final_active || atomic_read(&s.peak) != 1 ||
     atomic_read(&s.errors) || s.entry_ns[1] < s.finish_ns[0] ||
     s.before[0] != s.tag || s.after[0] != s.tag ||
     s.before[1] != s.tag || s.after[1] != s.tag) return -EINVAL;
 pr_info("PX1_ROW index=%u policy=%u tag=%u first_delay=%lu second=%u second_delay=%lu initial_pending=%u initial_busy=%u first_rc=%d first_ns=%llu second_rc=%d second_ns=%llu after_pending=%u after_timer=%u timer_wait_ns=%llu witness_pid=%u witness_entries=%u witness_active=%u held_pending=%u held_timer=%u held_busy=%u held_entries=%u held_active=%u hold_ns=%llu release_ns=%llu first_pid=%u successor_pid=%u successor_gap_ns=%llu first_before=%u first_after=%u second_before=%u second_after=%u peak=%d final_entries=%u final_pending=%u final_timer=%u final_active=%u cleanup_rc=%d\n",
  index, policy, s.tag, first_delay, second, second_delay, initial_pending,
  initial_busy, first_rc, first_ns, second_rc, second_ns, after_pending,
  after_timer, timer_wait_ns, s.witness_pid, s.witness_entries, s.witness_active,
  held_pending, held_timer, held_busy, held_entries, held_active, hold_ns,
  release_ns, s.pid[0], s.pid[1], successor_gap_ns, s.before[0], s.after[0],
  s.before[1], s.after[1], atomic_read(&s.peak), final_entries, final_pending,
  final_timer, final_active, cleanup_rc);
 return 0;
}

static int __init probe_init(void)
{
 unsigned int policy, repeat, index = 0;
 int error;
 for (policy = 0; policy < 6; policy++) {
  for (repeat = 0; repeat < 6; repeat++, index++) {
   error = run_case(index, policy);
   if (error) {
    pr_err("PX1_FAIL index=%u policy=%u error=%d\n", index, policy, error);
    return error;
   }
  }
 }
 pr_info("PX1_RESULT cases=%u status=pass\n", index);
 return 0;
}
static void __exit probe_exit(void) {}
module_init(probe_init);
module_exit(probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Native sleeping work and modified successor diagnostic");
