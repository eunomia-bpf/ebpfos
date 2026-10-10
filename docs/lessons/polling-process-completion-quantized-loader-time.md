# Child polling could quantize short loader timing

A coarse polling loop measures the delay before the parent notices child exit as well as the child workload. A short loader measurement can therefore be rounded by the polling period.

## What happened

The August 2 [Spindle comparison plan review](https://github.com/eunomia-bpf/ebpfos/blob/c764e37d/docs/tmp/2026-08-02-spindle-rq2-fuse-comparison-plan-review.md) rejected the inherited 10 ms child polling for a warm loader comparison. The [implementation](https://github.com/eunomia-bpf/ebpfos/blob/82e1fcbc/docs/tmp/2026-08-02-spindle-rq2-fuse-implementation.md) instead timed from before fork through blocking wait4 after pidfd readiness, with transcript parsing and output outside the timer and a separate bounded timeout. This is an identified measurement hazard and source repair, not evidence of a quantified 10 ms error in an executed formal result.

## Root cause

The intended completion event was child exit, but the observer woke only periodically. The review identifies the mismatch without measuring its magnitude.

## Options and trade-offs

Use event-driven completion and collect exact child status/rusage, at modest OS orchestration effort. A shorter polling interval reduces rounding but consumes CPU and can perturb scheduling. Timing in the child measures a narrower interval and excludes launch/reap costs; it must match the claim. None changes Linux source fidelity or stock acceptance, and repaired timing alone is not a speedup.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) own actual matched scope. The historical protocol used non-polling completion for the declared macro interval.

## Notice it early

Compare the polling period with workload duration and retain raw launch samples. State whether fork, scheduling, exit detection and reap belong in the metric.
