# Exception-table types had different recovery semantics

Kernel exception metadata describes what a fault does to status, values and continuation. Collapsing all fixup types into one behavior changes Linux semantics.

## What happened

The starting lessons cites [7ebc90da](https://github.com/eunomia-bpf/ebpfos/commit/7ebc90da), [87fc5a70](https://github.com/eunomia-bpf/ebpfos/commit/87fc5a70) and [032cd541](https://github.com/eunomia-bpf/ebpfos/commit/032cd541): type 3 reports fault status, type 20 zero-pads a word load whose first word must be readable, and type 9 covers MSR access. The [P KOperation archive](../history/2026-10-10-p-planner-kop-opcodes-rounds.md) and [user-copy design](../idioms/user-copies.md) retain October instruction/section requirements.

A configured alternative can leave an exception record at a NOP or internal direct branch. The record then supplies no fault edge: importing its fixup made dead code executable in the compiler CFG. Evidence: `results/p-inert-ex-20261010.tar.gz`, configured control-flow KVM comparisons and host controls. The real later faulting REP MOVSQ in `rep_movs_alternative` still needs its own descriptor; this repair alone adds no admission.

## Root cause

Inference: common metadata syntax encouraged a common fixup interpretation, although the kernel headers assign distinct semantics.

## Options and trade-offs

A generic zero-on-fault rule is cheap and may be verifier-friendly, but loses source errors or readability preconditions. Keeping raw assembly preserves source intent but blocks BPF codegen. Interpreting the kernel’s actual section conventions costs compiler effort and permits precise instruction lowerings or KOperations. It fits P1/P4; fault tests must compare partial outputs and recovery status, and performance is still measured per family.

## Decision and rule location

[Design Compilation](../design.md) interprets exception tables from kernel headers; P4 preserves source fault behavior.

## Notice it early

Read the exact configured exception type and handler before lowering. Include boundary and inaccessible-memory controls.

## Related lessons

[linked MC branch PCs](linked-mc-pcs.md), [fault semantics](fault-semantics.md), [nontext sections](nontext-sections.md), [explicit relocations](explicit-relocations.md).
