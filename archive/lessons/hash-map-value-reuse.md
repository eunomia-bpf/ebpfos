# A retained HASH-map pointer did not retain earlier record contents

## Problem

A running entry can hold a valid map value pointer after its key binding is
replaced. The one-replacement control preserved the old fields, but that did
not establish immutable record contents through later replacements. Correct
pending counts and final reservation/release totals can still hide a changed
work payload. Independent native record snapshots can hide that mutation too.

## Measured evidence

[Two replacements during an old claim](../../experiments/proto/archive/runtime/migration-access-map-storage-reuse/README.md)
holds an admitted entry on CPU 2 after its successful claim and before its
field reads. CPU 1 publishes and completes a successor at the same HASH key,
then publishes another. Both contributions remain correctly counted. In each
of two attempts, all sixteen late-read JIT cases under default preallocation
and all sixteen under BPF_F_NO_PREALLOC read the last increment through the
old pointer. The old and last entries apply that increment twice, replacing
the original increment and finishing four above the accepted sum. The marker
stays intact, pending drains to zero and access releases exactly once.

All sixteen saved-field JIT controls per attempt retain the original increment
and preserve the sum. Every native case preserves it because each invocation
owns an independent record snapshot. Thus each attempt has 32 unlike native/JIT
pairs and sixteen matching pairs. This compares storage models; it does not
establish equivalent native and BPF memory semantics or diagnose a Clang bug.
The old snapshots cannot serve as an oracle for kernel map storage reuse.

The initial compiled controller exits ten after all 48 cases because its
non-preallocated expectation was wrong; queried map flags really are one.
That failure, its sixteen expectation errors and all raw observations remain.
Changing only the controller expectation and rerunning preserves the behavior;
both corrected guests pass. Field bodies, ABI, native/BPF objects and emitted
IR are unchanged. Both attempts retain 192 execution cases / 2,880 snapshots /
384 reports / 2,688 entries; all 96 stock loads admit at unchanged budgets.
Timeouts, recursion misses and unexpected helper/execution errors are zero.
The analysis and nine CSVs retain both attempts and the actual disagreements.

## Mechanism and limits

Linux's preallocated HASH replacement exchanges the current element with a
per-CPU spare; another replacement can reuse the old element. Its non-preallocated
path returns removed elements to the BPF memory cache's current-CPU free list,
which also permits reuse. This source reading is consistent with the changed
held-pointer fields. No pointer addresses are exported, and the experiment
does not prove arbitrary allocation lifetime, scheduling or map behavior.

Bounds and pointer validity do not make field values an immutable snapshot.
A backend for compiled continuations must preserve the source's record lifetime
and mutation protocol. Switching the tested map flag alone did not retain old
values. Saving scalars worked for this finite fixture, whose contract retains
the published increment, but moving Linux loads before calls or waits can change
what they observe. It is not a general lowering. Native differential evidence
must include mutations visible through the source's retained records rather
than silently replacing them with independent copies.

Repeated source synchronization, other CPUs/map types, allocation errors,
cancellation, owner death, generated continuations, actual workqueue drain,
whole-call quiescence and retirement remain open. The current safety and source
semantics requirements remain in [design.md](../../docs/design.md); this adds no rule,
verifier extension, budget increase or product implementation.

## Separate binding and payload slots (2026-10-11)

[Separate payload storage](../../experiments/proto/archive/runtime/migration-access-payload-slots/README.md)
replaces only a scalar HASH binding while entries retain ARRAY payload pointers.
CPU 2 claims slot 0 and holds before its reads; CPU 1 publishes and completes
slot 1, then publishes to slot 0, completed slot 1, or distinct slot 2. All
contributions remain counted. Reusing held slot 0 changes its increment and
finishes four above the accepted sum in all sixteen trials per guest. Reusing
completed slot 1 or using distinct slot 2 preserves it in all thirty-two controls
per guest. Count zero, balanced access release and an intact marker hide the bad
sum. Inactive means claimed, not finished; it cannot authorize storage reuse.

The separate native guest now retains direct pointers to shared C slots rather
than independent entry copies. It observes the same unsafe overwrite as the
stock JIT. All 96 cases / 1,440 snapshots / 192 reports / 1,344 entries match,
including the negative policy; all 48 loads admit at unchanged budgets. First
builds, guests and extraction pass; timeouts and unexpected errors are zero.
This closes the earlier oracle gap for this finite storage arrangement.

A current binding and payload lifetime are different concerns. Rebinding a key
can preserve a running entry's fields only if its chosen storage is not written
again before its last use. The completed-slot control reuses storage only after
that entry returns; it is not a general allocator, reclamation or generation
proof. Preserving actual shared mutations in a native oracle is necessary to
observe these errors. Simultaneous publication, cancellation, allocation
failure, generated continuations and general source lifetime protocols remain
open; the existing architecture and rules are unchanged.

## Payload write before failed binding publication (2026-10-11)

[Binding failure after preparation](../../experiments/proto/archive/runtime/migration-access-binding-failure/README.md)
keeps accepted slot 1 pending while another submission writes a payload and
then really fails insertion of key 1 into a full capacity-one binding HASH.
All 48 failures per guest return -E2BIG (-7); key 0 still selects slot 1.
Removing only the failed count contribution 3→2 is correct, yet leaving its
payload overwrite changes accepted work from delta+4 to delta+6 and finishes
two above the accepted sum in all sixteen trials per guest. Count zero,
balanced release and the intact marker conceal the changed work.

Sixteen restorations of the saved bound payload and sixteen distinct-slot
preparations per guest preserve the accepted sum. Restoration finishes before
that entry begins; simultaneous consumption or rollback ownership is unmeasured.
The distinct slot retains prepared bytes without a binding and is not counted
or executed. All 96 native/stock-JIT cases / 1,344 snapshots / 192 reports /
1,248 entries match, including the bad policy; 48 stock loads admit at unchanged
budgets. First builds, guests and extraction pass; unexpected errors are zero.

Failure of the last binding update does not undo earlier stores to reachable
payload storage. This is another instance of preserving record contents and
source mutation protocols, now during failed publication. Count cleanup alone
cannot restore accepted work. Ordered restoration is a finite control, not a
general concurrent rollback rule; distinct preparation leaves resource cleanup
and later reuse open. The earlier allocation and lifetime limits still apply.

## Restoring saved claim state after consumption (2026-10-11)

[Payload rollback across consumption](../../experiments/proto/archive/runtime/migration-access-payload-rollback/README.md)
holds a failed producer before restoration/cleanup while the accepted entry
claims and completes the overwritten payload. All 48 failures per guest are
actual -E2BIG binding insertions. In all sixteen late-restoration trials per
guest, copying back the saved whole record changes completed active zero back
to one. Failed cleanup correctly removes its last contribution and releases
access. After layout copying, another claim succeeds, uses the old offset to
change the marker and subtracts zero pending to UINT64_MAX. The first accepted
entry also used the failed increment, leaving the counter two too high.

Sixteen restore-before-consumption and sixteen distinct unbound preparation
controls per guest preserve the accepted sum, marker and count; their repeated
claims refuse 125. All 96 native/stock-JIT cases / 1,152 snapshots / 192 reports /
1,056 entries match, including the bad policy. Forty-eight stock loads admit at
unchanged budgets. First builds, guests and extraction pass; timeouts and
unexpected errors are zero. Reservation/release totals balance even when work
is revived. Last failed-contribution cleanup releases access only when it
actually removes the final contribution.

Saved payload includes mutable claim state. Restoring it can reverse completion
metadata without reversing the already-completed field update. Restoration
requires exclusion from consumption or preservation of intervening changes;
this experiment measures the lost claim, not a general ownership solution.
The ordered and distinct-slot controls establish only their finite schedules.
General concurrent rollback, reclamation and source synchronization remain open.

## Ownership before payload preparation (2026-10-11)

[Preparation claim](../../experiments/proto/archive/runtime/migration-access-preparation-claim/README.md)
claims a bound record active 1→2 before writing prepared fields. In all sixteen
early-claim trials per guest, a held-stage consumer observes two and refuses;
after the real binding insertion fails, restoration and own-count cleanup let
the accepted continuation run with its original increment. Sixteen distinct
unbound preparation controls per guest also preserve that increment.

In all sixteen late-claim trials per guest, the accepted entry consumes the
prepared increment before the producer claims ownership. The later comparison
observes zero and refuses restoration. This prevents the preceding experiment's
revived claim, marker change and count underflow, yet leaves the counter two
above the accepted sum. No final repeat succeeds under any policy. Counts drain
to zero and reservation/release totals balance even with the wrong increment.

All 96 separate native/stock-JIT cases / 1,248 snapshots / 192 reports / 1,152
entries match, including the wrong-sum policy. All 48 stock loads admit at
unchanged budgets; first builds, guests and extraction pass. Forty-eight binding
failures per guest are actual -E2BIG insertions; timeouts and unexpected errors
are zero. Native slots remain shared and expose the same mutations.

Ownership acquired after a visible payload mutation can prevent stale rollback
without undoing the already-observed effect. The early claim excludes consumption
before this mutation in the finite fixture; it is a source synchronization phase,
not a verifier change or general compiler rule. Successful-publication handoff,
reservation/restoration failures, other producers and general source lifetime
protocols remain open. Existing architecture and safety rules are unchanged.

## Payload ownership after count refusal (2026-10-11)

[Claim reservation failure](../../experiments/proto/archive/runtime/migration-access-claim-reservation-failure/README.md)
holds a producer after payload active 1→2 ownership and before pending-count
comparison. A competitor reserves and publishes a distinct accepted continuation,
raising pending one to two. The held producer really loses its comparison,
expected one/observed two; it publishes nothing and subtracts no contribution.

Releasing its payload claim 2→1 preserves both accepted increments in all sixteen
trials per guest. Pending drains to zero, access releases once and copying
succeeds. Leaving the claim held strands the original accepted continuation in
all sixteen trials per guest: only the competitor completes, pending stays one,
access remains held, and copying/reading refuse. The missing original increment
is 3, 5, 7 or 9. The retained count corresponds to real accepted work.

All 64 separate native/stock-JIT cases / 960 snapshots / 128 reports / 896 entries
match, including the blocked policy. All 32 stock loads admit at unchanged
budgets. First builds and guests pass; a stale expected BTF member total in the
first extraction is retained and corrected on the same raw execution. Timeouts,
count underflows, marker changes and unexpected execution errors are zero.

Payload ownership and pending-count ownership have separate acquisition points.
Failed count acquisition can still require releasing an earlier payload claim;
subtracting a never-acquired contribution would instead damage accepted work.
This finite schedule extends the existing ownership lesson; publication handoff,
restoration failure and arbitrary producer/cancellation protocols remain open.

## Successful publication from an owned payload (2026-10-11)

[Publication handoff](../../experiments/proto/archive/runtime/migration-access-publication-handoff/README.md)
claims the original payload active 1→2, reserves pending one to two and really
publishes a new continuation through a distinct slot/binding. It holds before
original-claim release. Both policies release that claim 2→1 successfully.

All sixteen ready new records per guest complete during the hold, decrementing
pending two to one without releasing access. Original completion after claim
release drains pending one to zero, releases access once and permits layout
copying. The new completed phase stays zero and all repeated claims refuse.
All sixteen new records carrying the copied preparation phase two remain
unclaimable, even after original-claim release. The original completes but
pending stays one, access stays held and copying/reading refuse. Missing new
increments are 5, 7, 9 or 11; markers stay intact and counts never underflow.

All 64 separate native/stock-JIT cases / 960 snapshots / 128 reports / 896 entries
match, including blocked cases. All 32 stock loads admit at unchanged budgets;
first builds, guests and extraction pass. Timeouts and unexpected execution
errors are zero. All publications are actual successes, not fixture-injected
failures or phantom counts.

Original ownership and new-work readiness belong to different records. Releasing
the former cannot ready a copied private preparation phase in the latter.
This finite handoff extends the existing lesson; restoration failure, arbitrary
producer/cancellation schedules and generated ownership protocols remain open.

## Claim release after a real restoration failure (2026-10-11)

[Restoration failure](../../experiments/proto/archive/runtime/migration-access-restoration-failure/README.md)
claims the original payload active 1→2, prepares fields in its bound slot and
really fails binding insertion (-E2BIG). Rollback using BPF_NOEXIST on the
existing ARRAY slot then really fails -EEXIST; no saved fields are restored.

All sixteen ignored failures per guest release active 2→1 and let accepted work
apply the prepared increment. The counter is two high despite pending zero,
one access release and successful layout copying. All sixteen checked failures
retain active two and avoid that update, but leave accepted work blocked at
pending one, with copy/read refusal. All sixteen successful BPF_ANY restorations
preserve the original increment and finish. Markers stay intact, no count
underflows and no repeated claim succeeds. Retaining ownership alone is not a
completed recovery protocol; the saved fields here are local to the producer.

All 96 separate native/stock-JIT cases / 1,248 snapshots / 192 reports / 1,152
entries match, including wrong sums and blocked work. Each guest records 32
actual -17 restorations and 48 actual -7 publications. All 48 stock loads admit
at unchanged budgets; first builds, guests and extraction pass. Timeouts and
unexpected execution errors are zero. This is a controlled map-flag refusal,
not an injected error or allocation-failure measurement.

Payload ownership and count cleanup cannot substitute for rollback success.
Release after failed restoration may expose failed preparation as accepted work;
refusal prevents that effect here but leaves progress unrecovered. Other error
classes, retained recovery state and concurrent ownership protocols remain open.

## Later recovery from retained payload fields (2026-10-11)

[Restoration recovery](../../experiments/proto/archive/runtime/migration-access-restoration-recovery/README.md)
retains original offset/increment and validity in three shared words before
failed preparation. Publication and initial restoration really fail -E2BIG and
-EEXIST. The producer removes only its failed count contribution, keeps active
two and returns. Later recovery claims active 2→3, performs actual successful
restoration, clears validity and releases active 3→1 without changing pending.

All sixteen saved-field recoveries per guest preserve the accepted increment
and finish correctly. All sixteen current-field recoveries per guest restore
the prepared increment and finish with the counter two high. Both balance
pending/access, copy successfully and preserve markers. The journal exists in
both policies; the negative control ignores its original values. All 64 repeat
recoveries per guest refuse on ready or completed phases, without reviving work.

All 64 separate native/stock-JIT cases / 1,088 snapshots / 128 reports / 1,024
entries match, including wrong sums. Each guest has 32 actual failed publications,
32 actual initial restoration failures and 32 successful recovery restorations.
All 32 stock loads admit at unchanged budgets; first builds, guests and extraction
pass. Timeouts and unexpected execution errors are zero. The three journal words
persist in the shared state across producer return, rather than a local record.

Exclusive recovery and a successful store cannot reconstruct original values
from a payload already changed by failed preparation. Retained original fields
recover accepted work in this finite schedule; concurrent recovery, reuse,
interrupted journal publication and another recovery failure remain open.

## Returning failed recovery ownership for retry (2026-10-11)

[Recovery retry](../../experiments/proto/archive/runtime/migration-access-recovery-retry/README.md)
starts with accepted work claimed and original fields retained after real
publication/initial-restoration failures. Recovery claims active 2→3 and its
store really fails -EEXIST. Both policies preserve journal validity and pending
one. Sixteen claims per guest return phase 3→2; sixteen keep active three.

All ordinary consumers after the failure refuse under both policies, without
applying prepared fields or changing pending. Returning phase two lets all
sixteen correct-operation retries per guest claim recovery, restore original
fields and finish accepted work, releasing access once and permitting layout
copying. Keeping the returned call's running phase blocks all sixteen retries:
no store is attempted, accepted work remains pending, and copying/reading refuse.
Both preserve markers, without count underflow or revival of completed claims.

All 64 separate native/stock-JIT cases / 1,088 snapshots / 128 reports / 1,024
entries match, including blocked work. Each guest records 32 actual -7
publications, 64 actual -17 stores and sixteen successful retry restorations.
All 32 stock loads admit at unchanged budgets; first builds, guests and extraction
pass. Timeouts and unexpected execution errors are zero. The failure is a
controlled real map-flag refusal, not an injected return or allocator/OOM test.

A returning recovery failure needs a phase a later recovery can acquire.
Returning recovery ownership is separate from reopening ordinary consumption;
phase two protects prepared fields while permitting this retry. This measures
one failed recovery and one retry, not repeated-failure progress, concurrent
recovery, owner death or call-frame/code retirement.

## Series summary and closure (maintainer, 2026-10-11)

The payload-ownership/recovery series is stopped. The current
[recovery retry](../../experiments/proto/archive/runtime/migration-access-recovery-retry/README.md)
is already published as `bda67f52b`; no further replacement-protocol variants
will run before the core compiler/verifier blockers are covered.
[Series evidence](hash-map-value-reuse-series.csv) links the ten related
prototype records, including the earlier storage controls. Their finite schedules
establish these connected lessons:

- A retained pointer preserves an address/lifetime contract, not the earlier
  record contents. Reused shared storage can change work already claimed;
  independent native snapshots can conceal that change.
- Pending-count ownership, payload ownership and new-work readiness are separate
  resources. Correct counts and balanced releases can coexist with the wrong
  increment. Claim before a reachable write; return claims actually acquired
  after count refusal; publish a new record in its own ready state.
- Restoring saved claim state after consumption can revive completed work.
  A late claim refusal prevents that replay but cannot undo an increment already
  observed and applied. Exclusion must cover mutation and restoration.
- A real failed restore followed by reopening consumption can expose failed
  preparation. Keeping ownership prevents that effect here but leaves recovery
  incomplete. A later successful store still needs the original fields retained
  across producer return, rather than rereading the changed payload.
- A returning recovery failure needs a phase the next recovery can acquire.
  Returning running phase three to needs-recovery phase two permits the measured
  retry while still excluding ordinary consumers. Retaining phase three strands
  accepted work even with a valid journal. Neither recovery subtracts accepted work.

Stock admission and native/JIT agreement include deliberately incorrect or
blocked policies; neither alone establishes OS equivalence. The records preserve
actual helper failures, initial setup/extraction failures, image differences and
finite-schedule limits. They establish no automatic ownership lowering, general
concurrency/owner-death protocol, code retirement, WK gain or eBPF kernel boot.
The existing design and safety rules remain unchanged.

The series answered progressively narrower variations rather than reducing the
current compiler's leading blocked closures. PX2 now returns to WK's measured
verifier-limit and loop-bound failures, ranked by compiled callers reaching them.
One real core function family per prototype will compare a generic compiler
transformation under unchanged stock limits with separately run native Linux.
The next family is `_parse_integer_limit`, the highest measured failure in the
recorded `175901Z` graph (12,390 compiled callers; overlapping reach, not an
isolated closure-gain estimate). Earlier watermark/GCD/XArray steps already have
execution records; they are not repeated merely to restart the workstream.
