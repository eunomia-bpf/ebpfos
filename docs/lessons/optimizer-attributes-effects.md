# Stale purity attributes erased real call effects

A changed callable ABI or compiler-generated frame access can invalidate old optimizer attributes. An unused return value does not mean a Linux call has no effects.

## What happened

[697a7d6f](https://github.com/eunomia-bpf/ebpfos/commit/697a7d6f), 2026-09-20, finds 839 pointer-writing callees among 3,954 calls with unread nonvoid results; replacing them by effect-free stubs lost updates. The [I archive](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md) records packed clones retaining `memory(none)` and stale allocsize indices; the [LK linker archive](../history/toolchain-before-end-state/component_link/README.md) records stale call-site promises dropping calls after new effects. These old routes are retired, but the compiler fact remains.

The [I Step 10 record](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md), 2026-10-04, distinguishes two packing defects: lost calling convention and retained `memory(none)` despite new frame reads/writes. Keeping only the counter map made the fixture load, but the old ABI removed its callback continuation and execution returned `-EFAULT`; repairing both attributes restored six KVM load/execution controls. Raw: `results/i-indirect-20261004/step10/{abi-before-kvm,fixed-kvm}/`. Step 22 on 2026-10-05 then found `allocsize` indexes still referring to scalar parameters after those parameters became frame loads; dropping that invalid fact moved two allocator rows from lowering failure to later codegen rejection, with no new admission. Raw: `results/i-route-compiler-20261005/`. These are distinct effects of the same stale-attribute trap, not evidence that arbitrary allocator calls became safe.

On 2026-09-08 [f46c9103](https://github.com/eunomia-bpf/ebpfos/commit/f46c9103) removed stale memory-effect promises after real per-CPU pointer stores were introduced. The [September compiler document](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/component-compiler.md) records invalidating changed functions and direct callers while preserving live loads/stores, volatility and alignment. Raw `results/llvm-percpu-pointer-execution-20260908-v68b/` tested two stored values and adjacent bytes on four vCPUs; it did not prove loaded-pointee authority or BusyBox continuity.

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
