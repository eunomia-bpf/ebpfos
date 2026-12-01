# Unregistering callbacks did not retire every code reference

A component can leave code reachable through timers, work, notifiers, RCU callbacks or saved continuations after its entry binding changes. Removing a registration does not undo already completed effects.

## What happened

The [October 20 direct-BPF export differential](../archive/experiments/rt-component-runtime/sha-init/effects-analysis.md)
extends registration identity to the real executable-link inverse. Code review
found that a code handle alone cannot distinguish repeated publications of
that same resident code. The fixed inverse checks its registration epoch;
separate native/eBPF KVM refuses seven saved earlier epochs after reactivation.
Eight changed-effect inverse refusals retain closed admission and the live
link, then repair/retry removes both exports and the link. These are export
registrations; the SHA source registers no timers, work or callbacks. This
does not establish their discovery or general retirement.

The [effect-ledger catalog](../history/idioms/effect-ledger-catalog.md) reviews actual Linux register/unregister pairs and nonrevertible writes. The 2026-10-07 [M2 closure history](../history/m2-closure-measurement-rounds.md) records stale callback and partial-wait model controls. The stopped [restricted device histories](../history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/) cover timer/work/IRQ drains with scoped native routes. [Switching obligations](../history/idioms/component-switching.md) retains queued/executing holders and rearm cycles.

The 2026-08-18 [lineage result](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/split-lineage-retirement-result.md), commit `51a6506f`, found that no longer executing E4 still left its binding, program, map and lease pinned by each foreground call. The gate drained and detached those holders, then tested role-only calls and reader repair. Raw `/home/will/workspace/ebpfos/results/split-lineage-retire-committed-20260818a`; it expressly excludes revocation of independently retained userspace FDs and general bounded drain liveness. Absence of predecessor execution had not established complete resource retirement.

The [whole August 18 retirement plan](https://github.com/eunomia-bpf/ebpfos/blob/c2a699540/docs/tmp/provider-split-20260818/split-lineage-retirement-plan.md) distinguishes the old implementation's identity metadata from its live references: after retirement the route keeps its predecessor ID/schema but must drop the binding, program/map aliases and map lease. The [kernel retirement patch](https://github.com/eunomia-bpf/ebpfos-linux/commit/158f71e2b25abdc795b6ea66cef698392249984a) changes acquisition so a split call pins only its selected role after the retirement bit is set. Before that point it still pins the predecessor as well and increments `split_lineage_acquires`; that counter counts acquisitions, not executions. Retirement closes admission, drains acquired calls, checks complete reader/writer images, copies the reply before detachment, and then releases the detached references outside the locks. The [whole contemporary retirement report](https://github.com/eunomia-bpf/ebpfos/blob/be0703037/docs/tmp/provider-split-20260818/split-lineage-retirement-result.md) records subsequent role dispatch and another reader repair with no additional predecessor acquisitions. The marker's frozen count of six is therefore an acquisition observation, not proof that six predecessor bodies ran. This source/report cross-check introduces no new KVM claim.

## Root cause

Inference: a registration inventory or CPU-only quiescent sample omitted future producers and suspended references. Paired APIs describe intent, not completed retirement.

## Options and trade-offs

Keeping non-executable identity metadata preserves the historical route's lineage without retaining the old implementation. Keeping a live predecessor binding makes compatibility and rollback bookkeeping simpler but also retains its program/map resources even when dispatch never enters it. Dropping those references requires proving that the remaining roles, including their repair path, no longer need them. Full image comparison during the old retirement holds the route closed and costs export/validation work; the report provides no retirement-latency measurement. Today's [typed functions, effects and quiescence](../../docs/design.md) need complete reference lifetime accounting with direct bound calls; the old per-call lineage pin and signed native controller are retired. [whole August 18 retirement plan](https://github.com/eunomia-bpf/ebpfos/blob/c2a699540/docs/tmp/provider-split-20260818/split-lineage-retirement-plan.md), [kernel retirement patch](https://github.com/eunomia-bpf/ebpfos-linux/commit/158f71e2b25abdc795b6ea66cef698392249984a), [whole contemporary retirement report](https://github.com/eunomia-bpf/ebpfos/blob/be0703037/docs/tmp/provider-split-20260818/split-lineage-retirement-result.md).

Only rebinding entries has low cost but can leave retired code live. Per-call version accounting tracks some work with hot-path overhead and is outside the chosen end state. Whole-call epochs, complete effect ownership and quiescence preserve direct calls at the cost of discovery, drain and independent handover work. Exact inverse/effect multiplicity keeps Linux behavior; stock verification alone does not prove that discovery.

The native callback-chain control makes the drain choices concrete. Waiting
only for task death or a reader grace period has less work but leaves a queued
root executable. One callback barrier drains its covered callbacks, yet does
not prohibit a covered callback from producing a successor. Repeating barriers
drains this known finite chain with additional wait cost; it supplies no
termination argument for a timer/work/RCU rearm cycle. Closing external and
internal producers before draining their owned effects is more compiler and
runtime work, but matches Linux's callback semantics and
[Design Safety](../../docs/design.md#safety) without adding a counter to ordinary calls.
These alternatives explain the bounded native result; none was measured as a
compiled runtime or a stock-verifier gain.
[2026-10-10 source and measurements](../../experiments/proto/archive/runtime/exit-rcu-descendants/analysis.md).

The 2026-10-10 timer control distinguishes consumer drain from producer
shutdown. `timer_delete_sync` stops the current timer while requiring the
caller to prevent restart; `timer_shutdown_sync` closes that rearm path but
does not disable an independent RCU producer. Closing timer rearming and
draining the known RCU root before the final work drain costs synchronization
and preserves this fixture's completion boundary. Both orders between those
two producer operations are measured. Replacing an ordinary Linux deletion
with shutdown merely to simplify compilation would change future source
behavior. The compiled removal protocol must instead satisfy the source's
actual registration and lifetime contracts under
[Design Safety](../../docs/design.md#safety). The parked, nonfiring timer control
measures no actively rearming cycle, runtime speedup or verifier gain.
[Protocol comparison and source contracts](../../experiments/proto/archive/native-abi/rcu-work-timer-shutdown/analysis.md).

The [actual timer-requeue control](../../experiments/proto/archive/runtime/timer-queued-work-drain/analysis.md),
published on 2026-10-10 in [6dbaf7bc](https://github.com/eunomia-bpf/ebpfos/commit/6dbaf7bc7867770f0514a705b6eef8e30ccfcfb0),
makes another trade-off explicit. Inference: cancellation removes a pending
successor and may finish a finite drain sooner, but drops that successor's
source effects; flushing preserves them and executes more work. Both wait
for the already running invocation here, and their true return values
describe different source conditions. No latency ranking follows from the
deliberate holds, tick expiry, instrumentation and clock instability. The
runtime must use the source-required completion/cancellation or a faithful
handover of queued effects, rather than select a drain solely because it
leaves an object idle. Discovering those effects and closing their producers
costs compiler/runtime work under [Design Safety](../../docs/design.md#safety).
The measured finite two-invocation setup retires no code and proves no
unbounded producer termination; approved store checks do not discharge it.

## Compiled export-registration removal, October 12

[RT's journal measurement](../archive/experiments/rt-component-runtime/effects-analysis.md)
records the runtime's two min/max export bindings in product C compiled to
admitted eBPF. Separate KVM guests match eight publications, 16 aborts,
eight partial reversals, eight superseded removals and one current removal,
with 552 source/entry and 2,992 journal observations. Superseded removal
preserves the successor's cells; current removal unregisters both and keeps
admission closed. The abort inverse is the validated post-drain predecessor;
the published unregister inverse does not resurrect that predecessor.

This target has no source callback/timer/work/ops registration, so the result
does not establish paired-idiom discovery, deadlines, callback multiplicity,
producer shutdown or general reference retirement. Both code graphs remain
resident. A registration journal and a zero execution inventory still leave
executable/address/future-producer references to account for. The result adds
no rule or ordinary-call counter; its analysis retains the actual admission
failures and fixes separately from this registration-lifetime scope.

## Decision and rule location

[Design Safety effect ledger and quiescence](../../docs/design.md) owns retirement; [switching obligations](../history/idioms/component-switching.md) states contexts and liveness requirements.

## Notice it early

Inventory queued work, active frames and every rearm path. Distinguish readiness notifications from conserved source operations. Track acquisition counts separately from execution counts and enumerate retained bindings, map aliases and leases even when old entry counts are zero. [whole August 18 retirement plan](https://github.com/eunomia-bpf/ebpfos/blob/c2a699540/docs/tmp/provider-split-20260818/split-lineage-retirement-plan.md).

Notice producer closure before treating a barrier as retirement: construct a
callback that queues another callback and inspect invocation timestamps after
the first barrier returns. Also distinguish a completion marker before the C
return from a completed callback frame. The recorded 36-case chain does both,
with an extra final barrier and resident code; these observations expose the
obligation but do not prove general drain liveness.
[Published in a554703c, 2026-10-10](https://github.com/eunomia-bpf/ebpfos/commit/a554703cc2537ca1b2fb656feb131436ade5ada2),
[full analysis and CSV](../../experiments/proto/archive/runtime/exit-rcu-descendants/analysis.md).

Notice rearm hazards by retaining one actual work invocation at its source
wait immediately before the timer operation, then checking pending state and
stored function after the drain. A zero `mod_timer` return does not separate
activation from suppressed rearm here, and a false `cancel_work_sync` return
does not mean no invocation existed. The recorded 24-case control retains
those outcomes and the still-allocated work object's function; no code is
freed while it is inspected.
[33e6ed15 publication, 2026-10-10](https://github.com/eunomia-bpf/ebpfos/commit/33e6ed1561776392bc027fa37e66030c24f52fea),
[analysis and key CSV](../../experiments/proto/archive/native-abi/rcu-work-timer-shutdown/analysis.md).

## Related lessons

[Thread join and later kernel exit](px1-user-thread-join-kernel-exit.md)
keeps the returned drain function separate from code used during task exit;
[exact serial recovery](interleaved-serial-records.md) preserves the notices
that split source keys in this run.

[switching rollback state](switching-rollback-state.md), [static call bindings](static-call-bindings.md), [execution context](../../docs/dev/lessons/execution-context.md).

## Exit callbacks can produce work after task death and a callback barrier

The [native exit-RCU prototype](../../experiments/proto/archive/runtime/exit-rcu-descendants/analysis.md)
queues a finite chain of 1/2/4 ordinary RCU callbacks from the actual final
file release of an exiting user thread. The corrected four-vCPU KVM guest
passes 36 cases and 84 callbacks. Every root was queued before, but began
after, a measured `synchronize_rcu()` following final worker switch-out.
All 48 descendants were queued after the worker's terminal snapshot.
Task exit and reader quiescence do not erase those queued code pointers.

One `rcu_barrier()` completes every single-callback case but leaves the
chain incomplete in 16 cases; 30 invocations begin after it returns.
The native source explicitly permits callback reposting and places barrier
callbacks after existing per-CPU callbacks. Future registrations from a
preceding callback need their own accounting. Retirement must close or
account for these producers before its drain can establish the desired
closure. This control allows the finite chain and uses 2–5 barriers per
case, including an extra barrier after the last end marker, rather than
pretending a marker before C return establishes frame completion.

All callback payloads match and final counts equal depth. The recorded
softirq context cannot sleep. Native code stays resident; no code is
retired or compiled to eBPF, and a finite chain supplies no general rearm
liveness proof. Actual image/toolchain identities and clock notices remain
in the analysis. The first host build collided with Linux's `barrier()`
macro and ran no guest; the private helper was renamed before the KVM run.
Raw `results/px1-exit-rcu-descendants-20261010a/` and
`results/px1-exit-rcu-descendants-20261010b/`, with their
[50-record CSV](../../experiments/proto/archive/runtime/exit-rcu-descendants/measurements.csv),
retain both attempts and the complete callback/barrier history. This is a
measured recurrence of the existing producer/drain obligation in
[Design Safety](../../docs/design.md#safety), not a new admission or runtime gate.

## Timer shutdown closes rearming, not independent RCU producers

The [RCU/work/timer control](../../experiments/proto/archive/native-abi/rcu-work-timer-shutdown/analysis.md)
passes 24 native KVM cases. One RCU callback queues work that sleeps just
before rearming a timer. Deleting the timer allows rearming in all eight
controls and leaves it pending after the work drain. Shutting it down
suppresses all 16 other rearms. All 24 `mod_timer` attempts return zero:
pending/function state, rather than that return alone, distinguishes
activation from the silently ignored shutdown attempt.

Shutting down the timer before queuing the RCU callback still allows that
producer to start work in eight cases. For this graph, drain the known
single RCU producer and close timer rearming before the final work drain;
both orders between those two producers are exercised. Every empty early
work cancellation is followed by a later work invocation. Final synchronous
cancellation returns false in all cases, meaning the work was not pending,
not that no callback existed. The work end marker lies inside its bracketed
interval; the API/source contract supplies completion, not the marker.

The 60-second expiry prevents all timer-handler invocations in this fixture;
an actively firing timer/work cycle remains unmeasured. After final cleanup,
all known registrations are inactive, while the allocated work object still
stores its function. Code stays native and resident; no retirement or eBPF
admission is claimed. Raw
`results/px1-rcu-work-timer-shutdown-20261010a/`, the analysis and its
[31-record CSV](../../experiments/proto/archive/native-abi/rcu-work-timer-shutdown/measurements.csv)
retain all contexts, waits, return values and timings, with the clock notice
unchanged. This recurrence extends the existing producer/drain obligation
without adding a rule, gate or general shutdown proof.

## An actual timer queue can be cancelled or completed, with different effects

The [timer-queued work control](../../experiments/proto/archive/runtime/timer-queued-work-drain/analysis.md)
passes 16 native KVM cases. An RCU callback starts work that sleeps; a real
timer then successfully queues the same work again in every case. The work
mask is 3: running plus pending, with one actual wait entry. After shutting
down the timer, a drain thread calls cancellation or flushing while the
first invocation remains asleep. Cancellation removes the pending bit;
flushing retains it. Both drains stay blocked through their 3/20 ms holds.

After gate release, the eight cancel cases execute only the first invocation;
the eight flush cases execute both. All 24 executed invocations attempt
rearming, which shutdown suppresses. Both APIs return true, for different
source reasons, and both leave the known registrations idle. These are
different invocation histories: a runtime cannot replace source-required
completion with cancellation merely to remove future code reachability.
Preserve or hand over queued operations and completed effects according to
the source lifecycle.

Native workqueue non-reentrance conditions hold here; zero body-overlap
errors and ordered markers supplement that source contract but are not
a frame proof. Code stays resident and native, with no admission or
retirement claim. `kthread_stop` joins the drain function, yet 13 immediate
task snapshots still read `(state=0,on_cpu=1)` in later exit; those samples
do not show the returned drain function executing. Raw
`results/px1-timer-queued-work-drain-20261010a/`, the analysis and its
[24-record CSV](../../experiments/proto/archive/runtime/timer-queued-work-drain/measurements.csv)
retain all timer firings, waits, drain effects, task observations and exact
clock notices. This recurrence adds no new gate or general liveness proof.

## An old export ledger removed a fresh publication of the same code, October 12

[RT's registration-reuse differential](../archive/experiments/rt-component-runtime/registrations-analysis.md)
retains a published min/max ledger, replaces that version, removes its original
registrations, then republishes the same admitted code and exports. Delayed
removal of the retained ledger succeeds in both KVM guests but deletes both
fresh cells and clears the fresh entry binding: code owner and target match.
Source state stays intact, but the new entries cannot reopen.

The runtime now names the publication with its positive inventory writer token.
Cells, ledger after-images and entry bindings carry this registration incarnation.
Removal compares owner and incarnation before touching a cell or clearing the
binding; rollback compares and restores the full predecessor tuple. The writer
already refuses generation overflow. Eight delayed removals preserve the fresh
registrations; matching current removal still clears both while admission stays
closed. No ordinary-call counter is added. This is export-registration lifetime
within one inventoried domain, not code reclamation, arbitrary source callback
pairs, queued work or producer shutdown. The design and frozen switching
obligations remain the rule location.

## Removing entries left a domain unable to reactivate, October 12

[RT's reactivation differential](../archive/experiments/rt-component-runtime/reactivation-analysis.md)
removes the current min/max registrations after held source calls drain. Source
objects remain live and compatible, but the ordinary drain rejects retiring
version zero. Both separate KVM guests then refuse publication of prepared typed
entries with `EINVAL`. This is a measured lifecycle refusal, not corruption or
an infinite-hang claim.

An explicit absent-domain scan now has no retiring version and blocks on every
held record, regardless of code version. The ordinary nonzero-version API keeps
its previous refusal. Publication still requires closed admission, complete
inspection and a fresh generation under its writer. Explicit pending-record and
changed-zero controls refuse, partial entry writes revert to absence, and eight
reactivations preserve completed Linux state with fresh registration identities.
No data reconstruction, ordinary-call counter or verifier rule is added.
The caller must supply compatible retained data and complete record/reference
inventories; absence of an entry does not establish those properties. Independent
loading, incompatible layout migration and general reclamation remain open.
The first repaired native run exposed a diagnostic fault: XOR-one on an empty
predecessor creates an unknown handle. Using an actual known export as the wrong
predecessor preserves the intended partial-apply refusal; the native failure
and absence of a compiled run are retained separately.
The design and frozen switching obligations retain the requirements.

## Every loaded entry must outlive its registrations, October 13

[RT's complete-entry journal differential](../archive/experiments/rt-component-runtime/entry-set-effects-analysis.md)
publishes two distinct admitted program targets under one component version.
Its no-registration retirement control deliberately omits the old interface's
required external removal: both real descriptors close, but two export cells
still name their cleared member references. Separate native/eBPF KVM reproduces
the two residual-target failures; no stale target is invoked.

The new compiled interface retains the set with its actual journal, removes
registrations under the fresh entry writer, then makes the members closable.
An unavailable current inverse preserves both descriptors and closed admission;
close cannot bypass a published or partially applied journal. Eight partial
publications reverse to the complete predecessor; eight old removals preserve
new targets, and current removal clears both before either descriptor closes.
Nine repeated inverses refuse EALREADY. The repaired pair matches 288 original
Linux source calls and all 50 object/36 journal observations. Source objects and
the unsafe/repaired manager are byte-identical. Actual source timer/work/callback
registration pairs and producer discovery remain open; the journal owns runtime
exports here. Design Safety and the frozen obligations remain the rule location.

## Real link removal needs an inverse before descriptor release, October 14

The [real-entry inverse/CSVs](../archive/experiments/rt-component-runtime/rseq-entry/remove-analysis.md)
retains a duplicate link descriptor while compiled C removes its actual
registration. The previous L1 helper refuses-22; the journal correctly remains
BOUND at epoch9. Generic native non-sleepable tracing detach now stops new
callbacks and drains the held old one before owned descriptor close. A retained
descriptor cannot update that detached binding; its later release must not
remove the callback twice. Eight held inverse/rebind trials and the preceding
eight switches pass in separate native/eBPF KVM guests, with1,024 fixed cases
and16 BusyBox outputs equal. Source executables remain unchanged.

A bind that resets its epoch to one can let a saved first-incarnation inverse
match a later registration. Retaining and incrementing the epoch across
removal fixes that identity reuse; initial/preceding stale inverses preserve
all eight new journals in KVM. Record DETACHED before descriptor cleanup,
retaining it for retry if cleanup refuses, rather than claiming registration
rollback after a completed inverse. Cleanup failure and allocation/patch
failure are not injected here. The source stub registers no timers or work:
this is the runtime's actual entry inverse, not full source-effect discovery
or physical code reclamation. Raw attempts and the preserved loader refusal
for an admitted filesystem callback remain in the linked analysis.

## A real entry set needs its own inverse cursor, October14

[RT's filesystem lifecycle/CSVs](../archive/experiments/rt-component-runtime/native-entry/lifecycle-analysis.md)
replaces the controller's three independent removals with a compiled retained
reverse-order cursor. Partial removal stays REMOVING, and all three inverses
finish before ABSENT advances the set epoch. Eight real duplicate-target bind
failures reverse their just-installed first registration; individual binding
epochs retain that history. Eight held callbacks keep their version while new
opens stop entering the old source, and64 stale/partial-state controls preserve
the entire journal. Separate native/compiled KVM matches512 file cases and24
BusyBox outputs. Retained open descriptors preserve writes completed during
absence. This is the runtime's actual entry ledger; these source bodies do not
register timers/work, and general effect/producer discovery remains open.


The [two descriptor-table version experiment](../../experiments/rt-live/unshare-analysis.md) adds an explicit copied-observer holder. Immediate fentry handles copied by CLONE_FILES/unshare keep all24 target graphs live after both tasks restore native;only both table exits retire them. Attaching the same checked observers in a separate supervisor table gives24→14→0 while tasks remain alive,matching an independent probe-free KVM arm. All264 target observations pass across the three compiled arms. The generic loader now supports deferred attachment while source views/tasks retain actual program ownership. Parent detachment cannot revoke handles copied into another table;record their owners rather than label their retention a kernel failure. This is target-code retirement,not automatic effect discovery or reclamation of every control-manager resource.

The [RT source-contract retirement/CSV](../archive/experiments/rt-linking/source-contract-retirement-20261024/analysis.md) distinguishes source-contract lifetime from descriptor lifetime. Keep a version’s effects through deselection, revocation and final held-object use; release them only after its BPF program IDs or native module BTF disappear. Preserve global and untracked core-native contracts. A fresh publication owns a separate contract even when it reuses an old view name; retire a complete batch together. Two KVM sessions retain held-file/native module leases and then remove six contracts, while eleven host controls preserve other owners and refuse a live range conflict. Reader output lacking the shared comparator’s newer range-safety fact must refuse; regenerate it with the shared reader rather than supplying the fact by hand. This session registry does not discover unrelated publishers or establish general shared-state invariants.


The [LINK dynamic-holder control](../../experiments/v-linking/l9/dynamic-holders/analysis.md)
on 2026-10-30 separates publication targets from escaped replacement code.
The holder's original stores write private BPF addresses into object fields;
those addresses remain callable after the entry link and its owner close.
The journal's conservative address-taken-code guard must remain. It need not
also retain an unused ordinary tracing trampoline or the restored publication
module after its source frames drain. Prototype BTF, actual Native imports,
publication text and escaped code have distinct references. The KVM control
keeps an old object across detach, observes Native behavior for a new object,
then removes the module after both close. It does not establish eventual BPF
graph reclamation or infer a complete callback population from stack checks.
