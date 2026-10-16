# The existing ordinary-memory proposal benefits a continuous live workload

The existing agent [full-C-source proposal](source-analysis.md) changes ordinary
`mm/vma.c` without an extension hook. It defers a populated shared anonymous-VMA
merge only with one mm user, low map count and sufficient remaining headroom.
Verified bodies switch at the original entry; no scheduler policy is used.
Four processes keep their own allocations live through all selections,
refusals and native restoration.

Resident windows start after one trial request and end before the next. They
include validation, CSV writing and periodic COW. Trials 4/6 are excluded from
both native and compiled rate comparisons because they contain faulty
admissions in compiled guests. Whole 64-update blocks inside each window bound
completions from below; intersecting blocks bound them from above. Summed
bounds and durations give these finite-window rate-ratio intervals:

| Ordinary triple | Revised/original completion rate | Unchanged second/first |
|---|---:|---:|
| Repeat-00 | 13.02–14.19x | 0.937–1.152x |
| Repeat-01, reversed source slots | 13.37–15.42x | 0.980–1.199x |

[All windows and boundary bounds](stream-resident-windows.csv),
[summed rates](stream-resident-summary.csv), [exact ratio bounds](stream-benefit.csv).
These intervals account only for timestamp/block resolution. They are not
statistical confidence intervals or bounds on future speedup; two ordinary
boot triples and correlated windows support a workload-specific result.
The ratio of the lower-bound rates alone is not a lower bound on speedup.
All comparison windows and the admission exclusions remain visible.

Direct counters observe both compiled policies on CPUs 0/1/2/3, original true
and revised false returns with one-mm-user/low-map snapshots. The locked
control records zero target calls and supplies no demonstrated default-mode
benefit. The earlier [per-call result](../overhead/exec-call-analysis.md)
shows that the revised predicate itself costs more; this run adds no new
per-call timing or causal lock/cache attribution.

The agent proposal and its limits remain unchanged: larger-pool regressions,
extra live VMAs, fork-worker zero hits, shared-mm guard exclusion and ENOMEM
after code rollback remain. Same-allocation data continuity here does not undo
those effects or establish general kernel-state recovery. This is one selected
memory entry in partial native Linux, not a full subsystem, broad application
benefit or per-process code selection. [Execution scope](../coverage/stream-analysis.md).
Raw: `results/ev-eval-20261016-33/`. [Method](../overhead/stream-analysis.md),
[C worker](protected_stream.c), [C++ controller](../stream_control.cpp),
[runner](../stream_run.py), [reader](../stream_report.py).
