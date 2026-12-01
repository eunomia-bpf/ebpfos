# An assembly template's first opcode was not its refused instruction

A source assembly site can start with a supported instruction and fail later
in the decoded sequence. Reporting only its entry opcode misidentifies the
required compiler work; a whole-function proof failure may have no single
refused instruction at all.

## What happened

The 2026-10-10 ordinary-store control reported `MOV64rm` at the first
`__memcpy_flushcache` site, while its actual unsupported operation was later
MOVNTI. The [streaming-store analysis](../../experiments/p-asm-files/BATCH.md)
and [store lesson](non-temporal-store-lowering-preserves-ordering.md) retain
that experiment's separate instruction tests and original body's later
missing-BTF stop; they supplied no original admission gain.

[56ed2d60](https://github.com/eunomia-bpf/ebpfos/commit/56ed2d60)
then retained the actual failed MC attempt's opcode, flags and reason on the
residual site. Its configured 22-function host comparison changed 35 of 53
requirements; six named a later CALL, CLWB or MOVNTI. Entry-state, SSA and
frame failures deliberately retained no fabricated instruction attribution.
After removing only diagnostic metadata, old/new LLVM IR matched byte for
byte; a successful arithmetic/flag BPF object also matched. The all-120
catalog kept 34 definitions, 47 aliases, 39 unavailable and one call-context
definition, with no lost definition. Thirty-three MC controls and fifty
report tests passed. [Analysis](../../experiments/p-asm-files/BATCH.md),
[CSV](../../experiments/p-asm-files/mc-refusals-20261010.csv), raw
`results/p-mc-refusals-20261010.tar.gz`; LLVM 18.1.3, host diagnostics only.
No new KVM execution, semantics, original admission or WK gain was measured.

## Root cause

On 2026-10-11 the file-batch integration still discarded the decoder and
emitter's `InstructionRefusal`. Its new prefix control initially reported
`LOCK_PREFIX` with flags zero for `lock addq`, rather than `ADD64mr` with
LOCK. The batch now retains the actual failed attempt and shares inline
lifting's contiguous-prefix attribution; ABI and whole-function proofs
remain without an opcode. Three new host methods, seventeen batch methods
and nine inline refusal methods pass. The paired all-120 overlays are
byte-identical, with 20 instruction refusals and 18 unassigned ABI/frame/state
failures in the [analysis and CSV](../../experiments/p-asm-files/BATCH.md);
raw `results/p-batch-refusals-20261011/` retains the initial failed control.
This is reporting repair, with no new instruction semantics or KVM claim.

Selecting the first source site answers diagnostic order, not which instruction
inside that site failed. Post-emission whole-function checks also left a stale
current-instruction cursor that could blame the last RET. The compiler repair
records an instruction only at an actual instruction refusal and clears that
cursor before whole-function proofs. [Emitter and requirement patch](https://github.com/eunomia-bpf/ebpfos/commit/56ed2d60).

## Options and trade-offs

- Report the entry opcode. This is compact and cheap but misroutes the observed
  multi-instruction sites and supplies a false expected-gain estimate.
- Rerun a separate decoder or lifter to diagnose the site. This adds compiler
  work and can diverge from the original failure's context; it was avoided by
  preserving the actual failed attempt's facts.
- Retain the failed instruction and distinguish whole-function proofs. This
  needs modest emitter/reporting work, preserves Linux code and existing
  exception, CPU and atomic contracts, and fits [P2/P4/P9](../../docs/design.md).
  Prefix-aware meaning remains necessary: an opcode alone does not describe
  LOCK atomicity. The host comparison establishes unchanged output, not stock
  acceptance, runtime speed or a fix for the unsupported operation.

## Decision and rule location

The [function emitter](../../tools/componentizer/plan/asm_function_lifter.h),
[inline lifter](../../tools/componentizer/plan/asm_inline_lifter.h) and
[requirement query](../../tools/componentizer/plan/asm_inline_requirements.h)
own refusal metadata and its interpretation. The
[file batch](../../tools/componentizer/plan/asm_file_batch.h) carries the same
facts into WK's assembly report. [Implementation](../../docs/implementation.md)
owns first-failure ranking and expected gain; [CONTRIBUTING.md](../../CONTRIBUTING.md)
keeps diagnostic corrections separate from real compiler/verifier outcomes.

## Notice it early

Use a site with a supported leading instruction and an unsupported later one,
then a site that reaches a whole-function frame or entry-state failure. Confirm
that the former names the real refusal and the latter does not name RET.
Compare output after removing only diagnostic metadata and keep prefix flags.

## Related lessons

[First emitted source-site attribution](first-emitted-failure-attribution.md),
[LOCK prefixes hidden by opcode clusters](opcode-only-clusters-lost-lock-prefix.md),
[instruction rules versus image binding](mc-rule-without-image-binding.md),
[zero-gain probes](zero-gain-probes.md).
