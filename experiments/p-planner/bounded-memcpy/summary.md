# Bounded dynamic memcpy lowering (2026-10-02)

The saved whole-LTO `mpi_read_buffer` closure stopped at LLVM 18.1.3 BPF
codegen: its source-derived `llvm.memcpy` has a dynamic length. LLVM
ScalarEvolution gives that length the unsigned range `[1,17)`, so the
componentizer's generic x86 IR pass now emits up to 16 guarded byte loads and
stores. It leaves copies without a proved bound unchanged. This is an LLVM IR
transformation before BPF codegen; it does not rewrite bytecode or change
verifier semantics.

The extracted source method passes LLVM IR verification and emits BPF ELF
after lowering. On the same extracted IR, the prior pass leaves the dynamic
`llvm.memcpy` and LLVM 18 fails BPF codegen at that intrinsic. The fixed
139-candidate LLVM 18 round remains **35/139 BPF
ELF**, with no candidate changing codegen status and no verifier attempt in
this rerun. Raw IR, range analysis, compiler output, and fixed-round coverage:
`results/p-memcpy-20261002/`.

The saved whole-LTO `mpi_read_buffer` entry moves from the prior
`builtin_memcpy` codegen failure to **BPF ELF and stock verifier admission**
with the committed pass `0a4ceb7`. A real four-vCPU KVM guest loaded the
generated synthetic entry (`PROGRAM f_probe_entry PASS`, `LOAD_RESULT 0`).
Raw object, coverage, compiler and guest logs:
`results/p-memcpy-20261002/lto-mpi/`. The guest image SHA-256 is
`0870cd80d1549ef532b569cd56f766138b176ae59986bcb6f8966e839eb1e539`.

The saved LTO source and guest image differ, and the synthetic entry may skip
the copy. Admission does not establish source execution, copy-byte
equivalence, differential testing, or takeover. Arena compat isolation is
not verification.
