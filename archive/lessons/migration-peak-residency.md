# Simultaneous source and target maps exhausted the guest

A replacement’s peak memory includes the live source, privately prepared targets and temporary conversion state. Steady-state provider size can underestimate the required guest memory.

## What happened

The [2026-08-21 split-v2 target result](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/split-v2-target-grant-result.md) preserves preflight b: two concurrent 32 MiB target maps exhausted the 512 MiB guest. A 768 MiB diagnostic completed, followed by clean raw `results/split-v2-target-final-20260821b/` at parent `d1b835a1`. The earlier preflight a failed on the old map-tuple restriction, and the first clean run failed on a split serial marker; these are separate failures, not memory evidence.

## Root cause

The experiment deliberately retained source and target state together before publication, but the original guest size did not accommodate that peak (directly reported in the result).

## Options and trade-offs

More guest memory supports the declared workload without changing verifier semantics but consumes shared-host capacity. Early source destruction lowers memory while breaking rollback/continuity. Incremental compiled conversion may reduce scratch space at greater protocol effort, while all live objects still need correct lifetime. No latency or production memory efficiency was established by the resized diagnostic.

## Decision and rule location

[Design replacement/field ownership](../../docs/design.md), [AGENTS.md shared execution workflow](../../AGENTS.md) and the operator’s shared-disk constraint govern resource use. The historical guest-memory failure was repaired; complete compiled replacement remains open.

## Notice it early

Measure peak resident memory during staging/import, not only after publication. Keep allocation/OOM failures separate from verifier rejections and output-transport failures.
