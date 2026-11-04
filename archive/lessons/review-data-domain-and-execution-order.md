# Review findings used the wrong data domain and execution state

A review can report a blocker when it mistakes a mask for a count, a per-boot assertion for an aggregate, or a reused variable’s later value for its earlier state. Such findings need source rechecking before implementation or experiments are changed.

## What happened

The August 1 [formal-v1 review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-08-01-semantic-continuation-formal-v1-review.md), Protocol V2 Pre-Formal Review, records two withdrawn blockers: engagement_specs values 2/6/10 were target bitmasks, and the two-identity assertion ran once per boot. The [implementation review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-08-01-semantic-continuation-implementation-review.md) separately withdrew a cleanup blocker after tracing fixture.selected: case directories were created under physical roots before that field was overwritten with logical placeholders. These are explicitly corrected review errors. The same implementation review later missed a real attach/scope error; withdrawal of a false finding did not prove the program correct.

The [whole September 6 blocker review](https://github.com/eunomia-bpf/ebpfos/blob/2c22453f63897fbbb1d607c30f1ec3fa21e32bfe/docs/tmp/20260906-v49-blocker-review.md), removed on [October 1](https://github.com/eunomia-bpf/ebpfos/commit/6c54c861), withdrew a diagnosis that instruction 140577 operated on an arena root rather than an added length. The trace loaded the same map-value immediate into R9 and argument R1 before vscnprintf, then added sign-extended R0 to R9. Resolved IR identified that immediate as `@vpanic.buf`, the callee's return as the scalar, and the missing span as 0..1,023. Raw: `results/upstream-jit-busybox-compiler-20260905-field-traversal-v49/stdout.log`. The arena-root recognizer being attempted also did not compile: a truncated enum and swallowed function signature were recorded. The [corrected handoff](https://github.com/eunomia-bpf/ebpfos/blob/2c22453f63897fbbb1d607c30f1ec3fa21e32bfe/docs/tmp/20260906-continuation-state.md) says the pass was restored to committed source before implementation. Neither correction establishes a new verifier admission. The actual [return-range obligation](callee-return-bounds-before-masking.md) is kept in its own lesson.

## Root cause

The findings interpreted values without their use sites and state without execution order. This diagnosis follows the reviewers’ own rechecks; it does not infer why the reviewers made the mistakes.

The review's recheck establishes the operand-role error: an arena map's total extent was mistaken for the identity of the particular object at its immediate offset, and the pointer base was confused with the returned scalar added to it. It does not establish why the mistaken diagnosis was made. [Whole blocker review](https://github.com/eunomia-bpf/ebpfos/blob/2c22453f63897fbbb1d607c30f1ec3fa21e32bfe/docs/tmp/20260906-v49-blocker-review.md).

## Options and trade-offs

Reconstruct variable state, loop scope and bit operations from actual code, with focused review effort. Accepting every proposed blocker creates unnecessary work or can alter valid Linux behavior. Dismissing review wholesale misses real defects. Small concrete counterexamples can resolve a disputed claim before rerunning a guest. Review supplies neither stock admission nor a performance result, and a GO remains bounded to what was checked.

Following the immediate through the call's actual arguments and resolved IR costs focused compiler review and exposes the right missing fact. Adding a recognizer for the assumed arena-root pattern spends compiler effort on a different problem; a mask/clamp without a source range proof can change Linux accesses. Restoring the interrupted recognizer recovered a compilable starting point, not a demonstrated semantic fix. The corrected approach fits [Design P2/P3/P4](../../docs/design.md) and unchanged stock rules, with no measured performance benefit. [Historical review and handoff](https://github.com/eunomia-bpf/ebpfos/blob/2c22453f63897fbbb1d607c30f1ec3fa21e32bfe/docs/tmp/20260906-continuation-state.md).

## Decision and rule location

[AGENTS.md Execution evidence and Rule hygiene](../../AGENTS.md) owns factual bounded review; [design Measurement](../../docs/design.md) owns independent semantic outcomes. Historical reviewers withdrew the false findings and retained real failures. Current compiler decisions need their actual source and measured failure cluster.

## Notice it early

Write the unit and lifetime beside each value. Trace assignments in execution order and locate the exact loop scope before counting rows or changing cleanup.

Write down which register is the pointer base, which is the scalar offset and which argument each value supplies. Map an immediate back to its actual object before inferring a type or range; confirm the failing operation and its branch in emitted instructions and IR. [Trace-based correction](https://github.com/eunomia-bpf/ebpfos/blob/2c22453f63897fbbb1d607c30f1ec3fa21e32bfe/docs/tmp/20260906-v49-blocker-review.md).


The [98-root control setup/CSV](../history/wk-runs/wk-cpu-offset-rule-20261017T041505Z/analysis.md) reuseda Popen variable forits analysisPath afterlaunch,andthenfailed while recording `.pid`. The child wasalreadyrunning:recoverits actualPID fromthe CSV writtenbeforethe failure andcheckits command,insteadofreexecuting setup andduplicating thecontrol. Onlybookkeepingwasrepaired;no compiler/KVM failure oradditionalprocesswasclaimed. The retained initialreader showsthe exactorder.
