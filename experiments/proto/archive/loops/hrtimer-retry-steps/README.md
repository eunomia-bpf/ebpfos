# Retaining the phases of hrtimer_active

Question: what state must a bounded step retain when splitting the two
writer-dependent loops in `hrtimer_active`, and can pending mean inactive?

Setup: native Linux module in a four-vCPU KVM guest. Ten staged reader
scenarios use private, never-enqueued timer/base objects. A source-style
reader and a reader split into selection, even-sequence wait, activity test
and validation phases see the same staged changes. Steps permit 1, 4 or 16
phases; odd-sequence delays permit 1, 17, 65 or 257 polls. Linux's exported
`hrtimer_active` supplies a separate final stable-state control.

Result: all 120 final cases match answers and the recorded read-event arrays;
CPU and preempt count stay unchanged across 1,932 pending returns. The
longest case needs 264 one-phase calls. In 59 cases the first quantum is
pending and the final answer is true: mapping pending to false would report
an active timer as inactive. This policy comparison follows from the measured
outputs; no truncated Linux implementation is installed.

What it teaches: retain the original timer, selected base, sampled sequence
and phase, including the distinction between pending, false and true. An
odd-sequence wait keeps its selected base even when `timer->base` changes;
later sequence/base validation may restart selection. A true activity result
exits before validation. The logical live tuple is 24 bytes on this guest,
not a measured compiled transport size or a verifier pointer contract.

[Analysis](analysis.md), [cases](cases.csv), [shapes](shapes.csv),
[summary](summary.csv), [guest](guest.csv).
Raw: `results/proto-hrtimer-retry-steps-20261011/`, compressed and retained.
An initial 120-case run passed but inlined the step; the final run forces
separate functions and reproduces those counters. Both remain in the CSVs.
No BPF load, product change, whole-image batch, timing study or concurrent
timer-writer/lifetime proof.

```sh
python3 experiments/proto/archive/loops/hrtimer-retry-steps/run.py --out results/proto-hrtimer-retry-steps-new
python3 experiments/proto/archive/loops/hrtimer-retry-steps/extract.py --raw results/proto-hrtimer-retry-steps-new
```

The runner requires the existing native image and archived build headers
named in `run.py`. The extractor writes this directory's CSV files.
