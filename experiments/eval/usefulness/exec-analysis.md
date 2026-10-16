# The existing memory proposal helps independent single-user address spaces

The agent's existing [full-C-source proposal](source-analysis.md) changes ordinary
`mm/vma.c`, with no extension hook or scheduler policy. It defers a populated
shared anonymous-VMA merge only with one mm user, map count below 128 and more
than 16 mapping slots of headroom. Both full-source bodies are freshly verified
and switched at `is_mergeable_anon_vma`; Linux's own callers execute them.
This experiment adds independent exec-started processes on one/four CPUs,
not a new source optimization or per-process code binding.

| Configuration | Workers | Revised/original, two ordinary triples | Unchanged second/first controls |
|---|---:|---:|---:|
| Default locked | 1 | 0.9850 / 1.0230 | 0.9956 / 1.0077 |
| Default locked | 4 | 1.0707 / 1.4664 | 0.6736 / 0.9044 |
| Explicit unlock | 1 | 0.3945 / 0.3841 | 0.8573 / 1.0183 |
| Explicit unlock | 4 | 0.0629 / 0.0717 | 0.9353 / 1.3698 |

[Every comparison](exec-ratios.csv), [all case costs](exec-cases.csv),
[worker costs/resources](exec-workers.csv). Explicitly unlocked batches cost
60.5–61.6% less for one worker and 92.8–93.7% less per aggregate update for
four. The latter measures inverse group throughput, not individual latency.
Four-worker original/revised costs are 4,467.630→280.943 and
5,246.561→376.189 ns per aggregate update; each worker includes 16 COW snapshots
inside its 16,384-update batch. Entire commands, including both configurations,
exec/setup/warm-up/probes/free, cost 76.2–76.5% less for revised than original.
[Whole-command times](../overhead/exec-workloads.csv).

Direct counters show both bodies on CPUs 0/1/2/3, single-mm-user/low-map-count
snapshots and revised false versus original true returns. Default locked cases
retain 4 KiB locked per process and have zero calls: no default-configuration
benefit is demonstrated. Unlocked revised workers have 33 process VMAs after
warm-up and timing, versus 31 for original/native; all return to 29 after free,
with no selected user-page mappings. These are measured resource costs, not
physical reclamation or a general state inverse.
[Execution scope](../coverage/exec-analysis.md).

Only two ordinary boot triples, one fixed sample/body/case/boot and variable
unchanged-copy timings support this descriptive workload result. Allocation
history, periodic COW and excluded warm-ups differ from the [prior fork-worker
zero-hit/thread guard-inactive test](concurrency-analysis.md). Do not erase
that negative result, claim broad application/SMP safety, or infer the cause
of the unusually large four-worker timing difference beyond the measured
policy/workload comparison. Earlier larger-pool regressions, fragmentation
and ENOMEM after code rollback remain. Fixed comparisons use fresh worker
allocations; the earlier balanced experiment supplies same-allocation evidence.

Raw: `results/ev-eval-20261016-31/`.
[Timing/setup](../overhead/exec-analysis.md), [C client](sodium_exec.c),
[runner](../exec_run.py), [reader](../exec_report.py).
