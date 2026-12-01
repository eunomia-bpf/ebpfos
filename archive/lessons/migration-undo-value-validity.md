# A reserved migration did not establish a usable undo value

[Migration undo validity](../../experiments/proto/archive/runtime/migration-undo-validity/README.md)
reserved copying=3 before saving the old counter. An injected returning
source error left that reservation held at each of three boundaries: before
the save, after the save and validity flag, or after the source overwrite.
Recovery ran only after the original invocation returned.

All 16 unconditional pre-save undos per separate native/stock-JIT KVM guest
stored the zero journal value into an untouched counter. Subsequent reads,
writes and final state were wrong. All 48 controls that recorded saved-value
validity preserved the actual unchanged history; they skipped the 16 unwritten
journal values. Both policies restored all post-save failures. The guests
matched 224 trials, 2,016 shared snapshots and 4,032 actor reports; all 112
stock loads admitted. The prototype retains source boundaries, raw records,
error returns, actual admission and small extracts.

Reservation establishes an owner, but can precede initialization of recovery
data. Undo must distinguish the values that were saved from storage that merely
exists. A blind inverse can create the first corruption while recovering a
migration that changed no layout field. This differs from
[completed-effect replay](migration-continuation-replay.md), where re-entry
repeated a forward write, and from [partial in-place rollback](px1-migration-rollback-storage.md),
where undo was absent. Here the undo itself applied an unavailable old value.

The measured validity field costs eight bytes and a source store/branch in
this journal. It protects the demonstrated failure before saving. The ordered
controls establish no recovery after owner death, during simultaneous access,
between saving and setting validity, or across repeated aborts. Keeping
unpublished shadow storage is another trade-off, measured by the earlier
native rollback prototype; no relative performance was measured here.

[Design replacement safety](../../docs/design.md) owns abstract-state preservation and
rollback, and [CONTRIBUTING.md](../../CONTRIBUTING.md) owns measured
scope. This finding adds no product rule or verifier check. Notice it by
injecting errors on both sides of journal initialization and checking old
results and state after reopening access, rather than checking only that the
reservation was cleared or that the undo returned successfully.

## Undo while the reserved owner remained active

[Active-owner abort](../../experiments/proto/archive/runtime/migration-abort-active-owner/README.md)
held the prefix after saving a valid counter but before changing its source
word. All 16 early undos per separate native/stock-JIT KVM guest restored that
valid value and cleared the tag and phase while the owner was still running.
A normal read and write completed through the reopened old layout. Releasing
the owner then let it overwrite the completed update with the marker and
return the injected error. The final read and counter were wrong although
both normal write returns, the sum and call count matched unchanged history.

All 16 controls that joined the actual owner return before undo preserved
results and final state. Native and JIT matched 96 trials, 960 shared snapshots
and 192 actor reports; all 48 stock loads admitted, with 32 held prefixes per
guest and zero timeouts or unexpected execution errors. The analysis retains
the first host extraction marker error and its correction; no guest changed.

A valid undo value does not establish that it is safe to use while the owner
can still mutate the recovered field. Clearing a reservation changes shared
state, not the control flow already executing in that owner. This extends
the recovery obligation above: recovery needs both usable saved data and an
account of remaining writes before reopening access. The return-first
control waits for the actual invocation and retains exclusion until recovery
finishes. It establishes no cancellation generation protocol, recovery after
owner death, repeated aborts or general latency bound. Design replacement
safety and CONTRIBUTING.md remain the rule locations; no product rule is added.

## A fresh cancellation check still preceded the store

[Cancellation check window](../../experiments/proto/archive/runtime/migration-cancel-check-window/README.md)
adds a generation comparison inside the original live prefix. All 16 checks
before the hold per native/stock-JIT KVM guest matched owned generation 1.
Abort then advanced the generation to 2, restored the counter and reopened
normal access. A completed write was overwritten when the old prefix resumed
past its already successful comparison. Final reads were wrong although the
original tag, cleared phase, new generation, sum and call count looked correct.

All 16 holds before the comparison instead let it observe generation 2 and
return ECANCELED=125 without the layout store. All 16 return-first controls
also preserved unchanged history. Native and JIT matched 128 trials, 1,280
snapshots and 256 actor reports; all 64 stock loads admitted. Both guests
completed 48 held prefixes with zero timeouts or unexpected execution errors.
The first builds, guests and extraction succeeded; compressed raw is retained.

The generation detects cancellation that precedes the check, but an atomic
load does not make its later dependent store atomic with abort. This extends
the active-owner recovery evidence above rather than adding another rule.
The after-hold control has no cancellation between its comparison and store;
it is a measured detection boundary, not a general cancellation repair.
Coupling the remaining field mutation to exclusive ownership, generation
reuse/wrap and owner-death recovery remain open. The extra generation costs
eight bytes and source atomic operations/branch; no performance was measured.

## Object stores ended before invocation return

[Migration store ownership](../../experiments/proto/archive/runtime/migration-store-ownership/README.md)
reserves writing=4 before the pending field store and permits abort only from
stores-done=6. All 32 aborts at the owned-store hold per separate native/stock-JIT
KVM guest return EBUSY=16 without undo or reopening access. The associated
normal reads and writes also defer. After the store, the same invocation
publishes stores-done and holds again; it has no further state or journal
writes on that return path.

All 16 undos during this second hold restore the valid old counter, reopen
normal access and complete the following read/write before invocation return.
Releasing the held return path preserves that completed update. All 16
return-first controls also match the actual original-access history. Native
and JIT match 96 trials, 1,152 shared snapshots and 192 actor reports; all 48
stock loads admit. Each guest completes 448 entries and 64 hold stages with
zero diagnostic timeouts, unexpected execution errors or recursion misses.
One host extraction count error was corrected without changing either guest;
its failed source and log remain with the compressed evidence.

This measures a usable recovery boundary before whole-call return: exclusive
ownership covers the object store, and undo retains exclusion until it has
restored the original layout. The source promise of no remaining object
writes is stronger than a passing cancellation comparison. It permits object
recovery here but does not retire code still executing in the held invocation.
The journal needs no generation word in this fixture; phase transitions add
ownership states and abort can wait indefinitely for a stuck owner. No
performance, owner-death recovery, phase reuse or simultaneous normal-access
protocol is established. This extends the existing recovery lesson; design
replacement safety and CONTRIBUTING.md retain the rules.

## Two recovery calls consumed the same valid journal

[Migration undo ownership](../../experiments/proto/archive/runtime/migration-undo-ownership/README.md)
starts recovery only after the forward migrator returns. The first undo reads
a valid saved counter and holds before applying it. Without reserving recovery
ownership, a second undo reads the same counter, restores it and reopens normal
access. All 16 shared-undo trials per separate native/stock-JIT KVM guest then
complete a normal write before the held first undo restores over that update.
Final reads and counter state are wrong although normal write returns, sum,
call count and the cleared journal match the original-access history.

All 16 exclusive-undo controls atomically reserve aborting=5 from stores-done=6.
Their competing abort returns EBUSY=16 and normal access defers until the first
undo returns. All 16 return-first controls instead delay the competing abort,
which sees original=0 and does nothing. Both preserve original-access results
and final state. Native and JIT match 128 trials, 1,408 shared snapshots and
256 actor reports; all 64 stock loads admit. Each guest completes 528 entries
and 48 held undos with zero timeouts, unexpected errors or recursion misses.
The first builds, guests and extraction succeed; compressed raw is retained.

A validity flag describes the available undo data, not the right of every
reader to apply it. Clearing that flag cannot revoke a value already read by
a running recovery call. Recovery itself needs ownership through restoration
and reopening, even when the forward migration has completely returned.
The measured reservation uses the existing phase word and an atomic transition,
with deferred competitors; no extra journal storage or performance claim.
Owner death, phase reuse and general retirement remain open. This extends the
existing recovery lesson rather than adding a separate rule; design replacement
safety and CONTRIBUTING.md retain the requirements.

## Old cleanup cleared a reused journal's new validity flag

[Migration journal reuse](../../experiments/proto/archive/runtime/migration-journal-reuse/README.md)
reserves exclusive undo ownership and restores the counter before its hold.
The failing policy reopens original-layout access with its last journal-validity
clear still pending. A normal write finishes and a second migration saves the
updated counter in the same journal, sets valid=1, overwrites the field and
returns an injected error. All 16 early-reopening trials per separate
native/stock-JIT KVM guest then let the old undo clear that new flag. Second
recovery reads the updated saved counter but valid=0, skips restoration and
leaves the marker as the counter. Both undos return busy tag 1 successfully;
final tag, phase, validity, sum and call count miss the incorrect field value.

All 16 cleanup-before-reopening controls finish journal writes before exposing
reuse; all 16 return-before-reuse controls finish the actual first call before
the next migration. Both preserve original-access results and final state.
Native and JIT match 128 trials, 1,536 shared snapshots and 256 actor reports;
all 64 stock loads admit. Each guest completes 592 entries and 48 held first
undos with zero diagnostic timeouts, unexpected errors or recursion misses.
The first builds, guests and extraction succeed; compressed raw is retained.

The restored object's fields can be correct while an old recovery call still
has authority to change reusable journal storage. The no-remaining-writes
boundary above must include those journal fields. Moving the final clear
before reopening needs no extra storage here; actual-return ordering also
works. This measures two migrations on one unchanged object, not arbitrary
epoch reuse, owner-death recovery or code retirement. No performance or
production wait bound is established. This extends the same recovery lesson;
design replacement safety and CONTRIBUTING.md retain the rules.

## A current recovery claim applied an earlier attempt's data

[Migration undo attempt](../../experiments/proto/archive/runtime/migration-undo-attempt/README.md)
holds an undo after recording the first attempt's valid counter but before
its atomic ownership claim. Another recovery finishes that attempt, a normal
write completes, and a second migration saves the updated counter in the same
journal. The ownership word packs attempt number and phase together. Both
attempts reach phase 6, with distinct full words 22 and 38.

All 16 current-phase claims per separate native/stock-JIT KVM guest reserve
word 38 but apply the old counter associated with word 22. Final reads lose
the intervening update although the latest ownership, validity, tag, sum and
call count match completed recovery. All 16 saved-attempt controls compare 22
against actual 38, return ECANCELED=125 without an inverse store, and leave
fresh recovery to restore the updated counter. All 16 return-before-reuse
controls also preserve original-access history. Native and JIT match 128 trials,
1,536 shared snapshots and 256 actor reports; all 64 stock loads admit. Each
guest completes 640 entries and 48 held undos with zero diagnostic timeouts,
unexpected errors or recursion misses. First builds, guests and extraction
succeed; compressed raw is retained.

Exclusive ownership of the current phase cannot establish that previously
saved inputs belong to it. The measured claim retains the expected attempt
and phase in one atomic comparison, using the existing journal word rather
than another field. This protects the demonstrated association across ordered
reuse; it does not establish concurrent journal snapshots, attempt wrap,
owner-death recovery or general retirement. No performance or production wait
bound is measured. This extends the existing recovery lesson; design replacement
safety and CONTRIBUTING.md retain the requirements.

## The saved counter and ownership word came from different attempts

[Migration journal sampling](../../experiments/proto/archive/runtime/migration-journal-sampling/README.md)
holds recovery between reading the saved validity/counter and reading the
ownership word. Both read orders retain their sampled word for the final
compare-and-exchange; neither replaces it at the claim. Another recovery,
a completed normal write and a second failing migration reuse the same journal
while the first recovery remains active.

All 16 data-first trials per separate native/stock-JIT KVM guest retain the
first counter, then sample and claim the second attempt. They lose the completed
update despite a successful exclusive atomic claim. All 16 attempt-first
controls retain the first ownership word, then read the second counter. Their
claims fail against the second ownership word and return ECANCELED=125 without
inverse or cleanup stores; fresh recovery restores the updated counter.
All 16 return-before-reuse controls also preserve original-access history.
Native and JIT match 128 trials, 1,536 shared snapshots and 256 actor reports;
all 64 stock loads admit. Each guest completes 640 entries and 48 held undos,
with zero diagnostic timeouts, unexpected errors or recursion misses. First
builds, guests and extraction succeed; compressed evidence is retained.

A sampled attempt number cannot identify data read before it across reuse.
The prior saved-attempt measurement kept both reads before its hold; this
measurement separates them. Reading ownership first and checking the same
full word after data reads rejects the demonstrated mixture, even when the
data belongs to a later attempt. This needs no extra journal bytes here and
establishes no general snapshot algorithm or performance result. Arbitrary
field interleavings, attempt-number wrap, owner death and code retirement
remain open. This extends the existing recovery lesson; design replacement
safety and CONTRIBUTING.md retain the requirements.


## Cancellation accepted a different prepared journal, October 12

[RT's admitted migration runtime](../archive/experiments/rt-component-runtime/owned-journal-analysis.md)
reserved a writer and applied one export change. Cancellation accepted another
complete prepared journal with no applied changes, reversed nothing and released
the writer. Both separate KVM guests reopened the old graph with its min export
still naming the candidate; min refused while max executed. A valid journal is
insufficient when the API lets recovery select a journal unrelated to its writes.

Begin now copies the prepared journal, selected graph and object count into its
own domain under the writer. Abort and publication consume that retained journal
without another journal argument. Preparing another journal leaves the active
transaction intact; an unavailable inverse still retains exclusion for repair.
The owner archives finished registration records before reusing the domain.
This costs one retained journal and preparation storage, with no new ordinary
source-call operation. The eight-trial differential and layout regression are
finite private-domain evidence; owner-death recovery, general holders and code
retirement remain open. Existing design safety and CONTRIBUTING.md own the rules.

The [complete loaded entry-set migration](../archive/experiments/rt-component-runtime/entry-set-layout-analysis.md)
extends retained transaction ownership from one descriptor to both entries of
an allocator component. Begin captures the actual set journal while reserving
the closed/drained writer, then retains every member until commit or abort.
Descriptor close refuses during copying. Eight actual copied cancellations and
eight partial registration-publication reversals preserve post-drain source
work, without restoring an earlier snapshot. Four nonzero-prefix inverse
refusals preserve both current and inactive object bytes and the real ERANGE;
32 stale-token/wrong-set commands preserve the active transaction. Both KVM
guests match 288 original Linux calls and all 58 object/44 transaction states.
The unchanged accounting regression passes. This covers one explicitly owned
pointer-free object, not general alias discovery, owner-death recovery or source
registration producers; Design Safety remains the rule location.

## A held compiled abort terminated a newer transaction, 2026-10-13

The [allocator command differential](../archive/experiments/rt-component-runtime/abort-command-analysis.md)
reproduces the ownership gap in product runtime C. An abort validates its old
token and holds. Another abort finishes and a new begin reuses the domain. The
held old abort then rolls back that newer journal, marks its cursor aborted and
releases its writer. Both separate native/eBPF KVM guests reproduce old token
51 terminating new token 53; no replacement is published in the diagnostic.

The compiled runtime now atomically claims aborting/publishing from copying,
then validates its retained token and inventory/binding. Another command cannot
reuse or release the domain while this command changes the journal. A rejected
inverse releases only command ownership, retaining the transaction writer for
repair. Publication failure reverses the journal within the publisher's owned
command. The existing phase field suffices; record layouts remain unchanged.
Copy/advance still require the serialized owner, and old-protocol calls must
finish before adoption. The bounded test hold adds scheduling evidence, not
owner-death recovery or all-context discovery.

## A generated copy outlived its completed abort, 2026-10-13

The [allocator copy-command differential](../archive/experiments/rt-component-runtime/copy-command-analysis.md)
reproduces the active-migrator trap with the product runtime and actual
BTF-generated layout stores. A copy validates its token/index and holds before
its stores. Abort completes, but releasing the held call still changes the
inactive CPU object before advance returns stale. Separate native/eBPF KVM
observes the full target change and unchanged aborted cursor; the stale reply
alone did not prevent writes.

Product C now claims copy ownership before either layout access, checks the
retained transaction and next index after the claim, and retains it through
the generated stores and progress update. Abort/publication/another copy cannot
release or reuse that command. A refused migrator releases only the command,
not the transaction writer; a completed index refuses before stores. These
stores-done boundaries do not make actual running code reclaimable, establish
owner-death recovery, or discover unknown object/reference holders.

## Component metadata retention must precede command release, 2026-10-13

The [compiled allocator retention differential](../archive/experiments/rt-component-runtime/retention-analysis.md)
reproduces a journal-reuse gap after core recovery finishes. The component
wrapper selects the aborted disposition and holds before copying the journal.
Another refused wrapper retains that old result, enabling a new begin. The held
old wrapper then copies the newer journal and marks its in-progress set ready;
its writer remains odd and copying refuses. Separate native/eBPF KVM reproduces
token 51 interfering with token 53, with complete source data preserved.

Recovery/publication now returns a positive prepared token while retaining
command ownership and the inventory writer. The component archives its journal
and state before completing the binding and releasing exclusion. A refused
prepare carries no right to retain or complete another command. The winning
invocation alone completes once; no domain/registration stores follow. This
extends the cleanup boundary through metadata, while actual code lifetime still
requires invocation return and owner-death recovery remains unresolved.

The [single-program wrapper differential](../archive/experiments/rt-component-runtime/program-retention-analysis.md)
then found the same late retention in the other product wrapper. Separate
native/eBPF KVM reproduces token 15 marking token 17's active program reference
prepared, leaving its writer odd and copying stale. Repairing one entry-set
wrapper did not repair the single-program registration path. Both now retain
actual ledger and disposition stores before complete releases the command;
refused commands cannot retain terminal metadata. Eight held aborts and eight
held publications per guest preserve complete transaction/registration/layout
state across 64 peer refusals, and the hook-free arrival/layout regression
passes. Read the remaining wrapper paths when a shared core's release boundary
changes; a correct core alone does not protect stores made after it returns.

## Compiled component inverse re-entry, 2026-10-14

The [BusyBox recovery step/CSVs](../archive/experiments/rt-component-runtime/native-entry/recovery-analysis.md)
adds cancellation and one-entry inverse progress to the compiled C registration
runtime. A valid begin token still returns EBUSY from the former recovery API
while the group is UPDATING; cancellation first records RECOVERY without
changing a binding. Eight trials cover prefixes zero through seven. Seven
diagnostically damaged old descriptors cause actual typed BPF_LINK_UPDATE
refusals; cursor, binding and damaged journal bytes remain unchanged. Repair
only that descriptor from current metadata, then resume the compiled inverse.
Do not restore a binding epoch or source snapshot to make retry appear safe.

Separate native/compiled KVM matches all 64 BusyBox outputs and 64 retained
append effects. Twenty-nine inverse invocations include empty-prefix completion;
each other successful invocation reverses exactly one target. All eight trials
restore the predecessor targets at the original group epoch and preserve the
other three journals. Forty-eight stale/state refusals leave bytes unchanged.
These are serialized code-only transactions with retained descriptors; the
fault is deliberate journal damage, not a spontaneous failure of a valid
handle. Owner-death recovery, arbitrary source frames and all-user layout
migration remain open. Existing design safety retains the obligations.
