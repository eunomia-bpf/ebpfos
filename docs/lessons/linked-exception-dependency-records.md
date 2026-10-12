# Linked exception records are separate terminated strings

The [TRAP family check/CSV](../../experiments/p-asm-files/trap-cluster-20261012.md)
reproduced `invalid exception entry name` when LLVM emitted two private
`.ebpfos.exceptions` records into one ELF section. The original reader removed
only the section's final NUL, then treated the first record's terminator and
alignment padding as part of the next handler name. A one-record test passed.
Raw `results/p-trap-cluster-20261012/dependencies-baseline.log` retains the
failure; the first fixture construction error is retained separately.

The reader now consumes each NUL-terminated record, skips NUL alignment
padding and unions all newline-delimited handler names. Empty or incomplete
records still cannot establish dependencies. The linked-record control keeps
both invalid-opcode entries and a distinct page-fault entry; it changes no
KOperation, verifier or execution semantics. Ten dependency methods pass.

The format lives in `tools/componentizer/whole_kernel/compiled_calls.cpp`.
Exercise linked records, including alignment, before relying on a compiler
section to preserve real exception-handler closure obligations. These host
controls do not establish compiled exception delivery or original admission.
