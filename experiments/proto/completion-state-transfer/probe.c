// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: stored completion state before the next waiter. */
#include <linux/module.h>
#include <linux/completion.h>
#include <linux/ktime.h>
#include <linux/limits.h>

static struct completion original, replacement;
struct observation {
 unsigned before, after, ready_before, ready_after, queue_empty;
 unsigned long remaining;
 u64 begin_ns, end_ns;
};
static unsigned initial_count(unsigned mode)
{
 return mode == 3 ? UINT_MAX : mode == 2 ? 3 : mode;
}
static int run_case(unsigned index, unsigned method, unsigned mode, unsigned consume,
                    unsigned timeout_ms, unsigned repeat)
{
 struct completion *active;
 struct observation obs[4];
 unsigned initial, before, selected, pre_result = 0, ready_old, ready_new;
 unsigned old_final, new_final, final_active, empty_old, empty_new, successes = 0;
 unsigned expected, expected_original, i, errors = 0;
 unsigned long flags, flags2, timeout = msecs_to_jiffies(timeout_ms);
 u64 transfer_begin, transfer_end;
 init_completion(&original); init_completion(&replacement);
 if (mode == 3) complete_all(&original);
 else for (i = 0; i < initial_count(mode); i++) complete(&original);
 initial = READ_ONCE(original.done);
 if (consume) pre_result = try_wait_for_completion(&original);
 before = READ_ONCE(original.done);
 ready_old = completion_done(&original);
 transfer_begin = ktime_get_ns();
 active = &original;
 if (method) {
  /* Both queue heads are empty and no publisher or waiter runs concurrently.
   * Keep each new lock and list initialized; transfer only semantic state. */
  raw_spin_lock_irqsave(&original.wait.lock, flags);
  raw_spin_lock_irqsave(&replacement.wait.lock, flags2);
  if (method == 1) replacement.done = original.done;
  if (method == 2) replacement.done = !!original.done;
  active = &replacement;
  raw_spin_unlock_irqrestore(&replacement.wait.lock, flags2);
  raw_spin_unlock_irqrestore(&original.wait.lock, flags);
 }
 transfer_end = ktime_get_ns();
 selected = READ_ONCE(active->done);
 ready_new = completion_done(active);
 expected_original = initial_count(mode);
 if (consume && expected_original && expected_original != UINT_MAX) expected_original--;
 expected = method == 2 ? !!expected_original : method == 3 ? 0 : expected_original;
 errors += initial != initial_count(mode) || pre_result != (consume && initial_count(mode));
 errors += before != expected_original || selected != expected;
 errors += ready_old != !!before || ready_new != !!selected;
 for (i = 0; i < 4; i++) {
  struct observation *o = &obs[i];
  o->before = READ_ONCE(active->done);
  o->ready_before = completion_done(active);
  o->begin_ns = ktime_get_ns();
  o->remaining = wait_for_completion_timeout(active, timeout);
  o->end_ns = ktime_get_ns();
  o->after = READ_ONCE(active->done);
  o->ready_after = completion_done(active);
  o->queue_empty = !swait_active(&active->wait);
  successes += !!o->remaining;
  errors += o->before != expected || o->ready_before != !!expected;
  errors += o->remaining != (expected ? timeout : 0);
  if (expected && expected != UINT_MAX) expected--;
  errors += o->after != expected || o->ready_after != !!expected || !o->queue_empty;
 }
 old_final = READ_ONCE(original.done); new_final = READ_ONCE(replacement.done);
 final_active = READ_ONCE(active->done);
 empty_old = !swait_active(&original.wait); empty_new = !swait_active(&replacement.wait);
 errors += !empty_old || !empty_new || final_active != expected;
 errors += method ? old_final != before : new_final != 0;
 /* No waiters/users survive this case. Reinitialize both before reuse. */
 reinit_completion(&original); reinit_completion(&replacement);
 for (i = 0; i < 4; i++) {
  struct observation *o = &obs[i];
  pr_info("PX1_ROW index=%u method=%u mode=%u consume=%u timeout_ms=%u repeat=%u attempt=%u timeout_jiffies=%lu initial_done=%u pre_result=%u before_done=%u selected_done=%u ready_old=%u ready_selected=%u wait_before=%u wait_after=%u ready_before=%u ready_after=%u remaining=%lu success=%u queue_empty=%u successes=%u old_final=%u new_final=%u final_active=%u empty_old=%u empty_new=%u reset_old=%u reset_new=%u errors=%u transfer_begin_ns=%llu transfer_end_ns=%llu transfer_ns=%llu wait_begin_ns=%llu wait_end_ns=%llu wait_ns=%llu\n",
   index, method, mode, consume, timeout_ms, repeat, i, timeout, initial, pre_result,
   before, selected, ready_old, ready_new, o->before, o->after, o->ready_before, o->ready_after,
   o->remaining, !!o->remaining, o->queue_empty, successes, old_final, new_final,
   final_active, empty_old, empty_new, READ_ONCE(original.done), READ_ONCE(replacement.done), errors,
   transfer_begin, transfer_end, transfer_end-transfer_begin, o->begin_ns, o->end_ns, o->end_ns-o->begin_ns);
 }
 return errors ? -EINVAL : 0;
}
static int __init probe_init(void)
{
 unsigned method, mode, consume, delay, repeat, index = 0;
 int error;
 for (method = 0; method < 4; method++) for (mode = 0; mode < 4; mode++)
  for (consume = 0; consume < 2; consume++) for (delay = 0; delay < 2; delay++)
   for (repeat = 0; repeat < 2; repeat++, index++) {
    error = run_case(index, method, mode, consume, delay ? 12 : 3, repeat);
    if (error) { pr_err("PX1_FAIL index=%u error=%d\n", index, error); return error; }
   }
 pr_info("PX1_RESULT cases=%u waits=%u status=pass\n", index, index*4);
 return 0;
}
static void __exit probe_exit(void) {}
module_init(probe_init); module_exit(probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Stored completion count and complete-all state during replacement");
