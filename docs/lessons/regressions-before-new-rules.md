# New rules accumulated while old admissions regressed

A compiler that gains functions while losing previously admitted ones needs explicit regression ownership. Net improvement alone can hide a damaged common-kernel path.

## What happened

WK run `wk-20261009T121314Z` lost 18 formerly admitted bodies, recorded by [61fca246](https://github.com/eunomia-bpf/ebpfos/commit/61fca246) and the starting lessons. [U history](../history/2026-10-10-u-imports-rounds.md) identifies unconditional late LCSSA introducing pointer PHIs even when no loop was unrolled; `rcu_segcblist_advance` then failed its write proof. [3155a6aa](https://github.com/eunomia-bpf/ebpfos/commit/3155a6aa) confirms recovery of all fourteen U regression bodies in completed stock batches; [9fc9ee5b](https://github.com/eunomia-bpf/ebpfos/commit/9fc9ee5b) records V recovery. Attribution overlaps concurrent changes.

On 2026-10-10 [0da8e37c](https://github.com/eunomia-bpf/ebpfos/commit/0da8e37c) publishes the completed `wk-20261010T001808Z` batch: 13,851 compiled original bodies, 2,813 own-body admitted and 2,605 closure-complete, each out of 20,965. On the same IR/BTF/stock guest cohort, compilation changed by -42 (17 gained/59 lost), admission by -16 (37 gained/53 lost) and closure-complete by +3 (23 gained/20 lost). The closure increase does not erase the admission losses. No per-rule attribution is available. Raw named rows and summary remain under `results/wk-20261010T001808Z/`; [the committed status](https://github.com/eunomia-bpf/ebpfos/blob/0da8e37c/experiments/wk-whole-kernel/STATUS.md) keeps source execution and all-eBPF boot untested.

## Root cause

The recorded loop defect came from cleanup applied beyond the transformation’s actual scope. Inference: pass-local success and net counts were insufficient to detect changed pointer facts across the pipeline.

## Options and trade-offs

Adding more rules may raise totals quickly but compounds uncertainty about losses. Restoring affected bodies first costs time up front and stabilizes the baseline. Restricting cleanup to actual transformed loops preserves original scalar facts; increasing verifier limits would hide the problem and is forbidden. Compare the same source and stock image, then test source behavior; no regression recovery alone is a performance claim.

## Decision and rule location

[Implementation lane rules](../implementation.md) says owners fix regressions before new rules. [Design P4](../design.md) requires semantic fidelity; the [WK archive](../history/2026-10-10-wk-whole-kernel-rounds.md) records gained/lost functions.

## Notice it early

Inspect the lost-function set, not just the net total. Replay old and new passes on frozen input and find the first changed IR fact or verifier diagnostic.

## Related lessons

[loop scalar range](loop-scalar-range.md), [shared state extraction](shared-state-extraction.md), [duplicate image batches](duplicate-image-batches.md).
