# Scheduler priority scan costs

Question: what does saving a scheduler loop's state and calling a verified
source step cost, compared with the original native loop?

Setup: RT's complete135-original object, real Linux globals and unchanged
842-row write table; three new bodies admitted in WK's completed172810Z table.
Separate native/compiled KVM guests, same inputs, direct calls and TSC.
Thirty-two independent native objects keep mutating calls' inputs identical.
Four compiler forms alternate across three copies in one further guest.

Median ns/call from32-call windows; input medians summarize three copies:

| Body/input | Native | Baseline | First callback direct | Step inlined |
|---|---:|---:|---:|---:|
| `balance_stop`, across inputs | 4.69 | 7.66 | unchanged code | unchanged code |
| `sched_get_rd`, atomic increment | 6.25 | 7.19 | unchanged code | unchanged code |
| `cpupri_find`, zero buckets | 5.31 | 25.31 | 14.38 | 24.06 |
| `cpupri_find`, nine buckets | 16.56 | 128.44 | 122.19 | 109.69 |
| `cpupri_find`,49 buckets | 71.25 | 565.33 | 586.89 | 473.76 |
| `cpupri_find`,100 buckets | 133.13 | 1124.71 | 1181.59 | 938.15 |

Result: **11 KVM guests,28 successful full-object admissions and two normal
verifier refusals**. All **243,648 timing windows /2,734,560 timed calls** match
native returns and complete object bytes. The two compiler changes pass RT's
actual non-sleepable entry-context admission; checks/limits stay unchanged.

* Run the first callback directly, retaining N−1 remaining iterations. This
  saves about12 ns on immediate exits; long scans regress in this sample.
* Inline the source-step function into its callback, preserving checked read
  helpers. Long cases save **179–186 ns** against the cleanup control, despite
  one new eight-byte spill. The72-byte saved record remains.

A further volatile-reader inlining attempt **refuses**: its computed counter
address is scalar at the direct load. It executes zero source calls. U/V must
preserve the real pointer's proof before considering that change.

What it teaches: repeated function boundaries and saved state make this loop
an exception to near-native small bodies. Removing one boundary helps, but the
long scan remains about7× native. Root-only loop counts miss outlined loops;
code size and spill counts alone do not predict execution cost.

Historical retained-object coverage grows **97→100/135**;35 remain untimed.
This adds zero real entries. RT separately has110 active together under BusyBox
with rollback; all-task stack drain remains open.

[Analysis](analysis.md), [U/V/P/RT handoff](handoff.md),
[paired medians](paired-summary.csv), [tails](latency.csv),
[saved state](saved-state.csv), [refusals](refusals.csv).
Raw: `results/proto-sched-priority-loop-cost-20261015-01/`.
