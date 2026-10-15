# Scheduler selector costs and delayed iterator setup

Question: how much do seven more admitted scheduler selectors cost through a
resolved direct call, and can a walk that finishes on its first visit avoid
constructing its numeric iterators?

Setup: use RT's unchanged full 135-body object, real typed Linux globals and
all 842 writer declarations. Separate native/compiled KVM guests call the
original bodies on identical private native objects. Three loaded copies,
eight cases each, one TSC clock; no checks or limits change. All seven names
remain admitted in WK's latest completed `161029Z` table.

| Body | Native ns | Compiled ns |
|---|---:|---:|
| `__pick_first_entity` | 2.50 | 10.31 |
| `__pick_root_entity` | 2.81 | 10.31 |
| `__pick_last_entity`, 1–255 tree nodes | 2.81–11.25 | 24.69–100.31 |
| `pick_task_idle` | 2.50 | 10.31 |
| `pick_task_stop` | 2.81–3.13 | 10.63–14.06 |
| `get_rr_interval_fair` | 3.13 | 5.31–6.88 |
| `get_rr_interval_rt` | 2.81–3.13 | 5.94–6.25 |

Values summarize 32-call window medians; all single-call windows, tails and
copy spreads are retained. Read-only bodies reuse the same initialized object
inside a window. Saved argument records are prepared outside timing.

Result: **six KVM guests, 20 full-object admissions, 153,408 matching windows
and 1,721,760 timed calls**. Complete object bytes and every individual return
match native. Historical retained-object coverage grows **82 →89/135**;
46 remain untimed. No real Linux entry is installed by this prototype.

Two controlled compiler changes are measured in one alternating-form guest:

* Ordinary late InstCombine/SimplifyCFG removes a redundant loop guard,
  saving roughly 0.6–5.0 ns over these cases while preserving failures.
* Running the first source visit before iterator construction saves another
  **10.3 ns** on a one-node tree. Longer walks retain every original iteration
  check; the largest tested tree loses about **2.2 ns** beyond cleanup.
  The new form adds an eight-byte spill, so it is not a universal winner.

What it teaches: bookkeeping for loop proofs and out-of-line checked reads
are substantial costs in these selectors. The helpers themselves are verified
BPF code; their calls must not be counted as source calls into native Linux.
The prototype does not remove their checks. A further correctness limit is
explicit: retained tree-selector IR has a terminal failure before its nullable
return on an empty tree. Empty trees were **not executed** in this experiment;
V needs to repair that source-guard placement before general activation.

[Short analysis](analysis.md), [U/V/P/RT handoff](handoff.md),
[paired incremental savings](paired-incremental.csv), [scope](coverage.csv).
Raw: `results/proto-sched-selector-body-cost-20261015-01/`.
