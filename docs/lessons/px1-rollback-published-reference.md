# Owner rollback does not revoke an escaped owning reference

Restoring an owner pointer after a failed publication does not restore the
object identity held by readers that acquired an owning reference meanwhile.
RCU completion and correct reference counting protect lifetime, but cannot
revoke those references or undo their observations and writes.

## What happened

On 2026-10-10,
[commit 31454a24](https://github.com/eunomia-bpf/ebpfos/commit/31454a244db59811d4fff36fd8502b808ad95eff)
published this deliberately ordered native experiment.

In the [native KVM prototype](../../experiments/proto/rollback-published-reference/README.md),
a controller copied a retained scalar into a replacement and published an RCU
owner pointer. A reader acquired a reference while the replacement was
published, then left its RCU read-side scope. Failure restored the owner to
the old object. Even after `synchronize_rcu` and release of the staging
reference, all eight such saved-reference cases kept the replacement live
and wrote it while the restored object stayed unchanged. Destruction began
only when the reader released its owning reference after an imposed sleep.

## Root cause

All 48 owner snapshots showed the old generation/value after rollback. That
local observation did not establish restoration of external users' object
identity. A completed grace period joins covered RCU readers; it does not
release owning references acquired within those scopes. Correct reference
counting prevents premature free but supplies no alias revocation or state
rollback. Unpublished staging avoids this particular escape; a visible
candidate requires an account of the references and effects already exposed.

## Options and trade-offs

Keeping the replacement unpublished until a successful commit avoids this
particular escape, at the cost of separate storage and staging time. Publishing
early permits actual readers to acquire it; rollback then needs a protocol for
the references and effects already exposed and may retain abandoned storage.
Reference counting preserves native lifetime with no alias-revocation promise.
Forced reload chooses the restored object but changes the behavior of Linux
source that saves a reference. These choices fit [design's switching obligations](../design.md)
only when observation, alias and lifetime semantics are explicit. This native
fixture measures neither compiled BPF cost nor stock-verifier acceptance.

## Decision and rule location

The reload control selected the restored object at the next operation. It
demonstrates a different object selection rule, not a semantics-preserving
repair for Linux source that retains a reference. These finite checks do not
establish general concurrent migration, alias discovery or code retirement.

[Analysis and raw path](../../experiments/proto/rollback-published-reference/analysis.md)
and the adjacent [50-record CSV](../../experiments/proto/rollback-published-reference/measurements.csv)
document generations, values, reference counts and intervals. Raw remains
under `results/px1-rollback-published-reference-20261010a/`. The stronger
replacement contract lives in [design](../design.md); no runtime fix is claimed.

## Notice it early

Gate a reader to acquire during candidate publication, leave its RCU scope and
use the saved reference after rollback and the staging-reference drop. Record
both owner and reader identities, reference counts and eventual destruction.
The imposed sleep in this control establishes retention, not general latency.

## Related lessons

[Unpublished rollback](px1-migration-rollback-storage.md),
[relocated aliases](px1-migration-interior-pointers.md) and
[dependent inverses](px1-notifier-dependent-inverses.md) cover separate
restoration obligations.
