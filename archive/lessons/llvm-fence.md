# LLVM 18 BPF did not emit a plain fence

Linux barriers are observable ordering constraints even when they do not compute a value. A backend’s lack of fence support is a semantic obligation, not a license to erase it.

## What happened

[349334ab](https://github.com/eunomia-bpf/ebpfos/commit/349334ab) records LLVM 18’s BPF plain-fence failure, preserved in the original index. The [locking design](../history/idioms/locking.md), [RCU design](../history/idioms/rcu-protected-pointers.md) and [KOperation archive](../history/2026-10-10-p-planner-kop-opcodes-rounds.md) state source ordering and machine-operation obligations. This is a backend fact for the recorded compiler, not a claim about every later LLVM.

## Root cause

Inference: scalar-value equivalence can conceal missing cross-CPU ordering when lowering barriers. Backend and memory-model support must be checked together.

## Options and trade-offs

Erasing a fence reduces instructions but violates P4. Strengthening it indiscriminately may preserve some ordering while adding cost and changing permitted execution contexts; it needs a justified contract. A stock-understood atomic or instruction-specific KOperation can represent a supported source barrier, with proof/emission and context work. Design P1/P3/P4 requires preserving actual ordering; sequential tests alone cannot decide SMP fidelity.

## Decision and rule location

[Design P4 and KOperations](../../docs/design.md) preserves atomics, barriers and RCU ordering; [AGENTS.md](../../AGENTS.md) prohibits verifier changes as a shortcut.

## Notice it early

Compile barrier-containing IR early, inspect emitted operations and use ordering-sensitive controls alongside value tests. Record the LLVM identity.

## Related lessons

[execution context](../../docs/dev/lessons/execution-context.md), [typed memory model](typed-memory-model.md), [machine flags and atomicity](machine-flags-and-atomicity.md).
