# Separate processes and shared address spaces reach different paths

Six KVM guests exercise the existing ordinary-memory entry
`is_mergeable_anon_vma`; only that entry is replaced. Separate counted native
and compiled guests observe these fixed loops:

| Caller/configuration | Workers | Native calls (two loops) | Original calls | Revised calls |
|---|---:|---:|---:|---:|
| Default locked, either model | 1/4 | 0 | 0 | 0 |
| Unlocked forked processes | 1/4 | 0 | 0 | 0 |
| Unlocked threads, plus waiting main | 1 | 65,536 | 32,768 | 32,768 |
| Unlocked threads, plus waiting main | 4 | 131,072 | 65,536 | 65,536 |

[Cases](concurrency-cases.csv), [all decoded observations](concurrency-decisions.csv),
[entry totals](concurrency-totals.csv), [attachments](concurrency-attachments.csv),
[recursion misses](concurrency-misses.csv). Each counted guest has 294,912
entries and matching exits across all phases, zero decode errors and zero
reported recursion misses. Fixed one-thread calls occur on CPU 0; four-thread
calls occur on CPUs 0 and 3, although all four workers run pinned to CPUs 0–3.
Do not infer compiled predicate execution on every worker CPU.

Every observed return is true, with post-call `mm_users > 1` and
`map_count < 128`. Workers remain alive until all timed loops finish; even one
worker thread shares its mm with the waiting main thread. The revised
single-mm-user guard therefore does not apply to these observed threaded calls.
Fexit fields are snapshots after the call, not proofs of source-branch inputs,
ownership or lifetime. Boolean returns use the low byte.

Fork workers allocate after fork and make zero calls to this selected
out-of-line entry, even unlocked. Public API names and COW checks alone do not
establish path use; zero entries do not exclude inlining or other native paths.
This allocation/fork history differs from the earlier positive single-process
case. No new subsystem coverage percentage or source admission follows.

Raw: `results/ev-eval-20261016-30/`. [Setup](../overhead/concurrency-analysis.md),
[runner](../concurrency_run.py), [reader](../concurrency_report.py).
