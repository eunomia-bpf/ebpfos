# A producer's queue flush does not join work it creates elsewhere

In the [64-case native KVM prototype](../../experiments/proto/release-work-descendant/README.md),
a final file release queued a parent work item. During its join the parent
queued a distinct child item on a separate queue. Both `flush_work(parent)`
and `flush_workqueue(parent_queue)` returned while the child still owned a
real object reference, pending or sleeping. Parent joins took
45.510–285.980 us including fixture coordination; they did not encompass
child execution. This extends the previous final-release experiment to a
registration made by its resulting work, and tests whole-parent-queue scope.

The [analysis](../../experiments/proto/release-work-descendant/analysis.md) and
[CSV](../../experiments/proto/release-work-descendant/measurements.csv) cite
`results/px1-release-work-descendant-20261010a/`. Separate child cleanup ran
48 bodies and cancelled 16 pending ones, then left only the control reference.
Both callback fields still held native addresses until storage was freed;
all 64 objects were freed and the module unloaded.

Finishing a producer establishes that it can no longer emit registrations
in this fixture; it does not settle registrations it already emitted into
another queue. The compiled runtime's effect ledger must include those new
effects and drain or reverse them separately before retiring their code.
This is a bounded native observation with distinct work items and no racing
producer after the parent join. It is not the earlier overlapping execution
of one migrated work item, a generic teardown implementation, or a proof for
unbounded registration chains. Native text remained resident throughout.
