# An atomic migration claim did not make the new fields ready

In [migration-claim-ready](../../experiments/proto/migration-claim-ready/README.md),
a compare/exchange changed a record's tag from original to ready before its
counter and marker fields were swapped. It selected exactly one migrator,
but all 16 intervening reads per native/stock-JIT guest interpreted the
unchanged marker as the new-layout counter. Both claims were atomic, all
48 stock programs admitted, and final state matched the unchanged baseline.
The incorrect return existed only between claiming and copying.

Claiming busy instead selected the same single migrator while deferring
the intervening read. Publishing ready after copying let every retry read
the correct counter. Native and JIT matched all 96 trials and 1,536 state
rows. See the prototype's analysis and CSV for raw evidence and scope.

A per-object version tag must distinguish ownership of an unfinished
migration from availability of the completed layout. Admission of the
atomic and field operations does not establish that protocol. Joining
ordered calls demonstrates this interval; simultaneous copying, memory
ordering, failure recovery and repeated application remain unproved.
This differs from [publishing the wrong set of layout users](../../experiments/proto/layout-user-publication/README.md):
here one accessor already selects its fields by the actual tag, whose
premature ready value supplies the wrong interpretation.

## A writer had selected the old layout before busy was claimed

[Migration active access](../../experiments/proto/migration-active-access/README.md)
holds a normal writer after it checks original=0 and selects its field offset,
but before its atomic increment. Claiming busy selects a migrator, which swaps
the fields and publishes ready=2 while that writer remains active. All 16
unreserved writers per final separate native/stock-JIT KVM guest then increment
the marker at their old counter offset. Their fetch/add returns, following
reads, final counter, marker and sum differ from unchanged history, even though
the object remains live, every memory access is within bounds and migration
and writer both complete.

All 16 access-reservation controls use the same version word to reserve
original|active=4 before selecting the field. The first migration CAS observes
4 and loses; retry after writer return copies its completed counter. All 16
return-before-claim controls instead join that writer before migration.
Both preserve every logical value and return. Native and JIT match 128 final
trials, 1,280 shared snapshots and 256 actor reports; all 64 final stock loads
admit. Each final guest completes 432 entries and 64 held writers with zero
diagnostic timeouts, unexpected errors or recursion misses.

The first native run also completes; its first compiled load returns ENOSPC
with a saturated 2 MiB diagnostic log. Enlarging only that buffer to 16 MiB
admits byte-identical BPF with unchanged verifier work limits. Both attempts,
first native results and independent extracts remain with compressed evidence;
see the existing [log-capacity lesson](px2-verifier-log-capacity.md).

Busy excludes callers that observe it; it cannot revoke a layout choice already
made by an active accessor. This extends the earlier distinction between
migration ownership and readiness to the old accessors that must quiesce.
The reservation adds atomic reserve/release operations and serializes one
accessor in this fixture; it establishes no general multi-reader/writer
protocol, ordinary-call cost, source-lock lowering or code retirement.
Design replacement safety and AGENTS.md retain the requirements; no new
product or verifier rule is added.
