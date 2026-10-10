# Trace shutdown raced with a marked writer operation

Stopping instrumentation while the measured writer continues can leave an update in the raw trace without its required association markers. A valid operation then looks like malformed history.

## What happened

The July 31 [third follow-up review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-31-rq3-concurrent-target-lifetime-implementation-review.md) found a window after marker generation was disabled but before tracing_on was cleared. A writer could enter an unmarked control write while update probes remained active. The repair serialized each complete writer operation and trace shutdown with one publication-cell mutex, removed probes before releasing the writer, and published an abort flag if stopping tracing failed. Host builds and 27 analyzer tests passed; this review admitted a later preflight, not a runtime result.

## Root cause

Two parts of the observer lifecycle changed independently while the writer could interleave. The report gives the exact shutdown window.

## Options and trade-offs

Serializing the observer transition with complete operations gives each update a consistent observation mode at locking effort and perturbation cost. Stopping the workload first is simpler but changes the measured schedule. Tolerating arbitrary unmarked events weakens the history evidence. The historical mutex protects instrumentation, not a new Linux policy or verifier rule; neither its host validation nor its trace proves race freedom or uninstrumented performance.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) owns bounded observations; [design Measurement](../design.md) separates actual compiled execution from diagnostic instrumentation. The historical stop path was repaired. Current replacement safety still requires the compiled runtime and its actual synchronization obligations.

## Notice it early

Enumerate writer interleavings at every shutdown step. Inject trace-stop failure and require the writer to see abort before another control operation.
