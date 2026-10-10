# A recovered function prototype disagreed with its parameter nodes

Repairing a function's debug signature alone leaves inconsistent metadata when retained parameter variables still carry old types. Consumers that require agreement can skip a real recovered pointer contract.

## What happened

On 2026-10-05 [d4d3c202](https://github.com/eunomia-bpf/ebpfos/commit/d4d3c202) and the [whole parameter-node record](https://github.com/eunomia-bpf/ebpfos/blob/d4d3c202/experiments/v-verifier/BTF-DEFINITION-NODES.md) show `9dac32e1` completing a forward-only outer parameter from the matching native FUNC while leaving its `DILocalVariable` types unchanged. The new regression failed with `parameter 1 debug variable disagrees with recovered prototype`. LLVM API repair replaced the affected parameter nodes and their debug uses, retaining argument indices, names, scopes, locations, flags, alignment and annotations; unrelated locals stayed unchanged.

The frozen 1,028-root d93 comparison used 184 available source units, with 844 extraction stops retained. Both arms emitted 148 objects and admitted 17 in two complete four-vCPU KVM guests. All verdicts and terminal diagnostics stayed identical. Only `inode_init_owner` changed debug/BTF data; it still failed its missing `invalid_mnt_idmap` import. Raw: `results/v-btf-definition-nodes-20261005.tar.xz`, including failed setup builds from a missing finalizer-plugin path. No changed function ran composed.

## Root cause

The source signature was replaced without updating all parameter descriptions consumed later. Inference: a locally correct metadata replacement was treated as a consistent complete callable description.

## Options and trade-offs

Ignoring the consumer's disagreement is cheap but can invent or lose a contract. Rebuilding all metadata risks losing source scopes and annotations. Updating only matching parameter nodes and uses through LLVM APIs preserves source descriptions with modest compiler effort. The actual physical ABI and native graph still need independent agreement; metadata cannot create stock pointer authority. This fits [Design Compilation and Verification](../design.md), with no demonstrated runtime-performance or admission gain.

## Decision and rule location

The compiler made recovered signatures and parameter nodes consistent and checked emitted BTF plus repeat stability. [Design types/layouts](../design.md) owns real callable contracts; [AGENTS.md](../../AGENTS.md) owns honest evidence. The reproduced inconsistency was fixed; missing imports and general source closure remain **open**.

## Notice it early

After signature recovery, inspect every retained argument variable and debug use against its actual parameter index/type. Include both forward-only and already complete qualified pointers, and inspect final emitted BTF rather than only the subprogram signature.
