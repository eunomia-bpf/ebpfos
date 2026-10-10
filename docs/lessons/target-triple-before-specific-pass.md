# The diagnostic’s native triple disabled a BPF-specific pass

A target-specific compiler pass can correctly do nothing when a diagnostic invokes it before selecting the target. Matching a pass list alone does not establish matching compilation behavior.

## What happened

On 2026-10-10 [8a3bd107](https://github.com/eunomia-bpf/ebpfos/commit/8a3bd107) retained a scalar diagnostic whose source unit stayed native until export lowering. The earlier BPF-only table pass skipped it; HUF_selectDecoder still failed at its table offset with 4,096 native and zero eBPF cases. Selecting `-mtriple=bpf` for that pass repaired the BPF path while preserving the native oracle. The body independently admitted and matched 4,096 separate KVM pairs. Raw failure/pass output/execution: `results/v-type-next-20261010.tar.gz`; [driver](../../experiments/v-verifier/run-scalar-differential.py).

## Root cause

The pass’s target guard saw the native module triple at the wrong pipeline stage. The pass list and source function were the same, but target and order differed.

## Options and trade-offs

Selecting the BPF target before its pass is small orchestration work and keeps the separate native baseline intact. Removing the target guard would let BPF-specific transformations alter the native oracle. Maintaining separate unreviewed recipes risks the same divergence. P2/P4 require actual pass context and faithful comparison; stock semantics remain unchanged and no whole-image gain follows from the diagnostic repair.

## Decision and rule location

The scalar driver sets the target at this boundary. [Design Compilation/P4](../design.md) owns target-specific lowering and the separate native oracle.

## Notice it early

Record module triple, data layout and pass order at each stage. Confirm the expected IR change before blaming a stock rejection on an ineffective pass.

## Related lessons

[two pipelines](two-pipelines.md), [measurement identity drift](measurement-identity-drift.md), [constant storage address chains](constant-storage-address-chains.md).
