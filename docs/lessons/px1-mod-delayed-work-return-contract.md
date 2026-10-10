# A false delay modification could schedule or suppress work

The [native KVM prototype](../../experiments/proto/delayed-work-modify/README.md),
[analysis](../../experiments/proto/delayed-work-modify/analysis.md) and adjacent
[48-row CSV](../../experiments/proto/delayed-work-modify/measurements.csv)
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

The [Linux implementation](../../kernel/kernel/workqueue.c) returns prior
pending state from `work_grab_pending`. It tests the disable count afterward
before arming or queueing. Thus false is neither an unconditional rejection
nor an unconditional successful schedule. The zero-delay path skips the timer
but still goes through the disable check. Compiler lowering must preserve
both the return contract and the separate enqueue effect.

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

This extends [disable-depth semantics](px1-delayed-work-disable-depth.md) and
[enqueue versus requests](px1-work-enqueue-not-request.md), under
[design P4/P5/Safety](../design.md). The LS-owned index is unchanged.
