# Current credentials survive a per-process code rollback

Two persistent authorization services run the existing paired-copy and
batched-copy `getgroups` implementations through the shared named runtime.
This step adds real credential replacement while children retain the original
aliased credential graph. It checks that code rollback preserves completed
credential updates and that both algorithms read the current graph.

The final separate-native/compiled KVM pair passes **1,792 IPC requests**,
**80 prelude checks**, two exact stdout comparisons and all phase-table
comparisons. The compiled guest records **512 original-entry compiled calls**,
six successful native `setgroups` updates, six refused oversized updates and
four worker code rollbacks after completed updates. Both retained children
continue to read their original 4,097-ID vector in all seven phases. Both
workers return to native; producer journals unwind independently.

[Summary](../../archive/experiments/rt-live/credentials-20261019-01-data/summary.csv),
[current worker state](../../archive/experiments/rt-live/credentials-20261019-01-data/workers.csv),
[retained children](../../archive/experiments/rt-live/credentials-20261019-01-data/retained-credentials.csv),
[preserved effects](../../archive/experiments/rt-live/credentials-20261019-01-data/preserved-effects.csv),
[object identities](../../archive/experiments/rt-live/credentials-20261019-01-data/objects.csv) and
[shared named receipts](../../archive/experiments/rt-live/credentials-20261019-01-data/live/named-commands.csv)
are extracted from raw `results/rt-credentials-20261019-01/final/`.

This is bounded copy-on-write state/lifetime evidence. The two compiled
implementations still only read group_info; Linux's native `setgroups`
constructs and publishes replacement credentials. This is not acceptance for
two compiled mutable-state writers, layout migration or usefulness.

## Runtime sequence and ordinary workload

The original launch prefix sets one 4,097-ID group list. Each service forks an
IPC client before any update. Both services initially share the observed
nonzero group_info address; their credentials are distinct. The client keeps
its original credentials while its service replaces its own. Each request
returns the complete group vector plus an allow/deny decision. Both endpoints
check every ID and decision; the service checks all unused output bytes remain
poisoned, including its empty-list case. Each client also reads its own kernel
group list once per phase, checking every original ID and recording a digest.

| Phase | Selected worker view | Credential state/effect |
|---|---|---|
| 0 | Native | Original 4,097 IDs |
| 1 | First offered algorithm; opposite algorithms in the two workers | Original shared group_info |
| 2 | Second offered algorithm, then injected code-trial rollback | Successful native update to zero IDs / 17 new IDs; oversized setter refuses; completed replies use the new state |
| 3 | Restored first algorithm | New zero/17-ID state remains; no restoring setgroups is called |
| 4 | Native offer after both producer journals unwind | Both services publish new 4,097-ID vectors; oversized setter refuses |
| 5 | Retained second algorithm, then injected code-trial rollback | Both publish another 4,097-ID vector; oversized setter refuses; code lease works after producer rollback |
| 6 | Worker close restores native | Latest credentials remain; retained children still read the initial vector |

Each worker has its own manager, immutable view leases and existing trial
journal. All links/offers/switches use the common `tools/rt.py run` interface.
No per-function runtime handling, product/kernel/verifier change or new
operation is added. The implementation objects and original checked native
imports are reused and freshly load through the ordinary current-image
link interface in every compiled guest. This step makes no new compilation
or source-equivalence claim.

The removable observer retains first and last group_info/cred identities for
each worker/version. Both first-version initial group_info addresses agree;
the two initial credentials differ. Each version's last group_info differs
from its first; first-version credentials also differ after the update.
Both user_namespace identities remain common. These are address observations,
not allocation-generation or physical-free proofs. Returned vectors and child
checks establish current/retained contents separately from pointer identity.

The two full-vector phases with different algorithms overlap in both arms.
Compiled overlaps are **6.210 ms in phase1 and 4.144 ms in phase5**.
All signed phase intervals remain in [overlap.csv](../../archive/experiments/rt-live/credentials-20261019-01-data/overlap.csv):
empty/small phases2/3 do not overlap in this pair and receive no concurrency
credit. Selection of different versions does not itself imply simultaneous
execution. These observed workload intervals are not per-call prices.

## Checked compatibility and its limits

| Obligation | Execution/check | Boundary |
|---|---|---|
| Representation/fields | Unchanged native layouts; complete returned vectors/counts; poisoned unused user bytes; first/last real objects | No layout conversion; good compiled versions retain read-only group_info authority |
| Synchronization/lock order | Independent services run different algorithms concurrently; credential replacement follows native commit/COW semantics | No new lock order or competing compiled field writers |
| Ownership/lifetimes | Forked children preserve the original group vector through all parent replacements; new and retained objects are read after code rollback | Native credential construction/reference/RCU machinery remains responsible for lifetimes; no exact physical reclamation claim |
| Callbacks | Original syscall entry, ordinary checked helpers and synchronous user-copy completion | No persistent callback or IRQ replacement |
| In-flight calls | Caller-owned switches occur between finished request batches; fork-owner and active-trial reception guards remain exercised | No remote interruption, asynchronous cancellation or shared control owner |
| Migration | None: layout unchanged | Two-layout migration is still open |
| Rollback/effects | Phase2→3 and phase5→6 preserve current counts, IDs and reply digests; refused setters leave that state unchanged; producer rollback does not revoke worker leases | Completed native setgroups and user/IPC effects are preserved, not reversed |

Four compiled transitions after real updates are checked; the native arm adds
four corresponding unchanged-state observation pairs. The eight rows in
preserved-effects.csv are not eight compiled code rollbacks.

## A stale snapshot is rejected in KVM

The separate `stale/` pair enables the test-only
`RT_STALE_CREDENTIAL_ROLLBACK=1` in compiled sessions. After phase2's code
rollback, it incorrectly calls native setgroups with the original vector,
simulating restoration of a stale credential snapshot. Both clients reject
the next reply (exit4: count/authorization mismatch); both services exit2
before completing phase3. Native completes all seven phases.

The next native-view offer is delivered but cannot be acknowledged by the
failed worker: the common service reports EPROTO(-71), closes that channel,
then joins with ECHILD(-10) and `children_drained:true`. Both producer journals
have already restored native. The normal shared pipeline rejects the pair
(returncode1); it is not an expected-success run or a compiler refusal.
[Observed counterexample](../../archive/experiments/rt-live/credentials-20261019-01-data/stale-snapshot.csv).
The underlying guest launcher records0, which does not override failed named
receipts; the existing pipeline checks catch the actual failures. No bad
kernel algorithm was admitted or published: the deliberately wrong snapshot
restoration is native application test code.

## Execution identity and retained attempts

Six KVM boots total: initial pair, final pair and stale-snapshot pair. Only the
final pair receives the headline counts above. Both arms use the retained
ed435a749 Linux7.1.8#6 image, Clang/LLD18.1.3, four vCPUs, 4GiB and forced TSC.
bzImage SHA256:
`fdc2a01f8a48d25aff4810d8987e2003edc977f1e6e41d0d5388905f6a269e13`.
Native Linux runs separately. Final and negative pairs ran concurrently with
each other; their times are not comparable performance populations.

The initial observer build missed asm/types.h, then bpf_helper_defs.h; using
the retained controller's SDK headers and original multiarch include recipe
fixed both before a guest ran. A prematurely invoked plan failed to locate
that missing observer object, also before boot. Their logs remain. The first
real pair passed both output differentials; its initial reader incorrectly
required every phase to overlap and refused native phase2 at −820,317 ns.
Every initial signed interval remains in
[initial-overlap.csv](../../archive/experiments/rt-live/credentials-20261019-01-data/initial-overlap.csv).
The corrected reader requires the relevant full-vector concurrency and
retains short-phase non-overlap explicitly. The final application additionally
writes each retained child's actual credential table.

**In-place functions: one existing entry; new names0.** Individual function
state differential and per-call median/tail remain unmeasured; exact
application/output/state comparisons have the bounded scope above. The
prior adaptive-group and residency usefulness cases remain negative. Full
mutable-writer compatibility, useful conflicting-policy workloads and the
unverified per-process route to the beneficial VMA predicate remain open.

Replay/extract with the common runtime, after restoring the raw replay ZIPs
from the repository root if this step has been retired:

```sh
python3 tools/rt.py run --plan .build/rt-distinct-components-image-20261018-01/credentials/plan/plan.json \
  --work .build/rt-distinct-components-image-20261018-01/credentials/replay \
  --out results/rt-credentials-replay --guest-jobs 1
python3 experiments/rt-live/evolving-credentials/analyze.py \
  --run results/rt-credentials-20261019-01/final \
  --negative results/rt-credentials-20261019-01/stale \
  --out archive/experiments/rt-live/credentials-20261019-01-data
```

After f25adabf9 and its extracts were pushed, retired 2,313 own build/raw files (52,674,108 logical bytes) under the six recorded paths. inputs.zip andoutputs.zip passed CRC and exact member/hash readback before removal. Existing borrowed kernel/candidates remain;the two RT roots stay below3GiB each.
