# Bounded dynamic memcpy lowering (2026-10-02)

The saved whole-LTO `mpi_read_buffer` closure stopped at LLVM 18.1.3 BPF
codegen: its source-derived `llvm.memcpy` has a dynamic length. LLVM
ScalarEvolution gives that length the unsigned range `[1,17)`, so the
componentizer's generic x86 IR pass now emits up to 16 guarded byte loads and
stores. It leaves copies without a proved bound unchanged. This is an LLVM IR
transformation before BPF codegen; it does not rewrite bytecode or change
verifier semantics.

The extracted source method passes LLVM IR verification and emits BPF ELF
after lowering. The fixed 139-candidate LLVM 18 round remains **35/139 BPF
ELF**, with no candidate changing codegen status and no verifier attempt in
this rerun. Raw IR, range analysis, compiler output, and fixed-round coverage:
`results/p-memcpy-20261002/`.

This is codegen evidence for an extracted method, not verifier admission,
execution, differential testing, or takeover. Arena compat isolation is not
verification.
