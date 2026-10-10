# Correct source types disappeared during LLVM transformations

Optimization, extraction and ABI packing can discard or misdescribe source debug types. BTF emitted from those descriptions can then fail load or describe the wrong callable contract.

## What happened

The [2026-10-05–06 V archive](../history/2026-10-10-v-verifier-rounds.md) records missing compile-unit roots, old parameter indices, recursive scopes and lost pointer tags. The [two-pipeline report](../history/m2-busybox-two-pipeline-20261005.md) records eighty objects losing BTF with `DICompileUnit not listed in llvm.dbg.cu`. The [I stopped-lane archive](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md) records anonymous parameter BTF and packed ABI repairs. A tag fixture incorrectly placed its attribute after `*`, where Clang ignored it.

The [2026-10-05 two-pipeline record](../history/m2-busybox-two-pipeline-20261005.md) also separates form inventory failure from codegen: the MC probe aborted on a word XADD because its typed effect lacked debug metadata. Supplying a compile unit made all 580 forms finish, but that host repair supplied no admissions. The interrupted 700-row census had eighty early objects without BTF and ran no guest batches; it was not a full result. On 2026-10-06 [09cdf253](https://github.com/eunomia-bpf/ebpfos/commit/09cdf253) repaired three reproduced nullable-parameter name copies by selecting the original DISubprogram rather than an inlined callee's parameters. These repairs concern metadata ownership and actual ABI, not a permission to create pointer capabilities from names. Raw: `results/m2-probe-debug-20261005/` and the commit's retained host controls.

On 2026-10-06 the [void-alias trial](../history/toolchain-before-end-state/v-native-read-trials/BTF-VOID-POINTER-FACTS.md), [430623ad](https://github.com/eunomia-bpf/ebpfos/commit/430623ad), found an empty debug pointee ID entering the fact map before the real BTF field/return description and blocking it. Ignoring empty descriptions recovered `pid_delete_dentry`'s actual `inode` type without inventing a containing `proc_inode`, pointer trust or writable authority. All 59 targeted objects stayed byte-identical; full paired KVM stayed 790 emitted/22 admitted. Conflicting real descriptions remained ambiguous. Raw: `results/v-void-pointer-facts-6531-20261006.tar.gz`. This is a metadata-ordering repair; missing capabilities and excluded container accesses remain open separately.

## Root cause

The reports identify debug ownership and ABI-origin loss, distinct from runtime pointer provenance. Inference: a plausible source type name was treated as sufficient without checking emitted binary BTF.

## Options and trade-offs

Recreating types from text is quick but duplicates source/compiler knowledge. LLVM metadata APIs and libbpf binary BTF comparisons cost implementation effort while preserving recursive layouts and actual ABI. Recovered metadata does not add pointer authority or prove object lifetime. Keeping all image metadata is expensive; reachable roots and correct scope remapping fit P2/P3/P9 without runtime cost.

## Decision and rule location

[Design Compilation/Verification](../design.md) uses C++ LLVM and BTF; [AGENTS.md](../../AGENTS.md) requires actual compiler identities and honest failures.

## Notice it early

Inspect binary BTF after full optimization/packing and check real TYPE_TAG nodes, parameter indices and global/static linkage. Distinguish missing descriptions from scalar capabilities.

## Related lessons

[loaded pointer is scalar](loaded-pointer-is-scalar.md), [bpf call abi](bpf-call-abi.md), [btf storage extent](btf-storage-extent.md).
