# A reserved migration did not establish a usable undo value

[Migration undo validity](../../experiments/proto/migration-undo-validity/README.md)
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

[Design replacement safety](../design.md) owns abstract-state preservation and
rollback, and [AGENTS.md execution evidence](../../AGENTS.md) owns measured
scope. This finding adds no product rule or verifier check. Notice it by
injecting errors on both sides of journal initialization and checking old
results and state after reopening access, rather than checking only that the
reservation was cleared or that the undo returned successfully.

## Undo while the reserved owner remained active

[Active-owner abort](../../experiments/proto/migration-abort-active-owner/README.md)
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
safety and AGENTS.md remain the rule locations; no product rule is added.

## A fresh cancellation check still preceded the store

[Cancellation check window](../../experiments/proto/migration-cancel-check-window/README.md)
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

[Migration store ownership](../../experiments/proto/migration-store-ownership/README.md)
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
replacement safety and AGENTS.md retain the rules.
