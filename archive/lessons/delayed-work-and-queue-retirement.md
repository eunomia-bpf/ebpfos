# Delayed work and queue retirement

These related records were merged on 2026-10-27. Each section retains the original observations, dates, limits and evidence. Rules remain in [CONTRIBUTING.md](../../CONTRIBUTING.md). The [lesson index](../../docs/dev/lessons.md) links to individual records; the [merge record](../history/2026-10-27-lessons-by-topic.md) lists the source files.

<a id="px1-delayed-work-disable-depth"></a>
<a id="px1-delayed-work-disable-depth--a-false-disable-still-acquired-a-hold"></a>
# A false disable still acquired a hold

The Boolean returned by a Linux delayed-work API does not describe every state effect. A false persistent disable can still acquire an exclusion hold, and a false enable can still release one while another hold remains. Treating these values as universal success/failure loses nested ownership and can reopen producers too early or leave an item permanently disabled.

<a id="px1-delayed-work-disable-depth--what-happened"></a>
## What happened

On 2026-10-10 [4234a00d](https://github.com/eunomia-bpf/ebpfos/commit/4234a00d) published
the [native KVM prototype](../../experiments/proto/archive/runtime/delayed-work-disable/README.md),
[analysis](../../experiments/proto/archive/runtime/delayed-work-disable/analysis.md) and adjacent
[36-row CSV](../../experiments/proto/archive/runtime/delayed-work-disable/measurements.csv)
cite retained compressed raw output at
`results/px1-delayed-work-disable-20261010a/`. Four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63 ran the native module; no compiled
eBPF admission or execution was claimed.

Ordinary synchronous cancellation removed/drained the initial delayed-work
instance but accepted all 12 later producer enqueues. Persistent disabling
rejected all 24 later attempts. In 12 nested cases the second disable returned
false because no instance was pending, but still raised the disable count.
Subsequent cancellation preserved both holds. The first enable returned false
and scheduling still rejected; the second returned true and scheduling resumed.
All 54 initial, late or explicitly resumed callbacks retained their tags.

<a id="px1-delayed-work-disable-depth--root-cause"></a>
## Root cause

The [Linux implementation](../../kernel/kernel/workqueue.c) temporarily
disables during synchronous cancellation and releases that temporary hold
after joining the body. Persistent disable keeps its increment regardless of
the returned pending-state boolean. Enable releases one hold and reports
whether any holds remain. Treating a false disable as a failed acquisition
would leave an unbalanced hold; treating one enable as unconditional reopening
would ignore another owner's exclusion.

<a id="px1-delayed-work-disable-depth--options-and-trade-offs"></a>
## Options and trade-offs

Synchronous cancellation joins current work but permits the observed later producer enqueues. Persistent disabling closes this known item's submissions, with bookkeeping and balanced release obligations; nested owners need every acquired hold released exactly once regardless of the pending-state Boolean. Joining or retiring producers separately costs synchronization but covers their captured references. Counting only accepted enqueues is cheaper and misses rejected requests and producer ownership. Replaying canceled deadlines or suppressed requests would require preserving their source meaning and ordering, which this fixture does not implement. The eventual compiled ledger must preserve these Linux state transitions and satisfy unchanged stock context/lifetime rules under [Design P3/P4/P5/Safety](../../docs/design.md). Native API timing does not measure compiled switching performance.

<a id="px1-delayed-work-disable-depth--decision-and-rule-location"></a>
## Decision and rule location

For the runtime's effect ledger, current-instance drain, persistent enqueue
exclusion and producer-reference retirement are separate obligations. A known
disabled item rejected submissions, but its producer still captured queue/item
references and had to be joined before storage retirement. Native code/state
stayed valid throughout. Pending removal cost 0.45–1.81 us; sleeping drain
10.333–12.053 ms included a deliberate 10 ms release hold. These are not
latency bounds. A watchdog remote-CPU timeout limits precision.

The experiment explicitly creates new resume enqueues; it does not preserve
canceled deadlines or rejected requests. No physical reclamation, migration,
multiple-producer proof or automatic ledger discovery was tested. This extends
the [delayed timer-stage lesson](delayed-work-and-queue-retirement.md#px1-delayed-work-timer-stage) and
[enqueue/request lesson](delayed-work-and-queue-retirement.md#px1-work-enqueue-not-request), under
[design Safety/P4/P5](../../docs/design.md), which owns producer/reference retirement. The native diagnostic adds no product lowering or admission rule.

<a id="px1-delayed-work-disable-depth--notice-it-early"></a>
## Notice it early

Test pending and entered bodies, then acquire two holds after the first instance is drained. Check the second disable's Boolean, scheduling after one enable and scheduling after the final enable. Join the producer task before destroying its item/queue even when its submission was rejected. Keep callback completion separate from the final API join.

<a id="px1-delayed-work-disable-depth--related-lessons"></a>
## Related lessons

[Delay modification return contract](px1-mod-delayed-work-return-contract.md), [timer stage](delayed-work-and-queue-retirement.md#px1-delayed-work-timer-stage), [enqueue versus source requests](delayed-work-and-queue-retirement.md#px1-work-enqueue-not-request), [timer shutdown leaves work](delayed-work-and-queue-retirement.md#px1-timer-shutdown-leaves-work), [flush return versus completion](flush-return-versus-work-completion.md).


<a id="px1-delayed-work-timer-stage"></a>
<a id="px1-delayed-work-timer-stage--a-pending-delayed-item-was-absent-from-the-queue-flush"></a>
# A pending delayed item was absent from the queue flush

Delayed work can retain a callback and destination queue while still waiting on a timer, before it enters the queue. Flushing the queue or embedded work item then misses the pending producer and cannot establish safe queue or code retirement.

<a id="px1-delayed-work-timer-stage--what-happened"></a>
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

<a id="px1-delayed-work-timer-stage--root-cause"></a>
## Root cause

The [Linux workqueue source](../../kernel/kernel/workqueue.c) holds nonzero
delays on a timer containing the destination queue reference. Only timer expiry
submits the work to that queue. The work pending bit covers both stages;
queue flushing cannot account for a producer still outside the queue.
Queue destruction explicitly requires delayed items to be canceled first.
Flushing the delayed item is also a way to join this single non-rearming body,
but it causes the effect to run early instead of dropping it.

<a id="px1-delayed-work-timer-stage--options-and-trade-offs"></a>
## Options and trade-offs

Queue flush is cheap here because the body has not been submitted, but cannot cover its timer stage. Synchronous delayed cancellation drops the pending effect and joins execution; delayed flush runs the effect immediately and joins it. Those choices change whether and when Linux work occurs and cannot be exchanged merely to simplify migration. Following the actual source inverse and producer relationship costs ledger/dependency work while preserving P4/P5. Native timing and these short bodies establish no stock-verifier, compiled-switching or universal latency result.

The runtime's effect ledger needs the complete producer/consumer relationship,
not just a list of pending work flags. Compiler lowering must preserve whether
Linux drops or executes pending effects and when it executes them. This adds
the delayed-timer stage to the [timer/workqueue lesson](delayed-work-and-queue-retirement.md#px1-timer-shutdown-leaves-work)
and [effect removal order](px1-effect-removal-order.md), under
[design Safety/P4/P5](../../docs/design.md). No product implementation was changed.

Final-run cancellation took 0.36–0.65 us and delayed flush 71.04–123.13 us,
including clocks and scheduling, with no active old body held at entry.
TSC instability was reported while kvm-clock was selected. These are no latency
bounds. Code/state stayed mapped; external producers, self-rearming, actual
code reclamation, automatic ledger discovery and BTF migration remain untested.

<a id="px1-delayed-work-timer-stage--decision-and-rule-location"></a>
## Decision and rule location

[Linux workqueue.c](../../kernel/kernel/workqueue.c) owns delayed timer submission and destruction prerequisites. [Design Safety/P5](../../docs/design.md) owns effect retirement, and [CONTRIBUTING.md](../../CONTRIBUTING.md) owns bounded native evidence. The separate [flush Boolean lesson](flush-return-versus-work-completion.md) records a corrected source-based oracle assumption; it claims no observed false-return failure.

<a id="px1-delayed-work-timer-stage--notice-it-early"></a>
## Notice it early

Inspect timer pending, work pending, callback entry and destination queue before the removal call. Exercise cancellation and forced execution separately, retaining expiry and actual callback times. Keep the queue and old text valid until the delayed item is canceled or joined; later external producers need their own closure.

<a id="px1-delayed-work-timer-stage--related-lessons"></a>
## Related lessons

[Timer shutdown leaves work](delayed-work-and-queue-retirement.md#px1-timer-shutdown-leaves-work), [flush return semantics](flush-return-versus-work-completion.md), [effect removal order](px1-effect-removal-order.md), [work generation](px1-work-flush-generations.md).


<a id="px1-workqueue-identity"></a>
<a id="px1-workqueue-identity--an-unchanged-work-callback-can-overlap-after-its-queue-changes"></a>
# An unchanged work callback can overlap after its queue changes

The previous callback-identity prototype kept the queue fixed. Keeping only
the callback fixed is also insufficient: Linux's documented non-reentrance
conditions require the item to remain on the same workqueue.

<a id="px1-workqueue-identity--what-happened"></a>
## What happened

On 2026-10-10 [fc2ef6cc](https://github.com/eunomia-bpf/ebpfos/commit/fc2ef6cc) published [this native KVM prototype](../../experiments/proto/archive/runtime/workqueue-identity/README.md),
the same initialized work item and unchanged callback moved from a normal
unbound queue to a high-priority unbound queue while its first body slept on a
closed gate. In all six migration cases the successor ran on a different
worker, nice -20 versus the old worker's 0, with both bodies active. After the
successor finished, synchronous item cancellation returned false in
0.43–0.85 us while the old body remained held. Advisory busy reporting was zero.
Six same-queue controls serialized; six drain-before-move controls prevented
overlap. Every object's before/after tag was retained across all 36 entries.

The [analysis](../../experiments/proto/archive/runtime/workqueue-identity/analysis.md) records four-vCPU/512-MB KVM, native Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0 and QEMU 8.2.2. Raw: `results/px1-workqueue-identity-20261010a/`; the adjacent [18-row CSV](../../experiments/proto/archive/runtime/workqueue-identity/measurements.csv) retains all cases. No compiled eBPF was attempted.

<a id="px1-workqueue-identity--root-cause"></a>
## Root cause

The inspected Linux queueing path reroutes to an old executing worker's pool
only when its captured workqueue matches the newly requested queue. Collision
and item-flush lookups search the pool represented by the item, not all pools.
Moving the item can therefore hide old execution from item cancellation even
without changing its callback. Each worker still accounts completion to its
own captured queue. Keep both queues/code/data alive and join their outstanding
work; an item's latest association is insufficient evidence of retirement.

<a id="px1-workqueue-identity--options-and-trade-offs"></a>
## Options and trade-offs

Keeping the original queue and callback serialized this control and avoids migration work, but cannot replace source code that intentionally changes queues. Drain-before-move preserved sequential execution here and delayed publication by 10.304–12.884 ms including an imposed 10 ms release hold. Tracking each outstanding queue/version permits intentional source overlap but adds lifetime-accounting effort. Final flushing of both known queues supplied full joins; no general registration census or reclamation protocol was implemented. Runtime dispatch/queue overhead and compiled stock acceptance remain unmeasured. Preserve Linux's conditional scheduling semantics under [Design P4/P5/P6](../../docs/design.md); an unconditional serialization rule would change them.

<a id="px1-workqueue-identity--decision-and-rule-location"></a>
## Decision and rule location

[Design Safety](../../docs/design.md) requires retired code's executions to finish, while source queue changes remain source operations. The native experiment adds a counterexample to callback-only lifetime accounting and no product route. Its [source contract](../../kernel/Documentation/core-api/workqueue.rst) gives the same-queue non-reentrance condition.

<a id="px1-workqueue-identity--notice-it-early"></a>
## Notice it early

Different queue names alone need not produce different pools: unbound queues
can share pools with matching attributes. This test forced distinct priorities.
It establishes the permitted overlap for that setup, not overlap for every
queue move or a kernel bug. The compiler must preserve intentional source
queue changes as well as same-queue serialization. No eBPF admission, actual
code reclamation or compiled runtime was tested.

Keep the old gate closed while checking successor entry and a witness worker. Record priority/pool distinctions and each worker's original queue; drain all known queues before cleanup. Body timestamps stop before callback tails, so they are not full-return evidence.

<a id="px1-workqueue-identity--related-lessons"></a>
## Related lessons

[Callback identity](px1-work-callback-identity.md), [item join scope](delayed-work-and-queue-retirement.md#px1-workqueue-join-scope), [running successors](px1-running-work-pending-successor.md), [flush generations](px1-work-flush-generations.md).


<a id="px1-workqueue-join-scope"></a>
<a id="px1-workqueue-join-scope--a-synchronous-item-join-can-leave-an-older-queues-execution-alive"></a>
# A synchronous item join can leave an older queue's execution alive

When one work item has outstanding executions on different worker pools, a synchronous operation can join its currently associated execution while leaving an older execution alive. Retirement must account for the executions actually dispatched, rather than read an item's latest queue association as a global lifetime guarantee.

<a id="px1-workqueue-join-scope--what-happened"></a>
## What happened

On 2026-10-10 [ce472051](https://github.com/eunomia-bpf/ebpfos/commit/ce472051) published
the [native KVM prototype](../../experiments/proto/archive/runtime/workqueue-join-scope/README.md), which
held both executions of one unchanged work item and callback on separate
normal/high-priority unbound queues. Both enqueues finished before any join;
no enqueue raced with synchronization. Independent gates released destination
first and source later.

All six `cancel_work_sync` cases stayed without return during an initial
30 ms observation, then returned 137.790–175.170 us after destination release
while the source body remained held. Its false return described prior pending
status, despite waiting. Six destination-flush cases behaved similarly. A
further full destination flush still left source activity one in all 12 cases.
Six source-flush controls stayed blocked through another 30 ms observation
following destination completion, then returned only after source release.
All 36 entries retained their tags; final flushing of both queues left no
active or pending work.

The [analysis](../../experiments/proto/archive/runtime/workqueue-join-scope/analysis.md) and [18-row CSV](../../experiments/proto/archive/runtime/workqueue-join-scope/measurements.csv) record four-vCPU/512-MB KVM, Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0 and QEMU 8.2.2. Raw: `results/px1-workqueue-join-scope-20261010a/`. All callback code, queues and state remained allocated until final joins; there was no eBPF admission, product runtime or actual reclamation.

<a id="px1-workqueue-join-scope--root-cause"></a>
## Root cause

Item cancellation's flush lookup searches the pool represented by the item's
current association. Each executing worker retains accounting for its own
queue. Moving one item therefore does not move every old execution's lifetime
into its new queue. A component retirement ledger must retain outstanding
executions and their original queues, rather than infer global quiescence from
an item's latest association or the word “sync.”

<a id="px1-workqueue-join-scope--options-and-trade-offs"></a>
## Options and trade-offs

Draining before a queue move avoids this simultaneous-execution setup but delays publication and cannot erase source moves that intentionally permit overlap. Recording each outstanding execution's original queue/version preserves that overlap and requires more runtime accounting. Flushing the destination alone is simpler and demonstrably insufficient; flushing both known queues after release supplied full joins. Broader queue flushes may wait for unrelated work and need bounded retirement/progress analysis. The imposed 30 ms holds dominate these timings, so no switch-speed or call-overhead claim follows. [Design P4/P5/P6/Safety](../../docs/design.md) requires source scheduling fidelity and completed old calls; unchanged stock acceptance of a compiled runtime remains untested.

<a id="px1-workqueue-join-scope--decision-and-rule-location"></a>
## Decision and rule location

[Design Safety](../../docs/design.md) owns execution lifetime and effect-ledger rebinding. The prototype's [API discussion](../../experiments/proto/archive/runtime/workqueue-join-scope/analysis.md) retains both inspected source behavior and the following contract ambiguity:

The cancellation API comment says migration is supported and no execution
remains on return without racing enqueues. That broad wording does not describe
this observed simultaneous cross-pool case. The experiment intentionally breaks
the separate same-workqueue non-reentrance condition. Preserve the measured
counterexample and that scope; this prototype does not resolve upstream contract
intent or establish a bug within the non-reentrance guarantee. No compiled eBPF,
actual code reclamation or product runtime was tested.

<a id="px1-workqueue-join-scope--notice-it-early"></a>
## Notice it early

Use independent old/new release gates and complete both enqueues before starting the join. Release the destination first, confirm a full destination flush, and test whether the source gate still holds a body. A false cancellation result reports prior pending state, not absence of waiting; body-end markers precede callback tails. The source-flush control in the cited analysis supplies the distinguishing join.

<a id="px1-workqueue-join-scope--related-lessons"></a>
## Related lessons

[Queue identity](delayed-work-and-queue-retirement.md#px1-workqueue-identity), [callback identity](px1-work-callback-identity.md), [flush generations](px1-work-flush-generations.md), [flush return versus completion](flush-return-versus-work-completion.md).


<a id="px1-work-enqueue-not-request"></a>
<a id="px1-work-enqueue-not-request--a-work-enqueue-result-did-not-account-for-source-requests"></a>
# A work enqueue result did not account for source requests

The return value of queue_work describes whether an invocation was scheduled, not whether a source request was accepted or how many payloads exist. Treating successful enqueue attempts as the request ledger can lose work during pending or disabled phases.

<a id="px1-work-enqueue-not-request--what-happened"></a>
## What happened

On 2026-10-10 [d8e8334f](https://github.com/eunomia-bpf/ebpfos/commit/d8e8334f) submitted 4,096 distinct native requests while a work item was pending and another 4,096 while disabled. Every enqueue returned false. A policy storing only requests whose enqueue succeeded lost all 8,192; four cases retaining requests in an independent FIFO delivered all 32,768 IDs/payloads exactly once after pending-item cancellation and callback rebinding. See [the report](../../experiments/proto/archive/runtime/work-request-coalescing/analysis.md) and `results/px1-work-requests-20261010a/console.log.gz`.

All producers joined before reopening; the diagnostic explicitly supplied its request registry and retained both code bodies. Concurrent reopening, overflow/backpressure, layout migration and BPF admission were not tested. Single-run times describe this setup, not ordinary call cost or latency bounds. This workstream did not repeat it.

<a id="px1-work-enqueue-not-request--root-cause"></a>
## Root cause

Already-pending and disabled scheduling attempts can both return false. Neither return encodes source request multiplicity or payload retention.

<a id="px1-work-enqueue-not-request--options-and-trade-offs"></a>
## Options and trade-offs

Keeping only successful enqueues is simple and wrong for the test’s distinct-request semantics. An independent locked FIFO preserves those requests with storage and synchronization costs; canceling an invocation leaves that state intact and one resumption drains it. A source that intends only a coalesced notification has different obligations, so inserting a FIFO everywhere would change semantics. P4/P5 require actual source state/effect analysis and stock-admitted compiled switching, including reopening races; this manual registry does not establish them.

<a id="px1-work-enqueue-not-request--decision-and-rule-location"></a>
## Decision and rule location

[Design Safety](../../docs/design.md) owns abstract-state and effect-ledger preservation; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns bounded native evidence. The diagnostic adds no product mechanism or blanket request-retention rule.

<a id="px1-work-enqueue-not-request--notice-it-early"></a>
## Notice it early

Track source requests and payloads independently of scheduling returns; distinguish coalesced notifications from distinct requests and test both pending and disabled arrival phases.

<a id="px1-work-enqueue-not-request--related-lessons"></a>
## Related lessons

[px1 rollback pending work](px1-rollback-pending-work.md), [px1 work flush generations](px1-work-flush-generations.md), [effect ledger retirement](effect-ledger-retirement.md).


<a id="px1-timer-shutdown-leaves-work"></a>
<a id="px1-timer-shutdown-leaves-work--timer-shutdown-does-not-drain-its-workqueue"></a>
# Timer shutdown does not drain its workqueue

A timer can be shut down while work it previously queued still owns the old callback or executes its body. Closing the timer's future arms therefore does not join outstanding work or authorize retirement of its code and payload.

<a id="px1-timer-shutdown-leaves-work--what-happened"></a>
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

<a id="px1-timer-shutdown-leaves-work--root-cause"></a>
## Root cause

The [Linux timer API](../../kernel/kernel/time/timer.c) documents this cycle
and orders synchronous timer shutdown before workqueue destruction. Closing
one producer does not remove references already held by another execution
mechanism: queued work retains an old callback and sleeping work retains old
execution. An effect ledger needs both the timer and the work retirement
obligations. A NULL timer function and an idle timer alone are insufficient.
Ordinary deletion retains reuse behavior and cannot substitute for closing
the work-to-timer restart path during teardown.

<a id="px1-timer-shutdown-leaves-work--options-and-trade-offs"></a>
## Options and trade-offs

Timer shutdown alone closes future timer arms but leaves queued/sleeping work alive. Queue drain alone allows this work to rearm an ordinarily deleted timer. Source-ordered shutdown followed by workqueue destruction closes the measured producer and joins outstanding work, at waiting and dependency-analysis cost. Replacing every reusable deletion with shutdown changes Linux behavior; immediate reclamation changes safety. The control fits [Design P4/P5/Safety](../../docs/design.md) as native evidence, without stock admission or compiled runtime performance credit.

Measured flush times were 10.827–15.378 ms, including a deliberate 10 ms hold
and scheduling. Code/state stayed valid until final shutdown, queue destruction
and releaser join. The later timer callback only observed a tag instead of
queueing another generation. No physical reclamation, external producer,
delayed-work retirement, BTF migration or global reference proof was tested.
This extends the [timer drain/shutdown lesson](timer-lifetime-and-deadlines.md#px1-kernel-timer-drain-and-shutdown)
and [work generation lesson](px1-work-flush-generations.md) under
[effect retirement](effect-ledger-retirement.md). No product implementation was changed.

<a id="px1-timer-shutdown-leaves-work--decision-and-rule-location"></a>
## Decision and rule location

[Linux timer.c](../../kernel/kernel/time/timer.c) and [workqueue.c](../../kernel/kernel/workqueue.c) define source shutdown/destruction ordering. [Design Safety/P5](../../docs/design.md) owns effect reversal and whole-call retirement; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns native/compiled evidence scope. Automatic discovery of every producer remains open.

<a id="px1-timer-shutdown-leaves-work--notice-it-early"></a>
## Notice it early

Hold an old work body queued or asleep before timer shutdown and inspect its actual state afterward. Compare a later arm's pending flag and delivered callback as well as its return value. A timestamp before the work body's final return is not quiescence; use an actual flush/destruction join while code and storage remain valid.

<a id="px1-timer-shutdown-leaves-work--related-lessons"></a>
## Related lessons

[Kernel timer drain/shutdown](timer-lifetime-and-deadlines.md#px1-kernel-timer-drain-and-shutdown), [delayed timer stage](delayed-work-and-queue-retirement.md#px1-delayed-work-timer-stage), [work generations](px1-work-flush-generations.md), [effect removal order](px1-effect-removal-order.md).


<a id="px1-mapping-failed-work"></a>
<a id="px1-mapping-failed-work--failed-callback-cleanup-did-not-reverse-its-workqueue-effect"></a>
# Failed callback cleanup did not reverse its workqueue effect

A driver callback can publish another effect before failing. Removing its temporary VMA and last reader file does not cancel separately queued work or complete the original callback's pending page writes. [Native counterexample and explicit inverse](../../experiments/proto/archive/process-versions/mapping-failed-work/analysis.md).

<a id="px1-mapping-failed-work--what-happened"></a>
## What happened

On 2026-10-10 [995a50b8](https://github.com/eunomia-bpf/ebpfos/commit/995a50b8576f10107c1e8f47831c48b6ee7a5bbc) publishes 32 four-vCPU/512-MiB KVM cases, dirty native Linux 7.1.8 #63, GCC/G++ 13.3.0, GNU ld 2.42 and QEMU 8.2.2. The native module/static C++17 client perform no BPF admission or replacement. [Identity and cases](../../experiments/proto/archive/process-versions/mapping-failed-work/analysis.md).

The [native KVM prototype](../../experiments/proto/archive/process-versions/mapping-failed-work/README.md)
queues a page-changing work item from an original mremap method, then returns
EIO. An ordered queue's separate blocker holds that item pending. All 32
cases restore the source and close the temporary destination, yet retain
pending work. Sixteen allowed items later run through original methods;
eight run after all source VMAs and the reader file are gone. The original
pages change even though the move failed. A companion writer retains the
allocation and independently pins native code, making this controlled
observation safe rather than executing retired code.

<a id="px1-mapping-failed-work--root-cause"></a>
## Root cause

The trap is treating temporary-object cleanup or an error return as the
inverse of every registration made inside the failing callback. This work
item has a separate lifetime and retains an original function target. An
effect ledger must record it before failure can unwind and supply its own
inverse, with allocation/code retention until cancellation or execution
finishes. A VMA close that only releases mapping ownership supplies no
workqueue cancellation automatically.

All 16 explicit cancel_work_sync controls remove the pending item and prevent
both invocation and page writes. They return true in 0.950–7.150 µs. This is
pending-item cancellation: it says nothing about preventing the side effects
of a callback already executing. Both control groups then release the
blocker and flush the queue before allocation cleanup.

Local [`kernel/mm/mremap.c`](../../kernel/mm/mremap.c) restores translations
and removes the temporary VMA on callback error, without knowing arbitrary
work registered by that callback. [`kernel/mm/vma.c`](../../kernel/mm/vma.c)
invokes the driver's close before dropping its file; this fixture's close
does not cancel work. [`kernel/kernel/workqueue.c`](../../kernel/kernel/workqueue.c)
provides the separate cancellation and flush operations. No product rule
or actual driver cleanup was changed; this is a deliberately incomplete
callback inverse compared with explicit pending cancellation.

<a id="px1-mapping-failed-work--options-and-trade-offs"></a>
## Options and trade-offs

Relying on VMA close is inexpensive and leaves the work pending. Explicit `cancel_work_sync` removes all sixteen still-pending items here; subsequent flush joins the queue, at fixture scheduling/drain cost. Letting work run while retaining its captured allocation/code preserves that source effect but cannot serve as rollback of page changes. Canceling already-running work needs a different side-effect/inverse argument and is untested. A generic compiled ledger must preserve source effects and record their actual inverses without native fallback, per-call accounting or budget changes. No compiled runtime acceptance or production cancellation cost was measured. [Design P3–P6/Safety](../../docs/design.md), [allowed/canceled control and exclusions](../../experiments/proto/archive/process-versions/mapping-failed-work/analysis.md).

The [analysis](../../experiments/proto/archive/process-versions/mapping-failed-work/analysis.md) and
[32-row CSV](../../experiments/proto/archive/process-versions/mapping-failed-work/measurements.csv)
cite retained compressed raw at `results/px1-mapping-failed-work-20261010a/`.
All 32 objects and 96 pages are freed; opens/closes balance at 64, and all
3,072 snapshot bytes match changed or retained values. Queue-to-entry delays
of 30.247–32.525 ms are dominated by the intentional 30 ms hold and are not
ordinary queue latency. One exact mouse-message split is joined only for
parsing; raw remains unchanged. Instrumented timings establish no bound,
and no eBPF replacement or code retirement was tested. LS owns the index.

<a id="px1-mapping-failed-work--decision-and-rule-location"></a>
## Decision and rule location

[Design Safety effect ledger](../../docs/design.md) owns registration/inverse and captured-version obligations; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns bounded execution evidence. This deliberately incomplete native callback inverse is a control, not a product fix or an accusation about every driver. The writer/control descriptors retain allocation/code, and final flushing adds a join beyond counters. Eighteen repeated unload-summary fields record one run. [Primary analysis](../../experiments/proto/archive/process-versions/mapping-failed-work/analysis.md).

<a id="px1-mapping-failed-work--notice-it-early"></a>
## Notice it early

Observe enqueue, failure, temporary cleanup, last-reader release, actual work entry and completion separately. Test a pending cancellation while a deterministic blocker holds the item, then compare allowed original page writes; keep executing/rearming producers outside this control's claim. [Recorded ordering and snapshots](../../experiments/proto/archive/process-versions/mapping-failed-work/analysis.md).

<a id="px1-mapping-failed-work--related-lessons"></a>
## Related lessons

[Displaced-destination rollback](px1-mapping-move-rollback.md), [shutdown leaves work](delayed-work-and-queue-retirement.md#px1-timer-shutdown-leaves-work), [workqueue join scope](delayed-work-and-queue-retirement.md#px1-workqueue-join-scope), [effect rollback](switching-rollback-state.md).


<!-- End of merged records. -->
