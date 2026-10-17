# Timer shutdown does not drain its workqueue

A timer can be shut down while work it previously queued still owns the old callback or executes its body. Closing the timer's future arms therefore does not join outstanding work or authorize retirement of its code and payload.

## What happened

On 2026-10-10 [2dc0a16e](https://github.com/eunomia-bpf/ebpfos/commit/2dc0a16e), the [native KVM prototype](../../experiments/proto/archive/runtime/timer-workqueue-shutdown/README.md),
[analysis](../../experiments/proto/archive/runtime/timer-workqueue-shutdown/analysis.md) and adjacent
[24-row CSV](../../experiments/proto/archive/runtime/timer-workqueue-shutdown/measurements.csv)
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

## Root cause

The [Linux timer API](../../kernel/kernel/time/timer.c) documents this cycle
and orders synchronous timer shutdown before workqueue destruction. Closing
one producer does not remove references already held by another execution
mechanism: queued work retains an old callback and sleeping work retains old
execution. An effect ledger needs both the timer and the work retirement
obligations. A NULL timer function and an idle timer alone are insufficient.
Ordinary deletion retains reuse behavior and cannot substitute for closing
the work-to-timer restart path during teardown.

## Options and trade-offs

Timer shutdown alone closes future timer arms but leaves queued/sleeping work alive. Queue drain alone allows this work to rearm an ordinarily deleted timer. Source-ordered shutdown followed by workqueue destruction closes the measured producer and joins outstanding work, at waiting and dependency-analysis cost. Replacing every reusable deletion with shutdown changes Linux behavior; immediate reclamation changes safety. The control fits [Design P4/P5/Safety](../design.md) as native evidence, without stock admission or compiled runtime performance credit.

Measured flush times were 10.827–15.378 ms, including a deliberate 10 ms hold
and scheduling. Code/state stayed valid until final shutdown, queue destruction
and releaser join. The later timer callback only observed a tag instead of
queueing another generation. No physical reclamation, external producer,
delayed-work retirement, BTF migration or global reference proof was tested.
This extends the [timer drain/shutdown lesson](px1-kernel-timer-drain-and-shutdown.md)
and [work generation lesson](px1-work-flush-generations.md) under
[effect retirement](effect-ledger-retirement.md). No product implementation was changed.

## Decision and rule location

[Linux timer.c](../../kernel/kernel/time/timer.c) and [workqueue.c](../../kernel/kernel/workqueue.c) define source shutdown/destruction ordering. [Design Safety/P5](../design.md) owns effect reversal and whole-call retirement; [AGENTS.md](../../AGENTS.md) owns native/compiled evidence scope. Automatic discovery of every producer remains open.

## Notice it early

Hold an old work body queued or asleep before timer shutdown and inspect its actual state afterward. Compare a later arm's pending flag and delivered callback as well as its return value. A timestamp before the work body's final return is not quiescence; use an actual flush/destruction join while code and storage remain valid.

## Related lessons

[Kernel timer drain/shutdown](px1-kernel-timer-drain-and-shutdown.md), [delayed timer stage](px1-delayed-work-timer-stage.md), [work generations](px1-work-flush-generations.md), [effect removal order](px1-effect-removal-order.md).
