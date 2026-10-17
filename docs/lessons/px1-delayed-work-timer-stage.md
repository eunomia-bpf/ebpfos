# A pending delayed item was absent from the queue flush

Delayed work can retain a callback and destination queue while still waiting on a timer, before it enters the queue. Flushing the queue or embedded work item then misses the pending producer and cannot establish safe queue or code retirement.

## What happened

On 2026-10-10 [4b08de37](https://github.com/eunomia-bpf/ebpfos/commit/4b08de37), the [native KVM prototype](../../experiments/proto/archive/runtime/delayed-work-retirement/README.md)
and [analysis](../../experiments/proto/archive/runtime/delayed-work-retirement/analysis.md)
cite `results/px1-delayed-work-retirement-20261010a/` and
`results/px1-delayed-work-retirement-20261010b/`, with adjacent committed
[initial](../../experiments/proto/archive/runtime/delayed-work-retirement/measurements-a.csv)
and [final](../../experiments/proto/archive/runtime/delayed-work-retirement/measurements.csv)
24-row CSVs. Raw is retained compressed. Both four-vCPU KVM native module
runs passed; neither supplies compiled eBPF admission or execution evidence.

In each run, ordinary queue flushing and embedded work flushing returned
with 12 delayed timers still pending and zero entered old callbacks. All
12 callbacks later executed with their retained tags. Synchronous delayed
cancellation removed six pending instances, with no callback observed during
the subsequent timeout. Delayed-work flush instead executed all six old
bodies immediately, 500 ticks before their original expiry. Final cancellation
and queue destruction joined outstanding execution before storage retirement.

## Root cause

The [Linux workqueue source](../../kernel/kernel/workqueue.c) holds nonzero
delays on a timer containing the destination queue reference. Only timer expiry
submits the work to that queue. The work pending bit covers both stages;
queue flushing cannot account for a producer still outside the queue.
Queue destruction explicitly requires delayed items to be canceled first.
Flushing the delayed item is also a way to join this single non-rearming body,
but it causes the effect to run early instead of dropping it.

## Options and trade-offs

Queue flush is cheap here because the body has not been submitted, but cannot cover its timer stage. Synchronous delayed cancellation drops the pending effect and joins execution; delayed flush runs the effect immediately and joins it. Those choices change whether and when Linux work occurs and cannot be exchanged merely to simplify migration. Following the actual source inverse and producer relationship costs ledger/dependency work while preserving P4/P5. Native timing and these short bodies establish no stock-verifier, compiled-switching or universal latency result.

The runtime's effect ledger needs the complete producer/consumer relationship,
not just a list of pending work flags. Compiler lowering must preserve whether
Linux drops or executes pending effects and when it executes them. This adds
the delayed-timer stage to the [timer/workqueue lesson](px1-timer-shutdown-leaves-work.md)
and [effect removal order](px1-effect-removal-order.md), under
[design Safety/P4/P5](../design.md). No product implementation was changed.

Final-run cancellation took 0.36–0.65 us and delayed flush 71.04–123.13 us,
including clocks and scheduling, with no active old body held at entry.
TSC instability was reported while kvm-clock was selected. These are no latency
bounds. Code/state stayed mapped; external producers, self-rearming, actual
code reclamation, automatic ledger discovery and BTF migration remain untested.

## Decision and rule location

[Linux workqueue.c](../../kernel/kernel/workqueue.c) owns delayed timer submission and destruction prerequisites. [Design Safety/P5](../design.md) owns effect retirement, and [AGENTS.md](../../AGENTS.md) owns bounded native evidence. The separate [flush Boolean lesson](flush-return-versus-work-completion.md) records a corrected source-based oracle assumption; it claims no observed false-return failure.

## Notice it early

Inspect timer pending, work pending, callback entry and destination queue before the removal call. Exercise cancellation and forced execution separately, retaining expiry and actual callback times. Keep the queue and old text valid until the delayed item is canceled or joined; later external producers need their own closure.

## Related lessons

[Timer shutdown leaves work](px1-timer-shutdown-leaves-work.md), [flush return semantics](flush-return-versus-work-completion.md), [effect removal order](px1-effect-removal-order.md), [work generation](px1-work-flush-generations.md).
