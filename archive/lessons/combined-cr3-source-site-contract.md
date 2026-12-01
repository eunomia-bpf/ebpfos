# A combined CR3 reload needed the complete assembly-site contract

Two adjacent machine instructions can share one LLVM inline-assembly call. A
rule for separate read/write calls then misses the source, while matching only
the decoded opcodes can discard section metadata or admit a different page-table
write. The compiler must account for the whole site and its operands.

## What happened

On 2026-10-10, [8dfb8392](https://github.com/eunomia-bpf/ebpfos/commit/8dfb839293c54d55bc5584c273ab4f3ab56d34f9)
added the combined-site matcher. The [assembly report](../../experiments/p-asm-files/BATCH.md)
and [16-line CSV](../../experiments/p-asm-files/combined-cr3-20261010.csv)
retain the scoped comparison: baseline assembly refusal becomes compilation
and stock admission of `bpf_ebpfos_x86_reload_cr3` on the canonical image/BTF,
using frozen WK `073245` stages and LLVM 18.1.3. Its original body has four BPF
instructions; the six-instruction load object processes five. That body is
not executed in the scoped admission test; the full WK delta remains pending.

The separate family comparison executes 1,024 matching native/BPF pairs on
retained L1 `070ca0e24`, with RAX/R10 forms, live scalars and unchanged CR3.
The native oracle calls Linux's read/reload bodies through a test transport.
The canonical transport first returns `-524` before any comparison case.
Twenty-seven host shapes cover 15 GP-register positives, nine opcode/section
negatives and three contract negatives; six existing refusal methods pass.
The earlier metadata-negative failure and mixed-header crash remain distinct
from these successful controls. [Candidate record](../history/data/p-combined-cr3-20261010.md),
[completed archive analysis](../history/data/p-combined-cr3-20261010.tar.gz.md).
Raw: `results/p-combined-cr3-20261010.tar.gz`, including first/final controls,
scoped verdict and separate differential attempts. No prior all-120 assembly
overlay or whole-image batch is rerun by this change.

## Root cause

The [C++ matcher](../../tools/componentizer/plan/x86_ir_pass.cpp) previously
handled adjacent LLVM calls. The new source site contains both `MOV64rc` and
`MOV64cr` in one void call with no arguments. Its temporary must be the same
64-bit GP register in both instructions and a declared clobber; RSP, different
control registers, unrelated source registers and extra instructions are
refused. Strict MC parsing also refuses the saved `__ex_table` directives
that the initial instruction-only match ignored. This explains the matcher
coverage and negative controls; it does not identify a general TLB or
interruption-equivalence proof.

## Options and trade-offs

Keeping only the separate-call matcher is conservative but leaves this real
source body uncompiled. Supporting the complete combined contract costs a
small C++ rule and operand/metadata controls, and preserves the recorded
current-value restriction. Accepting arbitrary scalar writes to CR3 would
lose that restriction; deleting extra source instructions or exception data
would change Linux semantics. General per-instruction lifting has wider reach
and greater effort, including proof of the control-register value and exact
machine effects. [Design P1/P2/P4/P8](../../docs/design.md) still requires that account
and single-instruction KOperations. The existing reload binding and bounded
comparison do not establish all end-state obligations: TLB invalidation,
interrupts and task switches are untested. No runtime cost or WK gain is measured.

## Decision and rule location

The scoped rule lives in `matchCombinedReloadCr3Koperation` and its lowering
in the linked C++ pass; [host controls](../../tools/componentizer/plan/test_asm_reload_pair.py)
retain the actual contract. [The design](../../docs/design.md) owns source fidelity
and the KOperation boundary; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns truthful guest
evidence. A test transport is not a revived native component route.

## Notice it early

Inventory both the LLVM call boundary and the decoded instruction sequence.
Test an unchanged positive site alongside different registers, altered
operands, extra instructions and section directives. Keep successful loading,
test-run availability and the actual execution image in separate results.

## Related lessons

[Discarded MC directives](mc-streamer-discarded-data-directives.md),
[exception-table types](exception-table-types.md),
[mixed plugin helpers](mixed-plugin-inline-helper-interposition.md),
[test-run versus execution](test-run-not-execution.md).
