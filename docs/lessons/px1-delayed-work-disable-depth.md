# A false disable still acquired a hold

The [native KVM prototype](../../experiments/proto/delayed-work-disable/README.md),
[analysis](../../experiments/proto/delayed-work-disable/analysis.md) and adjacent
[36-row CSV](../../experiments/proto/delayed-work-disable/measurements.csv)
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

The [Linux implementation](../../kernel/kernel/workqueue.c) temporarily
disables during synchronous cancellation and releases that temporary hold
after joining the body. Persistent disable keeps its increment regardless of
the returned pending-state boolean. Enable releases one hold and reports
whether any holds remain. Treating a false disable as a failed acquisition
would leave an unbalanced hold; treating one enable as unconditional reopening
would ignore another owner's exclusion.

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
[design Safety/P4/P5](../design.md). The LS-owned index is unchanged.
