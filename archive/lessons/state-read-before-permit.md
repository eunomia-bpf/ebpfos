# New code can receive state read before its entry permit

Reopening an entry gate does not refresh state that a caller already read.
The [state sampling prototype](../../experiments/proto/archive/runtime/entry-state-order/README.md)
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
[Analysis and CSVs](../../experiments/proto/archive/runtime/entry-state-order/analysis.md).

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

The switching obligations belong to [Design Safety](../../docs/design.md), and
prototype scope belongs to [CONTRIBUTING.md](../../CONTRIBUTING.md). Related:
[reopening restores comparisons](gate-reopen-restores-comparison.md),
[closure does not drain callers](px1-entry-gate-existing-sleepers.md).

## Owning-reference control, October 11

The [object-reference control](../../experiments/proto/archive/runtime/entry-object-reference/analysis.md)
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

## Mutable fields in an owned object, October 11

The [field-pair control](../../experiments/proto/archive/typed-memory/entry-object-fields/analysis.md)
updates the removed object before dropping its owner while a caller retains
another reference. In `results/proto-entry-object-fields-20261011-02/`, all
16 callers per guest reading across that update combine an original left
field and updated right field. The relation held by both complete states
fails for that pair, although both reads stay within the same live, typed
object. Both new helpers receive those values. All 16 after-update controls
read the fully updated old pair; the 32 no-update controls read its original
pair, and all 64 fresh calls select the replacement pair. Separate native
and stock-JIT boots match 128 calls / 256 helper calls each and 896 stage rows
across both boots. All 129 loads admit; final errors are zero.

Owning a reference does not exclude a writer or freeze a field snapshot.
Reading both fields afterward obtains the updated old object in this forced
schedule, with no writer remaining between those reads; it establishes no
general snapshot protocol. The observed relation failure is source behavior,
not a compiler error. No field-width tearing, migration, physical reclamation
or arbitrary concurrency is measured. The two scalar read orders share one
admitted body, without repairing the previous owning-pointer join rejection.

## Registered code target sampled before reservation, October 13

The [compiled allocator entry differential](../archive/experiments/rt-component-runtime/registered-entry-analysis.md)
extends the early-read trap to an actual runtime export and changed layout.
Separate native/eBPF KVM samples target 1 before a hold, migrates the owned
allocator object from 32 to 40 bytes, publishes version 2 and then reserves
version 2 while retaining target 1. The still-loaded old program actually
executes two original Linux calls, changing inactive old state while the
published new object stays unchanged. Keeping the descriptor alive prevents
reclamation but does not make that target/state choice consistent.

Product C now selects the registered cell and reserves pending execution under
one existing inventory writer. Its owner/incarnation must match the current
binding, and selected metadata is stored before release. Actual source return
still precedes slot completion. Eight held entries per guest select the current
version; their pending holders refuse actual current registration removal and
descriptor close. Combined journal retention also passes. Ordinary source calls
remain direct and inspect neither registry nor reservation metadata. This
covers layout-independent parked inputs at known exported entries; an already
captured old-layout object remains a holder to drain, and unknown Linux queues,
rearm producers, deadlines and physical reclamation are unresolved.

## Registered selection also needs accepted-input ownership, October 13

The [registered-input differential](../archive/experiments/rt-component-runtime/registered-input-analysis.md)
extends the compiled boundary operation to conserved inputs. Selecting/reserving
a registered target and then claiming the input separately yields two valid but
different tickets: execution 23 and input claimant 25 in both separate KVM
guests. After actual current-version source work, bound completion correctly
returns stale and changes neither record. The primitives are valid; that pairing
is incompatible with a finish interface requiring one owner ticket.

The compound product C operation claims the exact waiting input, selects the
current registration and reserves execution under the existing writer. The same
positive ticket names both holders. Per-invocation output descriptors avoid a
shared reply/selection word. Eight accepted inputs per guest preserve all bytes
through copying, cancellation, registration rollback and publication, return
to waiting only before source execution, reacquire a fresh ticket/selection and
complete once after actual return. Old owners cannot finish the replacement
claim, and executing inputs cannot defer. The existing registered-only API and
held journal-retention checks still pass. These are layout-independent scalar
inputs; captured object layouts, arbitrary queues/producers and reclamation
still require the existing complete holder/closure obligations.

## Deferred registered inputs span a fresh layout epoch, October 13

The [layout handoff integration](../archive/experiments/rt-component-runtime/registered-handoff-analysis.md)
reserves an accepted scalar input in the old registered version before closing
admission. That pending holder blocks both drain and migration. Only its bound
pre-execution deferral releases the old target; the full waiting input then
survives generated copying, cancellation, partial registration rollback and
publication in both layout directions. Fresh registered dispatch selects the
new target with a new shared claimant/execution ticket. The old owner cannot
complete it, and the old program closes before new-version source execution.
Actual return precedes one completion; another completion refuses unchanged.

The first passing pairs ran the new cycles after the 128-request BusyBox workload
ended. Extending the producer to 130 requests and acknowledging the last two
only after their cycles makes the workload synchronization explicit. Both final
native/eBPF pairs pass. A waiting scalar input acquires no old-object authority;
this check supplies no rule for dropping captured object references or unknown
producer lifetimes. Product boundary APIs are unchanged.
