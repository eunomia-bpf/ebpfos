# A call's argument registers were declared read-only

An actual embedded BPF call overwrites R1–R5. Declaring its argument registers only as inline-assembly inputs lets LLVM assume their values survive and keep unrelated live values there across the call.

## What happened

On October 11, the [local/locked bit control and extracts](../archive/experiments/u-imports/locked-bits-20261011.md)
found a different boundary error: an inline KOperation proof updated r3, while
native code left its previous value 777. Declaring an LLVM clobber does not
erase the verifier's inline proof state for arbitrary BPF callers. Both the
existing local OR and new LOCK OR returned 777 in initialized stack-only
KVM controls. Clearing r3 in both proof and native code repairs both to zero;
register-only MOVs preserve the actual memory instruction's flags. All 20
final load controls pass and 1,024 separate-native source effects match.
Before/after logs and the missing-sysfs attempt remain compressed under
`results/u-locked-bits-20261011/`; no kernel-object negative executes.

On 2026-10-03 [b1db47dd](https://github.com/eunomia-bpf/ebpfos/commit/b1db47dd) tied each KOperation argument to an unused output and declared the remaining argument registers clobbered. The [whole register-contract record](https://github.com/eunomia-bpf/ebpfos/blob/b1db47dd/archive/experiments/p-planner/BUSYBOX-KOP-ARG-CLOBBERS.md) contrasts an LLVM 18 fixture using live R2 after the old call with corrected code saving that value in R6 first. Raw: `results/p-kop-arg-clobber-20261003/fixture/`. A paired complete 993-root round remained 225 compiled/76 stock-admitted in six real four-vCPU KVM batches, with no gained or lost verdicts. Raw: `results/p-kop-arg-clobber-20261003/full/`. Those loads did not establish execution of the copied Linux bodies or composed replacement.

## Existing instruction inputs, 2026-10-16

The [bit-update input contract and CSVs](../experiments/p-asm-files/bit-argument-preservation-20261016/analysis.md)
find the opposite overstatement for existing inline bit instructions: their
expanded proofs and native recipes both preserve R1/R2. The compiler now
retains those inputs for all seven update recipes; ordinary calls and other
instruction families keep their conservative clobbers. R0 and R3–R5 retain
their existing result/scratch contracts, including the native zero writes
that match visible proof state. No kernel/proof/native template changes.
One eight-recipe KVM family retains 32,780 complete native comparisons with
zero differences; the JIT drops six copies (147→141 instructions, 566→548
bytes). Both unbounded-index controls still refuse. The selected scheduler
initializer emits identical BPF; its apparent duplicate-counter cost also
survives neither LLVM cleanup nor paired codegen, so that candidate is
removed. Raw `results/p-loop-counter-reuse-20261016/` retains both diagnoses;
original scheduler admission remains WK's measurement.

The [TZCNT input check/CSVs](../experiments/p-asm-files/tzcnt-input-preservation-20261016/analysis.md)
extends input preservation to the existing unary TZCNT proof/native pair.
R1 remains untouched; all scratch clobbers remain. One family matches32,780
KVM/native results and removes four copies plus a save/restore (64→58 JIT
instructions). All50 retained touched scheduler originals emit, with one
slot removed and no size increase; all11 previously admitted bodies retain
identical text. Allowing the also-preserved R4/R5 instead grows eight bodies
and six aggregate slots through allocation changes, so that candidate is
withdrawn. A more exact clobber set alone does not establish better machine
code. Whole-image admission and original execution stay unclaimed. Raw
`results/p-tzcnt-input-20261016/` retains both variants.

## Root cause

The record directly identifies an incomplete inline-assembly register contract. Inference: LLVM allocation obeyed the declared read-only inputs while the actual call invalidated those registers.

## Options and trade-offs

Read-only inputs are simple and incorrect for a clobbering call. Tied outputs and explicit remaining clobbers let LLVM save genuinely live values at register-allocation and possible spill cost. Manually reserving registers everywhere wastes resources and still needs an exact call convention; repairing emitted bytecode would conceal the compiler bug. Preserving Linux values requires the compiler contract to describe the actual machine effect, followed by unchanged stock verification. Today's single-instruction KOperations still need faithful operands/clobbers; the native effect wrappers used then are retired. Unchanged admission totals do not excuse wrong emitted code, and this fixture measured no performance benefit.

## Decision and rule location

The default lowering retains all argument-register clobbers; the existing bit-update instruction family retains inputs only because both its proof and native recipe preserve them. [Design Compilation and KOperations](../../docs/design.md) owns faithful machine lowering; [AGENTS.md Safety invariant](../../AGENTS.md) forbids bytecode repairs that hide structure or weakened verifier rules. General closure-complete source execution remains open.

## Notice it early

Keep a value live in an argument register across a generated call and inspect the emitted use afterwards. Verify the full call convention, including non-argument clobbers, rather than only the callee's scalar prototype.
