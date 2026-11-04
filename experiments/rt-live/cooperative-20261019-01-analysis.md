# Persistent workers switch their own verified component views

The shared named runtime can now pass selected immutable history views to a
workload with `inherit_views`. A generic client lets the **same worker PID**
select, trial and roll back those views at explicit idle batch boundaries.
The earlier in-flight case only changed the parents while children retained
birth-time views. This step switches the persistent services themselves.
It adds no ordinary component-call operation and changes no kernel code.

The final separate-native/compiled KVM pair passes **2,304 real IPC requests,
80 compatibility/client checks and two byte-exact output comparisons**. Each
of two persistent service PIDs executes both genuinely different, already
verified getgroups implementations on one observed immutable `group_info`.
Observers attribute **800 compiled calls**. Four trial rollbacks and subsequent
requests preserve the preceding worker version; both workers restore native.
All nine batches have positive measured cross-client overlap.
[Summary](../../archive/experiments/rt-live/cooperative-20261019-01-data/summary.csv),
[workers](../../archive/experiments/rt-live/cooperative-20261019-01-data/workers.csv),
[overlap](../../archive/experiments/rt-live/cooperative-20261019-01-data/overlap.csv).

**New linked names: 0**, one existing function, four resident version graphs
across the two named sessions. Per-call cost is unmeasured. The previous
getgroups usefulness case remains closed negative: uniform adaptive defeated
mixed selection. This lifecycle extension supplies no new benefit or mutable
shared-writer acceptance. Full PoCs5/6 and the requested stronger usefulness
demonstration remain open. [Headline](../../archive/experiments/rt-live/cooperative-20261019-01-data/headline.csv).

## Shared protocol and quiescence

A task-scoped `exec` or `spawn` can request `inherit_views: [1,2,0]`. Positions
refer to the service's existing rollback history followed by its current view;
in this run they are the earlier paired graph, current batch graph and native
selection. Every graph was already loaded and passed the ordinary current-image
verifier, native-entry and context checks. Invalid positions/types refuse
before fork. The reply records each exported history position and its actual
function/candidate/version bindings. Native is an empty binding set, not an
unchecked fallback for an incomplete component.

The workload owner changes CLOEXEC only in the fork child's private descriptor
table and exports `RT_WORKLOAD_VIEW_FDS`. The parent flags and selection remain
unchanged. The client restores CLOEXEC, opens a private ordinary task manager,
and uses the existing caller-owned trial journal. It consumes that fd handoff;
close releases it. Reopening requires a new handoff. A second live open refuses,
an out-of-range local choice refuses, and a fork child cannot reuse its parent's
owner record. Both versions stay pinned through trial/rollback and synchronous
calls; descendants drain before the named session returns.

The client verifies the ELF request map's actual value size before any request
update. An eight-export client against this 32-export manager would otherwise
let map_update copy beyond its request object. The default client matches the
shared builder's32-export layout; mismatches return EPROTOTYPE before dispatch.
Two actual manager-ELF controls exercise matching/default and short layouts.
This is transport bounds checking, not an identity/provenance gate.

The worker explicitly chooses an idle batch boundary. Its ordinary synchronous
syscall has returned before entering the native BPF selection boundary; the
existing L1 guard excludes nested selection beneath a selected syscall frame.
There is no remote preemption or forced switch of a blocked/running kernel
frame. Each owner/manager belongs to one worker; concurrent control writers,
signal-handler selection, cancellation and owner reuse across fork are outside
the API contract. Ordinary component calls consult no new map, counter, lock,
atomic or selector. Existing JIT/body costs remain; observers add temporary
measurement work in these execution guests.

The common receipt reader checks exported views against the exact previously
acknowledged history and candidate versions. The task collector accepts either
exported version for a cooperative worker, while ordinary workloads retain
single birth-version attribution. It does not infer an offered view was
executed: actual positive per-PID/per-version observer counts supply that claim.
Wrong candidate, version, position, missing/unsolicited receipt and boolean
position mutations all refuse. [Named receipts](../../archive/experiments/rt-live/cooperative-20261019-01-data/live/named-commands.csv),
[counts](../../archive/experiments/rt-live/cooperative-20261019-01-data/live/task-counts.csv).

## Real workload and compatibility scope

The retained paired and batched graphs are unchanged. They use different
conversion/copy algorithms at the real `__x64_sys_getgroups` entry. One launch
prefix initializes a4,097-ID native group list before both controllers fork.
The two server processes retain their own credentials but reference that same
immutable group object and namespace. Each server has a real pipe client;
requests ask for a full identity vector and an allow/deny decision. Every
request poisons its output, invokes the ordinary syscall, sends all4,097 IDs,
and validates every ID and the decision at both ends. One wire destination is
aligned and the other packed; they use the existing implementations unchanged.

Each server handles64 requests in each of nine batches. Mixed, opposite trial,
restored mixed, native, mixed trial/rollback, restored native, uniform paired,
uniform batch and final native all run in the same server PID. The immutable
shared-object address is nonzero and identical across both versions and both
servers. Their credential objects differ, as expected. The four mixed/opposite
batches overlap by1.440–5.289ms in the final compiled guest. These clock intervals
establish overlap, not per-call or causal performance attribution.
[Objects](../../archive/experiments/rt-live/cooperative-20261019-01-data/objects.csv),
[all worker rows](../../archive/experiments/rt-live/cooperative-20261019-01-data/workers.csv).

The existing compatibility obligations remain: same BTF/layout and native
entry prototypes; no good-version group-field write authority; immutable
storage retained by native credential references; original typed user-copy
contracts and ordered fault-prefix behavior; independent task ownership;
synchronous calls and code leases through rollback. The17 original count/size/
address/fault-prefix checks and three client lifecycle checks pass per worker
in both guests. Eight invalid history exports refuse before any workload PID
is created. All parent journals finish native with empty history. Completed
user copies and replies remain completed: code rollback does not undo effects.
This is not competing mutable writers, arbitrary algorithm equivalence,
layout migration, queued IRQ/worker routing or exact physical reclamation.

## Identities, controls and retained attempts

Raw: `results/rt-cooperative-20261019-01/`. The only runner is `tools/rt.py run`;
plan.py supplies data and analyze.py uses the shared task collector. There is
no private guest runner, verifier, interpreter or JIT. No compiler transformation,
new native registration, KOperation, kernel patch or verifier-budget/semantic
change is introduced. The controller/manager are rebuilt with the shared build
command and retained SDK. Candidate compilation is reused; actual graph loads
and entry/context checks run again in each compiled guest.

The execution image remains ed435a749, Linux7.1.8 #6 SMP PREEMPT Oct12,
Clang/LLVM18.1.3, bzImage SHA256
`fdc2a01f8a48d25aff4810d8987e2003edc977f1e6e41d0d5388905f6a269e13`.
It differs from the current kernel gitlink. Native boots load no target graph.
Both final clock readbacks are tsc. Actual application/controller/managers,
source, observer, prepared-object and field hashes are extracted.
[Identities](../../archive/experiments/rt-live/cooperative-20261019-01-data/identities.csv).

Forty-seven host tests pass: real process fd transfer and parent flag isolation,
stale environment removal, forbidden non-task export, actual KVM receipt
counterfactuals, ordinary birth-version preservation, failure rollback, native
oracle, process drain and the two manager-layout configurations. They are
host controls, separate from execution evidence.
[Controls](../../archive/experiments/rt-live/cooperative-20261019-01-data/controls.csv).

Four scoped native/compiled pairs (eight KVM boots) are retained. The first
three are protocol/application diagnostics; only settled/ supplies the final
counts above. The first aggregate used XOR over an even request count and
cancelled to zero despite complete per-ID checks; final aggregation is nonzero.
The third adds absolute batch clocks; the fourth validates the final manager
layout check. No timing result is pooled or selected as a policy win. All
pairs pass their outputs. A duplicate fixture request-struct definition fails
host compilation before the first guest; its failure log remains. A stale
frozen-framework path and an initial edit assertion stop setup before build;
the archived runtime snapshot supplies the corrected build.
[All boots](../../archive/experiments/rt-live/cooperative-20261019-01-data/arms.csv).

After analysis/CSV commit `1e23c4ccb` was pushed, exact archive-to-file
readback preceded retirement of2,354 own files/26,148,484 logical bytes from
the cooperative build subtree and five expanded output directories. Checked
ZIPs and top-level source,build/run logs and publication records remain;two
RT SDK roots and borrowed active inputs remain. Restore outputs.zip from the
repository root to re-extract. inputs.zip retains controller/application/manager
products and exact candidate objects. [Archives](../../archive/experiments/rt-live/cooperative-20261019-01-data/archives.csv),
[retirement](../../archive/experiments/rt-live/cooperative-20261019-01-data/retirement.csv).
