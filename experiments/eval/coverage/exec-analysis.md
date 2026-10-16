# Independent exec-started callers execute on all four CPUs

Eight real KVM guests exercise the existing ordinary-memory entry
`is_mergeable_anon_vma`. Separate counted native/policy guests establish
selected-entry execution in the fixed measured batches:

| Configuration | Workers | Native calls, two batches | Original calls | Revised calls |
|---|---:|---:|---:|---:|
| Default locked | 1/4 | 0 | 0 | 0 |
| Explicit unlock | 1 | 65,600 | 32,800 | 32,800 |
| Explicit unlock | 4 | 262,400 | 131,200 | 131,200 |

[Cases](exec-cases.csv), [per-CPU entries](exec-hits.csv),
[all return/field observations](exec-decisions.csv). Both original and revised
four-worker bodies execute on CPUs 0/1/2/3, including the concurrent switching
phase. Each measured worker contributes 32,800 fixed calls: 32,768 for update
protection pairs plus 32 parent calls for 16 periodic COW snapshots. Snapshot
children have a different task name and are excluded. Excluded warm-ups,
allocation, access probes and free are also outside the counter name window.

All observed native/original returns are true; all revised returns are false.
Post-call snapshots have exactly one mm user and map count below 128. They
support the intended guard regime; they do not prove source-branch inputs,
ownership or lifetime. The native guest records 492,000 entries/exits, compiled
1,804,000; totals include fixed, concurrent and refusal phases. Decode errors
and reported recursion misses are zero. [Totals](exec-totals.csv),
[attachments](exec-attachments.csv), [misses](exec-misses.csv).

This adds all-four-CPU execution of the single-user policy in independent
address spaces. It does not establish shared-address-space or whole-subsystem
coverage. The [prior fork-worker zero hits and shared-mm guard exclusion](concurrency-analysis.md)
remain valid for that different workload/history. Only one entry is replaced;
other code stays native under the current open boundary. Global bindings are
shared by all workers; this is not per-process code selection.

Raw: `results/ev-eval-20261016-31/`.
[Setup](../overhead/exec-analysis.md), [runner](../exec_run.py), [reader](../exec_report.py).
