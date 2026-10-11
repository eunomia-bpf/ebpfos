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
