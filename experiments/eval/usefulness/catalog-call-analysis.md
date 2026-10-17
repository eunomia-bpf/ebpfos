# Fresh current-image costs separate the policy gain from predicate cost

The existing agent change to ordinary mm/vma.c is unchanged: defer a populated
shared anonymous-VMA merge for one mm user, map_count<128 and more than 16
remaining mapping slots. It has no existing extension hook and uses no
scheduler policy. Both complete-C-source bodies freshly admit and switch at
the original Linux entry. [Proposal/port](catalog-memory-analysis.md).

Two ordinary native/policy pairs reverse guest and body order:

| Configuration | Workers | Revised/original aggregate update cost, both pairs |
|---|---:|---:|
| default-locked | 1 | 1.0126x / 0.9846x |
| default-locked | 4 | 1.0272x / 0.5740x |
| explicit-unlock | 1 | 0.3955x / 0.4155x |
| explicit-unlock | 4 | 0.0513x / 0.0552x |

[All cases](catalog-call-ratios.csv), [case times](catalog-call-cases.csv),
[workers/resources](catalog-call-workers.csv). Unlocked measured cost falls
58.5–60.5% with one worker and 94.5–94.9% per
aggregate update with four. The four-worker metric is inverse aggregate
throughput, not individual-operation latency. COW is inside these batch
timers. Only two ordinary pairs and one fixed sample/body/case/boot support
a workload-specific result. Unchanged-copy controls in the earlier
[persistent-current-image test](catalog-memory-analysis.md) stay separate.

Locked cases have zero observed target calls. The apparent four-worker ratio
0.5740x in repeat-01 is retained despite that zero-hit control; it cannot be
credited as a measured policy benefit. No cause for the timing variation is
isolated. Equal or favorable command times alone do not show changed code
executed. The original/native previous/next medians are 40/30 and 30/30 ns,
while revised false-return spans are 50 ns. A faster predicate does not explain
the application gain; avoided later merge work is consistent with the source
change, without a measured lock/cache attribution.
[Per-call method/limits](../overhead/catalog-call-analysis.md).

Original/native unlocked workers retain 31 VMAs; revised workers retain 33.
All return to 29 after free, with no selected user-page mappings. Prior fork-
worker zero hits, shared-mm exclusion, larger-pool regressions and ENOMEM after
code rollback remain. These commands use fresh allocations, not state migration
or general state recovery. Only one entry is replaced in partial native Linux.
Raw: `results/ev-eval-20261016-36/`. [Runner](../catalog_call_run.py), [reader](../catalog_call_report.py).
