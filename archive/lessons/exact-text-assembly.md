# Assembly spelling is not an instruction semantics

Lowering inline assembly by matching exact strings makes equivalent spellings separate cases and misses semantic differences in widths, operands, flags and metadata.

## What happened

The original [lessons snapshot](../history/2026-10-10-lessons-review.md) records gains of 0–3 functions per exact-text rule. The [P planner archive](../history/2026-10-10-p-planner-rounds.md) documents 2026-10-03–06 MC opcode/operand families and removal of old bit-count and exact OR32/PAUSE fallback branches. [02a00b9](https://github.com/eunomia-bpf/ebpfos/commit/02a00b9) had shown x86 IR reaching the BPF backend was insufficient; [the abandoned-path record](../history/2026-10-01-abandoned-paths.md) preserves that failure. LLVM MC lifting, rather than spelling tables, is specified in [design P1](../../docs/design.md).

The [September 8 pointer-storage review](https://github.com/eunomia-bpf/ebpfos/blob/bb76099c/results/llvm-percpu-pointer-execution-20260908-v68b/review.md) records an earlier unrecognized form: the v68 fixture’s typed memory-operand GS read failed before VM execution. Support for that form was added; production LLVM lowering and Clang 19 then stored/loaded two distinct pointer values in a real four-vCPU KVM diagnostic, without dereferencing them. The final corrected operation bytes matched the executed fixture and no new full compiler KVM success was claimed. The record identifies the missing operand form, but does not give the exact parser branch or establish a spelling-only cause. It supplies concrete operand-coverage evidence for the general lesson: acceptance of one GS-read form does not establish all actual source forms, pointer authority or performance.

## Root cause

The 2026-10-12 [protected-CALL compiler check/CSV](../../experiments/p-asm-files/protected-call-20261012.md)
records an LLVM 18 BPF encoding trap. Splitting a label-relative branch into
`.byte`, `.short` and `.long` emits an incorrect offset/immediate, while one
packed `.8byte` expression emits the intended ordinary branch and leaves the
real CALL relocation intact. LLVM also merges identical recovery blocks,
placing one behind its CALL. A forward MAY_GOTO to an ordinary local JA stub
preserves both verifier-visible successors independent of that block layout.
Raw: `results/p-protected-call-20261012/encoding/` and `family-merged/`.

Inference: matching syntax treated the source spelling as the contract. The machine instruction and its constraints, memory effects, condition codes and kernel section conventions are the contract.

The [October 10 encoded-refusal report/CSV](../../experiments/p-asm-files/encoded-refusals-20261010.csv), raw `results/p-encoded-refusals-20261010.tar.gz` (expanded `results/p-encoded-refusals-20261010/`), records a distinct diagnostic trap. Linux writes TPAUSE and XSHA256 as byte directives. The LLVM 18 recording streamer sees data, while the assembled-object disassembler identifies both opcodes and the lifting attempt records their unsupported effects. Re-parsing the template for a residual diagnostic lost that result and reported a generic parse failure. The diagnostic now keeps the failed decoder/lifter result when the second parser reports no instructions; it matches no assembly text and grants no lowering. Seven host methods cover encoded instructions, truncated bytes, entry-state failures and existing prefix/refusal behavior. Scoped checks of both original bodies leave intermediate IR byte-identical and both uncompiled. No new KVM execution or admission follows; the instruction effects remain unresolved.

On 2026-10-11 the residual exception query read original section bytes after
the lifter had selected configured alternatives. In the exact canonical
`_copy_from_user`, FSRM feature 580 is false: the NOT-feature alternative
replaces MOVSB with a CALL. The decoder refused the CALL's type-3 exception
entry, but the report named MOVSB and a missing register binding. Propagating
the configured opcode and failed lifting attempt fixes the diagnosis; it
does not discard that exception entry or grant call/stack semantics.
[Analysis/CSV](../../experiments/p-asm-files/BATCH.md), raw
`results/p-configured-refusal-20261011.tar.gz`, retain the two failing baseline
controls, nine passing candidate controls, both feature arms and a missing
feature, descriptor failure, three REP controls and the legacy diagnostic.
The original unit differs only in one refusal metadata string. No new KVM,
instruction semantics or admission gain follows. Diagnose the selected
instruction before assigning a family repair; original section bytes are
not necessarily the code Linux executes.

On 2026-10-11 LLVM 18 named the 32-bit FS-base read `RDFSBASE`, while its 64-bit form was `RDFSBASE64`; `RDFSBASE32` was only the recipe identifier. The first width control therefore left the 32-bit source unlowered. The corrected MC dispatch passes both width controls and retains missing-binding/nonvolatile/prefix refusals. Evidence: `results/p-fsbase-20261011.tar.gz`, `host-controls.log`, `host-controls-final.log`, and the generated opcode manifest; [short analysis/CSV](../../experiments/p-asm-files/BATCH.md).

## Options and trade-offs

Exact rules are cheap for one fixture but expensive across Linux and brittle under compiler or source changes. Passing x86 assembly unchanged to LLVM BPF fails at register constraints and instruction selection. MC decoding and generic IR lowering require register/flag modeling and section interpretation; they preserve native semantics and feed ordinary BPF forms or single-instruction KOperations. Admission and speed still need measurement by family and full-image impact.

## Decision and rule location

[Design Compilation](../../docs/design.md) chooses LLVM MC and interpretation of kernel section conventions; KOperations cover instructions without an eBPF meaning. Product rules are generic, with no per-function cases.

## Notice it early

Before adding a spelling rule, enumerate the opcode family, operand widths, flags, addresses and relocations. Compare native and lifted execution, then check the affected WK rows.

## Related lessons

[assembly backend residue](assembly-backend-residue.md), [explicit relocations](explicit-relocations.md), [machine flags and atomicity](machine-flags-and-atomicity.md).

## Unused constraints and output spills, 2026-10-11

SC's [timekeeping analysis/CSV](../archive/experiments/sc-static-calls/CLOCK-CONSTRAINT-EFFECTS-20261011.md)
retains the actual LLVM constraint inspector in
`results/sc-clock-constraint-effects-20261011/constraints.log` (later archived).
LLVM 18 parses `=*rm` as separate `[r][m]` codes; the first candidate looked
for `[rm]` and left all eight writers unchanged. The corrected MC analysis
requires operand-independent expansion and a complete memory-free stream,
then retains complete `elementtype` loads/output spills for either backend
choice. An empty template alone does not justify discarding its output
storage. Seven actual timekeeping bodies lose eight false callback writers
with identical IR; callback, overrun and incomplete-width controls retain
unknown effects. This is host effect analysis, with no KVM or admission credit.


## Late register outputs and memory operand roles, 2026-10-11

V's [late-output ABI analysis/CSV](../../experiments/v-verifier/LATE-OUTPUT-ABI-20261011.md),
raw `results/v-late-output-abi-20261011/raw.tar.gz`, records two constraint traps.
A non-early-clobber, untied register output can share an input memory address;
its fault recovery preserves that actual incoming register. An indirect
memory **output** address stays live after the register write and cannot
share it. The first candidate broke the existing random-result/store control;
input-only sharing and a new output-address control repair it. A 64-bit
incoming address also needs `ptrtoint` before selecting an integer recovery
result: the first fast-path control generated an invalid pointer/integer
LLVM select. Both failures remain raw. Six affected host methods pass; the
complete 79-method suite has the same twelve existing failure instances as
baseline, with no candidate-only failure. Four-width bounded reads match
8,192 separate-native KVM pairs across six words; this does not establish
arbitrary-address fault behavior or original-kernel admission.

## Appended returns are not source returns, 2026-10-11

The [user-window step/CSV](../../experiments/p-asm-files/user-window-20261011.md)
initially treated the last decoded RET as its appended wrapper return.
`stac; retq` stops decoding at the source RET and falsely passed that test.
Compare the RET offset with the exact appended symbol instead; the retained
source-return control now refuses. Raw initial/final headers and controls
are under `results/p-user-window-20261011/`; this is a host compiler trap.

## MC flags can omit ignored instruction prefixes, 2026-10-12

The [file-window step/CSV](../../experiments/p-asm-files/file-user-windows-20261012.md)
initially admitted `.byte 0x66; stac`: LLVM 18 MC reported STAC with zero
instruction flags, despite its four-byte extent. Flags alone cannot establish
an unprefixed transition. The shared rule in
`tools/componentizer/plan/asm_user_window_opcode.h` now also requires the exact
three-byte STAC/CLAC extent for file and inline lifting. This conservatively
limits supported encodings; it does not assert different hardware behavior.
Raw `results/p-file-user-windows-20261012/host-controls/report.json` retains the
false positive; `host-controls-shared/controls.json` and
`inline-controls-shared/controls.json.gz` retain corrected prefix refusals.
The final producer emitted the same ELF as the one family KVM differential.

The [CR0/CR4 control-write check/CSV](../../experiments/p-asm-files/control-writes-20261012.md) initially expected an operand-size prefix to reject a 64-bit control-register MOV. LLVM MC decoded the prefixed transfer as `MOV64cr`; the expectation was wrong. Intel's [MOV control-register specification](https://cdrdv2-public.intel.com/868141/253667-089-sdm-vol-2b.pdf) states that 64-bit mode fixes the operand width at 64 bits and ignores `66H`. Corrected host controls and 512 prefixed cases within the 1,024-case native/L1 differential pass. Preserve the failed expectation in raw `results/p-control-writes-20261012/controls/`; do not impose a narrowing rule on an ignored prefix. Illegal control words and #GP delivery remain untested.

## RDPMC prefix decoding, 2026-10-12

The [RDPMC family/CSV](../../experiments/p-asm-files/rdpmc-20261012.md)
retains `host-controls-v1/rep.out.ll`: LLVM 18 decodes the REP-prefixed
instruction as RDPMC with no prefix flag, so testing `MCInst::getFlags()`
alone admitted a form the new rule had not reviewed. The tested candidate also
checks the two-byte decoded extent of bare RDPMC. It is withdrawn under the
updated native-set plan before any KVM; no production rule is published. Seven host controls cover
bare, missing binding, nonvolatile, LOCK, REP, operand-size and address-size
forms. This records a decoder fact and conservative refusal; no prefixed
instruction execution or source misbehavior is claimed. Raw:
`results/p-rdpmc-20261012/`.

SC's [retention-symbol check/CSV](../archive/experiments/sc-static-calls/RETENTION-SYMBOLS-20261013.md)
initially sends a one-byte raw x86 source stream to LLVM 18 BPF object emission;
it aborts with `unable to write nop sequence of 7 bytes`. Source-reference
inspection does not discharge assembly lowering. That case now checks only
unchanged source IR; separate assembly-free cases check native FUNC BTF and
call relocations. The initial failure remains in the compressed evidence.

The [scheduler loop check/CSVs](../archive/experiments/u-imports/scheduler-loops-20261015/analysis.md)
initially emitted stock BPF `may_goto` before `p-x86-require-lowered`; nine
candidates then correctly refused with `MC instruction parse failed` because
that check still interprets unclassified assembly as source x86. The final
compiler emits its BPF escape after the unchanged source-assembly check.
Twenty final KVM loads admit the complete eight-function loop group and retain
two controls. A separate40,000-instruction MC check uses a32-bit escape
trampoline rather than truncating a16-bit displacement. Neither phase order
nor the emitted opcode grants a bound, pointer fact or verifier exemption.
Raw failed preparation and both loaded candidates remain in
`results/u-scheduler-loop-bounds-20261015/`. The [October19 entry-replay class/CSVs](../experiments/p-asm-files/checked-loop-replay-20261019/analysis.md) reproduces the same format mix-up on retained BPF inputs:15 of26 entry candidates decode their stock escape as x86 ADD32mr. O2 also merges the empty continuation,so the old pre-optimization CFG recognizer no longer suffices;reapplying the producer duplicates groups_search's two escapes into four. The shared exact emitted-branch recognizer now handles optimized backedges in the producer,lifter and closure audit,retaining all21 branches in15 terminal units without duplicates. A first candidate incorrectly accepts source-x86 bytes,and another clears a failed x86 prefix on retry;both failed host negatives remain in raw and the final rule preserves those refusals. Final KVM recovers14 scoped body/complete admissions,links4 together and adds3 names;calls0 and source equivalence remain unproved.

The [C6 native-sequence encoding experiment](../../experiments/p-compiler/c6/analysis.md)
finds the same dialect boundary in the opposite direction: the late source-asm
carrier also sees BPF narrow-result masks inserted by earlier ELF preparation.
Mark those masks as `bpf.asm`, including masks that already exist, and retain
the structured KOperation/protected-call descriptions. Data directives such as
`.8byte` are accepted by both assemblers and cannot identify the dialect.
An explicitly tagged BPF escape and an empty BPF r8 read remain ordinary BPF in
the encoding controls. These are host object checks, with no execution credit.
