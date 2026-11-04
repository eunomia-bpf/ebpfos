# Scheduler CPU queries and checked argument reads

Question: what do eight more admitted scheduler bodies cost through a direct
call, and how much does calling a checked reader for a saved argument cost?

Setup: RT's complete 135-body linked object, real typed Linux globals,
842 writer declarations, normal verifier checks and unchanged limits.
Separate native/compiled KVM guests use identical inputs and one TSC clock.
Three copies of each compiler form alternate in a further guest. All eight
names remain admitted in WK's latest completed `172810Z` scheduler table.

| Function | Native ns | Compiled ns | Checked read inlined ns |
|---|---:|---:|---:|
| `cpus_equal_capacity` | 3.13 | 5.94 | 5.63 |
| `cpufreq_this_cpu_can_update` | 3.28 | 22.34 | 20.16 |
| `group_balance_cpu` | 2.81 | 15.47 | 13.75 |
| `single_task_running` | 3.13 | 5.31 | 5.63 |
| `__x64_sys_sched_get_priority_max` | 2.97 | 5.31 | 5.31 |
| `__x64_sys_sched_get_priority_min` | 3.28 | 5.63 | 5.94 |
| `pick_task_rt` | 4.38 | 24.53 | 22.66 |
| `set_next_task_stop` | 3.13 | 5.00 | 5.00 |

These summarize input medians from 32-call windows, with the median across
three loaded copies taken first. The inliner changes only three of these
bodies; other differences show placement/measurement variation. Single-call
windows, all input medians, p99 and copy spreads remain in the CSVs.

Result: **six KVM guests, 20 complete-object admissions, 336,144 matching
windows and 3,772,680 timed calls**. The generic compiler change copies the
actual one-word reader's guard and load into its caller, then runs ordinary
cleanup. It removes one BPF call, retaining the memory check. Trial-paired
savings beyond cleanup are **1.6–2.8 ns** over the tested cases. No spill slot,
loop, native source call or externally saved continuation is removed.

What it teaches: out-of-line argument reads have a measurable cost, even when
the argument record is already constructed outside timing. Larger remaining
costs include object-read helpers and outlined scalar operations. Inlining a
saved-word read does not repair its native C calling convention.

Historical retained-object timing coverage grows **89 →97/135**, leaving
38 untimed. This prototype activates zero real entries. RT separately
[publishes 110 together under BusyBox](../../../../../../experiments/rt-live/entry-callback-analysis.md),
with rollback; whole-call stack drain remains open.

[Short analysis](analysis.md), [U/V/P/RT handoff](handoff.md),
[median and tail summary](summary.csv), [paired savings](paired-summary.csv),
[explicit scope](coverage.csv). Raw:
`results/proto-sched-cpu-query-cost-20261015-01/`.
