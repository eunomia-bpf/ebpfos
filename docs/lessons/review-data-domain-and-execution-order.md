# Review findings used the wrong data domain and execution state

A review can report a blocker when it mistakes a mask for a count, a per-boot assertion for an aggregate, or a reused variable’s later value for its earlier state. Such findings need source rechecking before implementation or experiments are changed.

## What happened

The August 1 [formal-v1 review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-08-01-semantic-continuation-formal-v1-review.md), Protocol V2 Pre-Formal Review, records two withdrawn blockers: engagement_specs values 2/6/10 were target bitmasks, and the two-identity assertion ran once per boot. The [implementation review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-08-01-semantic-continuation-implementation-review.md) separately withdrew a cleanup blocker after tracing fixture.selected: case directories were created under physical roots before that field was overwritten with logical placeholders. These are explicitly corrected review errors. The same implementation review later missed a real attach/scope error; withdrawal of a false finding did not prove the program correct.

## Root cause

The findings interpreted values without their use sites and state without execution order. This diagnosis follows the reviewers’ own rechecks; it does not infer why the reviewers made the mistakes.

## Options and trade-offs

Reconstruct variable state, loop scope and bit operations from actual code, with focused review effort. Accepting every proposed blocker creates unnecessary work or can alter valid Linux behavior. Dismissing review wholesale misses real defects. Small concrete counterexamples can resolve a disputed claim before rerunning a guest. Review supplies neither stock admission nor a performance result, and a GO remains bounded to what was checked.

## Decision and rule location

[AGENTS.md Execution evidence and Rule hygiene](../../AGENTS.md) owns factual bounded review; [design Measurement](../design.md) owns independent semantic outcomes. Historical reviewers withdrew the false findings and retained real failures. Current compiler decisions need their actual source and measured failure cluster.

## Notice it early

Write the unit and lifetime beside each value. Trace assignments in execution order and locate the exact loop scope before counting rows or changing cleanup.
