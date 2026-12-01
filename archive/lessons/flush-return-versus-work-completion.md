# A flush Boolean did not say whether the work completed

An API's Boolean can describe whether it waited rather than whether the required work has completed. Requiring true can reject a valid short execution that finishes before the flushing path needs to wait.

## What happened

On 2026-10-10 [4b08de37](https://github.com/eunomia-bpf/ebpfos/commit/4b08de37) records two successful 24-case native delayed-work KVM runs. Run a expected `flush_delayed_work` to return true; source inspection found that the underlying work-flush Boolean says whether it waited. The published control removes that expectation and retains exactly-once completion and the original tag. Run b repeats the experiment after this assertion change.

Both runs actually return true in all six delayed-flush cases; no false-return failure was observed. The possible false rejection is inferred from the API implementation. [Analysis](../../experiments/proto/archive/runtime/delayed-work-retirement/analysis.md), [initial CSV](../../experiments/proto/archive/runtime/delayed-work-retirement/measurements-a.csv), [final CSV](../../experiments/proto/archive/runtime/delayed-work-retirement/measurements.csv), and raw `results/px1-delayed-work-retirement-20261010a/` / `...b/` retain both controls and the old source. Neither run compiles or executes eBPF; this workstream did not rerun them.

## Root cause

The oracle equated a waited flag with the source completion guarantee. A newly submitted short body can already have finished before the flush looks for an active worker. The actual completion and retained payload are separate observations.

## Options and trade-offs

Requiring true is simple but imposes a guarantee the API does not provide. Delaying the body to force a wait would change the control rather than repair the contract. Checking the actual joined completion and tag costs explicit oracle state and preserves the source semantics. Keep the return value as data without treating it as a universal success flag. This fits [Design P4/Measurement](../../docs/design.md), changes no stock checking or product path and measures no performance improvement.

## Decision and rule location

[The native prototype](../../experiments/proto/archive/runtime/delayed-work-retirement/probe.c) owns its corrected assertion. [Linux workqueue.c](../../kernel/kernel/workqueue.c) owns the API result contract; [CONTRIBUTING.md](../../CONTRIBUTING.md) requires that inferred and executed results remain distinct.

## Notice it early

Read an API's exact return contract before using it as a verdict. Observe joined work completion, actual entries and payload independently of a waited/queued Boolean. Retain a source-based correction without claiming an unobserved failing schedule.

## Related lessons

[Delayed timer stage](delayed-work-and-queue-retirement.md#px1-delayed-work-timer-stage), [enqueue versus request](delayed-work-and-queue-retirement.md#px1-work-enqueue-not-request), [kernel timer return values](timer-lifetime-and-deadlines.md#px1-kernel-timer-drain-and-shutdown).
