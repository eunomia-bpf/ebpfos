# Adding kernel views before the core was admitted

A new capability can be architecturally sound while being premature implementation work. Per-process kernels added concurrency, ownership and versioning obligations before the common kernel closure was admitted.

## What happened

[2b4ae4d7](https://github.com/eunomia-bpf/ebpfos/commit/2b4ae4d7), dated 2026-10-07, added P10, task and object binding points, and three levels of per-process variation. The same day [ce08e6a5](https://github.com/eunomia-bpf/ebpfos/commit/ce08e6a5) put the core first. The [M2 closure history](../m2-closure-measurement-rounds.md) records zero complete subsystem and view-switching executions. [Design Per-process kernels](../../../docs/design.md) retains the goal, while [implementation](../../../docs/implementation.md) defers it.

## Root cause

Inference: a coordinator design extension expanded the proof and test agenda independently of the actual compiler bottleneck. This is a sequencing lesson, not evidence that kernel views are impossible.

## Options and trade-offs

Working on views immediately exposes shared-object and interleaving questions, but consumes effort without making the core admissible. Deleting the goal would simplify scope but discard the intended product capability. Keeping its end-state contract and deferring execution work preserves the design with low ongoing cost. Same-source specialization may preserve semantics; different implementations over shared state need stronger proofs and may change code size or dispatch costs, all still to be measured.

## Decision and rule location

[Implementation Current phase](../2026-10-25-implementation-before-organization.md) defers per-process views until core admission; [design P10](../../../docs/design.md) remains the specification.

## Notice it early

For a scope proposal, identify the already-admitted prerequisite closure and the next measurable compiler result. If none exists, record the obligation briefly and continue the largest current failure cluster.

## Related lessons

[whole image course correction](../../lessons/whole-image-course-correction.md), [switching proof scope](../../lessons/switching-proof-scope.md), [function type safety units](../../lessons/function-type-safety-units.md).
