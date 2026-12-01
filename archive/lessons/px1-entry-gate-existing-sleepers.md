# Closing entries excludes new readers but does not drain existing sleepers

The recorded failure or scope limit shows why closing entries excludes new readers but does not drain existing sleepers.

## What happened

On 2026-10-10 the prototype/archive workstream recorded the following evidence. These are its reported observations; this lessons workstream did not rerun the experiment.

Sixteen closed-entry drains over four native workers saw no mixed generation
or completion while closed (127,151 batches). Normal drain reached 10.02 ms;
a deliberately sleeping existing reader retained the old epoch for 97.77 ms.
Evidence: `results/px1-entry-gate-20261010a/console.log.gz`.

A gate addresses new-reader extension of a grace period, but old calls still
need a quiescent point. This native condition-variable gate uses per-batch
accounting and does not establish the zero-cost ordinary-call requirement
in `docs/design.md` Performance, nor a wall-time scheduling bound.

The [compiled entry/drain prototype](../../experiments/proto/archive/runtime/compiled-entry-drain/README.md)
on 2026-10-11 adds actual stock-JIT entry exclusion around two helper bindings.
Its atomic closed bit and active count denied all 1,536 late attempts per
separate native/compiled guest. Closing alone left one held caller active:
all 16 such calls later used new A / original B after the second attachment
failed, and retained A's state change through binding rollback. In all 16
controls, finishing the caller and observing count zero before publication
preserved original/original results and unchanged state through rollback.
Reopened original calls and later successful new calls worked in every trial.
The 96 completed calls / 192 helper calls per guest matched, with zero local,
count, gate or timeout errors and 97 unchanged-budget stock admissions.
Raw `results/proto-compiled-entry-drain-20261011-03/`; its linked analysis and
CSVs retain host-only naming failures in attempts `-01/` and `-02/` too.

This compiled diagnostic uses per-entry atomic accounting and a native test
pause. It does not establish the zero-cost ordinary-call target, an entirely
compiled runtime or arbitrary entry/closure races, nested and sleeping calls.
The recurrence is closure without completion of an already admitted call;
the old call need not sleep to expose that separation.

## Root cause

Closing admission cannot finish an already admitted sleeping call.

## Options and trade-offs

Entry gates cheaply stop new-reader extension but add per-batch accounting in this prototype. Existing sleepers need source restart/progress or eventual completion, with semantic and liveness effort. Design P5/P6 targets direct ordinary calls; native bounded timing does not prove that contract or stock-compiled runtime.

## Decision and rule location

The existing rule remains in [CONTRIBUTING.md](../../CONTRIBUTING.md) (honest evidence and prototype scope) and [design.md](../../docs/design.md) (the relevant compilation, context, switching or performance property). The implementation detail above fixes or limits this diagnostic; it adds no admission policy.

Prototype work is listed in [implementation.md](../../docs/implementation.md); native/host controls do not establish compiled component execution.

## Notice it early

Close entries while an old reader sleeps and measure when it actually becomes quiescent.

## Related lessons

[switching proof scope](switching-proof-scope.md), [px1 entry restart partial effects](px1-entry-restart-partial-effects.md).

## RT's compiled holder inspection, October 12

[RT's drain measurement](../archive/experiments/rt-component-runtime/drain-analysis.md)
adds a product C scanner compiled by the project pipeline into admitted eBPF.
An explicit idle-CPU record followed by an old-version saved-task or IRQ-return
record returns `-EBUSY`. An idle prefix alone returns `-EAGAIN`, so the saved
return in its suffix remains inspectable; changing the inventory generation
refuses `-ESTALE`. Separate native/compiled guests match 69 policy cases,
352 complete observations and 138 original Linux min/max calls, with zero
assertion failures. Inspection/refusal preserves all completed component work.

These execution records are diagnostic inputs, not actual suspended frames
discovered by compiled scheduling code. The producer must close affected
admission, enumerate every holder and exclude mutation through publication.
The admitted scanner does not implement that producer, the actual drain,
direct-call switching or retirement. It adds no ordinary-call bookkeeping;
neither switch latency nor ordinary-call overhead is measured.

## Actual compiled boundary producers, October 12

[RT's next measurement](../archive/experiments/rt-component-runtime/boundary-analysis.md)
replaces supplied holder records with its compiled boundary producer in three
actual task entries held before their second original Linux call. The compiled
scanner sees three blockers while held and three→two→one→zero as actors return
and are joined. Seven stale-incarnation completions refuse while their slots
hold new segments of the same code version. Separate KVM guests match eight
trials, 117 full record/state snapshots and 48 source calls, with checked
locals and zero failures. The stock callback loop is test delay, not native
runtime policy. Source min/max calls themselves gain no record operations.

An old output-pointer API also admits a legal alias with the writer generation:
a host counterexample returns success but leaves generation one odd instead
of publishing generation four. Scalar-return APIs remove that alias rather
than checking addresses at run time; final KVM repeats the complete schedule.
Actual admission closure, all-context inventory discovery, nested-context
progress, suspended-frame handover and a code switch remain unestablished.
The reported release/join/inspection samples do not price ordinary calls or
constitute switch latency.

## A pre-permit owner can write after a zero-count copy, October 11

The [owned-counter write control](../../experiments/proto/archive/runtime/entry-object-write/analysis.md)
adds a write consequence to the existing entry-accounting gap. In
`results/proto-entry-object-write-20261011-01/`, all 16 closed, zero-permit
copies per guest occur while a caller still owns an old reference before its
permit. After reopening, that caller increments the old object and runs both
new helpers. The published counter and a fresh fetch/add's returned old value
omit exactly that increment compared with the no-publication history. All
16 controls that finish and join the entire caller before closing and copying
preserve both updates and fetch/add results. This control's join precedes
closure; it is not a general algorithm for draining a closed entry.

Separate native and stock-JIT boots match 96 calls / 192 helper calls each
and 672 stage rows across both boots, with 65 unchanged-budget admissions
and zero final errors. The old write remains memory safe through its owned
reference; copying an earlier value does not transport its later update.
These are legitimate separate object histories, not a compiler bug. A permit
count does not cover the reference-acquisition prelude. Arbitrary acquisition
races, references exported after return, migration and physical reclamation
remain unmeasured. This recurrence adds no product gate or epoch rule; the
[reference](../../experiments/proto/archive/runtime/entry-object-reference/README.md) and
[field-read](../../experiments/proto/archive/typed-memory/entry-object-fields/README.md) controls
retain the corresponding lifetime and consistency observations.

## Compiled closure covers reservation and a delayed prelude, October 12

[RT's admission measurement](../archive/experiments/rt-component-runtime/admission-analysis.md)
selects a binding and reserves its pending record under the same compiled
writer that closes admission. A real delayed prelude acquires neither binding
nor source object before reservation. After closure it refuses, alongside
late entries, without changing the inventory generation or source state.
Existing segments finish while closed; a wrong-version abort refuses, and
reopening retains the completed source updates. Separate native/compiled KVM
guests match 240 observations, 520 denied entries and 48 original Linux calls.

The new schedule finds another inventory omission: a never-used slot is all
zero, so the old scanner reports unsupported kind even when all active calls
have returned. Three native attempts retain nine failed assertions each. The
product scanner now recognizes exactly that unused record; an unknown live
holder remains unsupported. Existing 69-case drain and 117-observation boundary
regressions pass in separate KVM guests. This covers the fixture's entries and
post-drain abort, not complete hardware/scheduling admission, arbitrary queued
arrivals or actual second-version publication. The test harness retains the
refused request; no compiled scheduler queue is established. Entry/control
timings are not ordinary-call overhead or switch latency.

## Resident caller-graph publication after a stable drain, October 12

[RT's publication measurement](../archive/experiments/rt-component-runtime/switch-analysis.md)
adds a compiled writer operation that checks closed admission, prepared typed
selection and an unchanged complete zero drain before publishing/reopening.
Two already resident min/max compilations have different emitted code and
matching original Linux BTF interfaces. Two actual old callers finish before
their independent entry clears records; late preludes retain only request
scalars. Separate KVM guests match eight publications, 384 snapshots and 80
source calls on the same live objects, with busy/stale publication refusals.
A stale completion after zero demonstrates why generation must be checked
under mutation exclusion, rather than treating a preceding zero as permission.

The test entry also loses a validated index when it reloads a request or passes
the cached index by address through a callback. Actual bounds refusals retain
both paths. Keeping the owner index in its stable frame and passing a separate
checkpoint/no prelude context fixes the fixture. Separating entry, return and
delay callbacks also removes the multipurpose delay's record-mutation paths;
the earlier unchanged-budget instruction-limit refusal remains recorded.
These are C entry/fixture corrections, not changes to Linux source bodies or
verifier acceptance. Prepared graphs stay resident: all-context discovery,
independent instruction patches, queued-arrival transport and text retirement
remain open. The linked analysis separates measured test publication latency
from those missing operations.
