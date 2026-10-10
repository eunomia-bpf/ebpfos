# Stale purity attributes erased real call effects

A changed callable ABI or compiler-generated frame access can invalidate old optimizer attributes. An unused return value does not mean a Linux call has no effects.

## What happened

[697a7d6f](https://github.com/eunomia-bpf/ebpfos/commit/697a7d6f), 2026-09-20, finds 839 pointer-writing callees among 3,954 calls with unread nonvoid results; replacing them by effect-free stubs lost updates. The [I archive](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md) records packed clones retaining `memory(none)` and stale allocsize indices; the [LK linker archive](../history/toolchain-before-end-state/component_link/README.md) records stale call-site promises dropping calls after new effects. These old routes are retired, but the compiler fact remains.

The [I Step 10 record](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md), 2026-10-04, distinguishes two packing defects: lost calling convention and retained `memory(none)` despite new frame reads/writes. Keeping only the counter map made the fixture load, but the old ABI removed its callback continuation and execution returned `-EFAULT`; repairing both attributes restored six KVM load/execution controls. Raw: `results/i-indirect-20261004/step10/{abi-before-kvm,fixed-kvm}/`. Step 22 on 2026-10-05 then found `allocsize` indexes still referring to scalar parameters after those parameters became frame loads; dropping that invalid fact moved two allocator rows from lowering failure to later codegen rejection, with no new admission. Raw: `results/i-route-compiler-20261005/`. These are distinct effects of the same stale-attribute trap, not evidence that arbitrary allocator calls became safe.

On 2026-09-08 [f46c9103](https://github.com/eunomia-bpf/ebpfos/commit/f46c9103) removed stale memory-effect promises after real per-CPU pointer stores were introduced. The [September compiler document](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/component-compiler.md) records invalidating changed functions and direct callers while preserving live loads/stores, volatility and alignment. Raw `results/llvm-percpu-pointer-execution-20260908-v68b/` tested two stored values and adjacent bytes on four vCPUs; it did not prove loaded-pointee authority or BusyBox continuity.

Replacement also invalidated native result summaries, even with identical BTF prototypes. On 2026-10-05 [35d59ef2](https://github.com/eunomia-bpf/ebpfos/commit/35d59ef2) found all eight calls retained but source NULL checks folded to zero, including five NULL returns. Removing `nonnull` alone was insufficient because real Attributor inference reused `dereferenceable(8)`; the fix also cleared invalid result alignment/dereferenceability summaries. Fifty-six paired host comparisons passed, while both global-pointer KVM variants still rejected and none ran. Raw: `results/lk-import-results-20261005.tar.gz`.

On 2026-10-06 [c4673ef7](https://github.com/eunomia-bpf/ebpfos/commit/c4673ef7) found a same-BTF provider returning an existing argument where the original allocator returned fresh storage. Stale definition/call `noalias` summaries made six source and six real-cut results ignore writes through that alias. Thirty paired host comparisons passed after invalidation, with native-only allocator controls unchanged; KVM still admitted zero of the pointer-boundary variants. Raw: `results/lk-import-noalias-20261006.tar.gz`. These reports separate optimizer correctness from admission. Inference: summaries of one implementation cannot be assumed to hold for every implementation satisfying its typed interface; retain only facts established by that interface or the newly compiled body.

The September 8 [allocation-contract review](https://github.com/eunomia-bpf/ebpfos/blob/a3088bcb/results/llvm-allocation-contracts-20260908-v71/review.md) records the opposite attribute mistake: blanket allocsize loss removed valid source facts even when function/call types were unchanged. The repair retained the 25 actual mm/slub.c occurrences and used separate attribute groups only for rewritten pointer-frame edges whose integer indexes became invalid. Review additionally found and repaired a non-size argument-type gap. Sixty-nine provenance and eight closure tests passed; these were compiler diagnostics, not allocator lifetime or KVM delivery. Selective invalidation preserves genuine optimization facts while avoiding invented authority.

## Root cause

The source’s effects and the transformed function/call attributes disagreed. Inference: attributes were copied as labels instead of revalidated after the transformation.

## Options and trade-offs

Retaining invalid purity gives smaller code and wrong semantics. Removing all optimization facts is safe only insofar as behavior is retained, but sacrifices optimization. Recomputing or selectively dropping invalid attributes costs compiler analysis and preserves genuine readonly/pure facts. The backend still needs stock-admissible actual effects. This fits P2/P4/P6; effectful calls cannot be replaced to move a verifier frontier.

## Decision and rule location

[Design P2/P4](../design.md) requires generic faithful compilation; [AGENTS.md](../../AGENTS.md) forbids bytecode/stub repairs hiding source structure.

## Notice it early

After ABI/frame/effect changes, inspect attributes on definitions and call sites. Test out-parameters, global writes and unchanged return values under O2.

## Related lessons

[shared state extraction](shared-state-extraction.md), [source less admissions](source-less-admissions.md), [bpf call abi](bpf-call-abi.md).
