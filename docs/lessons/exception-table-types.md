# Exception-table types had different recovery semantics

Kernel exception metadata describes what a fault does to status, values and continuation. Collapsing all fixup types into one behavior changes Linux semantics.

## What happened

The starting lessons cites [7ebc90da](https://github.com/eunomia-bpf/ebpfos/commit/7ebc90da), [87fc5a70](https://github.com/eunomia-bpf/ebpfos/commit/87fc5a70) and [032cd541](https://github.com/eunomia-bpf/ebpfos/commit/032cd541): type 3 reports fault status, type 20 zero-pads a word load whose first word must be readable, and type 9 covers MSR access. The [P KOperation archive](../history/2026-10-10-p-planner-kop-opcodes-rounds.md) and [user-copy design](../idioms/user-copies.md) retain October instruction/section requirements.

## Root cause

SC's 2026-10-10 source-effect check found that a register-only opcode is not
enough to exclude a callback-storage write. Unchecked MSR types 8/9 execute
logging and stack reporting in `arch/x86/mm/extable.c:ex_handler_msr`; safe
types 10/11 update saved register outputs and the continuation instead.
The C++ MC effect analysis validates the packed type/register data, matching
instruction and continuation boundaries before excluding the safe forms.
It retains unchecked/MCE handlers and real writes. In a scoped canonical
comparison, two of 27 sites changed, with all source calls preserved.
Host controls and the product build passed; KVM and WK acceptance are pending.
Evidence: [SC analysis and CSV](../../experiments/sc-static-calls/safe-msr-effects.md),
`results/sc-safe-msr-effects-20261010.tar.gz` (`checks.json`, paired effects,
native handler excerpt and compiler-control logs). This classifies effects;
it does not implement instruction execution or fault recovery.

Inference: common metadata syntax encouraged a common fixup interpretation, although the kernel headers assign distinct semantics.

The 2026-10-10 scoped `sized_strscpy` check separates descriptor availability from recovery implementation. Canonical BTF binds 25 descriptors and lacks `fault_mov64`; the existing L1 `fa4111f7e` binds 59, supplies it, and the same extracted body compiles. Stock KVM on that matching L1 then rejects the named body at instruction 21: `R2 pointer arithmetic on mem_or_null prohibited, null-check it first`. The remaining failure is pointer typing, not a missing MOV rule. Evidence: `results/p-regression-routing-20261010.tar.gz` (`summary.json`, `matching-l1.json`, `sized-verdict.json`, raw KVM records). This is a load-only result, with zero new admissions; the alternate image is not the canonical WK headline.

## Options and trade-offs

A generic zero-on-fault rule is cheap and may be verifier-friendly, but loses source errors or readability preconditions. Keeping raw assembly preserves source intent but blocks BPF codegen. Interpreting the kernel’s actual section conventions costs compiler effort and permits precise instruction lowerings or KOperations. It fits P1/P4; fault tests must compare partial outputs and recovery status, and performance is still measured per family.

## Decision and rule location

[Design Compilation](../design.md) interprets exception tables from kernel headers; P4 preserves source fault behavior.

## Notice it early

Read the exact configured exception type and handler before lowering. Include boundary and inaccessible-memory controls.

## Related lessons

[inert exception records](inert-exception-records.md), [linked MC branch PCs](linked-mc-pcs.md), [fault semantics](fault-semantics.md), [nontext sections](nontext-sections.md), [explicit relocations](explicit-relocations.md).
