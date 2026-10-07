# Bounded dynamic memcpy lowering (2026-10-02)

Historical result: its Python IR-editing guest recipe was removed in the
[end-state cleanup](../../../docs/history/2026-10-06-transitional-removal.md).
The current C++ LLVM copy lowering and source fixtures remain; the results
below are not current closure-complete admissions.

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

## Non-null source-method execution

`run-kvm.sh` links the same lowered `mpi_read_buffer` IR to a BPF syscall
probe. The probe supplies a one-limb MPI and non-null stack buffers; the guest
runner compares the returned byte count, sign, return code, copied bytes and
untouched buffer tail for six limb values and both sufficient and short
capacity. LLVM 18.1.3 emits the BPF object. In a real four-vCPU KVM guest,
the stock verifier admits the specialized object and `BPF_PROG_TEST_RUN`
reports `MPI_COPY_EXEC_PASS cases=12`. This covers zero, one-, two-, three-
and eight-byte outputs, as well as `-EOVERFLOW` without output writes. The
run uses the current generic `cmd/ebpfos-elf.c` loader. Raw IR, ELF, console
and identity: `results/p-memcpy-20261002/kvm-current-loader/`.
The guest image is the same SHA-256 as above.

With the same current loader and guest image, an out-of-line link of the
non-null probe is rejected by the stock verifier for its indexed stack read
(`invalid unbounded variable-offset read from stack R6`). Raw failure:
`results/p-memcpy-20261002/kvm-current-noinline/`.
The passing harness marks the extracted method `alwaysinline` only for its
test link, letting LLVM propagate the probe's one-limb bound; it changes no
source-method operations and no product lowering rule. This is a specialized
execution test of the bounded copy, not admission of a general MPI component,
a native differential test, or takeover. The ordinary whole-LTO synthetic
entry admission remains the broader codegen/verifier result above.
