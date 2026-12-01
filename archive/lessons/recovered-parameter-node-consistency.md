# A recovered function prototype disagreed with its parameter nodes

Repairing a function's debug signature alone leaves inconsistent metadata when retained parameter variables still carry old types. Consumers that require agreement can skip a real recovered pointer contract.

## What happened

On 2026-10-05 [d4d3c202](https://github.com/eunomia-bpf/ebpfos/commit/d4d3c202) and the [whole parameter-node record](https://github.com/eunomia-bpf/ebpfos/blob/d4d3c202/experiments/v-verifier/BTF-DEFINITION-NODES.md) show `9dac32e1` completing a forward-only outer parameter from the matching native FUNC while leaving its `DILocalVariable` types unchanged. The new regression failed with `parameter 1 debug variable disagrees with recovered prototype`. LLVM API repair replaced the affected parameter nodes and their debug uses, retaining argument indices, names, scopes, locations, flags, alignment and annotations; unrelated locals stayed unchanged.

The frozen 1,028-root d93 comparison used 184 available source units, with 844 extraction stops retained. Both arms emitted 148 objects and admitted 17 in two complete four-vCPU KVM guests. All verdicts and terminal diagnostics stayed identical. Only `inode_init_owner` changed debug/BTF data; it still failed its missing `invalid_mnt_idmap` import. Raw: `results/v-btf-definition-nodes-20261005.tar.xz`, including failed setup builds from a missing finalizer-plugin path. No changed function ran composed.

The same parameter-node consistency problem appeared during [f1c022ab continuation cloning](https://github.com/eunomia-bpf/ebpfos/blob/f1c022ab/experiments/v-verifier/BTF-STEP-SCOPES.md) on 2026-10-05: recovered native types could themselves be scoped to the source subprogram. Remapping variables without the signature produced different parameter type nodes. One complete metadata remap, with source parameters installed after DIBuilder finalization, kept the implementation signature and retained nodes consistent. The new implementation also needed its actual continuation argument and static callable linkage. The valid-BTF cuts still failed atomic compare-exchange; newer full stock loading remained 747/19. Raw intermediate mismatch and final captures: `results/v-btf-intrinsic-params-20261005.tar.gz`, including `4958-before-signature-remap.bc`, `5010-before-signature-remap.bc` and final counterparts.

## Root cause

The source signature was replaced without updating all parameter descriptions consumed later. Inference: a locally correct metadata replacement was treated as a consistent complete callable description.

## Options and trade-offs

Ignoring the consumer's disagreement is cheap but can invent or lose a contract. Rebuilding all metadata risks losing source scopes and annotations. Updating only matching parameter nodes and uses through LLVM APIs preserves source descriptions with modest compiler effort. The actual physical ABI and native graph still need independent agreement; metadata cannot create stock pointer authority. This fits [Design Compilation and Verification](../../docs/design.md), with no demonstrated runtime-performance or admission gain.

## Decision and rule location

The compiler made recovered signatures and parameter nodes consistent and checked emitted BTF plus repeat stability. [Design types/layouts](../../docs/design.md) owns real callable contracts; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest evidence. The reproduced inconsistency was fixed; missing imports and general source closure remain **open**.

## Notice it early

After signature recovery, inspect every retained argument variable and debug use against its actual parameter index/type. Include both forward-only and already complete qualified pointers, and inspect final emitted BTF rather than only the subprogram signature.


The earlier [parameter-debug archive](../history/data/lk-parameter-debug-20261005.tar.gz.md) retains stale private formals after dead-argument elimination and return packing. Actual optimized helpers have one result-storage pointer while old debug/BTF retains the removed value argument and an unnamed result; the wide-frame failure additionally gives the removed `next` and generated `ebpfos_result` the same formal index. Projection uses whole-value debug uses of actual SSA arguments before packing and during late finalization, retaining source types and refusing missing, fragment, conflicting and public controls. Named LLVM/BTF extracts separate actual arguments from debug formals, and unchanged executable/non-debug instructions remain host checks. Optional BTF fallback still loads ordinary programs before its inventory fails; corrected metadata enables accurate callable inventory, not a measured admission gain.

## Public empty-record arguments, 2026-10-11

Clang also omits a zero-sized record argument on a public function. In the
canonical `vma_modify_flags_uffd`, the source/debug signature has eight inputs
but LLVM has seven: four pointers, two u64 values and a bool. Restricting all
projection to private functions leaves this valid scalar-packet shape blocked.
The [repair and CSVs](../../experiments/v-verifier/EMPTY-RECORD-PARAMETERS-20261011.md)
allow an explicit public projection only when every surviving physical input
has a matching whole-value source binding. Missing, fragment and conflicting
bindings still refuse; private fallback stays unchanged. The removed source
variable becomes a local description and the original logical signature stays
attached for linking.

Order matters: the first late-only check still rejects after the BTF pass
describes a pointer result as a scalar register ABI. Projection during
preparation, before that independent result lowering and before extraction,
compiles the actual Linux body to 47 instruction slots. Generic extracted
definitions and callers both pack to five inputs; 8,192 separate native/BPF
KVM pairs match all six words. WK admission remains pending, with an unresolved
callee import already recorded. Raw failed/final checks:
`results/v-abi-shapes-20261011.tar.gz`. A first conflicting-variable control
was itself invalid LLVM debug information; the final refusal control instead
binds one source variable to two real SSA arguments. Inspect physical inputs,
source variables, result lowering and extracted references together; linkage
alone does not determine whether an argument was omitted.

## Unused returns and encoded definition names, 2026-10-12

[Scoped analysis/CSV](../../experiments/v-verifier/DEFINITION-PARAMETERS-20261012.md)
finds two unchanged input signatures after LLVM removes their unused returns:
`rb_erase_cached` and `mas_state_walk`. The first return-only repair still
adds no native input tag because WK encodes debug names. Reusing WK's exact
name encoder with the existing native FUNC/source-parameter checks restores
three input tags, with identical 21/40 instruction bodies. Two positive and
four mismatched-description controls distinguish retained inputs from an
inherited or conflicting debug scope. Raw variants and commands remain in
`results/v-definition-parameters-20261012/raw.tar.gz`; WK admission is pending.
