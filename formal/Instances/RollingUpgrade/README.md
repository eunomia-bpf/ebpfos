# Distributed rolling upgrade

`Model.lean` instantiates `ResourceSystem` with storage and an outgoing reply
log. Both wire versions retain the same idempotent shared effects. A store
sets a key; an acknowledgement is enabled only after that key is stored.
`protocol_preserves` proves that every acknowledged key remains stored.
`rolling_composition` uses the general resource composition theorem; the proof
has no address or process-memory interpretation. `durable_writes_commute`
includes duplicate requests. `rolling_history` additionally preserves one
version per node request through arbitrary node-local switches and returns.
`rollback_available` keeps storage and replies current. The checked
`lost_acknowledgement_rejected` example excludes incompatible data loss.

`../Examples/rolling.c` uses separate TCP node and storage processes. Concurrent
clients use both versions; node 0 is replaced and returned at drained request
boundaries. The storage process outlives workers, including the old reader's
return. The key range is a protocol precondition. There is no version guard or
adapter in a request and no extra per-message safety bookkeeping.

This is a native illustration, not a verified database or a C-to-Lean proof.
The abstract store is assumed to preserve acknowledged data. The executable
preserves data across worker replacement but does not survive storage-service
or machine crashes. Network delivery is reliable for these TCP runs; eventual
delivery under partitions, crash recovery, schema-incompatible wire formats,
and distributed consensus are outside the proved fragment. The model retains
already sent replies and does not claim to reverse external I/O.
