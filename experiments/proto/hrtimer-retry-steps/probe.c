// SPDX-License-Identifier: GPL-2.0-only
// Native reader-protocol diagnostic, not a product continuation compiler.
#include <linux/module.h>
#include <linux/hrtimer.h>
#include <linux/hrtimer_defs.h>
#include <linux/seqlock.h>
#include <linux/slab.h>
#include <linux/smp.h>

enum phase { SELECT, WAIT_EVEN, ACTIVITY, VALIDATE, FINISHED };
enum event { BASE, SEQUENCE, QUEUED, RUNNING, RETRY, SAME_BASE, ANSWER };
struct observation { unsigned int event, value; };
struct reader {
 struct hrtimer timer;
 struct hrtimer_clock_base bases[2];
 raw_spinlock_t lock;
 struct hrtimer_clock_base *saved;
 unsigned int seq, pc, kind, hold, polls, changed;
 unsigned int events, phases, context_bad, cpu, preempt;
 int answer;
 struct observation trace[1024];
};
static void note(struct reader *r, unsigned int event, unsigned int value)
{
 if (r->events < ARRAY_SIZE(r->trace))
  r->trace[r->events] = (struct observation){event, value};
 ++r->events;
}
static void init_reader(struct reader *r, unsigned int kind, unsigned int hold)
{
 memset(r, 0, sizeof(*r));
 raw_spin_lock_init(&r->lock);
 seqcount_raw_spinlock_init(&r->bases[0].seq, &r->lock);
 seqcount_raw_spinlock_init(&r->bases[1].seq, &r->lock);
 // Private, never-enqueued objects: only the reader's inspected fields matter.
 r->timer.base = &r->bases[0]; r->kind = kind; r->hold = hold;
 r->cpu = smp_processor_id(); r->preempt = preempt_count();
 r->answer = -1; r->pc = SELECT;
 if (kind == 1 || kind == 4) r->timer.is_queued = true;
 if (kind == 2 || kind == 5) r->bases[0].running = &r->timer;
 if (kind >= 3 && kind <= 6)
  WRITE_ONCE(r->bases[0].seq.seqcount.sequence, 1);
 if (kind == 6 || kind == 8) r->bases[1].running = &r->timer;
}
static void select_base(struct reader *r)
{
 r->saved = READ_ONCE(r->timer.base);
 note(r, BASE, r->saved == &r->bases[1]);
}
static unsigned int poll_sequence(struct reader *r)
{
 unsigned int seq;
 ++r->polls;
 // Deterministic input schedule, not a concurrently running Linux writer.
 if (r->kind == 6 && !r->changed) {
  WRITE_ONCE(r->timer.base, &r->bases[1]); r->changed = 1;
 }
 if (r->kind >= 3 && r->kind <= 6 && r->polls == r->hold + 1)
  WRITE_ONCE(r->bases[0].seq.seqcount.sequence, 2);
 seq = seqprop_sequence(&r->saved->seq);
 note(r, SEQUENCE, seq);
 return seq;
}
static bool activity(struct reader *r)
{
 bool queued, running;
 if (r->kind == 9 && !r->changed) {
  WRITE_ONCE(r->bases[0].seq.seqcount.sequence, 2);
  r->timer.is_queued = true; r->changed = 1;
 }
 queued = r->timer.is_queued; note(r, QUEUED, queued);
 if (queued) return true;
 running = r->saved->running == &r->timer; note(r, RUNNING, running);
 return running;
}
static bool needs_retry(struct reader *r)
{
 bool retry, same;
 if (r->kind == 7 && !r->changed) {
  r->bases[0].running = &r->timer;
  WRITE_ONCE(r->bases[0].seq.seqcount.sequence, 2); r->changed = 1;
 }
 if (r->kind == 8 && !r->changed) {
  WRITE_ONCE(r->timer.base, &r->bases[1]); r->changed = 1;
 }
 retry = read_seqcount_retry(&r->saved->seq, r->seq);
 note(r, RETRY, retry);
 if (retry) return true;
 same = r->saved == READ_ONCE(r->timer.base); note(r, SAME_BASE, same);
 return !same;
}
static int finish(struct reader *r, int answer)
{
 r->answer = answer; r->pc = FINISHED; note(r, ANSWER, answer);
 return answer;
}
// The source reader's do/while and raw_read_seqcount_begin spin, with hooks
// at the actual read sites to apply the same deterministic input schedule.
static noinline int source_reader(struct reader *r)
{
 do {
  select_base(r);
  while ((r->seq = poll_sequence(r)) & 1) cpu_relax();
  if (activity(r)) return finish(r, 1);
 } while (needs_retry(r));
 return finish(r, 0);
}
// A phase boundary retains the selected base and its sampled sequence.
// The source's ordered read_seqcount_retry barrier remains in needs_retry.
static noinline int bounded_reader(struct reader *r, unsigned int quantum)
{
 unsigned int n;
 for (n = 0; n < quantum; ++n) {
  ++r->phases;
  r->context_bad += smp_processor_id() != r->cpu || preempt_count() != r->preempt;
  switch (r->pc) {
  case SELECT: select_base(r); r->pc = WAIT_EVEN; break;
  case WAIT_EVEN:
   r->seq = poll_sequence(r);
   if (r->seq & 1) cpu_relax(); else r->pc = ACTIVITY;
   break;
  case ACTIVITY:
   if (activity(r)) return finish(r, 1);
   r->pc = VALIDATE; break;
  case VALIDATE:
   if (!needs_retry(r)) return finish(r, 0);
   r->pc = SELECT; break;
  default: return r->answer;
  }
 }
 return -1; // Pending is not the source Boolean false.
}
static int __init start(void)
{
 static const unsigned int quanta[] = {1, 4, 16};
 static const unsigned int holds[] = {1, 17, 65, 257};
 struct reader *oracle, *step;
 unsigned int kind, q, h, cases = 0, failures = 0, capped_false = 0;
 if (IS_ENABLED(CONFIG_PREEMPT_RT) || IS_ENABLED(CONFIG_KCSAN)) return -EOPNOTSUPP;
 oracle = kzalloc(sizeof(*oracle), GFP_KERNEL);
 step = kzalloc(sizeof(*step), GFP_KERNEL);
 if (!oracle || !step) { kfree(oracle); kfree(step); return -ENOMEM; }
 for (kind = 0; kind < 10; ++kind)
  for (q = 0; q < ARRAY_SIZE(quanta); ++q)
   for (h = 0; h < ARRAY_SIZE(holds); ++h) {
    unsigned int calls = 0, pending = 0, first_pc = 0, first_base = 0, bad;
    int expected, actual = -1, first = -2, kernel_answer;
    bool trace_equal;
    preempt_disable();
    init_reader(oracle, kind, holds[h]); init_reader(step, kind, holds[h]);
    expected = source_reader(oracle);
    do {
     actual = bounded_reader(step, quanta[q]); ++calls;
     if (calls == 1) { first = actual; first_pc = step->pc;
      first_base = step->saved == &step->bases[1]; }
     pending += actual == -1;
    } while (actual == -1 && calls < 2048);
    // Actual exported Linux function is the stable final-state control.
    kernel_answer = hrtimer_active(&step->timer);
    trace_equal = step->events <= ARRAY_SIZE(step->trace) &&
     step->events == oracle->events && !memcmp(step->trace, oracle->trace,
                                                step->events * sizeof(step->trace[0]));
    bad = actual != expected || actual != kernel_answer || !trace_equal || step->context_bad;
    capped_false += first == -1 && expected == 1;
    preempt_enable();
    ++cases; failures += bad;
    pr_info("PX_TIMER_CASE kind=%u quantum=%u hold=%u cpu=%u pc=%u calls=%u pending=%u first=%d first_phase=%u first_base=%u answer=%d source=%d kernel=%d polls=%u events=%u phases=%u trace_equal=%u context_bad=%u cap_false_negative=%u bad=%u\n",
     kind, quanta[q], holds[h], step->cpu, step->preempt, calls, pending, first,
     first_pc, first_base, actual, expected, kernel_answer, step->polls, step->events,
     step->phases, trace_equal, step->context_bad, first == -1 && expected == 1, bad);
   }
 pr_info("PX_TIMER_RESULT cases=%u failures=%u cap_false_negatives=%u state_bytes=%zu phase_offset=%zu base_offset=%zu seq_offset=%zu\n",
  cases, failures, capped_false, sizeof(unsigned int) * 2 + sizeof(void *) * 2,
  offsetof(struct reader, pc), offsetof(struct reader, saved), offsetof(struct reader, seq));
 kfree(oracle); kfree(step);
 return failures ? -EINVAL : 0;
}
static void __exit stop(void) {}
module_init(start); module_exit(stop);
MODULE_LICENSE("GPL"); MODULE_DESCRIPTION("Native hrtimer active retry phase prototype");
