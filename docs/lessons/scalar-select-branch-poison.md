# A scalar select cannot become a branch without preserving poison semantics

A compiler can replace scalar choices with branches to reduce register pressure, but LLVM gives a poison select condition and a poison branch condition different behavior. Introducing immediate undefined behavior where the original only produced a poison value would violate the lowering's semantic contract.

## What happened

On 2026-10-10 [72ceeb15](https://github.com/eunomia-bpf/ebpfos/commit/72ceeb15) added [constant scalar switches](../../tools/componentizer/idioms/constant_scalar_switches.cpp) to repair a SHA code-generation stack regression. Both linear selections and arithmetic bit-mask trees use one frozen selector before emitting branches. The [analysis and CSV](../../experiments/u-imports/sha-stack-regression-20261010.md) retain the pass isolation and 128 matching separate native/BPF full-width scalar outputs. Raw is `results/u-sha-stack-regression-20261010.tar.gz`, including the actual plugin snapshots, control IR/objects and failure logs.

The source comment explains the poison distinction and the use of `CreateFreeze`. This is a semantic obligation identified in the repair, not an observed poison-input miscompilation or a KVM test of LLVM undefined behavior. Original SHA admission remains unmeasured; defined scalar cases do not prove the transformation for every IR input.

## Root cause

The representation change moves a condition from value selection to control flow. A poison select condition propagates a poison result, whereas branching on poison introduces immediate undefined behavior. Inference: omitting the freeze could make the repair unsound for such IR; the recorded pass avoids that hazard rather than demonstrating a failing poison run.

## Options and trade-offs

Keeping selections preserves their existing IR semantics but retains the measured frame failure. Proving the selector always defined could permit branching without freezing, at extra analysis effort and reduced applicability. Freezing once leaves defined values unchanged and chooses a defined value for poison/undefined inputs, providing a refinement rather than equality of undefined behavior; it enables the generic integer repair. Branches add code and potential runtime cost, with speed unmeasured. Pointer selections are excluded, so the repair grants no storage or dereference authority. These choices fit [Design P2–P4](../design.md) and keep stock verifier semantics unchanged; verifier admission cannot prove LLVM poison preservation.

## Decision and rule location

[The scalar-switch pass](../../tools/componentizer/idioms/constant_scalar_switches.cpp) owns selector freezing and case/default construction. [Design P4](../design.md) owns faithful lowering. The existing pass rule is documented here without adding a runtime check or product admission gate.

## Notice it early

When moving computations into control flow, compare the source IR's poison/undefined behavior, not only defined numeric outputs. Inspect whether one frozen selector is shared by the new branches; retain default, full-width and duplicate-key priority. Report defined differential coverage separately from the semantic argument.

## Related lessons

[Scalar mux frame pressure](constant-scalar-mux-live-values.md), [dominance and self-use](dominance-self-use-control.md), [table bounds](immutable-table-bounds.md), [semantic negative controls](optimization-shape-versus-semantic-negative-control.md).
