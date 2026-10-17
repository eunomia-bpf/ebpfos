# A false disable still acquired a hold

The Boolean returned by a Linux delayed-work API does not describe every state effect. A false persistent disable can still acquire an exclusion hold, and a false enable can still release one while another hold remains. Treating these values as universal success/failure loses nested ownership and can reopen producers too early or leave an item permanently disabled.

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

## Root cause

The [Linux implementation](../../kernel/kernel/workqueue.c) temporarily
disables during synchronous cancellation and releases that temporary hold
after joining the body. Persistent disable keeps its increment regardless of
the returned pending-state boolean. Enable releases one hold and reports
whether any holds remain. Treating a false disable as a failed acquisition
would leave an unbalanced hold; treating one enable as unconditional reopening
would ignore another owner's exclusion.

## Options and trade-offs

Synchronous cancellation joins current work but permits the observed later producer enqueues. Persistent disabling closes this known item's submissions, with bookkeeping and balanced release obligations; nested owners need every acquired hold released exactly once regardless of the pending-state Boolean. Joining or retiring producers separately costs synchronization but covers their captured references. Counting only accepted enqueues is cheaper and misses rejected requests and producer ownership. Replaying canceled deadlines or suppressed requests would require preserving their source meaning and ordering, which this fixture does not implement. The eventual compiled ledger must preserve these Linux state transitions and satisfy unchanged stock context/lifetime rules under [Design P3/P4/P5/Safety](../design.md). Native API timing does not measure compiled switching performance.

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
the [delayed timer-stage lesson](px1-delayed-work-timer-stage.md) and
[enqueue/request lesson](px1-work-enqueue-not-request.md), under
[design Safety/P4/P5](../design.md), which owns producer/reference retirement. The native diagnostic adds no product lowering or admission rule.

## Notice it early

Test pending and entered bodies, then acquire two holds after the first instance is drained. Check the second disable's Boolean, scheduling after one enable and scheduling after the final enable. Join the producer task before destroying its item/queue even when its submission was rejected. Keep callback completion separate from the final API join.

## Related lessons

[Delay modification return contract](px1-mod-delayed-work-return-contract.md), [timer stage](px1-delayed-work-timer-stage.md), [enqueue versus source requests](px1-work-enqueue-not-request.md), [timer shutdown leaves work](px1-timer-shutdown-leaves-work.md), [flush return versus completion](flush-return-versus-work-completion.md).
