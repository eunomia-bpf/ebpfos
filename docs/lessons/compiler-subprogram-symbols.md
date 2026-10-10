# A compiler helper had instructions but no callable ELF symbol

A compiler-created private helper can have executable bytes and valid call instructions yet lack the ELF FUNC symbol libbpf needs to relocate the BPF subprogram call. The resulting loader error can misleadingly suggest that `.text` is absent. [LK private-subprogram report](../history/toolchain-before-end-state/lk-native-routes/STATUS.md)

## What happened

On 2026-10-05, `cputime_adjust` failed libbpf relocation with **-4005**, `no .text section found yet sub-program call exists`. `.text` existed, but the MC division helper lacked an ELF FUNC at its target. [02a0bf60](https://github.com/eunomia-bpf/ebpfos/commit/02a0bf60) retained helpers with internal/static linkage and named BTF parameters describing their actual lowered ABI. Unsupported helper signatures still required producer metadata. Raw: `results/lk-private-subprograms-20261005/`. [LK report](../history/toolchain-before-end-state/lk-native-routes/STATUS.md)

The component build already ran that finalizer; the prepared per-function recipe omitted it. [0552ab5e](https://github.com/eunomia-bpf/ebpfos/commit/0552ab5e) froze and ran it after lowering/map finalization and before ABI validation/codegen. A cached replay reproduced the original ELF exactly; finalization added local `p.lift.div64` and static BTF with **byte-identical executable sections**. Matching-image four-vCPU KVM cleared relocation, then rejected **R3 type=scalar expected=fp** at the typed entry. Zero cohort programs were admitted or invoked. Raw: `results/lk-unified-subprograms-20261005.tar.gz`. [LK unified-recipe report](../history/toolchain-before-end-state/lk-native-routes/STATUS.md)

The private division fixture separately admitted and passed **2,000 arithmetic comparisons** in a test-run-enabled KVM image. That fixture supplied no BusyBox gain, and its image differed from the minimal admission images lacking syscall test-run. [LK private-subprogram report](../history/toolchain-before-end-state/lk-native-routes/STATUS.md)

## Root cause

Lowering introduced a callable definition after earlier extraction/finalization. Ordinary compiler retention did not ensure the loader-visible symbol and BTF linkage matched that definition. The divergent component and per-function recipes exposed the missing late compiler step. [Archived finalizer design](../history/toolchain-before-end-state/component_link/README.md)

## Options and trade-offs

Inlining every helper removes relocation but duplicates arithmetic and can enlarge frames/verification. Making helpers public supplies symbols but changes independent stock verification and loses caller facts. A late LLVM finalizer preserves private caller-context checking, actual ABI descriptions and instructions with modest build effort. Repairing emitted objects would bypass the product compiler's responsibilities. Finalization improves loadability, not pointer authority or measured call cost. [Archived linker design](../history/toolchain-before-end-state/component_link/README.md), [today's design](../design.md)

## Decision and rule location

The historical recipes used the same C++ finalizer after the last helper-producing pass. Today's [design](../design.md) assigns object emission to LLVM and forbids post-emission bytecode repair. Complete helper ABI coverage and source-object admission remain open. [Implementation plan](../implementation.md)

## Notice it early

Inspect the actual relocation target and FUNC symbols when libbpf reports absent text. Exercise a real helper-producing pass through the frozen production order; compare executable sections and retain the next stock failure. [LK reports](../history/toolchain-before-end-state/lk-native-routes/STATUS.md)
