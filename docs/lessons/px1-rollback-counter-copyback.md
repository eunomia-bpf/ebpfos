# Copyback can lose updates, and a repaired count can retain old observations

The [native KVM prototype](../../experiments/proto/rollback-counter-copyback/README.md)
gave two kernel threads owning references to old and replacement counters.
The replacement increment completed first. The old increment was placed before
a reconciliation snapshot, between snapshot and store, or after the merge.
Failure then restored the owner to the old object.

Copying the replacement counter back lost the old increment in 16/24 cases.
Merging a delta with a read followed by a store lost it in 8/24. Atomic loads
and stores did not make the whole reconciliation indivisible. An atomic delta
add preserved both increments' final total in 24/24, but 16 of those still
retained an old caller return different from a separate native single-counter
replay of the same ordered additions. Final state did not establish equal
operation histories or reverse observations already returned to a caller.

This is an explicit attempt to reconcile two exposed allocations into one
logical counter. Linux's separate-object operations and returns are valid;
the experiment identifies obligations in the stronger rollback contract.
The successful atomic merge is limited to additive final state with a known
base. It supplies no general migration inverse, alias rebinding or field merge.

[Analysis and raw path](../../experiments/proto/rollback-counter-copyback/analysis.md)
and the adjacent [98-record CSV](../../experiments/proto/rollback-counter-copyback/measurements.csv)
retain all 96 cases, returned values, final values, references and intervals.
Raw remains under `results/px1-rollback-counter-copyback-20261010a/`.
This extends the [escaped owning reference lesson](px1-rollback-published-reference.md).
