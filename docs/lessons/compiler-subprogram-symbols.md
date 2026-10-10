# A compiler helper had instructions but no callable ELF symbol

A compiler-created private helper can have executable bytes and valid call instructions yet lack the ELF FUNC symbol libbpf needs to relocate the BPF subprogram call. The resulting loader error can misleadingly suggest that `.text` is absent. [LK private-subprogram report](../history/toolchain-before-end-state/lk-native-routes/STATUS.md)

## What happened

On 2026-10-05, `cputime_adjust` failed libbpf relocation with **-4005**, `no .text section found yet sub-program call exists`. `.text` existed, but the MC division helper lacked an ELF FUNC at its target. [02a0bf60](https://github.com/eunomia-bpf/ebpfos/commit/02a0bf60) retained helpers with internal/static linkage and named BTF parameters describing their actual lowered ABI. Unsupported helper signatures still required producer metadata. Raw: `results/lk-private-subprograms-20261005/`. [LK report](../history/toolchain-before-end-state/lk-native-routes/STATUS.md)

The component build already ran that finalizer; the prepared per-function recipe omitted it. [0552ab5e](https://github.com/eunomia-bpf/ebpfos/commit/0552ab5e) froze and ran it after lowering/map finalization and before ABI validation/codegen. A cached replay reproduced the original ELF exactly; finalization added local `p.lift.div64` and static BTF with **byte-identical executable sections**. Matching-image four-vCPU KVM cleared relocation, then rejected **R3 type=scalar expected=fp** at the typed entry. Zero cohort programs were admitted or invoked. Raw: `results/lk-unified-subprograms-20261005.tar.gz`. [LK unified-recipe report](../history/toolchain-before-end-state/lk-native-routes/STATUS.md)

The private division fixture separately admitted and passed **2,000 arithmetic comparisons** in a test-run-enabled KVM image. That fixture supplied no BusyBox gain, and its image differed from the minimal admission images lacking syscall test-run. [LK private-subprogram report](../history/toolchain-before-end-state/lk-native-routes/STATUS.md)

On October 6 [8de8e4de](https://github.com/eunomia-bpf/ebpfos/commit/8de8e4de) repaired the opposite source-helper linkage mismatch: LLVM had internalized helpers, while their debug scopes still caused BTF_FUNC_GLOBAL. In the [whole callable-linkage report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/v-verifier/BTF-CALLABLE-LINKAGE.md), final debug visibility was made consistent with actual LLVM linkage, leaving exports global. All 120 targeted executable sections stayed identical; 73 roots cleared the first container category but reached another stock rejection. Every one of 790 emitted objects was freshly loaded; admissions remained 22 and 21 composed providers ran cleanly. This was a targeted rebuild with recorded control outcomes, not a fresh paired full compilation. Raw `results/v-container-6531-20261006.tar.gz`. Making every callable global is easy but loses static caller facts; making actual exports static changes the interface. Correct final visibility preserves actual source/LLVM linkage at metadata-remapping effort, with no code-quality or admission gain inferred. Inspect ELF FUNC and BTF global/static visibility together after the last helper/internalization pass.

On 2026-10-10 a new inline negative-control recipe internalized its syscall entry without retaining a public API list. Libbpf reported `program 'write_closure_driver' is static and not supported` before stock verification. Removing that unnecessary internalization kept the real entry global; the one-byte-buffer control then reached stock verification and rejected the four-byte INSL access at 16 processed instructions. [Analysis/CSV](../../experiments/p-asm-files/BATCH.md) cite `results/p-string-ports-20261010.tar.gz`, `short-buffer-static-entry-execution.log` and the final negative verifier log. The initial failure was not a verifier verdict.

## Root cause

On 2026-10-10 [2fd4a2c8](https://github.com/eunomia-bpf/ebpfos/commit/2fd4a2c8761e07c8cdaea8b0ff3c817d375bde28) records the opposite diagnostic recurrence: changing the LRU writer to external LLVM linkage still leaves DWARF `SPFlagLocalToUnit` and static BTF. The first static-LRU attempt is excluded; existing `normalizeDebugLinkage` makes the actual final BTF global, and the full matrix independently validates the real LRU body before rejecting unmodeled publication at 13 processed instructions. No pointer writer executes. Raw `results/u-typed-pointer-stores-20261010.tar.gz`, `initial-static-lru-attempt/` and `global-matrix-complete-attempt/`; [actual identities, exclusions and verdicts](../../experiments/u-imports/typed-pointer-stores-20261010.md). A source linkage edit alone did not establish the independent-verification boundary.

Lowering introduced a callable definition after earlier extraction/finalization. Ordinary compiler retention did not ensure the loader-visible symbol and BTF linkage matched that definition. The divergent component and per-function recipes exposed the missing late compiler step. [Archived finalizer design](../history/toolchain-before-end-state/component_link/README.md)

## Options and trade-offs

Inlining every helper removes relocation but duplicates arithmetic and can enlarge frames/verification. Making helpers public supplies symbols but changes independent stock verification and loses caller facts. A late LLVM finalizer preserves private caller-context checking, actual ABI descriptions and instructions with modest build effort. Repairing emitted objects would bypass the product compiler's responsibilities. Finalization improves loadability, not pointer authority or measured call cost. [Archived linker design](../history/toolchain-before-end-state/component_link/README.md), [today's design](../design.md)

## Decision and rule location

The historical recipes used the same C++ finalizer after the last helper-producing pass. Today's [design](../design.md) assigns object emission to LLVM and forbids post-emission bytecode repair. Complete helper ABI coverage and source-object admission remain open. [Implementation plan](../implementation.md)

## Notice it early

Inspect the actual relocation target and FUNC symbols when libbpf reports absent text. Exercise a real helper-producing pass through the frozen production order; compare executable sections and retain the next stock failure. [LK reports](../history/toolchain-before-end-state/lk-native-routes/STATUS.md)

For an independently checked control, inspect final debug locality and `BTF_FUNC_GLOBAL` together with the named validation log. Do not credit a static fallback as a successful global contract. [Corrected LRU control](../../experiments/u-imports/typed-pointer-stores-20261010.md).

## Related lessons

[Named global attribution](global-verification-attribution.md), [extracted definitions](extracted-global-definition.md), [physical void result BTF](physical-void-result-btf.md), [typed-store read facts](typed-store-read-facts.md).

The retained [October 2 debug-linkage replay](../history/data/p-ir-debug-linkage-20261002.tar.gz.md) captures the earlier metadata form of this problem: entry-root internalization left a global debug subprogram until LLVM metadata remapping made it local. The saved BTF tables agree with the prior text-edited objects, and retained current/prior code disassemblies compare equal. The timer and xfrm KVM loads nevertheless reject scalar-base access and an infinite source retry loop. Correct LLVM/debug/BTF linkage removes a metadata inconsistency without establishing admission, execution or preservation of all metadata; the historical arena route remains retired. This archive review reran no compiler or guest.

The earlier retained [timer-root comparison](../history/data/p-timer-root-20261002.tar.gz.md) separates the verification consequences of actual global/static BTF linkage. Its global-object guest rejects nullable memory at the first source field; the separately documented static peer accepts that caller map-value access, then rejects the nested pointer as scalar. Saved text-comparison statements describe equal instructions, not a new byte comparison in this data review. Linkage can preserve a caller fact across a call without inventing the stored pointer's type, lifetime or synchronization; no timer body admits or executes. The synthetic arena route remains historical.
