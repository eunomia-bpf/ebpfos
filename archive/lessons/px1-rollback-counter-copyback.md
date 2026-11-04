# Copyback can lose completed counter updates

Copying a replacement counter back into an old object can overwrite a completed
old-object update. Individually atomic loads and stores do not make the snapshot
and later reconciliation one indivisible operation.

## What happened

On 2026-10-10,
[52a6782b](https://github.com/eunomia-bpf/ebpfos/commit/52a6782b9b314458834f2f8fd4e0fbb7d6052585)
published 96 deliberately ordered native KVM cases.

The [native KVM prototype](../../experiments/proto/archive/runtime/rollback-counter-copyback/README.md)
gave two kernel threads owning references to old and replacement counters.
The replacement increment completed first. The old increment was placed before
a reconciliation snapshot, between snapshot and store, or after the merge.
Failure then restored the owner to the old object.

Copying the replacement counter back lost the old increment in 16/24 cases.
Merging a delta with a read followed by a store lost it in 8/24. Atomic loads
and stores did not make the whole reconciliation indivisible. An atomic delta
add preserved both increments' final total in 24/24. The separate
[returned-observation lesson](px1-rollback-final-count-versus-call-history.md)
records why that did not restore an equivalent operation history.

## Root cause

The old update can occur after a read and before the later store. Absolute
copyback also omits an old update even when it precedes the snapshot. The
linked analysis observes both ordered failures without a race-stress claim.

## Options and trade-offs

Discarding candidate changes preserves old storage but omits all 24 replacement
increments. Absolute copying is cheap but loses 16 old increments. Snapshot
delta merging retains more values yet loses eight updates in its read/store
window. Atomic delta addition preserves final additive totals in all 24 tested
orders, requiring a known base and algebra that need not apply to other fields.
Private unpublished staging could avoid competing exposed histories, with
extra storage and publication work. These options concern [design's stronger
rollback contract](../design.md), not a change to Linux's valid separate-object
operations. No BPF cost, stock admission or production performance is measured.

## Decision and rule location

This is an explicit attempt to reconcile two exposed allocations into one
logical counter. Linux's separate-object operations and returns are valid;
the experiment identifies obligations in the stronger rollback contract.
The successful atomic merge is limited to additive final state with a known
base. It supplies no general migration inverse, alias rebinding or field merge.

[Analysis and raw path](../../experiments/proto/archive/runtime/rollback-counter-copyback/analysis.md)
and the adjacent [98-record CSV](../../experiments/proto/archive/runtime/rollback-counter-copyback/measurements.csv)
retain all 96 cases, returned values, final values, references and intervals.
Raw remains under `results/px1-rollback-counter-copyback-20261010a/`.
The replacement contract remains in [design](../../docs/design.md); no generic runtime
merge or migration repair is implemented by this fixture.

## Notice it early

Place the old update before the snapshot, between read and store, and after
merge. Record both writers' returns, final values and object references; a
passing fixture can include expected lost-update outcomes. The recorded merge
intervals exclude gates and RCU, so they do not rank general switch latency.

## Related lessons

[Escaped references](px1-rollback-published-reference.md),
[final count versus history](px1-rollback-final-count-versus-call-history.md),
[dependent compensation](px1-notifier-dependent-inverses.md).
