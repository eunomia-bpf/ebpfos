# Robust futex exit state

These related records were merged on 2026-10-27. Each section retains the original observations, dates, limits and evidence. Rules remain in [AGENTS.md](../../AGENTS.md). The [lesson index](../../docs/dev/lessons.md) links to individual records; the [merge record](../history/2026-10-27-lessons-by-topic.md) lists the source files.

<a id="px1-robust-futex-bounded-order"></a>
<a id="px1-robust-futex-bounded-order--a-bounded-owner-death-walk-made-list-order-observable"></a>
# A bounded owner-death walk made list order observable

A bounded Linux cleanup walk makes ordered membership part of observable state. Preserving every lock word, address and list member can still change which lock receives owner-death cleanup and which sleeping waiter wakes.

<a id="px1-robust-futex-bounded-order--what-happened"></a>
## What happened

On 2026-10-10 [379ec0c4](https://github.com/eunomia-bpf/ebpfos/commit/379ec0c4) recorded the following original-Linux control, using GCC 13.3.0 C++17 and QEMU 8.2.2. The [full history report](../history/2026-10-10-proto-robust-futex-list-order-rounds.md) and prototype's linked data records preserve the results; this lane did not rerun it.

The [native KVM prototype](../../experiments/proto/archive/process-versions/robust-futex-list-order/analysis.md)
completed 36 cases on Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63;
[compressed raw output and checked analysis](../../results/px1-robust-futex-list-order-20261010a/)
retain every case. A child registered 2,048 or 2,049 held robust nodes, then
blocked in a pipe read. Two waiters were confirmed asleep on the original
last two words. With the owner blocked, the parent swapped their list
positions using three pointer assignments. Every live word retained its
value, every member remained linked, and all addresses stayed writable.
Each case had a separate untouched reference in the same initial state.

At 2,048 nodes all words became owner-death state. At 2,049 nodes without a
pending entry, 2,048 words changed and the original last node remained held.
Swapping the boundary nodes retained that count but changed which lock was
omitted and which waiter woke, in all six cases. Restoring the original
links before owner exit restored the original outcome in six further cases.

When the original last node B was pending and outside the bounded prefix,
all 2,049 words changed. Swapping B into position 2,048 while leaving its
pending pointer unchanged left the other boundary node held: only 2,048
words changed. References retained all 2,049 cleanups in those pending cases.
All omitted waiters stayed asleep across at least 5 ms; manual wakes drained
24 candidates and 18 reference waiters without changing their held words.
The completed run reaped 72 owners and joined 144 threads.

<a id="px1-robust-futex-bounded-order--root-cause"></a>
## Root cause

The inspected [ABI header](../../kernel/include/uapi/linux/futex.h) defines
`ROBUST_LIST_LIMIT` as 2,048 to protect against circular lists. The inspected
[exit traversal](../../kernel/kernel/futex/core.c) counts visited entries,
including a pending node whose regular handling is skipped, then breaks at
that limit. Pending handling follows the loop. Thus the pending exception
can clean up one node outside the prefix, but moving it inside does not give
the walk an extra slot for another node. Unlike the
[faulting-node case](robust-futex-exit-state.md#px1-robust-futex-traversal-fault), reaching the limit
breaks the loop rather than returning before pending cleanup.

These are measured word/wake outcomes and a source explanation; individual
cleanup calls were not traced, and the existing image is not claimed to
match every current checkout file. Lists are constructed ABI states, not
an actual pthread recovery implementation or a Linux bug.

<a id="px1-robust-futex-bounded-order--options-and-trade-offs"></a>
## Options and trade-offs

Preserving the original order preserved native cleanup identities. Relinking
and restoring before any owner-exit progress preserved them here, but this
does not establish rollback after cleanup has begun. Treating the population
as an unordered set would lose this observable source behavior. Extending
the walk to clean up all nodes would also change the source's explicit limit;
it is not a semantics-preserving compiler continuation for this loop.

Keeping the ordered list costs migration bookkeeping beyond field copying; it preserves this Linux behavior. Increasing or removing the source traversal limit might clean more locks but changes native semantics and can increase work on circular lists. A faithful compiler must retain the limit while separately satisfying stock loop admission; this native fixture supplies no BPF admission or runtime speed comparison. The small measured relinking time excludes quiescence and validation, so it cannot price a complete switching design.

<a id="px1-robust-futex-bounded-order--decision-and-rule-location"></a>
## Decision and rule location

[Design P4/P5, abstract state and Safety](../../docs/design.md) own faithful behavior
and migration/rollback obligations. Retained field values, list membership
and total cleanup counts were insufficient to characterize that state here.
The ordered registration and separate pending root belong to source abstract state; no product switching mechanism is established here.
No BTF generator, PI locking, eBPF admission, concurrent owner mutation,
code retirement, actual mutex recovery or memory reclamation was tested.

Relinking and clocks took 0.320–0.700 us; restoring links 0.160–0.190 us.
Those costs exclude quiescence and population checks. Natural candidate
returns took 0.421–1.297 ms. The guest selected `kvm-clock`; all outliers and
42 deliberate quiet observations remain in the evidence. All records parsed
without serial repair; these measurements establish no latency bounds.

<a id="px1-robust-futex-bounded-order--notice-it-early"></a>
## Notice it early

Test populations immediately below and above the source limit, including a pending node moved across the boundary. Compare lock and waiter identities, rather than total changed words alone. Restore links before any cleanup to distinguish the measured pre-exit reversal from untested rollback after partial owner-death progress.

<a id="px1-robust-futex-bounded-order--related-lessons"></a>
## Related lessons

[Pending robust roots](robust-futex-exit-state.md#px1-robust-futex-pending-state), [mixed robust offsets](robust-futex-exit-state.md#px1-robust-futex-mixed-offsets), [traversal faults](robust-futex-exit-state.md#px1-robust-futex-traversal-fault), [rollback state](switching-rollback-state.md), [exclusive wait order](px1-exclusive-wait-order.md).


<a id="px1-robust-futex-exit-registration"></a>
<a id="px1-robust-futex-exit-registration--moving-a-futex-wait-did-not-move-its-owner-death-registration"></a>
# Moving a futex wait did not move its owner-death registration

A held robust futex has an owner-exit registration in addition to its wait
registration. Copying its word and moving the wait queue left owner-death
cleanup at the original address.

<a id="px1-robust-futex-exit-registration--what-happened"></a>
## What happened

The native KVM [robust-futex relocation prototype](../../experiments/proto/archive/process-versions/robust-futex-relocation/analysis.md)
on 2026-10-10 ran 32 cases on Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63.
Raw evidence: `results/px1-robust-futex-relocation-20261010a/console.log.gz`;
the adjacent `analysis.json` checks every full record and measured time.
Commit `0155fd67855e9549c4fa6a50f9a6d17de5ac4925` records the experiment;
[the history](../history/2026-10-10-proto-robust-futex-relocation-rounds.md)
retains its reproduction. The native compiler was GCC 13.3.0/C++17 and QEMU
8.2.2; these are native Linux observations, not compiled-eBPF admissions.

A child registered an explicit robust-list head with one held node in shared
anonymous memory. The word contained its TID and `FUTEX_WAITERS`. Proc confirmed
the owner blocked before mutation; `get_robust_list` confirmed its registered
head. A parent waiter slept on the original shared futex key. The test used
Linux's robust-list ABI directly, without copying a pthread mutex or attempting
its consistency/recovery protocol.

In all eight copy/requeue-only cases, owner exit marked the original word
`FUTEX_OWNER_DIED`, cleared its owner TID and left the replacement word held by
the dead owner. The moved waiter remained asleep across a 5 ms observation.
In all eight list-rebinding-only cases, exit marked the replacement word but
left the original waiter asleep and original word held. A manual wake drained
each stranded waiter without changing either word. In all eight combined
cases, exit marked the replacement and woke the moved task, but its suspended
frame still read the unchanged original held word. Retained candidates and
every untouched reference woke naturally and read the owner-death state.

<a id="px1-robust-futex-exit-registration--root-cause"></a>
## Root cause

The inspected [exit implementation](../../kernel/kernel/futex/core.c)
follows the thread's registered robust-list head, reads its node links and
`futex_offset`, and derives each held word address from the node plus offset.
`handle_futex_death` checks the owner TID, atomically retains the waiters bit
while setting the death bit, and wakes one non-PI shared-key waiter there.
The [registration syscall](../../kernel/kernel/futex/syscalls.c) stores the
head pointer; it does not discover relocated nodes from copied word values.
These inspected checkout sources explain the observed mechanism, without
asserting exact source equality with every file in the existing guest image.

<a id="px1-robust-futex-exit-registration--options-and-trade-offs"></a>
## Options and trade-offs

Retaining storage and its registrations avoided these mismatches in the native
control, but postpones reclamation. Rebinding the held-lock node while the
owner was demonstrably blocked directed cleanup to new storage; it still
needed the wait registration moved too. That combination delivered the wake
without transporting the saved caller pointer, extending the
[saved futex-pointer lesson](futex-address-and-wait-state.md#px1-futex-key-saved-pointer).

A field migration alone cannot supply this ownership-reference transport.
A general protocol would also have to handle owner activity, pending robust
operations, changed offsets and mutex recovery; none is established here.
The manual wake was diagnostic cleanup, not a substitute for faithful exit
behavior, and a successful raw futex return was not a mutex acquisition.
Retaining storage costs deferred reclamation; rebinding every reference costs
coordination with the owner and suspended callers. Copying fields alone is
cheaper but failed to preserve these Linux effects. No stock-verifier memory
contract follows from this native control, and the measured setup times do
not establish replacement performance. These limits follow the [prototype](../../experiments/proto/archive/process-versions/robust-futex-relocation/analysis.md).

<a id="px1-robust-futex-exit-registration--decision-and-rule-location"></a>
## Decision and rule location

[Design Safety and P4/P5](../../docs/design.md) own abstract-state preservation, effect
registrations and faithful Linux behavior. This adds an owner-exit reference
observation, not a product rule or eBPF admission mechanism. All storage stayed
mapped, `list_op_pending` was null and node layout unchanged. No PI mutex,
pthread recovery, concurrent owner activity, BTF migration or code retirement
was tested. All 64 child owners were reaped and 64 waiter threads joined.

Requeue took 1.86–2.98 us; combined copying/list/requeue setup 2.51–3.93 us.
Natural candidate returns took 45.80–123.80 us from immediately before owner
exit. Times include clocks and scheduling, retain outliers and establish no
bound. One exact stack-depth notice interrupted a serial record; analysis
repairs its parsing view while compressed raw output remains unchanged.

<a id="px1-robust-futex-exit-registration--notice-it-early"></a>
## Notice it early

Before moving a held lock, inventory the owner's exit registration separately
from wait queues and saved caller addresses. Confirm the owner and waiter are
blocked, compare old and new words after exit, and drain negative controls
without counting the manual wake as success. Those controls exposed the
distinct missing references in `0155fd67`; include pending operations before
generalizing the unchanged-layout, non-PI case.

<a id="px1-robust-futex-exit-registration--related-lessons"></a>
## Related lessons

[Pending robust operations](robust-futex-exit-state.md#px1-robust-futex-pending-state), [saved futex
pointers](futex-address-and-wait-state.md#px1-futex-key-saved-pointer), [futex copy and registration](futex-address-and-wait-state.md#futex-word-copy-registration),
[effect registrations and retirement](effect-ledger-retirement.md).


<a id="px1-robust-futex-mixed-offsets"></a>
<a id="px1-robust-futex-mixed-offsets--a-list-wide-robust-offset-could-not-describe-two-lock-layouts"></a>
# A list-wide robust offset could not describe two lock layouts

A layout migration can keep every robust-list pointer valid while making owner-exit cleanup select the wrong word. Linux's registered head supplies one link-to-word offset for the whole list, so mixed old/new node layouts cannot be described independently by that ABI. [Control](../../experiments/proto/archive/process-versions/robust-futex-mixed-layouts/analysis.md).

<a id="px1-robust-futex-mixed-offsets--what-happened"></a>
## What happened

On 2026-10-10 commit `67965a1f` records the mixed-layout diagnostic; [the history](../history/2026-10-10-proto-robust-futex-mixed-layouts-rounds.md) preserves its full report.

The [native KVM prototype](../../experiments/proto/archive/process-versions/robust-futex-mixed-layouts/analysis.md)
completed 30 cases, six per policy, with
[compressed raw output and checked analysis](../../results/px1-robust-futex-mixed-layouts-20261010a/).
Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 ran four vCPUs; GCC 13.3.0
compiled the C++ diagnostic. Each child owned two locks in a registered list.
Proc confirmed the child blocked before changing its head offset. Two waiters
were confirmed asleep on the actual held words; a separate unmodified owner
and two waiters provided a uniform-layout reference.

Uniform offsets 8/8 and 16/16 cleaned up both words and woke both waiters in
every case. Mixed offsets 8/16 with head offset 8 cleaned up only the first;
changing the head to 16 cleaned up only the second. All 18 mixed cases left
one held word and one waiter asleep across at least 5 ms. Manual wakes drained
them without changing the word. In six mixed/offset-16 cases an unrelated
first-node field at offset 16 contained the held owner value: cleanup changed
that field to owner-death state while the actual first lock stayed held.
All references cleaned up both locks; 60 owners and 120 threads were drained.

<a id="px1-robust-futex-mixed-offsets--root-cause"></a>
## Root cause

The inspected [ABI head](../../kernel/include/uapi/linux/futex.h) carries one
`futex_offset`, not one per node. The inspected
[exit traversal](../../kernel/kernel/futex/core.c) reads that offset once and
adds it to each node address. `handle_futex_death` reads the resulting word
and compares its owner bits with the exiting task's TID. A nonmatching field
is skipped; a matching unrelated field can be changed. Source inspection
explains the observed words and wakes; individual cleanup calls were not
traced, and the existing image is not claimed to match every current checkout
file.

The mixed states violate the ABI's uniform link-to-word convention. This is
a migration trap, not a kernel bug or a supported pthread mutex layout change.
The previous [registration lesson](robust-futex-exit-state.md#px1-robust-futex-exit-registration)
studied moving addresses while keeping this offset fixed; here even correct
list pointers and still-live storage could not make one offset describe both
layouts.

<a id="px1-robust-futex-mixed-offsets--options-and-trade-offs"></a>
## Options and trade-offs

A migration can keep the relative link/word offset stable even when other
fields move. If that offset changes, all nodes in the registered list must
obey the new convention before owner-exit cleanup can run. A per-object tag
does not make the existing traversal understand different offsets; a stable
registration representation would need its own faithful ownership/lifetime
argument. These are constraints and options, not implemented product fixes.
Stable offsets restrict layout freedom; changing every node together requires
owner quiescence and more migration effort. Per-object tags are insufficient
for the existing Linux traversal. Neither native option establishes a stock
pointer contract or compiled switching performance; the design's shared-type
epochs must preserve the real registration ABI. [Design](../../docs/design.md),
[measured control](../../experiments/proto/archive/process-versions/robust-futex-mixed-layouts/analysis.md).

<a id="px1-robust-futex-mixed-offsets--decision-and-rule-location"></a>
## Decision and rule location

[Design P4/P5, type epochs and Safety](../../docs/design.md) own faithful behavior,
layout agreement, retained abstract state and retirement. This adds evidence
for those obligations without changing the design or lesson index.
No BTF-generated migration, actual mutex recovery, pending operation,
concurrent owner mutation, PI lock, eBPF component or memory retirement was
tested. Raw futex wake success did not mean lock acquisition.

The offset store and clocks took 0.170–0.780 us; natural candidate returns
0.039–5.145 ms. Neither measures a complete migration pause. Boot TSC skew,
the selected `kvm-clock`, all scheduling outliers and raw output are retained.
All records parsed without serial repair; timings establish no bounds.

<a id="px1-robust-futex-mixed-offsets--notice-it-early"></a>
## Notice it early

Inventory head-wide offset conventions as well as per-object fields. Test two
layouts in the same registered list and place an owner-matching value in an
unrelated field at the alternative offset. That negative control exposed a
real write to the wrong field in `67965a1f`; inspect both words and both wakes.

<a id="px1-robust-futex-mixed-offsets--related-lessons"></a>
## Related lessons

[Owner-exit registrations](robust-futex-exit-state.md#px1-robust-futex-exit-registration), [pending roots](robust-futex-exit-state.md#px1-robust-futex-pending-state), [traversal faults](robust-futex-exit-state.md#px1-robust-futex-traversal-fault), [type safety units](function-type-safety-units.md).


<a id="px1-robust-futex-pending-state"></a>
<a id="px1-robust-futex-pending-state--a-pending-robust-operation-was-another-root-into-old-storage"></a>
# A pending robust operation was another root into old storage

A robust-list walk is not a complete inventory of a thread's outstanding
lock operations. `list_op_pending` can name an unlinked held node, or retain
a second address while the linked registration has moved.

<a id="px1-robust-futex-pending-state--what-happened"></a>
## What happened

The native KVM [pending-operation prototype](../../experiments/proto/archive/process-versions/robust-futex-pending/analysis.md)
on 2026-10-10 completed 36 cases on Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63
after correcting a probe assertion. Completed raw evidence:
`results/px1-robust-futex-pending-20261010b/console.log.gz`; adjacent
`analysis.json` checks every complete record. The earlier failed run and exact
compressed source remain in `results/px1-robust-futex-pending-20261010a/`.
Commit `e58da3b6380d895ec7fb5359f79d8d221689338f` records this GCC
13.3.0/C++17, QEMU 8.2.2 native control; no compiled-eBPF admission resulted.

The child owner registered constructed Linux robust-list ABI states: after
acquisition but before linking, or after linking but before clearing pending.
Proc confirmed it blocked before the parent copied the held word and moved
its shared-key waiter. Linked entries were rebound where present. Both
allocations and the head remained live, and the relative futex offset stayed
unchanged. Each case had an untouched reference in the same initial stage.

In all six unlinked/stale cases, owner exit marked the old word dead and left
the new word held by the dead owner; the moved waiter stayed asleep. Clearing
pending instead left both words held and the waiter asleep in all six cases.
Rebinding pending directed the death state and wake to the replacement.
With a linked replacement but stale pending pointer, all six exits marked both
allocations dead despite successful replacement wake delivery. Rebinding both
references left old storage unchanged. Thus checking only the linked list,
replacement bytes and successful waiter return would miss a retained old root.

The earlier failed oracle compared observations from different cleanup
phases; its correction is recorded in [the phase-state lesson](protocol-oracle-phase-state.md).

<a id="px1-robust-futex-pending-state--root-cause"></a>
## Root cause

The inspected [exit path](../../kernel/kernel/futex/core.c) reads both the
registered head's linked entries and `list_op_pending`. It skips a linked entry
equal to pending to avoid handling that node twice, then handles the pending
address separately. Changing linked nodes does not change that other pointer.
The test did not trace individual cleanup calls; the final word changes and
wake outcomes are measured, and the inspected checkout source explains them
without asserting exact source equality with every file in the existing image.

<a id="px1-robust-futex-pending-state--options-and-trade-offs"></a>
## Options and trade-offs

Retaining the original word and pending reference preserved the native
unlinked control. Rebinding the pending pointer while the owner was blocked
directed that unfinished operation to new storage. Clearing pending before
the operation had become linked removed the only cleanup root. A general
migration would need to preserve the operation's stage and all its references,
not infer completion from new fields or queue membership. Saved frame pointers
still require separate reasoning; see the
[owner-exit registration lesson](robust-futex-exit-state.md#px1-robust-futex-exit-registration).
Retaining old storage postpones reclamation. Rebinding every stage-specific
root costs coordination with the owner; clearing an unlinked pending pointer
is cheap but loses Linux's cleanup behavior. Neither choice establishes a
stock-verifier pointer contract. Measured native times do not establish
compiled replacement performance. These are the design's faithful-state
obligations, with the bounded outcomes in the [prototype](../../experiments/proto/archive/process-versions/robust-futex-pending/analysis.md).

<a id="px1-robust-futex-pending-state--decision-and-rule-location"></a>
## Decision and rule location

[Design Safety and P4/P5](../../docs/design.md) own faithful state, registrations and
retirement. This adds native evidence, not a product rule or verified migration.
No actual pthread recovery, PI mutex, zero-owner unlock window, offset change,
concurrent owner update, BTF migration, code replacement or memory reclamation
was tested. The completed run reaped 72 owners and joined 72 waiters; manual
wakes merely drained the negative controls.

Relocation setup took 2.55–473.89 us; natural candidate returns
0.044–12.947 ms. Large scheduling outliers and both remote-CPU clocksource
watchdog notices remain in raw output; timings establish no bounds. Only the
failed run needed one exact serial-notice repair in its parsing view.

<a id="px1-robust-futex-pending-state--notice-it-early"></a>
## Notice it early

Enumerate the registered head, linked nodes and pending pointer independently.
Construct both acquired-but-unlinked and linked-but-pending states; check
final old storage even when the new waiter wakes. Keep the earlier resumed
read separate from post-exit words. These checks exposed the stale root and
the oracle error in `e58da3b6`, without tracing every cleanup call.

<a id="px1-robust-futex-pending-state--related-lessons"></a>
## Related lessons

[Owner-exit registrations](robust-futex-exit-state.md#px1-robust-futex-exit-registration), [protocol
phase state](protocol-oracle-phase-state.md), [saved futex pointers](futex-address-and-wait-state.md#px1-futex-key-saved-pointer),
[effect registrations and retirement](effect-ledger-retirement.md).


<a id="px1-robust-futex-traversal-fault"></a>
<a id="px1-robust-futex-traversal-fault--a-bad-earlier-robust-node-suppressed-later-cleanup"></a>
# A bad earlier robust node suppressed later cleanup

Retaining a later held lock and its pending pointer does not ensure exit cleanup reaches it. An earlier inaccessible registration can stop the entire Linux traversal; a parent mapping does not supply access in the exiting owner's address space. Retirement must preserve the preceding cleanup path, not just the target object. [Control](../../experiments/proto/archive/process-versions/robust-futex-broken-chain/analysis.md).

<a id="px1-robust-futex-traversal-fault--what-happened"></a>
## What happened

On 2026-10-10 commit `94b18572` records the page-protection and bypass controls, compiled with GCC 13.3.0/C++17 and run with QEMU 8.2.2 in four-vCPU KVM.

The [native KVM prototype](../../experiments/proto/archive/process-versions/robust-futex-broken-chain/analysis.md)
completed 36 cases on Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63;
[compressed raw output and checked analysis](../../results/px1-robust-futex-broken-chain-20261010a/)
retain all records. A child registered an explicit two-node robust list in
three shared pages. One waiter used the later word. After confirming actual
sleep, the child acknowledged changing the first node's page protection.
Proc confirmed owner permissions, writable head/later node, unchanged writable
parent mapping, and the owner blocked again before its exit.

In six no-access/held cases, both words stayed held and the later waiter
remained asleep. Six read-only/held cases had the same outcome although the
list link was readable. Marking the accessible later node pending did not
rescue it in six further no-access cases. Every stranded waiter remained
asleep across at least 5 ms; a manual wake drained it without changing the
word. Raw futex success was not lock acquisition.

Writable controls cleaned up both words. Bypassing the inaccessible first
node restored later cleanup while leaving the first held word unchanged.
Making an initially zero-owner first word read-only also allowed later
cleanup. Every policy had a separate untouched reference in the same initial
state; all 36 references delivered later cleanup. All 72 owners were reaped
and 72 waiter threads joined.

<a id="px1-robust-futex-traversal-fault--root-cause"></a>
## Root cause

The inspected [exit traversal](../../kernel/kernel/futex/core.c) returns on
an inaccessible link or a failed `handle_futex_death`. The latter reads the
word, checks its owner and, for a held word, needs to write owner-death state.
Failure to obtain writable access ends the traversal even when the next
pointer was readable. A zero-owner linked word needs no update, so read-only
access sufficed in that control. Pending cleanup runs after the list loop;
an early return prevents reaching it. Individual cleanup calls were not
traced; source inspection explains the measured words and wakes without
claiming the existing image matches every current checkout file.

Thus an accessible later object and its valid pending pointer are insufficient
if an earlier registration becomes inaccessible. Keeping storage alive in
another address space is also insufficient. This extends the
[pending-root finding](robust-futex-exit-state.md#px1-robust-futex-pending-state): the pointer is a
separate root, but its cleanup still depends on successful preceding traversal.

<a id="px1-robust-futex-traversal-fault--options-and-trade-offs"></a>
## Options and trade-offs

Retaining owner access preserved the native controls. Bypassing the broken
node demonstrates the traversal dependency, but dropping its still-held lock
loses required cleanup. A real migration would need to preserve that lock's
ownership and cleanup obligation before removing its registration; replacing
only a head pointer does not establish that. Readability alone cannot replace
the write access that owner-death cleanup needs. These are constraints and
options, not a product implementation or a Linux defect.
Retaining writable storage defers reclamation; repairing the full registration
chain costs migration and ownership coordination. Bypassing a held lock is
cheap but loses its Linux cleanup obligation. None of these native controls
supplies a stock-verifier pointer contract or compiled retirement speed.
The design's retirement and effect rules require both accessible storage and
preserved source effects. [Design](../../docs/design.md), [prototype](../../experiments/proto/archive/process-versions/robust-futex-broken-chain/analysis.md).

<a id="px1-robust-futex-traversal-fault--decision-and-rule-location"></a>
## Decision and rule location

[Design P4/P5 and Safety](../../docs/design.md) own abstract state, effect reversal,
reachable storage and retirement. This adds evidence without changing those
rules or the LS-owned index. The prototype uses constructed native ABI states,
not pthread mutex migration. No BTF generator, PI lock, compiled component,
concurrent owner mutation or actual memory reclamation was tested.

Protection operations and clocks took 9.34–7,856.70 us; natural candidate
returns 0.047–3.448 ms. Command acknowledgement and proc inspection are outside
that operation timing. The selected `kvm-clock` and all scheduling outliers
remain in raw output; neither measurement establishes a retirement pause
bound. All records parsed without serial repair.

<a id="px1-robust-futex-traversal-fault--notice-it-early"></a>
## Notice it early

Check accessibility and required writes in the dying owner's address space
for every preceding node. Test readable-but-not-writable held words separately
from zero-owner words, and retain a later pending pointer as a negative
control. Those cases distinguish missing link access, missing update access
and unvisited pending cleanup in `94b18572`.

<a id="px1-robust-futex-traversal-fault--related-lessons"></a>
## Related lessons

[Pending robust roots](robust-futex-exit-state.md#px1-robust-futex-pending-state), [mixed offsets](robust-futex-exit-state.md#px1-robust-futex-mixed-offsets), [owner-exit registrations](robust-futex-exit-state.md#px1-robust-futex-exit-registration), [effect retirement](effect-ledger-retirement.md).


<!-- End of merged records. -->
