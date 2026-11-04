# A false delay modification could schedule or suppress work

A delay modification can create new work after cancellation, and its Boolean reports prior pending state rather than a universal scheduling verdict. The same false return can accompany a successful new schedule or suppression by a disable hold; preserving only the Boolean loses the source effect and request accounting needed for retirement.

## What happened

On 2026-10-10 [132d3cb5](https://github.com/eunomia-bpf/ebpfos/commit/132d3cb5) published
the [native KVM prototype](../../experiments/proto/archive/runtime/delayed-work-modify/README.md),
[analysis](../../experiments/proto/archive/runtime/delayed-work-modify/analysis.md) and adjacent
[48-row CSV](../../experiments/proto/archive/runtime/delayed-work-modify/measurements.csv)
cite retained compressed raw output under
`results/px1-delayed-work-modify-20261010a/`. Four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63 ran a native module; no compiled eBPF
admission or execution was attempted.

`mod_delayed_work` returned false for 24 successful new schedules on idle or
canceled items and 12 suppressed submissions on disabled items. All 12
already-pending timer updates returned true. Zero delay respected disabling
in all six disabled zero-delay controls. After enable, all 12 explicit resume
modifications returned false and ran once. All 48 observed callbacks retained
their tags. Pending 500-tick timers changed to 49–50 ticks remaining for
50 ms updates; zero-delay updates instead submitted work immediately.

## Root cause

The [Linux implementation](../../kernel/kernel/workqueue.c) returns prior
pending state from `work_grab_pending`. It tests the disable count afterward
before arming or queueing. Thus false is neither an unconditional rejection
nor an unconditional successful schedule. The zero-delay path skips the timer
but still goes through the disable check. Compiler lowering must preserve
both the return contract and the separate enqueue effect.

## Options and trade-offs

Using the return alone simplifies bookkeeping but misclassifies both new schedules and disabled suppression. Recording the source state transition, actual pending effect and captured producer references costs more analysis and ledger work while preserving Linux behavior. Cancellation drains/removes the current instance but leaves this producer open; persistent disabling closes submissions for these states and requires later balanced release. Explicit resume creates new work; treating it as recovered old requests would lose canceled deadline/order semantics. A faithful C++ lowering must retain the return and effects within unchanged stock lifetime/context checks, fitting [Design P3/P4/P5/Safety](../../docs/design.md). Native timings include clocks and scheduling and establish no compiled runtime cost or admission improvement.

## Decision and rule location

For component retirement, cancellation permits this producer to create new
work; disabling closed it for the tested idle/pending states. That closure did
not release the producer's captured item/queue references: the task was joined
before storage retirement. Ledger accounting must use source requests and
actual state transitions rather than universal Boolean success conventions.

Enabled modifications took 0.77–3.50 us; suppressed ones took 0.27–49.90 us,
including a retained 49.90 us outlier. Clocks and scheduling are included.
The guest selected kvm-clock and reported TSC instability; no latency bound or
performance improvement is claimed. The queue blocker kept old bodies from
entering during modification. Running successors, multiple producers,
physical old-code reclamation, BTF migration and request recovery are untested.

This extends [disable-depth semantics](delayed-work-and-queue-retirement.md#px1-delayed-work-disable-depth) and
[enqueue versus requests](delayed-work-and-queue-retirement.md#px1-work-enqueue-not-request), under
[design P4/P5/Safety](../../docs/design.md), which owns source-effect preservation and retirement. This control implements no compiled ledger discovery or switching.

## Notice it early

Cross idle, canceled, disabled and timer-pending states with zero/nonzero delay. Hold the queue so target entry cannot obscure the post-modification state; check timer/work flags, the Boolean and eventual tagged entries independently. Separate the disabled observation interval from explicit resume timing: an eventual body does not mean the suppressed request executed.

## Related lessons

[Nested disable holds](delayed-work-and-queue-retirement.md#px1-delayed-work-disable-depth), [timer stage](delayed-work-and-queue-retirement.md#px1-delayed-work-timer-stage), [enqueue versus requests](delayed-work-and-queue-retirement.md#px1-work-enqueue-not-request), [timer rearm after disarm](timer-lifetime-and-deadlines.md#px1-timer-rearm-after-disarm), [flush return versus completion](flush-return-versus-work-completion.md).
