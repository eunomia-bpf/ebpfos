# A producer's queue flush does not join work it creates elsewhere

Joining a producer does not join work it already registered on another queue.
That descendant can retain a real reference and callback address after its
producer has finished. [Evidence](../../experiments/proto/archive/runtime/release-work-descendant/analysis.md).

## What happened

On 2026-10-10, [a5ac96e8](https://github.com/eunomia-bpf/ebpfos/commit/a5ac96e8f7b9ab14203fab92a2137a563af16ce1)
published the experiment below.

In the [64-case native KVM prototype](../../experiments/proto/archive/runtime/release-work-descendant/README.md),
a final file release queued a parent work item. During its join the parent
queued a distinct child item on a separate queue. Both `flush_work(parent)`
and `flush_workqueue(parent_queue)` returned while the child still owned a
real object reference, pending or sleeping. Parent joins took
45.510–285.980 us including fixture coordination; they did not encompass
child execution. This extends the previous final-release experiment to a
registration made by its resulting work, and tests whole-parent-queue scope.

The [analysis](../../experiments/proto/archive/runtime/release-work-descendant/analysis.md) and
[CSV](../../experiments/proto/archive/runtime/release-work-descendant/measurements.csv) cite
`results/px1-release-work-descendant-20261010a/`. Separate child cleanup ran
48 bodies and cancelled 16 pending ones, then left only the control reference.
Both callback fields still held native addresses until storage was freed;
all 64 objects were freed and the module unloaded.

## Root cause

Native work joins cover the named work instance or queue, rather than its
causal descendants on another queue. The source explanation is
`kernel/kernel/workqueue.c`; each middle snapshot retains an actual child
reference. [Analysis](../../experiments/proto/archive/runtime/release-work-descendant/analysis.md).

Finishing a producer establishes that it can no longer emit registrations
in this fixture; it does not settle registrations it already emitted into
another queue. The compiled runtime's effect ledger must include those new
effects and drain or reverse them separately before retiring their code.
This is a bounded native observation with distinct work items and no racing
producer after the parent join. It is not the earlier overlapping execution
of one migrated work item, a generic teardown implementation, or a proof for
unbounded registration chains. Native text remained resident throughout.

## Options and trade-offs

Joining only the producer is cheap but misses the child. Flushing its whole
queue covers more work at additional scheduling cost, yet still misses another
queue. Tracking and draining actual descendant registrations costs bookkeeping
and may extend replacement latency; it preserves Linux's asynchronous effects
and the [design's effect ledger](../../docs/design.md). Cancel can skip a pending child,
while running cancel must join its body; the fixture's 16 pending cancellations
and 48 executions retain that distinction. Arbitrary cancellation would lose
effects. These timings include coordination and holds, not product costs.
[Measured alternatives](../../experiments/proto/archive/runtime/release-work-descendant/analysis.md).

## Decision and rule location

[Design Runtime/effects](../../docs/design.md) owns the compiled ledger and lifetime
obligation; the [prototype](../../experiments/proto/archive/runtime/release-work-descendant/README.md)
supplies evidence, with no verifier change or implemented runtime fix.

## Notice it early

Observe registrations, real references and stored callbacks after each join,
including work on another queue. Separate body markers from the native join
that establishes return. The [CSV](../../experiments/proto/archive/runtime/release-work-descendant/measurements.csv)
retains both and all 64 final object frees.

## Related lessons

[Deferred release](px1-deferred-release-work.md), [queue join scope](delayed-work-and-queue-retirement.md#px1-workqueue-join-scope),
[sleeping notifiers](px1-notifier-sleeping-unregister.md).
