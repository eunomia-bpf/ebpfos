# Repeated compiler diagnostics made a key-data extract larger than the raw

A selected compiler failure line can be relevant once and still produce an unusably large extract when repeated many times. Keeping every identical occurrence as a CSV row consumes disk and review effort without adding distinct verdicts; repetition also must not be counted as independent compilation or execution.

## What happened

On 2026-10-10 [304162e2](https://github.com/eunomia-bpf/ebpfos/commit/304162e2) recorded 1,738,489 selected log rows and about 727 MB of CSV for retained `results/i-array-unified-20261005.tar.gz`. Individual compressed code-generation logs repeated BPF stack-limit diagnostics tens of thousands of times. The unpublished duplicate-heavy CSVs were discarded; retained raw was selected for rereading before publication. The reader now emits one identical selected line per member, its occurrence count and first/last source-line coordinates. These are reader changes and historical diagnostics, not new KVM runs. The frozen [original record](https://github.com/eunomia-bpf/ebpfos/blob/304162e2/archive/lessons/verifier-register-traces-versus-key-data.md) retains the observed volume and response.

## Root cause

The 2026-10-10 [heavy-warmup timing report](../../experiments/proto/archive/loops/bpf-private-continuation-heavy-warmup/README.md) records the same compact-data problem with repeated constant columns. Its first aggregate export was 1,001,995 bytes and failed the size assertion. Removing repeated recurrence/target/walk settings from aggregate tables produced 990,514 bytes across 28 CSVs; those settings remain in `timing-execution.csv`, and every window/control remains. Raw `results/proto-bpf-private-continuation-heavy-warmup-20261010/` retains failed and repaired reporters. No fixture/controller or guest run changed. Store invariant settings once with their cohort relationship; dropping measured samples to meet a size limit would change the evidence. This is report effort and storage, not a Linux/compiler/verifier optimization.

Filtering out register traces fixed a different selection problem but did not aggregate repeated relevant text. The [reader diff](https://github.com/eunomia-bpf/ebpfos/commit/304162e2) adds per-member exact-text counting; differing function names and diagnostic text remain separate. Inference: per-file CSV page limits alone cannot control a run's useful-data volume because identical selected content can fill arbitrarily many pages.

## Options and trade-offs

Keeping every occurrence gives all coordinates at high disk/review cost; splitting it into sub-megabyte pages preserves that excess. Dropping duplicates loses frequency evidence. Counting exact duplicates with first/last coordinates preserves distinct text and recurrence at modest parser effort, while compressed raw retains intervening details. Global deduplication across files would erase member attribution and was not taken. Linux semantics, stock acceptance and runtime performance are unaffected; accurate compact counts fit [Design Measurement](../../docs/design.md). Historical compiler suggestions to raise stack budgets do not authorize a changed verifier or budget.

## Decision and rule location

[results-records.py](../../scripts/results-records.py) owns aggregation; [AGENTS.md Execution evidence](../../AGENTS.md) owns small key data and publication before raw deletion. Occurrence counts describe text repetitions, never independent executions. The historical stack failure remains a failure.

## Notice it early

Inspect total extract volume, sampled repeated values and per-member occurrence distributions. Verify that distinct function/error text remains distinct and retain raw until the compact analysis/extract is pushed. A compliant page size is insufficient evidence that the output contains only key data.

## Related lessons

[Register traces versus results](verifier-register-traces-versus-key-data.md), [bounded previews](bounded-log-previews.md), [numbered failure reasons](numbered-failure-text-filter.md), [disk pressure](../../docs/lessons/disk-pressure.md).
