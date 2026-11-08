# A scalar select cannot become a branch without preserving poison semantics

A compiler can replace scalar choices with branches to reduce register pressure, but LLVM gives a poison select condition and a poison branch condition different behavior. Introducing immediate undefined behavior where the original only produced a poison value would violate the lowering's semantic contract.

## What happened

On 2026-10-10 [72ceeb15](https://github.com/eunomia-bpf/ebpfos/commit/72ceeb15) added [constant scalar switches](../../tools/componentizer/idioms/constant_scalar_switches.cpp) to repair a SHA code-generation stack regression. Both linear selections and arithmetic bit-mask trees use one frozen selector before emitting branches. The [analysis and CSV](../archive/experiments/u-imports/sha-stack-regression-20261010.md) retain the pass isolation and 128 matching separate native/BPF full-width scalar outputs. Raw is `results/u-sha-stack-regression-20261010.tar.gz`, including the actual plugin snapshots, control IR/objects and failure logs.

The source comment explains the poison distinction and the use of `CreateFreeze`. This is a semantic obligation identified in the repair, not an observed poison-input miscompilation or a KVM test of LLVM undefined behavior. Original SHA admission remains unmeasured; defined scalar cases do not prove the transformation for every IR input.

## Root cause

The representation change moves a condition from value selection to control flow. A poison select condition propagates a poison result, whereas branching on poison introduces immediate undefined behavior. Inference: omitting the freeze could make the repair unsound for such IR; the recorded pass avoids that hazard rather than demonstrating a failing poison run.

## Options and trade-offs

Keeping selections preserves their existing IR semantics but retains the measured frame failure. Proving the selector always defined could permit branching without freezing, at extra analysis effort and reduced applicability. Freezing once leaves defined values unchanged and chooses a defined value for poison/undefined inputs, providing a refinement rather than equality of undefined behavior; it enables the generic integer repair. Branches add code and potential runtime cost, with speed unmeasured. Pointer selections are excluded, so the repair grants no storage or dereference authority. These choices fit [Design P2–P4](../../docs/design.md) and keep stock verifier semantics unchanged; verifier admission cannot prove LLVM poison preservation.

## Decision and rule location

[The scalar-switch pass](../../tools/componentizer/idioms/constant_scalar_switches.cpp) owns selector freezing and case/default construction. [Design P4](../../docs/design.md) owns faithful lowering. The existing pass rule is documented here without adding a runtime check or product admission gate.

## Notice it early

The [October 13 typed-reader control/CSV](../../experiments/v-verifier/READ-ONLY-OBJECT-ARGUMENTS-20261013.md)
first selects a stack pointer or NULL. LLVM 18 emits a negated Boolean mask
ANDed with the pointer; KVM rejects at 27 processed instructions with
`R7 bitwise operator &= on pointer prohibited`. That backend stop is separate
from argument typing. The fixed-topology control isolates typed reads; the
failed object and serial remain in its compressed raw, with no BPF execution.

The [SC caller-path control/CSV](../archive/experiments/sc-static-calls/CALLER-PATH-SPANS-20261011.md)
keeps a frozen selector unconstrained while checking private input/edge
correlations. Its initial C++ control build fails because LLVM 18's
`IRBuilder::CreateFreeze` returns `Value *`, whose API has no
`eraseFromParent`. Casting the known nonconstant result to `Instruction`
repairs that test mutation; the failed build/source remain in
`results/sc-caller-guards-20261011.tar.gz`. A builder-produced value is not
automatically an instruction, and a freeze's defined result still does not
inherit a possibly poison operand's finite alternatives.

When moving computations into control flow, compare the source IR's poison/undefined behavior, not only defined numeric outputs. Inspect whether one frozen selector is shared by the new branches; retain default, full-width and duplicate-key priority. Report defined differential coverage separately from the semantic argument.

## Related lessons

[Scalar mux frame pressure](constant-scalar-mux-live-values.md), [dominance and self-use](dominance-self-use-control.md), [table bounds](immutable-table-bounds.md), [semantic negative controls](optimization-shape-versus-semantic-negative-control.md).

## October 11: freezing a selection does not preserve its finite arms

The [SC finite-offset repair/CSV](../archive/experiments/sc-static-calls/FROZEN-FIELD-OFFSETS-20261011.md)
reproduces another consequence of the same LLVM semantics. Given
`freeze (select condition, 0, 8)`, a possibly poison condition can make the
freeze choose any integer. Enumerating only 0 and 8 incorrectly recovers a
native pointer-field type. The baseline C++ boundary control exits 1 with
`frozen poison selector supplied a finite native field set`; this is an
observed compiler-analysis failure, not a guest execution of poison inputs.
The repaired finite-field walk traverses a freeze only when LLVM proves its
operand neither undef nor poison. A noundef condition, or a condition frozen
before the selection, retains the finite offsets. Otherwise the type stays
unknown; no executable check or verifier permission is added.
Raw `results/sc-native-members-20261011.tar.gz` retains the failed baseline,
corrected controls and scoped canonical/prepared checks. The previously
recovered allocator store remains recovered, without admission credit.
Check where the freeze occurs before transferring a finite value set; a
defined freeze result does not prove that its operand's alternatives bound it.

The [callable address-bit repair/CSV](../archive/experiments/sc-static-calls/FROZEN-CALL-VALUES-20261011.md)
repeats the same trap in the shared callable-value walk. Freezing a possibly
poison selection of integer function addresses does not bound the result to
those functions. The baseline compiler control fails with `frozen poison
address bits supplied a closed callable value set`. The repaired walk keeps
known producers and an unknown value, including through nested selections;
defined selectors and actual constants retain finite alternatives. Raw
`results/sc-core-field-effects-20261011.tar.gz` retains the failing baseline,
five boundary cases, both compiler suites and unchanged scoped core effects.
This is a compiler-analysis correction, with no guest execution or admission
gain established.

The [private reader-state control/CSV](../../experiments/v-verifier/PRIVATE-INTEGER-STATE-20261013.md)
repeats the stack-pointer/NULL selection failure: LLVM18 emits a pointer mask,
and KVM rejects `R2 bitwise operator &= on pointer prohibited` at24 processed
instructions, before any BPF case executes. The actual load returns `-EACCES`;
the guest reports `V_SCALAR_RC=1`, despite the controller's generic incomplete
message. Fixed input buffers and source predicates on their reads isolate the
state-transport rule;2,048 final separate-native pairs match. The pointer-select
lowering remains unresolved. Both topologies and raw failures are retained in
`results/v-private-integer-state-20261013/`.

## October16: a duplicated arithmetic input needs a shared undef choice

The [PX2 quotient-correction prototype](../experiments/proto/archive/performance/sched-correction-product-reuse/analysis.md)
extends the same LLVM semantic obligation to distribution. Replacing
`(x-1)*y` with `x*y-y` duplicates y: for x1/y undef the original must return0,
while independent undef uses can produce another result. LLVM18's optimized
control returns0 for original/final and undef for the deliberately broken
no-freeze variant; this is a compiler diagnostic, not Linux poison execution.
The first source-input KVM dump is retained as withdrawn generic compiler
evidence, not promoted by its defined-input results.

Freeze only the repeated factor once unless LLVM already proves it defined;
x has one replacement use and needs no extra freeze. A correct conservative
two-input freeze emits367 instructions/ten slots; factor-only freeze emits362/
nine slots on the same source. Do not copy nuw/nsw to a product speculated
across its guard. Fourteen compiler controls/1.4million host comparisons and
separate native/BPF65,536-record arithmetic runs retain their different scopes.
The [semantic control CSV](../experiments/proto/archive/performance/sched-correction-product-reuse/undef-control.csv)
and raw `results/proto-sched-correction-product-reuse-20261016-01/` retain the
initial variant, repair and exact emitted-code differences. No verifier check
or limit changes, scheduler-state differential or timing claim follows.

## October16: an admitted body can still contain an undefined branch

RT's [BusyBox linking step](../../experiments/rt-live/busybox-link-analysis.md)
finds literal `br i1 poison` and a poison native-call argument already in WK's
retained `d_lru_del` input. Entry ABI compatibility and BPF admission both pass;
a real BusyBox caller reaches the stock JIT's invalid-op path after the body
has changed dentry/per-CPU state. The guest faults and cannot complete rollback.
This is a real execution failure, unlike the earlier hypothetical selector
obligation. Its serial, original/final IR and machine-code bytes stay in
`results/rt-busybox-link-20261016-01/`; no successful differential or activation
count is inferred from that guest.

The existing component library audit now reports explicit poison/undef control
operands and noundef call arguments, propagating refusals through ordinary
compiled callers. It rejects both d_lru helpers in this source set while all140
preceding entries pass the same check. Defined variable branches, potentially
unused optional arguments and aggregate construction with overwritten poison
fields remain controls. This diagnoses the invalid lowered input; it neither
chooses an arbitrary branch nor repairs its missing original computation. P/U/V/WK
must repair the checked-use lowering before those inputs can be linked.
The actual declaration marks the fourth `list_lru_del` argument `readnone`/
`ebpfos.address.value=unused`; that poison argument is not itself a noundef
violation. Consuming it in a generated branch is the observed defect. No verifier
rule, budget, runtime branch or per-call instrumentation is added. Defined
inputs and this finite sink check do not prove the absence of other LLVM UB.
