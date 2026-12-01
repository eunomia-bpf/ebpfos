# An inactive exception record made dead recovery code reachable

Configured alternatives can replace a faulting instruction while leaving its original exception record in the ELF. Importing that record into the compiler CFG as an active edge can make unreachable fixup code executable and impose recovery requirements absent from the selected Linux instruction.

## What happened

On 2026-10-10 [37b6cc4d](https://github.com/eunomia-bpf/ebpfos/commit/37b6cc4d) stopped importing fault edges for unprefixed configured NOPs and resolved internal direct branches. [The configured CFG controls](../../tools/componentizer/plan/test_asm_configured_cfg.py) test a load replaced by JMP: the selected branch lifts, the original load still requires a fault descriptor, and an active branch to a terminal handler cannot be pruned. `results/p-inert-ex-20261010.tar.gz` retains host controls and 1,024 native/eBPF KVM comparisons with zero differences for the configured family.

The real later faulting REP MOVSQ in `rep_movs_alternative` still needs its descriptor. The repair alone adds no admission; this workstream did not rerun it.

## Root cause

The compiler treated exception metadata at an original address as a reachable fault successor even when the configured instruction had no corresponding data-fault behavior.

## Options and trade-offs

Importing every table entry is conservative for recovery coverage but can introduce nonexistent source paths. Discarding all fixups is simpler and loses real fault semantics. Checking the actual selected instruction and retaining calls, indirect/external transfers, memory/machine operations and active CFG branches costs decoder work and preserves the configured Linux behavior. P1/P4 require this distinction, and stock admission still applies to all genuine paths. Removing a false edge may reduce compilation work; no product performance gain was measured.

## Decision and rule location

[Design Compilation/P4](../../docs/design.md) owns configured alternatives and kernel exception conventions; [CONTRIBUTING.md](../../CONTRIBUTING.md) excludes hiding real structure or failures. The compiler prunes only an actually inert metadata edge, not a reachable handler.

## Notice it early

Use paired alternative-selected/original-load controls and a direct branch to the same handler. Confirm that only the nonexistent fault edge disappears.

## Related lessons

[exception table types](exception-table-types.md), [configured machine features](configured-machine-features.md), [linked mc pcs](linked-mc-pcs.md), [fault semantics](fault-semantics.md).
