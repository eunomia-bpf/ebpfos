# Rollback from a stale snapshot lost completed work

Restoring pre-switch bytes after an aborted update can undo completed calls or discard inputs that arrived during drain and migration. Switching back is another current-state transition.

## What happened

The era already contained a bounded retention control: on 2026-10-02 [c3347490](https://github.com/eunomia-bpf/ebpfos/commit/c3347490) closed native pipe read/write gates and the epoch-zero root gate, observed byte B buffered, rejected a first publication with no admitted provider, and read that same byte after abort/resume. The [runtime record](../history/runtime-before-end-state/README.md) and `results/kvm-test-20261002T031655Z/component-native-drain/` retain `NATIVE_STATE_ROLLBACK_PASS buffered=1 restored=B gates=3`; the eight-test aggregate passed. This tests state retention without publishing a pipe provider; it records no stale-snapshot loss or complete compiled switching proof.

The 2026-10-07 [M2 model history](../history/m2-closure-measurement-rounds.md), raw `results/m2-switching-preservation-20261007.tar.gz`, records counterexamples for stale arrival rollback, queue snapshot overwrite and stale progress. [Migration-values](../history/idioms/migration-values.md) distinguishes retained current fields from removed-field defaults. [Switching obligations](../history/idioms/component-switching.md) requires rollback from post-drain state, serialized arrivals and no duplicate effects. These are conditional diagnostics; no full compiled switch is claimed.

The 2026-10-10 native KVM [rearming rollback report](../../experiments/proto/archive/runtime/rearming-work-rollback/analysis.md), committed in [a0c636c5](https://github.com/eunomia-bpf/ebpfos/commit/a0c636c5), supplies a further negative control: restoring an early snapshot and resuming duplicated one effect although the final counter was 64. A separate effect record caught the duplicate in `results/px1-rearming-rollback-20261010a/console.log.gz`. This is bounded native evidence, not external I/O recovery or compiled switching proof; this lane did not rerun it.

The October 1 [whole G report in 3999b1f6](https://github.com/eunomia-bpf/ebpfos/blob/3999b1f6/experiments/g-migrate/README.md) records injected loader exit 42 for eventfd (`results/g-migrate-20261001T120910Z/`) and pipe (`...T120928Z/`) in four-vCPU KVM; both retained native data on abort. It separately says the provider-success path had not executed because the Z providers were not loadable. Reverse migration from mutated provider state to native was absent: the wired success path would close routed FDs instead of switching back to stale native state. This is an earlier retention control and missing reverse protocol, not observed stale-snapshot data loss or completed round-trip switching.

## Root cause

Inference: update transaction state was confused with ordinary ongoing kernel state. A saved checkpoint is not authoritative after real work has completed.

Inference from [G's explicit missing reverse path](https://github.com/eunomia-bpf/ebpfos/blob/3999b1f6/experiments/g-migrate/README.md): retaining native state on a prepublication failure differs from reconstructing current native state after a provider has executed. The former has no new-provider effects to migrate back.

## Options and trade-offs

Restoring a whole snapshot is easy but loses Linux-visible progress. Logging only update-owned unpublished changes or staging new storage costs memory and journal effort, preserving current old state on abort. Draining and serializing arrivals avoids torn versions but needs liveness and context proof. Inverse migrations must refuse information-losing reversals or use justified defaults. This fits P4/P5; performance requires measured drain latency.

Closing the donor/routed object avoided pretending that stale native bytes were current, but did not provide Linux-visible live reversal. Keeping a donor snapshot supports the observed prepublication abort at state/storage cost; it cannot recover later provider mutations. A reverse migration needs current field/pointer correspondence, callback and lifetime handling, with additional compiler/runtime effort and measured switching latency. The [G record](https://github.com/eunomia-bpf/ebpfos/blob/3999b1f6/experiments/g-migrate/README.md) supplies no successful stock-admitted provider, reverse execution or latency result; today the full protocol must run as compiled code under [Design Safety rollback](../../docs/design.md).

## Decision and rule location

[Design Safety rollback](../../docs/design.md) and [switching obligations](../history/idioms/component-switching.md) own the protocol; no extra gate is added.

## Notice it early

Inject aborts after completed calls and during new arrivals. Compare operation multiplicity, queues and abstract state, not just the binding pointer.

Separate abort before publication, abort after publication and reversal after successful new-provider calls. Record whether current state was converted, the old binding merely resumed, or the object closed. Exercise provider mutation before any round-trip claim. [Whole G report](https://github.com/eunomia-bpf/ebpfos/blob/3999b1f6/experiments/g-migrate/README.md).

## Related lessons

[switching proof scope](switching-proof-scope.md), [effect ledger retirement](effect-ledger-retirement.md), [live object ownership](live-object-ownership.md).

## Current-state compiled layout migration, October 12

[RT's live min/max measurement](../archive/experiments/rt-component-runtime/layout-analysis.md)
matches eight separate-native/eBPF KVM publications, 97 complete storage
observations and 112 source calls. BTF-derived typed migration copies three
current objects into inactive storage; eight failures after the first copy
preserve active state. Eight partial export-publication failures reverse only
the applied binding and keep the old graph closed. Calls completed during
drain and after earlier aborts remain in later migrations. Four reverse
attempts refuse a current nondefault field before that object's target write;
clearing it through a real new-layout call permits migration of current values.

The compiled driver performs all copies/publication for successful and failed
binding updates. It does not restore a pre-drain object snapshot. Inactive
prefix copies can remain after abort because no ordinary user can reach that
layout; later preparation must overwrite every object before publication.
This private three-object domain has no escaped pointers or source callback
registrations. General reference rebasing, owner-death recovery and code/storage
retirement remain open; no new rule or ordinary-call accounting is introduced.


## Cancellation must reverse its applied effects, October 12

[RT's cancellation differential](../archive/experiments/rt-component-runtime/cancellation-analysis.md)
observes a separate public abort after a real first-export write and second-export
refusal. The previous migration abort released its writer while leaving that
first change applied. Both KVM guests reopened the old graph: its min entry
refused the mismatched export while its max entry executed. The combined
publication path had already reversed this error, which did not cover callers
canceling a separately returned ledger failure.

Cancellation now receives the exact transaction ledger and reverses applied
changes before releasing exclusion. Eight unavailable-inverse tests retain the
writer and closed admission; repairing only the injected journal word permits
eight cancellations. Eight publication validation failures after complete copies
also cancel through compiled code. Current source objects remain unchanged across
abort, and later old calls and fresh migrations preserve completed work. This
bounded private-domain result does not cover owner death or general external
registrations. The existing design/switching obligations remain the rule location.

## Owned layout changes with retained source globals, October 14

[RT's scheduler placement layout differential/CSVs](../archive/experiments/rt-component-runtime/placement-layout-analysis.md)
moves the supplied runqueue/entity graph by 64 bytes while keeping both original
Linux setting allocations. Separate native/eBPF KVM matches 152 requests and
eight switches, cancellations and partial-publication rollbacks per guest.
After cancelling an inactive copy, the old code completes another request;
subsequent migration retains its current fields and setting increment. Reusing
an early owned-record copy would lose progress even if the setting map survives.
Sixteen typed pointer fields are checked and rebased by the existing BTF
generator. Eight external references and four non-default reverse fields refuse
before writes. This extends the existing current-state rule to owned layout
changes alongside retained globals; complete Linux user/alias discovery and live
scheduler routing remain open.

## Ordinary memory policy retains VMAs after code rollback, October 16

[EV's lifecycle analysis and CSV](../../experiments/eval/usefulness/lifecycle-analysis.md)
keeps one process alive across a real ENOMEM-triggered rollback in two KVM
pairs. The verified policy retains 33 rather than 17 arena VMAs; lowering
the guest mapping limit makes allocation fail. Restoring native entry bytes
leaves those VMAs and the failure intact. Ordinary protection calls then
merge the known regions and restore allocation under the same limit, with
data unchanged. This is source-specific application recovery, not a runtime
inverse or stale-snapshot restoration. Code restoration and current-state
recovery remain separate observations; the existing design owns their full
protocol. Raw: `results/ev-eval-20261016-08/lifecycle/`.

The [current-image full-C follow-up/CSVs](../../experiments/eval/safety/catalog-state-analysis.md)
repeats this boundary in eight KVM guests, including unchanged compiled controls.
All three revised-policy boots retain 33/45 arena/total VMAs and ENOMEM after
native code restoration; ordinary protection pairs return 17/29 and successful
allocation at the same limit 37. All 48 COW children/1,152 child page writes keep
sampled parent values intact, including after restoration and repair. The
parent is parked during publication, so this adds neither an in-flight-call
proof nor a general inverse. Five cold scalar-memory refusals remain separate
from the admitted policy's functional resource failure. Raw:
`results/ev-eval-20261017-37/`. No protocol or verifier rule changes.


The [339-entry retained-state sweep/CSVs](../../experiments/eval/safety/cohort-state-analysis.md)
extends the same code/state distinction to all 339 restored native entries on
EV39's retained image. Three revised-policy boots keep the same parent and
33/45 arena/total maps plus ENOMEM at limit 37 after restoration; ordinary
protection pairs repair 17/29 and successful allocation at that same limit.
All 192 one-page anonymous allocation probes leave mapping counts unchanged;
limits are restored before reporting. The sampled smallest success/largest
failure are not exact thresholds, and `/proc/self/maps` lines are not direct
`mm->map_count` reads: success at limit 28 with 29 lines remains explicit.
The parent is parked during code action, so no concurrent-call or general
state inverse follows. Five native/unchanged-copy controls pass; all 48 COW
children preserve sampled parent bytes. Raw: `results/ev-eval-20261017-40/`.

On 2026-10-18,[RT's copied-journal regression](../../experiments/rt-live/policy-conflict/effect-fork-analysis.md) demonstrates that private fork copies of a journal can still share one Linux open-file offset. The old helper lets child and parent each undo the same effect,ending4096 instead of8192;seven subject checks fail. The fixed cold helper rejects the child's active journal before inverse/selection and retains the parent's recovery. Three final KVM boots pass584 checks/114 native-equal observations. Its TID check requires a live creator and unchanged PID namespace;general migration and ownership transfer remain open. The existing no-duplicate-effects obligation applies;no new verifier or ordinary-call gate is added. Raw:`results/rt-policy-effect-fork-20261018-01/`.


The [13-export file/memory follow-up](../../experiments/rt-live/file-effects-analysis.md) composes the same caller-quiesced effect API over real shared file-table, open-file-offset, page-cache and VMA aliases. One group commits before the other captures its snapshot. The latter changes five effects, returns EIO, partially undoes and returns EAGAIN, then resumes without losing the peer's committed byte/offset/descriptor/permission state. Both trial versions actually execute their mmap entries. Separate native/observed/probe-free KVM arms pass;23 target graphs survive the partial journal,rollback leaves13 and final native restoration retires all23. The supplied inverse records completed operations;this is bounded current-state recovery,not automatic effect discovery,arbitrary concurrent undo or different-algorithm compatibility. General PoCs5/6 remain unaccepted.


The [15-export task-policy follow-up](../../experiments/rt-live/personality-analysis.md) exercises a direct compiled write to current->personality alongside shared OFDs/pages and independently split descriptor tables. Native/observed/probe-free KVM match3,819 child and12 supervisor observations per compiled arm. Fork children inherit then change only their own field; both parents retain distinct UNAME26 policies. Binding restoration preserves that policy and uname effect until an explicit native personality restoration. All150 target-lifetime checks pass25→15→0 while workers remain alive. This reinforces the existing code/state distinction for a task-owned field; it supplies no automatically inferred inverse or different-algorithm compatibility proof.

## Code-owner copies with a shared FD table, 2026-10-18

[RT's code-owner regression/CSVs](../../experiments/rt-live/file-owner-fork-analysis.md)
extends the earlier effect-journal ownership trap. CLONE_FILES gives a child
private journal bytes but the same descriptor table. The old close/commit API
releases four parent-owned view descriptors;two parent rollbacks return EBADF.
The fixed cold API checks its creating TID before selection or descriptor
release. Each compiled final boot refuses four copies with EXDEV while two
fresh child-owned lifecycles and parent recovery work. The existing word
changes0/1 to0/TID without growing20-byte layout;rebuild and freshly initialize
records,do not reuse a live old encoding. A live creator and unchanged PID
namespace are required;arbitrary shared-FD mutation outside the API and durable
ownership transfer remain outside this contract. No ordinary-call guard or
verifier change is added. Raw:`results/rt-file-owner-fork-20261018-01/`.


The [RT snapshot fork regression](../../experiments/rt-live/file-snapshot-fork-analysis.md)
repeats the shared-FD ownership trap in a separate inverse class:guarding the
outer effect/code owner does not protect a directly used or destroyed copied
snapshot. A pre-fix CLONE_FILES boot records two unauthorized shared-byte
restores,two closed parent pins and two EBADF parent restores. Bind cold
capture/restore/release to the capturing live task;foreign destructors leave
the shared pin alone,fresh child snapshots own separate pins. Three final
KVM boots retain all parent pins/bytes with no repair. Private-FD fork copies
retain their inherited CLOEXEC pin until exec/exit;there is no ownership
transfer,live-record migration or process-death inverse. All aliases/writers
still need quiescence and completed inverse prefixes must remain stable.
Raw:`results/rt-file-snapshot-fork-20261018-01/`.


The [named-link interface/CSVs](../../experiments/rt-live/link-interface-analysis.md)
reproduces a real publication conflict after a successful prefix:the second
client links priority-min,then priority-max returns EINVAL because a different
session owns it. Query actual state,reverse the min prefix,and preserve the
original owner. EINVAL here is a runtime refusal,not a cold prototype refusal;
report stage and raw errno together. Named per-function journals permit subset
unlink/rollback but have multiple visibility points,not one atomic cutover.
Code rollback does not undo completed source-call effects;published graphs
remain retained for suspended calls. All five final scoped KVM arms pass.
Raw:`results/rt-link-interface-20261018-01/`.


The October19 [RT failed automatic-restore case](../../experiments/rt-live/file-recovery-20261019-01-analysis.md)
checks the distinction between recovering an interrupted selection attempt and
undoing a committed history entry. Actual frozen/write-only map failures retain
an unknown selection and block exec. Healthy recovery first acknowledges the
pre-attempt version without popping history; a separate rollback selects the
older committed version. The shared reader previously rejected the nested
failure before it could check that recovery. Explicit expected-error readback
now retains both transitions and still rejects failed restoration by default.
Completed shared-file sequence/data changes remain, and no data inverse or
physical code-retirement proof is inferred. Four KVM boots pass16,384 file
transactions/340,096 checks,with36,864 observed compiled calls on three existing
same-source entries;distinct mutable-policy usefulness remains open.


## Persistent workers own their own switch journal

The [October19 cooperative-worker run](../../experiments/rt-live/cooperative-20261019-01-analysis.md)
extends the earlier parent-only in-flight test. Export immutable,previously
verified history views to each worker and keep its manager/journal private.
The same two service PIDs execute both copy algorithms on one immutable group
object; four trial rollbacks preserve preceding selection and completed user
copies.2,304 IPC requests and800 compiled calls pass separate-native KVM checks.
Selection happens after synchronous calls return,at the worker's explicit batch
boundary. Parent view changes are not remote child switches; code rollback does
not undo replies. The common reader checks exact exported history andversions
before accepting same-PID observations from multiple versions. Default32 and
short8 request-map layouts receive actual ELF checks to prevent a short client
buffer being read as a larger BPF map value. These bounded lifetime/state checks
add no per-call operation and do not close mutable-writer or usefulness acceptance.

## Views arriving after worker launch, October 19

[RT's post-launch handoff](../../experiments/rt-live/delivery-20261019-01-analysis.md)
uses a producer pidfd and private pipes to transfer immutable view references
at a cooperative idle boundary. Receiving ownership leaves selection unchanged;
ordinary trial begin/finish performs the later switch. Acknowledgement loss
must retain any acquired worker lease while retiring the uncertain channel.
Producer rollback does not revoke worker references: the KVM case re-selects
received code after both producer journals have returned to native. Completed
user copies and replies remain. This is bounded immutable-state evidence, not
mutable graph migration or automatic reversal of completed effects.

## Credential effects across a code trial, October 19

[RT's evolving-credential KVM case](../../experiments/rt-live/credentials-20261019-01-analysis.md)
updates real process credentials after trial publication, then restores only
code. Both compiled getgroups algorithms observe the updated zero/17-ID or
4,097-ID vectors after rollback; forked children retain the original aliased
graph. A native test-only stale credential restoration makes both clients
reject the next reply and the common named pipeline rejects the run. The
kernel's native COW/reference machinery owns publication/lifetimes here; this
does not establish compatibility of two compiled mutable writers or migration.


## Recover an unusable cooperative manager, October19

The [fresh-manager recovery run](../../experiments/rt-live/cooperative-recovery-20261019-01-analysis.md)
finds that the low-level owner can retry rollback with another manager while
the public cooperative wrapper exposes only its unusable stored manager. A
frozen map therefore leaves that public owner permanently pending. Fresh cold
transport preparation plus the existing rollback restores the pre-trial view;
failed preparation/restoration retains the pending journal and both leases.
Four actual frozen rollback/close failures and four acknowledged recoveries
retain live mappings/connections in KVM. Application batches pause while pending;
cold loading can itself issue syscalls, so both pinned versions must remain
compatible with that work. This recovers code selection and preserves completed
effects, not joint data undo or physical reclamation.
