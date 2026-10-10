# Stale purity attributes erased real call effects

A changed callable ABI or compiler-generated frame access can invalidate old optimizer attributes. An unused return value does not mean a Linux call has no effects.

## What happened

[697a7d6f](https://github.com/eunomia-bpf/ebpfos/commit/697a7d6f), 2026-09-20, finds 839 pointer-writing callees among 3,954 calls with unread nonvoid results; replacing them by effect-free stubs lost updates. The [I archive](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md) records packed clones retaining `memory(none)` and stale allocsize indices; the [LK linker archive](../history/toolchain-before-end-state/component_link/README.md) records stale call-site promises dropping calls after new effects. These old routes are retired, but the compiler fact remains.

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
