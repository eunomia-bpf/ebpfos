# Owner rollback does not revoke an escaped owning reference

In the [native KVM prototype](../../experiments/proto/rollback-published-reference/README.md),
a controller copied a retained scalar into a replacement and published an RCU
owner pointer. A reader acquired a reference while the replacement was
published, then left its RCU read-side scope. Failure restored the owner to
the old object. Even after `synchronize_rcu` and release of the staging
reference, all eight such saved-reference cases kept the replacement live
and wrote it while the restored object stayed unchanged. Destruction began
only when the reader released its owning reference after an imposed sleep.

All 48 owner snapshots showed the old generation/value after rollback. That
local observation did not establish restoration of external users' object
identity. A completed grace period joins covered RCU readers; it does not
release owning references acquired within those scopes. Correct reference
counting prevents premature free but supplies no alias revocation or state
rollback. Unpublished staging avoids this particular escape; a visible
candidate requires an account of the references and effects already exposed.

The reload control selected the restored object at the next operation. It
demonstrates a different object selection rule, not a semantics-preserving
repair for Linux source that retains a reference. These finite checks do not
establish general concurrent migration, alias discovery or code retirement.

[Analysis and raw path](../../experiments/proto/rollback-published-reference/analysis.md)
and the adjacent [50-record CSV](../../experiments/proto/rollback-published-reference/measurements.csv)
document generations, values, reference counts and intervals. Raw remains
under `results/px1-rollback-published-reference-20261010a/`. This extends the
[unpublished rollback lesson](px1-migration-rollback-storage.md) and
[relocated aliases lesson](px1-migration-interior-pointers.md).
