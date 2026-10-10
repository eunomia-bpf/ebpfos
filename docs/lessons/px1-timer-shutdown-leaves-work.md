# Timer shutdown does not drain its workqueue

The [native KVM prototype](../../experiments/proto/timer-workqueue-shutdown/README.md),
[analysis](../../experiments/proto/timer-workqueue-shutdown/analysis.md) and adjacent
[24-row CSV](../../experiments/proto/timer-workqueue-shutdown/measurements.csv)
cite retained compressed raw output under
`results/px1-timer-workqueue-shutdown-20261010a/`. Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63 ran a native module on four vCPUs;
there is no eBPF admission or execution claim.

In six queued and six sleeping controls, `timer_shutdown_sync` returned with
the old work item still queued or its old body still active. After separate
release and workqueue flush, all 12 bodies executed with their retained tags.
Their attempted timer arms were ignored. In 12 ordinary `timer_delete_sync`
controls, the same work restarted the timer and all 12 future callbacks ran.
Both successful new arms and ignored arms returned zero from `mod_timer`.

The [Linux timer API](../../kernel/kernel/time/timer.c) documents this cycle
and orders synchronous timer shutdown before workqueue destruction. Closing
one producer does not remove references already held by another execution
mechanism: queued work retains an old callback and sleeping work retains old
execution. An effect ledger needs both the timer and the work retirement
obligations. A NULL timer function and an idle timer alone are insufficient.
Ordinary deletion retains reuse behavior and cannot substitute for closing
the work-to-timer restart path during teardown.

Measured flush times were 10.827–15.378 ms, including a deliberate 10 ms hold
and scheduling. Code/state stayed valid until final shutdown, queue destruction
and releaser join. The later timer callback only observed a tag instead of
queueing another generation. No physical reclamation, external producer,
delayed-work retirement, BTF migration or global reference proof was tested.
This extends the [timer drain/shutdown lesson](px1-kernel-timer-drain-and-shutdown.md)
and [work generation lesson](px1-work-flush-generations.md) under
[effect retirement](effect-ledger-retirement.md). The LS-owned index is unchanged.
