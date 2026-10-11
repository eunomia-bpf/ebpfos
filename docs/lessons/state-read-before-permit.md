# New code can receive state read before its entry permit

Reopening an entry gate does not refresh state that a caller already read.
The [state sampling prototype](../../experiments/proto/entry-state-order/README.md)
measures this separately from the earlier gate comparison result.

In `results/proto-entry-state-order-20261011-01/`, CPU 0 paused before acquiring
a permit. CPU 2 closed the gate, changed a scalar configuration value,
replaced both compiled helpers and reopened the gate. All 16 callers that
read the scalar before acquisition ran both new helpers with the old value.
Their full results differed from consuming the current value. All 16 callers
that read it after acquisition used the new value. Thirty-two unchanged
controls and all 64 fresh calls used current state. Separate native Linux
and stock-JIT KVM runs matched all 128 completed calls / 256 helper calls per
guest; 129 stock loads passed, with zero execution/local/count/timeout errors.
[Analysis and CSVs](../../experiments/proto/entry-state-order/analysis.md).

The active count excludes the early read and its live sample. A successful
permit after reopening supplies permission for the current interval; it
neither changes that sample nor selects the code that originally produced
it. Helper versions alone therefore cannot identify a whole call's state
version. This is an intentionally measured ordering outcome, not a compiler
miscompilation or a memory-safety failure.

Reading this scalar after successful acquisition avoids the stale input in
the forced schedule, assuming publication stays excluded during the permitted
body. Tracking the earlier reader could instead require waiting for it to
return; that alternative was not measured. Neither observation justifies an
extra product gate or epoch check. General pointer-lifetime safety, actual layout
migration, retirement and arbitrary concurrency remain unmeasured. All storage and code
stayed resident, with one unchanged BTF layout.

The switching obligations belong to [Design Safety](../design.md), and
prototype scope belongs to [AGENTS.md](../../AGENTS.md). Related:
[reopening restores comparisons](gate-reopen-restores-comparison.md),
[closure does not drain callers](px1-entry-gate-existing-sleepers.md).

## Owning-reference control, October 11

The [object-reference control](../../experiments/proto/entry-object-reference/analysis.md)
reads through an owning pointer after permit acquisition. In final
`results/proto-entry-object-reference-20261011-08/`, all 16 references obtained
before the permit retain the old object across slot-owner removal: count two
at removal, then final release only after the caller resumes and drops its
reference. Both new helpers consume the old object's payload. All 16
after-permit acquisitions select the new object. Separate native/stock-JIT
boots match all 128 calls / 256 helper calls each, plus 704 state rows and
704 lifetime rows across both boots, with zero final errors. There are 130
admissions and one expected unreleased-reference rejection.

This measures a local, unchanged-layout reference protocol, with RCU scope
also retained. It does not establish physical reclamation, general reference
acquisition races or migration compatibility. Lifetime preservation and
selection of current state remain distinct. The combined run-time choice of
acquisition order still rejects at its pointer join; independently fixed
fixture orders are not a compiler repair.
