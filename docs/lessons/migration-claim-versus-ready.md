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
