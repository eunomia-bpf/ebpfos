# Placed JIT instructions also needed matching fault fixups

Machine-code placement is incomplete if the emitted faulting instructions move without their exception-table entries and final-address bindings. A successful normal result does not show that the relocated fault path can recover safely.

## What happened

On 2026-09-19 [a003dab5](https://github.com/eunomia-bpf/ebpfos/commit/a003dab5) withdrew the claim that two relocations were enough for entry. It added exported exception entries, rebinding each fault address while retaining fixup/data encodings, and accounted for arena-base width and per-CPU operands. Raw `results/upstream-jit-faultfixups-kvm-20260919/` recorded two relocations and one exception entry. [b20b7e5b](https://github.com/eunomia-bpf/ebpfos/commit/b20b7e5b) then executed placed code in KVM with four rebound operands/two rebuilt fixups: normal result/effect matched and an unmapped arena read recovered with zero at the moved address.

These used historical modified kernels and retired artifact/placement code. The [phase record](../history/2026-06-to-09-phases.md) gives their bounded scope. This lane did not rerun them, and the arena recovery result is not Linux fault-equivalence evidence.

## Root cause

The placement description tracked visible text operands but omitted exception metadata and other JIT-resolved operands. Fault metadata addresses must correspond to the real final code location.

## Options and trade-offs

Copying exact bytes is easy but leaves relative targets/fault tables bound to the previous address. Binding complete emitted dependencies and installing correct fault metadata costs loader/toolchain work and must preserve the source Linux recovery semantics. A no-fault test is cheaper but misses the observed defect. This fits P4/P8 obligations without authorizing a private JIT/cache or post-codegen BPF rewriting. Normal and fault paths need independent real execution evidence; no whole-kernel performance result follows.

## Decision and rule location

[Design Compilation and Bootstrap](../design.md) own exception conventions and emitted-code availability; [AGENTS.md](../../AGENTS.md) excludes the retired private code/cache route and requires honest raw failures.

## Notice it early

Inspect both emitted operands and exception entries, then fault a moved instruction deliberately and check its actual recovery value and effect.

## Related lessons

[jit return thunk closure](jit-return-thunk-closure.md), [exception table types](exception-table-types.md), [fault semantics](fault-semantics.md), [explicit relocations](explicit-relocations.md).
