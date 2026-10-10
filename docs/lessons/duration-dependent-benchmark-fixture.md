# Timed pre-work produced different directory sizes

Creating files for a fixed duration lets a faster setup path produce a larger tree. Conditions then enumerate different workloads, so equal measurement durations do not make their throughput comparable.

## What happened

The [July 28 readdir plan](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-rq2-fxmark-readdir-experiment-plan.md) and [implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-rq2-fxmark-readdir-implementation.md) found FxMark MRDL/MRDM creating files for the benchmark duration. A disclosed correction fixed the fixture to 8,192 unique files per worker, with private versus shared directories retained. The original archive and separate correction patches stayed in the results. The [preflight review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-rq2-fxmark-readdir-preflight-result-review.md), dated July 29, reports all 20 KVM preflight cells matching exact physical and logical cardinality at `results/experiments/fxmark-readdir-preflight/20260729T081348Z-fxmark-readdir-preflight-v3/`. No quantified bias from an uncorrected full matrix is reported.

## Root cause

Fixture size depended on setup throughput of the condition being tested. The source inspection directly identified this unequal-work contract.

## Options and trade-offs

Fixed cardinality spends predictable setup effort and makes operation count and tree size comparable. Time-bounded setup limits preparation time but needs a separately declared size-dependent question. Counting names independently catches unequal work without trusting a self-reported expected size. The patch preserves the selected enumeration operation but changes the upstream preparation, so label the benchmark corrected. It changes neither Linux semantics nor stock verifier budgets and does not prove general speed.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) owns honest patched-source identities and actual observations; [design Measurement](../design.md) owns comparable source work. These historical native/FUSE/namei tests supply no closure-complete Linux compiler result.

## Notice it early

Inspect preparation separately from measurement. Compare exact object counts and sizes across conditions before interpreting works per second.
