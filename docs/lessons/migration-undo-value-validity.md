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
