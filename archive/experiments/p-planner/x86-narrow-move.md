# Byte and word memory MOV lifting (2026-10-05)

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The C++ lifter binds 8/16-bit `r`/`q` register operands and `i`, `ri` or `qi`
immediates, then parses the expanded instruction with LLVM's X86 MC parser.
`MOV8mr`, `MOV8mi`, `MOV16mr` and `MOV16mi` become LLVM stores. Promoted
byte/word constants use the encoded immediate at the instruction's width.
Tied outputs retain their input register value. GS destinations use the
existing helper 154 path; dynamic inputs must retain stock per-CPU BTF pointer
provenance. Writes remain volatile and aligned to one byte, with memory
clobber barriers preserved. No pointer cast or kernel/verifier change is added.

The exact `movb $1, %gs:$0` / `=*m,qi,...` and
`movw $1, %gs:$0` / `=*m,ri,...` rules are removed from the machine pass.
Their original forms remain native differential fixtures, including named
per-CPU globals. The machine pass runs first and leaves those calls to the
opcode lifter. Its 32/64-bit legacy rules remain for their separate migration.
Section directives still belong to U; IRQ/control instructions belong to Q.

Sixteen native fixtures cover the four opcodes: register/immediate stores,
negative and promoted high constants, constant register operands, tied returns,
field offsets, ordinary memory and named per-CPU globals. Guard bytes and
unaligned word destinations are checked. **1,600,000 random comparisons per
invocation** pass on current and frozen lifters and on machine-then-lifter
pipelines. LLVM verification and BPF emission pass. Helper adaptation for
userspace uses LLVM APIs; these host checks are diagnostics, not admission.
Existing MOV fixtures pass another 900,000 comparisons and six dynamic GS
fixtures pass 600,000. Unsupported segments, LOCK MOV, sections, distinct
memory bindings and incompatible tied widths stay excluded.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/p-narrow-mov-20261005.tar.gz](../../results/p-narrow-mov-20261005.tar.gz).

[Full technical record and rounds](../../history/2026-10-10-p-planner-rounds.md#x86-narrow-move).
