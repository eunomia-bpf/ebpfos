# An atomic migration claim did not make the new fields ready

In [migration-claim-ready](../../experiments/proto/archive/runtime/migration-claim-ready/README.md),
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
This differs from [publishing the wrong set of layout users](../../experiments/proto/archive/native-abi/layout-user-publication/README.md):
here one accessor already selects its fields by the actual tag, whose
premature ready value supplies the wrong interpretation.

## A writer had selected the old layout before busy was claimed

[Migration active access](../../experiments/proto/archive/runtime/migration-active-access/README.md)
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
Design replacement safety and CONTRIBUTING.md retain the requirements; no new
product or verifier rule is added.

## A successful access retry retained an earlier field selection

[Migration access retry](../../experiments/proto/archive/runtime/migration-access-retry/README.md)
holds an ordinary writer after it reads original=0 and selects counter offset
0, but before reserving access. Migration claims busy, swaps the two words
and publishes ready=2. The writer's first CAS expecting 0 fails against 2;
both policies then reserve ready=2 to active=6 successfully. All 16 retries
retaining the old offset per separate native/stock-JIT KVM guest increment
the marker at offset 0. Write returns, following reads, final counter, marker
and sum are wrong despite successful exclusive access and release back to 2.

All 16 controls select offset 8 again from the version that their retry owns.
They preserve every original-access value and return. Native and JIT match
96 trials, 768 shared snapshots and 192 actor reports; all 48 stock loads
admit. Each guest completes 304 source entries and 48 held writers. Its
96 ordinary writes make 96 first access claims, 32 fail, and all 32 retries
succeed; all 96 completed reservations release. Unexpected errors, recursion
misses and diagnostic timeouts are zero. First builds, guests and extraction
succeed, with compressed primary evidence retained.

The earlier active-access control acquired its reservation before the hold.
Here a successful retry owns the current layout but can still retain a field
address selected before that ownership. Recomputing that selection from the
owned version protects the demonstrated boundary without extra shared bytes.
It adds selection work on the retry path; no relative performance is measured.
Multiple readers/writers, repeated failures, version reuse, source locks/RCU,
automatic lowering and general retirement remain open. This extends the
existing migration lesson; design replacement safety and CONTRIBUTING.md retain
the requirements, with no new product or verifier rule.

## Releasing one writer erased another active reservation

[Migration access count](../../experiments/proto/archive/runtime/migration-access-count/README.md)
measures two successful overlapping reservations. CPU 2 reserves access and
holds before its field increment. CPU 1 reserves a second access, updates the
counter and returns. All 16 releases clearing the shared count per separate
native/stock-JIT KVM guest erase CPU 2's reservation and permit migration.
The held writer later increments the migrated marker through its original
field offset. Its return, subsequent reads, final counter, marker and sum
are wrong, despite completed releases and ready=2 at completion.

All 16 controls subtract only CPU 1's reservation, leaving CPU 2 counted.
The first migration claim observes the remaining reservation and fails;
retry after the held writer returns preserves every original value and return.
All 16 return-before-claim controls also preserve the history, despite using
the clearing policy. Waiting for both actual invocations protects that control;
it does not repair the incorrect count. Native and JIT match 128 trials,
1,408 shared snapshots and 256 actor reports; all 64 stock loads admit.
Each guest executes 496 entries, 192 successful writer reservations/releases
and 64 held writers, with zero diagnostic timeouts or unexpected execution
errors. Builds and guests succeed first time. An inherited host extraction
field-count error is corrected and retained with compressed primary evidence.

Migration can use a shared access count only if one release preserves other
admitted accesses. Subtracting one reservation protects the measured boundary
with the same shared record. Only two writers and one migration are measured;
count overflow, owner death, arbitrary readers/writers, source locks/RCU,
automatic lowering, relative performance, general access quiescence and code
retirement remain open. Design replacement safety and CONTRIBUTING.md retain the
requirements; no new product or verifier rule is added.

## Releasing a read between field loads changed its result

[Migration read release](../../experiments/proto/archive/runtime/migration-read-release/README.md)
reserves original-layout access and reads the counter, then holds before
loading the marker through its already selected field address. All 16 releases
before the second load per separate native/stock-JIT KVM guest permit migration
between the loads. The reader gets the original counter twice and returns the
wrong weighted result. It never changes the data; all later reads, writes,
fresh pairs and final logical states match the unchanged cohort. Final-state
comparison alone misses the incorrect read in flight.

All 16 controls retain access through both loads, making the first migration
claim observe the reservation and fail. Migration after reader return preserves
the pair and every return. All 16 return-before-claim controls also preserve
the history. Native and JIT match 128 trials, 1,280 shared snapshots and
256 actor reports; all 64 stock loads admit. Each guest completes 432 entries,
192 successful access reservations/releases and 64 held pair reads, with zero
diagnostic timeouts, recursion misses or unexpected execution errors. First
builds, guests and independent extraction succeed; compressed evidence remains.

The reservation must cover the remaining field loads if migration uses it to
decide when field meanings may change. Holding it through both loads protects
this measured boundary with the same shared record. It establishes no snapshot
against ordinary concurrent writers; none runs between the held pair's loads.
Only one reader and one migration are measured. Arbitrary readers/writers,
count overflow, owner death, source locks/RCU, automatic lowering, relative
performance, general quiescence and code retirement remain open. Design
replacement safety and CONTRIBUTING.md retain the requirements; no new product or
verifier rule is added.

## Nested access during closure changed an admitted outer call

[Migration nested access](../../experiments/proto/archive/runtime/migration-nested-access/README.md)
holds an outer call after it reserves access and updates the counter, but
before its direct helper's second update. Migration closes new admission while
retaining that reservation. All 16 fresh helper reacquisitions per final
separate native/stock-JIT KVM guest reject with 16, leaving the outer call's
first update visible and omitting the second. Outer return, following reads,
final counter, sum and update count differ from the unchanged cohort.

All 16 helpers using the field address covered by their outer reservation
complete both updates; all 16 return-before-close controls preserve every
value and return too. All 48 independent late writers reject under the three
migrated policies. Using outer access does not reopen new admission. Migration
copies only after outer return and reservation drain. The final native/JIT pair
matches 128 trials, 1,408 shared snapshots and 256 actor reports, with 464
entries and 64 held outer calls each; all 64 final loads admit. Expected nested
and late rejections are distinct from zero unexpected execution errors,
recursion misses and diagnostic timeouts.

The first complete native run is retained and matches the repeated native run.
Its compiled load rejects before execution because LLVM lowers an outer-pointer
or NULL choice to a pointer mask. Two separate direct helper entries admit
without changing verifier semantics or budgets; the existing
[pointer-mask lesson](masked-pointer-narrow-stack-spill.md) records this
recurrence. First independent extraction succeeds and compressed evidence remains.

Closure must distinguish an independent new caller from a helper continuing
an outer call that already owns access. Reusing the caller's still-live field
address protects this measured boundary without another reservation, but
establishes no transferable permit or general lifetime proof. Only one nested
call, object and closure are measured. Recursion, exported references, source
locks/RCU, automatic lowering, relative performance, general quiescence and
retirement remain open. Design replacement safety and CONTRIBUTING.md retain the
requirements; no product or verifier rule is added.

## A reservation on one object did not protect its helper's other object

[Migration access object](../../experiments/proto/archive/runtime/migration-access-object/README.md)
separates the object reserved by the outer call, A, from the object updated by
its direct helper, B. Both have the same type and remain allocated. The outer
call holds A's reservation after updating A and selecting B's counter address.
All 16 policies without a separate B reservation per native/stock-JIT KVM
guest allow B to migrate while A's access remains active. The helper later
updates B's marker through its original counter address. Helper return, later
reads and B's final counter, marker and sum are wrong; A's state remains correct.

All 16 controls reserve B before selecting its address. Closure retains B's
count, and an actual early copy attempt rejects with 16 while B is active.
After the helper updates B and releases its reservation, copying succeeds and
every original observation is preserved. All 16 return-before-target-close
controls preserve the history too. All 48 independent late writers to B reject.
Native and JIT match 128 trials, 3,072 object snapshots and 256 actor reports;
all 64 loads admit. Each guest completes 480 entries, 160 reservations/releases
and 64 held outer calls, with zero diagnostic timeouts, recursion misses or
unexpected errors. First builds, guests and independent extraction succeed;
compressed primary evidence remains.

The earlier nested-access control used a field address in the same object
covered by the outer call. Here owning A does not keep B's field meanings
stable. Separately reserving B adds one reserve/release pair while retaining
both record layouts; no relative performance is measured. Only two live
objects, one helper and one migration are measured. Arbitrary object graphs,
source locks/RCU, owner death, count overflow, automatic lowering, general
quiescence and retirement remain open. Design replacement safety and CONTRIBUTING.md
retain the requirements; no product or verifier rule is added.

## Transferred access outlived its parent entry

[Migration access handoff](../../experiments/proto/archive/runtime/migration-access-handoff/README.md)
measures a parent that returns after its first counter update, leaving a second
update in a continuation record. Releasing the reservation on return and
attempting ordinary admission in the later continuation makes all 16
continuations per separate native/stock-JIT KVM guest reject after closure.
Copying and subsequent calls succeed, but the second updates are absent.

All 16 controls transfer the original reservation to the continuation. Closure
keeps that reservation, every early copy rejects, and the continuation updates
the original field and releases access before copying succeeds. All 16
completion-before-close controls also preserve both updates. All 48 independent
late writers reject. Native/JIT match 128 final trials, 1,536 full state snapshots
and 960 source entries; 64 loads admit with unchanged budgets. Each guest has
144 successful reservations/releases, zero recursion misses or unexpected
errors. The first native guest completes all trials but an incorrect expected
entry count flags 48 cases; correcting only that count preserves identical
source history and BPF bytes. All three actual boots and their extraction are
recorded, with compressed evidence retained.

The earlier nested helper remained inside its active outer invocation. This
fixture transfers one scalar reservation across an actual parent return to a
separate invocation. Ending that parent does not end its already admitted work;
fresh admission after closure can change the operation. Retaining the
reservation covers the demonstrated gap without admitting independent callers.
It is an ordered protocol diagnostic, not a workqueue, product per-call charge,
general continuation ownership rule or proof of quiescence. Replay, cancellation,
owner death, source lock/RCU discipline, overflow and code retirement remain
open. Replacement safety stays in design.md; no product or verifier rule changes.

## Cancellation released access after its continuation had started

[Migration access cancel](../../experiments/proto/archive/runtime/migration-access-cancel/README.md)
continues the transferred-reservation measurement. A parent returns with a
reservation and pending continuation. CPU 2 starts that continuation and holds
a selected counter address. All 16 policies per separate native/stock-JIT KVM
guest that leave it marked pending let cancellation win and release its access.
Copying then moves the counter. On resumption the continuation updates the
marker through its old counter address; a late cancelled-state observation
avoids double release but cannot undo the field update.

All 16 controls atomically claim running before selecting the field. Pending
cancellation rejects while running, early copying also rejects, and completion
releases the reservation before copying succeeds. Both increments are retained.
All 16 pre-start cancellation controls release pending access and suppress the
later continuation with 125, preserving the marker. All 48 independent late
writers reject. Native/JIT match 128 trials, 1,536 snapshots and 256 actor
reports; all 64 stock loads admit with unchanged budgets. Each guest executes
576 entries, 128 reservations/releases and 48 held continuations, with zero
timeouts, recursion misses or unexpected errors. First builds, both guests and
first independent extraction succeed; compressed evidence remains retained.

Counter and final-read values alone match between the negative policy and
successful pre-start cancellation, but only the former changes the marker.
Cancelling pending work must also exclude startup before releasing its reserved
access. The measured running claim provides that boundary without disabling
pre-start cancellation. It is one explicit scalar protocol, not a workqueue
implementation, a proposed product per-call charge or a general lifetime rule.
Replay, record reuse, owner death, overflow, source lock/RCU discipline, generated
continuations, whole-call drain and retirement remain open. Design replacement
safety retains the requirement; no product or verifier rule changes.

## A cancelled entry claimed the next continuation's reservation

[Migration access reuse](../../experiments/proto/archive/runtime/migration-access-reuse/README.md)
holds an old continuation before its running claim, after it saves pending,
increment and field offset. Cancellation releases the old reservation; copying
moves the counter; a second parent reuses the record with a new reservation.
All 16 phase-only reused claims per separate native/stock-JIT KVM guest then
succeed, use the first increment at the first offset, update the marker and
consume the second parent's reservation. The new continuation sees done and
rejects with 125, leaving its counter update missing. Reservation and release
totals still balance.

All 16 controls include the attempt in the saved comparison word. The old claim
sees the second attempt, returns 125 without changing its record or reservation,
and the fresh continuation completes the new counter update. All 16 controls
that join the old entry before reuse preserve the new work too. Native/JIT
match 96 trials, 1,248 snapshots and 192 actor reports; all 48 stock loads admit
with unchanged budgets. Each guest executes 528 entries, 144 reservations and
releases, and 48 held old entries. First builds, guests and extraction succeed;
timeouts, recursion misses and unexpected errors are zero. Both guests report
TSC instability; no timing claim is made. Compressed evidence remains retained.

Claiming running excluded cancellation in the preceding measurement, but the
pre-claim path can remain active after cancellation. Reusing pending restores
its comparison value and lets the old entry claim unrelated new work. A current
phase and balanced counts do not associate its saved address with the new
reservation. This repeats the comparison-value trap measured for migration undo
and now demonstrates the lost normal continuation and wrong-field write.
Retaining the saved attempt or joining before reuse covers this ordered case.
Only two attempts and stable operand sampling are measured; wrap, arbitrary
record writers, owner death, source lock/RCU discipline, real workqueues,
generated continuations, general quiescence and retirement remain open.
Replacement safety remains in design.md; no product or verifier rule changes.

## Packed count overflow admitted copying with pending work

[Migration access capacity](../../experiments/proto/archive/runtime/migration-access-capacity/README.md)
measures a previously untested count boundary. The fixture deliberately assigns
eight bits to two phase bits and six reservation-count bits. Sixty-four actual
parent entries retain reservations in distinct continuation records; no count
is seeded to represent fictitious calls. The final reservation wraps the packed
word 252→0 despite all 64 records remaining active. All four early-copy trials
per separate native/stock-JIT KVM guest close and copy at that false zero.
Every one of their 256 subsequent continuation increments changes the marker
through its saved counter address, leaving the counter updates missing.
Releases still balance modulo 256 and final active flags clear.

All four capacity-guard controls reject reservation 64 with 75 before writing,
retain 63 active records at word 252, reject copying at closed word 253, then
complete all admitted work and copy correctly. All four drain-first controls
complete all 64 updates before copying and preserve them too. The no-copy
controls demonstrate that wrapping arithmetic can balance after completion
without changing field meaning. Native/JIT match 32 trials and 4,176 actual
source entries; all sixteen loads admit with unchanged budgets. Each guest
executes 2,088 entries, 1,020 reservations/releases, four explicit capacity
rejections and twelve migrations. First builds, guests and independent
extraction succeed; unexpected errors and recursion misses are zero.
Compressed evidence remains retained.

A count used to permit field movement must distinguish representational wrap
from completion. Subtracting only one's own reservation, as in the earlier
count-release control, does not prevent this separate boundary. Rejecting at
capacity protects the measured case but changes admission by returning an
explicit error; it does not silently discard admitted work. Draining first is
the other control. The deliberately small representation makes the boundary
measurable with real records and is not the product's width. Production count
bounds, concurrent writers, owner death, retry, general quiescence and retirement
remain open. No per-call product charge, compiler or verifier rule is added;
replacement safety remains in design.md.

## Failed continuation publication leaked an access reservation

[Migration access publish failure](../../experiments/proto/archive/runtime/migration-access-publish-failure/README.md)
measures a real kernel HASH map at capacity one. The first parent publishes a
pending continuation and returns with its reservation retained. The second
parent reserves access, but publishing a different key fails with raw -E2BIG=-7.
Both separate native and stock-JIT KVM guests use actual kernel map capacity;
no fixture boolean or host model injects the failure. All 32 second attempts
per guest fail, leave the new key absent and perform no counter write.

All 16 policies that leave the failed entry's reservation behind retain count 4
after the existing continuation completes and its record becomes inactive.
Later copy/read attempts reject with 16 even though no active record remains.
All 16 cleanup controls subtract only the failed reservation, preserve existing
access during early closure, then copy/read correctly after its completion.
Counter, marker and successful continuation return match the no-failure control
in every policy; the missing cleanup blocks progress rather than corrupting
fields. Native/JIT match 96 trials and 640 source entries; all 48 stock loads
admit with unchanged budgets. Each guest takes 80 reservations, releases 64 and
retains 16 in the negative cases. First builds, guests and independent extraction
succeed, with zero recursion misses or unexpected errors. Compressed evidence
remains retained.

A count can lose correspondence with active work on the failure path too:
finishing every published continuation does not release access whose record
never existed. Returning an error does not undo the preceding acquisition.
Releasing the failed entry's own reservation restores the pre-attempt count
without clearing the existing reservation. Only real HASH capacity exhaustion
and serialized calls are measured; ENOMEM, concurrent publication, retry,
record deletion/reuse, owner death, source lock/RCU discipline, general quiescence
and code retirement remain open. Two blocked copy attempts are observed, not an
infinite-hang claim. No per-call product charge or compiler/verifier/kernel rule
is added; replacement safety remains in design.md.

## A continuation finished before its publisher's last access

[Migration access ready](../../experiments/proto/archive/runtime/migration-access-ready/README.md)
measures a successful publication while the parent remains held before its
last counter write. A continuation claims the visible record, performs its
increment and releases transferred access. All 16 early publications per
separate native/stock-JIT guest let copying proceed while the parent is still
active. The parent's resumed write increments the marker at its saved counter
address, omits its increment from the moved counter and returns the wrong value.
All 16 publications after the last write reject early consumption/copying and
preserve the fields; all 16 finish-before-close controls also preserve results.

Native/JIT match 96 trials, 1,152 state rows and 192 reports; each guest executes
480 source entries with 96 reservations and 96 releases. All 48 stock loads
admit at unchanged budgets. First builds, first native run, compiled retry and
independent extraction succeed. The first compiled archive is incomplete at the
transport deadline; unexpected errors, hold timeouts and recursion misses in
the completed native/JIT pair are zero.
Compressed execution and verifier evidence remains retained.

A transferred reservation must cover remaining parent accesses as well as
continuation accesses. A visible pending record can complete before its
publisher; balanced acquisition/release totals do not establish that the parent
finished using its saved field address. Publishing after the last write protects
this measured interval. Consumption between that publication and actual parent
return, general memory ordering, source workqueues, generated continuations,
owner-death recovery, source lock/RCU discipline, whole-call quiescence and code
retirement remain open. This is another early-release case of the existing
access/readiness trap, not a new product per-call charge or compiler/verifier
rule; replacement safety remains in design.md.

## First completion released a pending sibling's access

[Migration access siblings](../../experiments/proto/archive/runtime/migration-access-siblings/README.md)
measures one parent returning with two continuation records protected by one
transferred reservation. All 16 first-completion releases per separate native
and stock-JIT KVM guest allow copying while the second record remains pending.
That sibling's saved counter address then selects the marker: its increment
is missing from the counter, and its return is wrong. All 16 last-completion
releases reject early copying with 16, retain protection for the sibling and
copy correctly after both updates. All 16 finish-before-close controls preserve
results. The parent has actually returned before either continuation begins;
this differs from the preceding publication-before-parent-access window.

Native/JIT match 96 trials and 864 actual entries. Each guest completes 96
continuations, takes/releases 96 reservations and performs 48 migrations.
All 48 stock loads admit with unchanged budgets; first builds, guests and
independent extraction succeed, with zero unexpected errors or recursion misses.
The native boot reports TSC instability, so no timing conclusion is made.
Compressed raw evidence remains retained.

A shared reservation protects a group only while it covers every remaining
protected access. Completing the first sibling does not finish the group.
Every policy ends with remaining work zero, both records inactive, balanced
counts and ready=2; these final values do not establish that the earlier copy
was safe. Releasing on the last completion preserves this controlled pair.
The test serializes entries and uses explicit records, not Linux workqueues or
generated continuations. Concurrent siblings, new work added during completion,
partial submission, cancellation, owner death, source lock/RCU discipline,
whole-call quiescence and code retirement remain open. This extends the existing
early-release trap without adding a product per-call charge or changing a
compiler/verifier rule; replacement safety remains in design.md.

## Partial group submission retained nonexistent completion work

[Migration access partial group](../../experiments/proto/archive/runtime/migration-access-partial-group/README.md)
measures one parent taking one shared reservation for two planned continuations.
The first publication into a real capacity-one HASH map succeeds; the second
fails -E2BIG=-7. Both separate native/stock-JIT KVM guests use actual kernel maps.
All 48 second attempts per guest fail, leaving key 1 absent and key 0 intact.
The parent returns error 7 with its first publication and counter increment
already committed. This differs from the earlier failed-publication test's
second parent, which owned a separate reservation and performed no counter write.

All 16 policies that retain the failed child's completion contribution end with
remaining=1 and retained access even after every stored continuation finishes;
late copy/read reject 16. All 16 policies that subtract the failed contribution
and release the whole group allow early copying, then send the successful
child's saved-address increment into the marker. All 16 failed-child-only
cleanups preserve that child's protection, reject early copying and match the
one-child control's final fields/read after completion. The group's ownership
flag prevents double release in the premature-release cases; no count underflow
or wrapping creates the result.

Native/JIT match 128 trials / 768 source entries. Each guest completes 64 stored
continuations, takes 64 reservations, releases 48 and retains sixteen in the
negative missing-cleanup cases. All 64 stock loads admit at unchanged budgets;
first builds, guests and independent extraction succeed, with zero unexpected
errors or recursion misses. Compressed raw evidence remains retained.

Planned completion work differs from stored work after partial submission.
Cleanup must remove the nonexistent child's contribution while retaining access
for already published work. Releasing an entire group is not the same as
releasing a failed entry's separate reservation. This extends the existing
cleanup/early-release trap. Only a real storage-capacity failure and serialized
entries are measured; general allocation failure, concurrent submission,
cancellation, owner death, source lock/RCU discipline, generated continuations,
whole-call quiescence and retirement remain open. Two blocked copy attempts are
observed, not an infinite-hang claim. No product per-call charge or compiler,
kernel or verifier rule changes; replacement safety remains in design.md.

## A descendant joined after the group's last reservation was released

[Migration access descendant](../../experiments/proto/archive/runtime/migration-access-descendant/README.md)
starts with one parent reservation and one pending continuation. After the
parent returns and admission closes, that continuation creates a descendant.
All 16 late enrollments per separate native/stock-JIT KVM guest subtract the
last completion and release access before increasing remaining work and
publishing the descendant. Copying succeeds while that new record remains
pending; its saved counter offset then increments the marker, loses its counter
update and returns the wrong value. All 16 enrollments before completion release
retain access, reject the between-children copy with 16 and preserve both updates
when the descendant finishes. All 16 controls finish both before copying and
also preserve results, despite the same late-enrollment policy.

The descendant did not exist when the parent returned. This differs from two
initial siblings and a failed second submission. Every policy closes admission
before either continuation starts. Increasing remaining work after release
cannot restore the group's access. The group's ownership flag prevents double
release: final counts balance and both records are inactive even in corrupted
cases. Those final values do not establish safety of the earlier copy.

The final native/JIT pair matches 96 trials / 960 actual entries; each guest
creates 48 descendants, completes 96 continuations and takes/releases 96
reservations. All 48 stock loads admit at unchanged budgets. A complete earlier
pair is retained: its control was inaccurately named finish-before-close;
correcting that string to finish-before-copy and repeating preserves identical
BPF/native field-body objects and matching histories. Combined extracts retain
192 trials / 1,920 entries and 96 admissions, including original policy names.
Both builds, four guests and extracts pass with zero unexpected errors or
recursion misses. Compressed raw evidence remains retained.

New work must join the protected group before its last access is released.
This extends the existing early-release trap, with serialized explicit source
entries. Concurrent enrollment, memory ordering, real workqueue drain, failure,
owner death, source lock/RCU discipline, generated continuations, whole-call
quiescence and retirement remain open. No product per-call charge or compiler,
kernel or verifier rule changes; replacement safety remains in design.md.

## Zero pending work was revived before a selected release

[Migration access zero enrollment](../../experiments/proto/archive/runtime/migration-access-zero-enrollment/README.md)
measures a group still holding access after its last completion has reduced
pending work to zero. CPU 2 performs its field update, subtracts completion and
holds before releasing the reservation. CPU 1 sees group ownership=1 and
attempts enrollment during that interval. All 16 flag-only enrollments per
separate native/stock-JIT KVM guest accept pending 0→1 and publish a descendant.
CPU 2's saved last-completion result still causes release on resume. Copying
then succeeds while the descendant remains pending; its saved counter offset
updates the marker and loses its accepted counter increment.

All 16 nonzero-count checks reject enrollment with 125 and publish no record;
a subsequent inactive-record attempt also rejects. Every admitted update is
preserved. All 16 controls that enroll into pending work before CPU 2 starts
retain access after its completion and preserve both updates. Their enrollment
uses the flag-only policy at a positive count. The guarded positive-count CAS
and comparison races/retries are not executed. This measures refusal to revive
zero pending work, not a general concurrent enrollment algorithm.

Native/JIT match 96 trials / 1,248 snapshots / 192 reports / 1,056 entries.
Each guest observes 48 held completions (32 with zero pending work), accepts
32 enrollments, rejects sixteen, completes eighty continuation attempts and
rejects sixteen. All 48 stock loads admit at unchanged budgets; first builds,
guests and extraction succeed with zero timeouts, recursion misses or unexpected
errors. Every final pending count is zero, both records are inactive and each
trial takes/releases exactly one reservation, even in the corrupted cases.
Compressed raw evidence remains retained.

Unlike the preceding enrollment-after-release test, the reservation is still
active when enrollment occurs. Ownership alone cannot authorize new work after
a last completion has selected release. This extends the existing early-release
trap. General enrollment races, publication ordering, cancellation, failures,
owner death, real workqueue drain, source lock/RCU discipline, generated
continuations, whole-call quiescence and retirement remain open. Counts are a
diagnostic, not a product per-call charge. No compiler, kernel or verifier rule
changes; replacement safety remains in design.md.

## A positive pending count changed before enrollment

[Migration access enrollment compare](../../experiments/proto/archive/runtime/migration-access-enrollment-compare/README.md)
measures producers that all initially observe group ownership=1 and pending=1.
CPU 2 saves that count and the descendant's offset, then holds before enrollment.
CPU 1 completes the last continuation, decrements pending 1→0, releases access
and copies the fields. All 16 separate nonzero-check/increment policies per
separate native/stock-JIT KVM guest later accept pending 0→1 and publish the
old offset; their descendant updates the marker and loses its accepted counter
increment. An earlier positive sample does not protect a later increment.

All 16 compare-and-swap attempts against the changed count expect one, receive
zero and reject with 11 without publishing a record. The subsequent inactive
record attempt rejects 125; every admitted update is preserved. All 16 controls
perform that same comparison before the first completion starts: CAS succeeds
1→2, both updates are preserved and copying waits for the descendant. This
executes both the failed and successful positive-count comparison paths left
open by the previous zero-count refusal test. No retries are executed.

Native/JIT match 96 trials / 1,248 snapshots / 192 reports / 1,056 entries.
Each guest observes 48 held producers with positive samples, accepts 32
enrollments, rejects sixteen, completes eighty continuation attempts and
rejects sixteen. All 48 stock loads admit at unchanged budgets; first builds,
guests and extraction pass with zero timeouts, recursion misses or unexpected
errors. Every final pending count is zero, both records are inactive and each
trial takes/releases one reservation, including the corrupted cases.
Compressed raw evidence remains retained.

The nonzero test and increment must not be separated by a completion that
invalidates the observation. Atomic comparison rejects this measured race.
This extends the existing access/readiness trap; it does not establish retries,
count overflow, group reuse or a count restored to the same value, publication
ordering, cancellation, failures, owner death, source lock/RCU discipline,
Linux workqueue drain, generated continuations, whole-call quiescence or
retirement. Counts remain a diagnostic, not a product per-call charge. No
compiler, kernel or verifier rule changes; safety remains in design.md.

## Failed-publication cleanup restored a count across completion

[Migration access failure rollback](../../experiments/proto/archive/runtime/migration-access-failure-rollback/README.md)
measures one stored continuation finishing while another publication is held.
CPU 2 successfully reserves the second pending contribution (1→2) and holds
before publishing key 1. CPU 1 completes key 0 and decrements pending 2→1,
retaining access for the outstanding submission. Key 0 stays in the real
capacity-one HASH map. All 48 second publications per separate native/stock-JIT
KVM guest fail -E2BIG=-7, leaving key 1 absent and key 0 present but inactive.
Both guests use actual kernel maps.

All 16 cleanups that restore saved pending=1 after key 0 completes exchange
one for one and retain phantom work: pending=1, group ownership=1, version=5.
Copying and reading reject 16 even though every stored continuation is done.
The saved one originally counted key 0; the current one counts the failed
submission. Restoring that scalar value erases the other completion's
accounting. All 16 cleanups that subtract their own failed contribution instead
reach zero, release access and preserve the successful updates. All 16 controls
that fail and restore before completion also finish correctly. Returning error
7 and leaving key 1 absent do not establish correct shared-count rollback.

Native/JIT match 96 trials / 1,248 snapshots / 192 reports / 1,056 entries.
Each guest completes 48 stored continuations, rejects 48 absent-record attempts,
takes 48 reservations, releases 32 and retains sixteen in the intentional stale
cleanup cases. All 48 stock loads admit at unchanged budgets; first builds,
guests and extraction pass with zero timeouts, recursion misses or unexpected
errors. No policy loses a successful counter update or changes the marker.
Two post-cleanup copy rejections and a read rejection are finite observations,
not an infinite-hang claim. Compressed raw evidence remains retained.

Unlike the earlier partial-group test's missing cleanup, cleanup here executes
but restores a stale shared count across concurrent completion. A failed
submission must remove its own contribution from the current count, preserving
other completed work's accounting. This extends the existing cleanup/access
trap. General allocation failures, successful concurrent publication, retries,
cancellation, owner death, source lock/RCU discipline, generated continuations,
Linux workqueue drain, whole-call quiescence and retirement remain open. Counts
remain a diagnostic, not a product per-call charge. No compiler, kernel or
verifier rule changes; safety remains in design.md.

## Cancellation and failure cleanup removed one contribution twice

[Migration access publication cancellation](../../experiments/proto/archive/runtime/migration-access-publication-cancel/README.md)
measures cancellation while a new publication is held, followed by actual
publication failure. A parent takes one reservation, publishes key 0 in a
capacity-one kernel HASH map, increments the counter and returns. CPU 2 adds
another pending contribution 1→2 and holds before key 1 publication. CPU 1
claims submission ownership 1→0 and subtracts pending 2→1. Key 0 remains active.
All 48 second publications per separate native/stock-JIT KVM guest really fail
-E2BIG=-7; key 1 remains absent. Both guests use actual kernel maps.

All 16 unconditional failure cleanups subtract pending 1→0 after cancellation
already removed their contribution. They release access and permit layout
copying while key 0 is still pending. Key 0 then writes the marker through its
saved offset, loses its counter update and subtracts pending zero to UINT64_MAX.
Premature copying precedes the count underflow. All 16 claimed cleanups receive
zero from the submission-ownership comparison and skip subtraction, retaining
access until key 0 updates the counter and completes. All 16 failure-first
controls claim cleanup first, subtract 2→1 and reject later cancellation with
125; key 0 again finishes correctly. Cancellation here is an explicit fixture
operation, not cancellation of the real kernel publication helper.

Native/JIT match 96 trials / 1,248 snapshots / 192 reports / 1,056 entries.
Each guest takes/releases 48 reservations, including the corrupted cases.
Balanced totals miss release before the last field use. All 48 stock loads
admit at unchanged budgets; first builds, guests and extraction pass with zero
timeouts, recursion misses or unexpected errors. Both boots report unstable
tracing clocks and switch to the global clock; no timing claim is made.
Compressed raw evidence remains retained.

The previous count-rollback test required subtracting only one's contribution
from the current count. This test adds the ownership obligation: cancellation
and failure cleanup must not both remove that same contribution. A single
successful claim orders cleanup in the two measured schedules. Successful
publication after cancellation, retries, group reuse, other allocation failures,
owner death, source lock/RCU discipline, generated continuations, Linux workqueue
drain, whole-call quiescence and retirement remain open. Counts remain diagnostic,
not a product per-call charge. This extends the existing cleanup/access trap;
no compiler, kernel or verifier rule changes. Safety remains in design.md.

## Successful publication after cancellation escaped pending accounting

[Migration access publication ownership](../../experiments/proto/archive/runtime/migration-access-publication-success/README.md)
measures real successful publication after cancellation while submission is
held. A parent takes one reservation, publishes key 0 in a capacity-two kernel
HASH map, increments the counter and returns. CPU 2 adds another pending
contribution 1→2 and holds before inserting key 1. CPU 1 attempts cancellation.
Unlike the previous failure-cleanup test, every attempted second publication
succeeds: 32 per separate native/stock-JIT KVM guest. Sixteen other submissions
refuse publication before calling the helper. Both guests use actual kernel maps.

All 16 producers that publish after cancellation removed their contribution
really insert key 1. Key 0 then completes, subtracts pending 1→0 and releases
access while key 1 is active. Copying succeeds; key 1 uses its saved old offset,
changes the marker instead of the counter, then underflows pending to UINT64_MAX.
Copying and the wrong-field update precede the underflow. All 16 producers that
claim publication ownership 1→2 after cancellation receive zero and reject 125
without calling the map helper. Key 1 remains absent and the admitted update
is preserved. All 16 producers that claim before the hold retain pending two:
cancellation receives ownership two and rejects 125, publication succeeds, key
0 completes 2→1, intervening copying rejects 16, and key 1 completes 1→0 before
copying. Both published updates are preserved.

Native/JIT match 96 trials / 1,248 snapshots / 192 reports / 1,152 entries.
Each guest takes/releases 48 reservations, including the corrupted cases.
All 48 stock loads admit at unchanged budgets; first builds, guests and
extraction pass with zero timeouts, recursion misses or unexpected errors.
An explicit publication-attempted field distinguishes skipped calls from
successful helper returns; map_status zero alone cannot do so. Both boots
report unstable tracing clocks and switch to the global clock; no timing claim.
Compressed raw evidence remains retained.

Cancellation that removes a submission's contribution must prevent its later
publication, or lose to publication ownership and leave accounting intact.
The measured ownership comparison exercises both orders, retaining access
until every actually published record finishes. Cancellation is a fixture
operation, not cancellation of the kernel map helper or a real workqueue item.
Failures after publication ownership, retries, simultaneous submissions,
group/ownership-word reuse, owner death, source lock/RCU discipline, generated
continuations, Linux workqueue drain, whole-call quiescence and retirement
remain open. Counts are diagnostic, not a product per-call charge. This extends
the existing cleanup/access trap; no compiler, kernel or verifier rule changes.
Safety remains in design.md.

## Failed publication cleanup checked the state from before its claim

[Migration access publication-claim failure](../../experiments/proto/archive/runtime/migration-access-publication-claim-failure/README.md)
measures failure after a producer claims publication ownership. A parent takes
one reservation, publishes key 0 in a capacity-one kernel HASH map, increments
the counter and returns. CPU 2 reserves another pending contribution 1→2,
claims submission ownership 1→2 and holds before key 1 publication. Cancellation
receives state two and refuses 125 under every policy. In completion-first
cases, CPU 1 completes key 0 and subtracts pending 2→1, retaining access.
Key 0 remains in the actual map, inactive but still occupying its slot. All 48
second publications per separate native/stock-JIT KVM guest fail -E2BIG=-7
after successful ownership claims. Both guests use actual kernel maps.

All 16 old-state cleanup comparisons expect cancellable state one and receive
publisher-owned state two. They skip subtraction and leave submission ownership
two, pending one, group ownership one and version five after the only stored
continuation finishes. Both post-cleanup copying attempts and the read reject
16. These are finite refusals, not an infinite-hang claim. All 16 cleanup
comparisons against publisher-owned state two succeed, clear it, subtract
pending 1→0 and release access; copying/read preserve the successful updates.
All 16 failure-before-completion controls clear the same state and subtract
2→1, retaining access until key 0 later completes 1→0. Every policy preserves
counter and marker; no missing published update or count underflow occurs.

Native/JIT match 96 trials / 1,344 snapshots / 192 reports / 1,152 entries.
Each guest takes 48 reservations, releases 32 and retains sixteen in the
intentional stale-cleanup cases. All 48 stock loads admit at unchanged budgets;
first builds, guests and extraction pass with zero timeouts, recursion misses
or unexpected errors. Both boots report unstable tracing clocks and switch
to the global clock; no timing claim. Compressed raw evidence remains retained.

The successful publication test's claim transfers cleanup responsibility to
the publisher-owned state. On failure, cleanup must discharge that current
state rather than compare the old cancellable phase, then remove its own
contribution from the current count. Returning the actual publication error
and correctly refusing cancellation do not establish that access was released.
Only these schedules and capacity failures are measured. Other allocation
failures, retries, simultaneous submissions, group/ownership-word reuse, owner
death, source lock/RCU discipline, generated continuations, Linux workqueue
drain, whole-call quiescence and retirement remain open. Counts are diagnostic,
not a product per-call charge. This extends the existing cleanup/access trap;
no compiler, kernel or verifier rule changes. Safety remains in design.md.

## One overlapping submission cleared another's cleanup ownership

[Migration access overlapping submissions](../../experiments/proto/archive/runtime/migration-access-overlapping-submissions/README.md)
measures two overlapping source submissions sharing one pending-work group.
A parent takes one reservation, publishes key 0 in a capacity-two kernel HASH
map, increments the counter and returns. CPU 2 adds a contribution 1→2, claims
publication ownership and holds before inserting key 1. CPU 1 adds another
contribution 2→3 and really publishes key 2. In completion-first cases, key 2
completes 3→2 and clears its ownership; key 0 then completes 2→1. Both stored
records remain in the map, now inactive. All 48 held key 1 publications per
separate native/stock-JIT KVM guest fail -E2BIG=-7 because keys 0 and 2 occupy
the slots. All 48 key 2 publications succeed. Both guests use actual kernel maps.

All 16 shared-word cases assign both submissions the same ownership storage.
Key 2's completion clears it before key 1's failure cleanup. Cleanup expects
two, receives zero and skips subtraction, leaving phantom pending one, group
access held and version five after both stored continuations finish. Both
ownership words and stored active flags are zero: zero ownership flags alone
do not establish that every pending contribution was removed. The post-cleanup
copy attempt and read reject 16, finite refusals rather than an infinite-hang
claim. All 16 separate-word cases let key 2 clear only its own word. Key 1's
cleanup claims its retained two, subtracts 1→0 and releases access correctly.

All 16 shared-word controls resume the failed publication before the other
continuations complete. Cleanup clears two and subtracts 3→2; key 2 later
receives zero when clearing ownership but finishes its still-counted work
2→1, and key 0 finishes 1→0. Copying/read preserve the updates. This control
measures one successful order, not general safety of shared ownership. Every
policy preserves all published updates and markers; only cleanup availability
fails. Native/JIT match 96 trials / 1,440 snapshots / 192 reports / 1,152 entries.
Each guest takes 48 reservations, releases 32 and retains sixteen in the
intentional shared-word cases. All 48 stock loads admit at unchanged budgets;
first builds, guests and extraction pass with zero timeouts, recursion misses
or unexpected errors. Both boots report unstable tracing clocks and switch
to the global clock; no timing claim. Compressed raw evidence remains retained.

One group's access may protect several pending contributions, but a completion
must clear only its own submission's cleanup ownership. Separate words preserve
the two measured orders. General claim contention, cancellation of multiple
submissions, ownership-word/group reuse, retries, other allocation failures,
owner death, source lock/RCU discipline, generated continuations, Linux workqueue
drain, whole-call quiescence and retirement remain open. Counts are diagnostic,
not a product per-call charge. This extends the existing cleanup/access trap;
no compiler, kernel or verifier rule changes. Safety remains in design.md.

## Refused count reservation cleanup removed another producer's contribution

[Migration access reservation-refusal cleanup](../../experiments/proto/archive/runtime/migration-access-reservation-refusal-cleanup/README.md)
measures a count comparison losing to a competing producer while pending stays
positive. A parent takes one reservation, publishes key 0 in a capacity-three
kernel HASH map, increments the counter and returns. Admission closes. CPU 2
samples pending one and holds before comparing 1→2. CPU 1 reserves 1→2 and
really publishes key 2. CPU 2 resumes: its comparison expects one, receives two
and adds no contribution. All 32 held comparisons per separate native/stock-JIT
KVM guest refuse with source 11; neither calls the publication helper for key 1.
Both guests use actual kernel maps, and the actual competing increment causes
the failed comparison rather than an injected result.

All 16 refusal cleanups that subtract current pending 2→1 remove accounting
the refused attempt never owned. Key 0 then completes 1→0 and releases access
while key 2 is active. Copying succeeds; key 2 uses its saved old offset and
changes the marker instead of the counter, then underflows pending to UINT64_MAX.
Copying and the wrong-field update precede the underflow. All 16 untouched
refusals retain pending two, key 0 completes 2→1, intervening copying refuses
16, and key 2 completes 1→0 before copying. All 16 reserve-before-competitor
controls reserve 1→2 before holding; the competitor reserves 2→3, both really
publish, and all three continuations finish 3→2→1→0 before copying. This
control executes a successful comparison, not a retry after refusal.

Native/JIT match 96 trials / 1,440 snapshots / 192 reports / 1,344 entries.
Each guest observes 64 successful count reservations, 32 refusals, 112 completed
continuations, 32 missing-record refusals and 112 actual successful publications;
there are no publication failures. Every trial takes/releases one group
reservation, including corrupted cases; balanced totals miss premature release.
All 48 stock loads admit at unchanged budgets; first builds, guests and
extraction pass with zero timeouts, recursion misses or unexpected errors.
Both boots report unstable tracing clocks and switch to the global clock;
no timing claim. Compressed raw evidence remains retained.

This differs from cleanup after actual publication failure, where the attempt
already added a contribution. A rejected count reservation has no contribution
to subtract; cleanup must follow the operation that actually succeeded.
Only these finite contention schedules are measured. Retries, general claim
contention, cancellation of multiple submissions, ownership-word/group reuse,
other allocation failures, owner death, source lock/RCU discipline, generated
continuations, Linux workqueue drain, whole-call quiescence and retirement
remain open. Counts are diagnostic, not a product per-call charge. This extends
the existing cleanup/access trap; no compiler, kernel or verifier rule changes.
Safety remains in design.md.

## A count-reservation retry accepted work after the group finished

[Migration access reservation retry](../../experiments/proto/archive/runtime/migration-access-reservation-retry/README.md)
executes one retry after a real count comparison loses to another producer.
CPU 2 observes pending one and holds. CPU 1 reserves 1→2 and publishes key 2;
CPU 2's first comparison expects one, receives two and adds nothing. It holds
again before resampling for retry. All 48 first comparisons per separate
native/stock-JIT KVM guest fail against two. Both guests use actual kernel HASH
maps and actual atomics, with no injected comparison or publication results.

All 16 zero-accepting cases first complete key 2 and key 0, reducing pending
2→1→0, releasing access and allowing copying. The retry resamples zero, really
compares 0→1 and publishes key 1 with its retained old field offset. Its later
continuation updates the marker instead of the counter, then completes 1→0.
No count underflow or second group release occurs. All 16 zero-refusing cases
return 125 before retry CAS or publication, preserving all accepted updates.
All 16 positive controls complete only key 2 before retrying; key 0 remains
active and protects access. Retry compares resampled 1→2, publishes key 1 and
both remaining continuations finish 2→1→0 before copying. This is a successful
retry after refusal, rather than a successful first comparison. Every trial
ends with zero pending, inactive records and one balanced reservation/release;
those final totals and flags miss the old-offset update after migration.

The first native attempt completes 48 source cases but its controller expects
15 entries instead of the actual 14, reports 48 failures and returns 10; no
compiled guest starts. The corrected controller expects 14 and snapshots its
first release only after the second hold is reached (initial snapshots see
hold one once and hold two 47 times). Extraction verifies those two controller
changes, byte-identical native/BPF sources, objects and IR, and matching source
case histories. The corrected native/JIT pair matches 96 trials / 1,632
snapshots / 192 reports / 1,344 entries. Each corrected guest observes 32
successful retries, sixteen zero-refusals and 128 actual successful
publications, with no publication failures. All 48 stock loads admit at
unchanged budgets. Corrected guests and first extraction pass with zero
timeouts, recursion misses or unexpected execution errors. Both attempts'
compressed raw and the failed controller check remain retained.

A retry must reconsider whether its new expected value permits adding work;
atomic comparison success alone does not authorize zero. The positive control
measures one successful retry while the original group remains protected.
Further retry contention, count/group reuse, simultaneous cancellation, capacity,
owner death, source lock/RCU discipline, generated continuations, Linux workqueue
drain, whole-call quiescence and retirement remain open. Counts are diagnostics,
not a product per-call charge. This extends the existing access/enrollment trap;
no compiler, kernel or verifier rule changes. Safety remains in design.md.

## A saved enrollment count matched a different access group

[Migration access group reuse](../../experiments/proto/archive/runtime/migration-access-group-reuse/README.md)
measures a producer held before adding a pending contribution, while its
original group completes and a new parent starts another group after migration.
The original parent takes access, publishes key 0 and returns. CPU 2 saves
positive pending one, old offset zero and its next increment, then holds before
enrollment CAS. CPU 1 completes key 0, releases access, copies the layout and
starts a new parent at the same state/map key. The new parent uses offset eight,
replaces key 0's record and starts a new group with positive pending one.
Both separate native/stock-JIT KVM guests use actual kernel HASH maps and atomics.

All 16 count-only comparisons per guest accept the new one, add 1→2 and really
publish key 1 using the saved old offset. New key 0 correctly updates the
migrated counter and completes 2→1. Key 1 updates the marker, completes 1→0 and
releases the new group's access. No premature second copying or underflow is
needed. All 16 group/count comparisons pack the group number above eight count
bits: the saved 257 (group one/count one) receives 513 (group two/count one),
returns 11 and skips publication. New key 0 completes 513→512/count zero and
releases access correctly. All 16 before-reuse controls also use the packed
word but resume and join the producer before original completion: CAS 257→258
succeeds, both old continuations finish 258→257→256/count zero, then copying and
new-group reuse proceed. This confirms success for the matching group; it does
not isolate waiting as a count-only remedy. The separate group_observed report
is diagnostic; protection comes from comparing the complete saved atomic word.

Every trial ends ready two, group number two, zero pending, inactive records
and two balanced reservations/releases. All 96 parent publications and 32 held
publications per guest succeed; sixteen group-mismatching enrollments skip the
helper. Native/JIT match 96 trials / 1,536 snapshots / 192 reports / 1,248 entries.
All 48 stock loads admit at unchanged budgets. First builds, guests and
extraction pass with zero timeouts, recursion misses or unexpected execution
errors. Compressed sources, objects, machine bytes and guest/verifier logs remain.

This differs from the earlier paused continuation-phase claim: the paused
invocation here is a producer enrolling additional work, and old work completes
rather than being cancelled. Positive count equality does not bind retained
field operands to the current group. Comparing saved group/count rejects this
actual stale enrollment and admits the matching group. Further reuse,
generation/count wrap, concurrent operand sampling, cancellation, capacity and
allocation failures, owner death, source lock/RCU discipline, generated
continuations, Linux workqueue drain, whole-call quiescence and retirement
remain open. Counts are diagnostic, not a product per-call charge. This extends
the existing access/reuse trap; no compiler, kernel or verifier rule changes.
Safety remains in design.md.

## Successful publication replaced pending work without removing its contribution

[Migration access publication collision](../../experiments/proto/archive/runtime/migration-access-publication-collision/README.md)
measures two producers targeting one still-pending kernel HASH key. The returned
parent holds one access reservation and publishes key 0. CPU 2 reserves pending
1→2 and holds before publication. CPU 1 reserves 2→3 and really publishes its
work at key 1. CPU 2 resumes publication at key 1. Both separate native/stock-JIT
KVM guests use actual kernel map helpers/API flags and actual return values.

All 16 replacement publications per guest use BPF_ANY and return success,
overwriting the competitor's active key 1 record. The increment changes from
parent delta+6 to parent delta+4. No failure cleanup runs. Key 0 and surviving
key 1 complete 3→2→1; another key 1 invocation refuses 125 as inactive. Every
stored record is inactive, but pending one and access remain held at version
five. The competitor's accepted update is missing; COPY and final READ refuse
16. This is finite refusal evidence, not an infinite-hang claim. No marker
change or count underflow occurs.

All 16 insert-only publications use BPF_NOEXIST at the same key and actually
fail -EEXIST=-17. Cleanup removes their own contribution 3→2 and preserves the
competitor's record. Both accepted continuations finish 2→1→0, release access
and allow copying. Map capacity is three and key 2 is unused; this is collision
refusal rather than capacity failure. All 16 distinct-key controls put the
competitor at key 2; both replacement-capable writes insert new records and
all three continuations finish 3→2→1→0, preserving every accepted update.

Native/JIT match 96 trials / 1,440 snapshots / 192 reports / 1,344 entries.
Each guest observes 96 successful count reservations, 128 successful publications
and sixteen actual insert-only failures; sixteen pending records are replaced
and sixteen failed contributions are removed. Forty-eight group reservations
are taken, 32 released and sixteen retained. All 48 stock loads admit at
unchanged budgets. First builds, guests and extraction pass with zero timeouts,
recursion misses or unexpected execution errors. Compressed raw remains.

A successful update establishes that the record was stored, not that another
pending item exists. Accounting must follow which work survives publication.
The compiler/runtime must preserve the source's treatment of existing work;
blanket insert-only publication is not a general lowering. These finite controls
measure collision refusal with owned cleanup and preservation through distinct
keys. Concurrent completion during replacement, deliberate coalescing, deletion
or reuse of keys, other allocation failures, cancellation, owner death, source
lock/RCU discipline, generated continuations, Linux workqueue drain, whole-call
quiescence and retirement remain open. Counts are diagnostic, not a product
per-call charge. This extends the existing publication/access trap; no compiler,
kernel or verifier rule changes. Safety remains in design.md.

## Refused insertion cleanup deleted another producer's pending record

[Migration access collision cleanup](../../experiments/proto/archive/runtime/migration-access-collision-cleanup/README.md)
extends the occupied-key publication result with actual record deletion after
insert-only refusal. A returned parent owns one access reservation and publishes
key 0. CPU 2 reserves pending 1→2 and holds before inserting key 1. CPU 1 reserves
2→3 and publishes at key 1. CPU 2 resumes using BPF_NOEXIST; the actual kernel
helper/API returns -EEXIST=-17. Map capacity is three and key 2 is unused.

All sixteen bad cleanup cases per separate native/stock-JIT KVM guest then
really delete key 1 successfully. The held producer correctly removes its own
count contribution 3→2, but deletion removes the competitor's active record
without removing its contribution. Key 0 completes 2→1; both later key 1 calls
refuse 125 because the record is absent. The competitor's accepted update is
missing, pending one and access remain held at version five, and copying/final
reading refuse 16. These are finite refusals, not an executed infinite hang.
No marker changes or count underflows occur. Actual delete status zero is
paired with a deletion-attempt flag, distinguishing it from skipped deletion.

All sixteen count-only cleanup cases encounter the same actual -EEXIST and
remove their own contribution 3→2 without deleting the record. Both accepted
continuations complete 2→1→0 before access releases and copying succeeds. All
sixteen distinct-key controls place the competitor at key 2, insert held key 1
successfully and complete all three records 3→2→1→0. Native/JIT match 96 cases /
1,440 snapshots / 192 reports / 1,344 entries. Each guest has 96 successful
count reservations, 112 successful publications, 32 actual insert-only failures,
sixteen successful unowned deletions and 32 own failed contributions removed.
Forty-eight group reservations are taken, 32 released and sixteen retained.
All 48 stock loads admit at unchanged budgets. First builds, guests and extraction
pass; timeouts, recursion misses and unexpected execution errors are zero.
Both guests report unstable TSC; no timing claim. Compressed raw remains.

Failed insertion grants no ownership of the occupied record. Removing an
attempt's own count contribution does not justify deleting another producer's
pending item. Cleanup must follow which resources the attempt acquired. The
finite controls preserve accepted work here; concurrent completion/deletion,
intentional cancellation/coalescing, general key reuse, other allocation errors,
owner death, source lock/RCU discipline, generated continuations, Linux workqueue
drain, whole-call quiescence and retirement remain open. Counts are diagnostic,
not a product per-call charge. This extends the existing publication/access
trap; no compiler, kernel or verifier rule changes. Safety remains in design.md.

## Replacing a HASH binding did not stop its already-claimed entry

[Migration access running replacement](../../experiments/proto/archive/runtime/migration-access-running-replacement/README.md)
measures successful replacement while an old admitted entry still holds the
original kernel map value pointer. A returned parent holds one access reservation
and publishes key 0. Admission closes. CPU 2 claims active 1→0 and holds before
reading its offset/increment or updating the counter. CPU 1 reserves pending
1→2 and really publishes a successor at key 0 with BPF_ANY. The new record is
active at the key while the old claimed entry remains held.

All 32 same-key replacements per separate native/stock-JIT KVM guest succeed,
yet every old entry finishes using the old record after replacement. The bad
policy removes the old contribution 2→1 on publication. In all sixteen cases,
old completion reduces 1→0 and releases access; copying succeeds before the
successor runs. Its old offset then updates the marker rather than the migrated
counter, and its count subtraction sees zero and wraps to UINT64_MAX. Final
reading succeeds but misses the successor's accepted counter update. All sixteen
retained-count controls complete 2→1→0 before copying; all sixteen distinct-key
controls do likewise. Both controls preserve both accepted updates and the marker.
One reservation/release balances in every case, including the corrupting policy.

Native/JIT match 96 cases / 1,152 snapshots / 192 reports / 1,056 entries.
Each guest executes 96 successful publications, 48 count reservations and
96 completed continuations. Sixteen running contributions are withdrawn,
causing sixteen marker changes, missing accepted updates and underflows.
All 48 stock loads admit at unchanged budgets. First builds, guests and extraction
pass; timeouts, recursion misses and unexpected execution errors are zero.
Native invocations own independent record snapshots and publish their active-zero
claim before the hold; the adapter never writes a detached old snapshot over the
successor after return. Those adapter writes are not source publications.
Compiled entries use the actual old kernel HASH value pointer. This oracle checks
the explicit fixture's retained-record semantics and schedule, not native Linux
workqueue execution or general allocation lifetime. Compressed raw remains.

Updating the current key binding does not join an entry already using the old
record. Its remaining field access must stay covered until it finishes.
Publication success and balanced final reservation totals do not establish that
old work stopped. The finite controls retain both contributions. Repeated
replacement, preallocated element reuse, arbitrary map allocation lifetime,
cancellation/deletion, intentional source coalescing, owner death, source lock/RCU
discipline, generated continuations, actual workqueue drain, whole-call
quiescence and code retirement remain open. Counts are diagnostic, not a product
per-call charge. This extends the existing publication/access trap; no compiler,
kernel or verifier rule changes. Safety remains in design.md.


## Replacing a runtime with an unfinished migration, October 12

[RT's migration-runtime handover](../archive/experiments/rt-component-runtime/handover-analysis.md)
returns from a compiled prefix after copying one real min/max object. Two more
copies and publication remain pending. An independent execution record retains
the selected runtime as a saved continuation. Closing new admission refuses
replacement while that record remains; resuming it reaches the same compiled
runtime and finishes the migration without reopening admission for new callers.
A held whole-call prefix follows the same drain boundary.

Eight resident runtime publications, twelve migration cancellations and 104
original Linux calls match in separate native/eBPF KVM guests. Cancellation
retains current source work, and new entry after publication reaches the new
runtime. Scalar operation/disposition values keep the independent entry code
from reading the engine's owned layout. The recorded continuation is an explicit
migration restart point, not a saved arbitrary task stack. Runtime layouts stay
unchanged; other runtime dependencies, all-context holders and retirement remain
open. Existing design safety owns these obligations; no new rule is added.

## A delayed migration command acted on a newer transaction, October 12

[RT's transaction reuse differential](../archive/experiments/rt-component-runtime/tokens-analysis.md)
saves an old migration command, cancels its transaction, and begins a fresh
transaction selecting the same candidate. Cancellation and publication checked
the domain's current writer token rather than the command's saved token. Both
separate native/eBPF KVM guests accepted eight stale cancellations and eight
stale publications; the existing advance API refused the older tokens.

The runtime now accepts the saved begin token for cancellation and publication,
checks equality before any journal/binding/writer changes, and carries that token
through publication's internal failure rollback. Matching candidate identity is
insufficient when the same candidate can be prepared again. The compiled caller
keeps its token through a held frame; independent saved-continuation ownership
prevents domain reuse during that continuation. Twenty-four delayed operations
refuse with every current byte unchanged, while fresh migrations still complete.
This covers serial commands with a deliberately delayed predecessor, not parallel
commands sharing one valid token, arbitrary task continuation discovery or code
retirement. The design and frozen switching obligations remain the rule location.

## Compatible publication re-entry, 2026-10-14

The [compiled tracing-set continuation check/CSVs](../archive/experiments/rt-component-runtime/native-entry/stepped-analysis.md)
uses the same ownership rule for updates that return between entry bindings.
Begin saves the target list and advances a transaction token even if the
update later reverses. Steps and recovery carry that saved token. The group
epoch advances only after the last entry, so epoch alone cannot distinguish
an aborted update from its retry. The four-component KVM run records 24
same-epoch retries, 112 stale-step/recovery refusals with unchanged journal
bytes, and 32 complete switches. One cold owner serializes descriptor and
journal access; this does not establish concurrent commands sharing a token
or arbitrary saved source-frame transfer.
