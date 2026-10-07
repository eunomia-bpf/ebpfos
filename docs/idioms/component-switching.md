# Switching compiled components

Design status: **protocol and proof obligations; no admitted switching closure
or KVM switching proof yet**. Applies to the end state in
[design.md](../design.md): all runtime dependencies are compiled components;
KOperations are the only machine-code exception. Native Linux runs separately
as the differential oracle. [Milestone measurements](../../experiments/m2-busybox-set/MILESTONE.md)
recommend resolving pipes first; none of those subsystem closures is admitted.

The milestone frontier now attributes blockers to each selected entry and
records shortest paths with direct-call versus possible callback-table edges.
For pipes, the capability tracepoint hub appears in 27 of 33 entry envelopes;
two individual one-body limit graphs now have scoped stock admissions with
private linked source globals. Their actual subsystem caller contexts remain
unmeasured. These are static attribution facts, not exercised-call counts or
proof that fixing one hub completes a subsystem. Conservative table expansion
also reaches error/boot paths; choosing a smaller update group cannot justify
omitting a possible dependency or an unresolved target.

The read-only [target-set census](../../experiments/m2-busybox-set/CALL-TARGETS.md)
adds complete acyclic PHI/select alternatives and immutable initializer loads
to a supplementary dependency graph. Four sites resolve in the pinned image;
none is in a candidate subsystem envelope, and no configured root gains a
closed graph. Mutable registrations, partially known merges and cyclic flows
remain open. Knowing a symbol does not establish a compiled typed link, a
quiescent rebind or the absence of an escaped code address.

The read-only [MC assembly inventory](../../experiments/m2-busybox-set/ASSEMBLY-CALLS.md)
now retains named call/branch targets absent from the IR graph. It adds six
possible dependencies to the pipe envelope (3,060→3,066 names), including
`preempt_schedule_thunk`, `preempt_schedule_notrace_thunk` and
`rep_movs_alternative`. Original IR bodies are absent for those literal names;
`write_ibpb` is declaration-only. Parser failures, unexpanded operand templates
and encoded data remain open. The scheduler/thunk path cannot be excluded from
a compiled drain/runtime closure merely because its call is hidden in assembly.
No admitted pilot body contains an observed named transfer, but partial decoding
cannot establish an exhaustive closure or a switching proof. The full subsystem
experiment still requires the compiled scheduler, wait/restart and publication
dependencies.

The [file-assembly frontier](../../experiments/m2-busybox-set/FILE-ASSEMBLY.md)
joins all 497 original-image missing-IR names with P-ASM's pinned-image
decoding and assembled-source attribution. Of the pipe envelope's 145
unavailable names, 134 are Linux mutable static-call entries and eleven have
matching assembled object sources. The original image-wide split is 374
static-call entries, 66 assembled-source matches, two IR aliases with bodies,
54 decoded but unattributed extents and one missing sized extent. These are
source/byte observations, not compiled bodies, exhaustive targets or admissions;
the missing-body barriers and the exact-closure uncertainty remain.

A source static-call binding is a code reference even when ordinary calls
compile to directly patched instructions. Discovery must include its source
key/target state, every permitted compiled target, caller site and source
updater. Register/unregister pairs alone cannot enumerate mutable bindings.
An updater outside the closed/drained update set could republish an old
target after the switch; an old frame could also call a newly patched target
and tear its whole-call epoch. The affected updaters and callers therefore
belong to the publication/drain obligations, or their outstanding source
updates must be parked with their source ordering and progress preserved.
Patching follows drain; rollback restores bindings from the post-drain
checkpoint, retaining source progress and notifications. Boot-time jump bytes
and an expected private counter cannot exclude scheduler, user-copy fault or
runtime-selected targets. This requires compiled discovery/publication and
independent handover, with no per-call lookup or switch counter. It is not an
implemented static-call lowering or a KVM switching result.

### Function-pointer dispatch is part of publication

The verified dispatch required by `design.md` is part of the dependency graph
being replaced. For each BTF field `T.f`, discovery includes its initializers,
every IR store, registrations and copied pointer payloads, plus the SSA value
flow of pointers with no known field. Every possible non-null callable target
must have an admitted compiled closure with the field's BTF prototype and
actual entry context. A missing body or open target set leaves the entry unadmitted;
a list of symbol names or a private fixture admission cannot close it. Source
null tests and source invalid-state behavior must be preserved. No native
function pointer supplies a target.

Publishing code which can store a new target publishes the corresponding
dispatch and its dependencies in the same closed, drained transaction. Before
release, no reader can see a newly stored target with the old dispatch or a
new dispatch with an incompatible layout. Ordinary source stores selecting
existing admitted targets retain their source synchronization; they do not
require a component switch for each store. A singleton set binds directly;
a larger set uses compiled verified dispatch, without introducing per-call
switch accounting. Code, store sites and dispatch readers belong to the
whole-call/layout drain set when their publication assumptions change.

Target sets are scoped to the selected implementation and ownership domain.
Receiving a passed object uses its operations' dispatch; a callback uses the
registering frame's published version, not the receiving task's view. A shared
field cannot be narrowed independently by one view without a reachability
proof. Differing direct bindings or dispatch assumptions require separate
code instances. Different shared-state implementations still require the
level-3 interleaving proof; typed target admission does not establish it.

Removing a target requires accounting for live object slots, deferred callbacks,
copied pointers, saved continuations and active frames, then rebinding or
draining all affected holders. Unregistering one initializer is insufficient.
Rollback restores the dispatch, publication-owned pointer changes and code
bindings together from the post-drain checkpoint, preserving completed source
updates and accepted arrivals. Switching the dispatch publisher itself requires
the same independent compiled handover as the runtime/verifier/JIT. The
[formal argument](switching-preservation.md#field-dispatch-publication)
adds conditional preservation checks; no compiled dispatcher, target-completeness
proof or KVM switching execution is established by those host checks.

## Measured source operations for runtime duties (2026-10-07)

### An inverse name does not establish callback retirement

The [effect catalog](effect-ledger-catalog.md) identifies source registration
and removal families, including timer/work/wait callback stores that were
inlined into their callers. Those observations supply candidates for discovery;
same-caller names do not establish runtime object identity, synchronization,
postdominance, cancellation semantics or complete producer/holder sets.

The pinned timer implementation exposes two distinct hazards. In
`kernel/time/timer.c`, `expire_timers` detaches a queued timer, saves its
function in a local `fn`, then invokes that saved function through
`call_timer_fn`. An empty queue or overwritten `timer->function` cannot
exclude that executing/suspended code holder. Also, the documented
`timer_delete_sync` contract requires callers to prevent restarting:
another producer can rearm after the synchronized deletion returns.
Work which rearms a timer and a timer which queues work form a producer
cycle. Removing one ledger entry cannot break this cycle safely.

Discovery and drain must therefore include, separately:

- queued registration occurrences and their owning object/domain;
- saved callable values, executing callback frames and restart continuations;
- every producer able to register, rearm, copy or restore the old target,
  including producers reached from another view or from taskless contexts.

Close or park new affected producer operations at the existing entry/step
boundaries; preserve their inputs and source ordering. Old producer segments
may finish while draining, so their new pending effects also enter discovery
and the post-drain checkpoint. Drain saved callback frames before changing
their call/layout graph. Rebind surviving pending registrations with their
original object identity, progress, deadline and source multiplicity; the
registration's selected version follows its owning object/frame, not the
task which later happens to trigger it. A task-view change alone retires none
of these holders. Type/layout changes still drain every actual user across
all views, with the level-3 interleaving obligation for shared-state variants.

Do not replace temporary switch parking with `timer_shutdown_sync` semantics:
the source permanently ignores rearm attempts until reinitialization. Dropping
such an operation would change behavior. Source cancellation may itself
change pending state; the switch must justify that effect and its inverse
against the current abstract state. Undo preserves already completed callback
effects and accepted arrivals, rather than replaying callbacks or restoring a
pre-drain queue snapshot. Removal of a registration is not an inverse of
every observable action its callback previously performed.

These source routines are measurement examples; any runtime use requires
their complete compiled/admitted closures and source context/lock contracts.
No native timer/work helper is a publication or drain implementation. The
[formal model](switching-preservation.md#queued-effects-saved-callbacks-and-rearm)
now separates queued and executing holders and retains two concrete
missing-premise controls. Its conditional assignments do not prove actual
producer discovery, concurrent source synchronization or eventual drain.
Raw: `results/m2-effect-lifecycle-switching-20261007.tar.gz`; KVM switching
runs and admission gain from this model remain zero.

[SWITCHING-CLOSURES.md](../../experiments/m2-busybox-set/SWITCHING-CLOSURES.md)
measures twenty original Linux operations relevant to scheduling, RCU, timers,
work, instruction publication, allocation, verification and JIT compilation.
Every direct envelope is open: `timer_delete_sync` reaches thirteen known
names; `schedule` reaches 1,183; `bpf_arch_text_poke` reaches 1,210;
`bpf_check` reaches 1,800 and `bpf_int_jit_compile` reaches 1,313.
Their scoped admitted member counts are respectively zero, ten, ten, thirteen
and thirteen. Independent private leaf admissions provide no caller-context
admission, and unresolved indirect/assembly targets can enlarge these sets.
The report retains concrete direct paths to missing bodies and unknown calls.

These source operations are measurement examples, not a selected runtime API
or complete prerequisite set. A timer cancellation pair alone proves neither
inverse effects nor callback/reference drain. RCU alone cannot retire suspended
frames or old layout users. Existing text routines do not supply a native
publication path. The runtime's new discovery, migration, input parking,
effect accounting and independent handover functions still need compiled
closures; this report does not generate them. No new KVM execution or switching
proof follows. Complete subsystem admissions and concurrent switches remain
zero. Raw: `results/m2-switching-operation-closures-20261007.tar.gz`.

## Units, authority and dependency set

A component names a functional group: configured build objects, exported
functions, syscall entries and implemented interfaces, refined by measured
calls and co-writes. It does not enlarge write authority. The function and
its inlined source bodies own their source-written field set; the type is
the layout-version unit. Partitioning affects locality and update size.
[PARTITION.md](../../experiments/m2-busybox-set/PARTITION.md) gives a source-object
baseline, its call rate, sizes and access-sharing limits. Source-BTF access
identity is now measured for a partial subset; Kconfig attribution and the
complete layout-user inventory remain open.

Let `G` be the update set. Start with the replaced functions, then include:

- every reader, writer, embedded-layout user and suspended continuation that
  touches a changed type, including per-CPU instances;
- all compiled caller/callee links and registered entries that must rebind;
- dependency cycles that require publication together.

An inlined source function has no independent patchable entry or stack frame.
Replacing its implementation also replaces every compiled owner containing
that code, together with the affected owners' links and continuations. A task
with no frame named after the source root may still run or resume its old
implementation. Whole-call drain must therefore cover the owners, not only
named root frames. The [inlined tree audit](../../experiments/m2-busybox-set/INLINE-ROOTS.md)
observes this case in actual admitted fixture programs. Debug scopes are a
partial attribution aid; absence of a scope cannot exclude an owner or layout
user. The [canonical inline-owner census](../../experiments/m2-busybox-set/INLINE-OWNERS.md)
now records 122,538 observed source/owner pairs across 14,318 containing LLVM
functions and 934 source groups. Of 38,749 distinct debug source records,
2,567 occur in multiple groups; 57,392 non-debug instructions have no debug
location. Records with the same display name remain distinct, and standalone
definitions are associated only through the same DISubprogram metadata.
These are positive original-IR obligations, not a complete owner inventory.
Later component-local BPF inlining must retain its own compiler lineage;
this original census cannot exclude owners introduced there. None of these
static instruction counts supplies the missing compiled quiescence runtime
or a correction to measured cross-group call frequency.

U's private wait/swait construction pilot (`88f96ba6`) illustrates the later
placement obligation. Both original constructors are inlined into the
allocation-owning driver: one stock-admitted BTF/JIT function, rather than
two independently patchable entries. The producer's four-vCPU canonical
load admits 6,430 analyzed instructions at the unchanged 1,000,000 limit;
its separate native-source/BPF guests match 1,024 shared cases across both
call orders. M2 independently checks all six reported fixture words and
retains the current join's inlined-root exclusion. This provides no shared
queue publication, wait protocol, concurrent drain or switching proof.
Replacing these source constructors would also require replacing and
draining the containing driver. Raw census/review:
`results/m2-inline-owners-20261007.tar.gz`; producer execution:
`results/u-queue-init-closures-20261007.tar.gz`.

A caller outside `G` may remain unchanged only if its ABI/layout assumptions
are unchanged and its calls into `G` can be patched at a quiescent point.
Indirect targets must be exhaustive. Address comparisons, code pointers
stored in objects, work queues and callbacks cannot be silently omitted.
Unknown targets or untracked state block this update, not the source program's
ordinary execution. A component grouping never proves these obligations.

The current census exposes why writer ownership alone cannot choose `G`:
1,206 written member declarations have known readers in a source group with no
known writer of that member. For `pipe_inode_info`, the resolved subset has
25 reader functions in four groups and five writer functions in two groups.
The nominal address-reference inventory adds ten functions absent from those
read/write lists: 38 address users in six groups. Those potential update
obligations must also be resolved before selecting the drain set.
Exact pointer-field loads and direct pointer-returning callees with unique,
matching source declarations retain their nominal BTF target layouts without
granting bounds, lifetime or verifier trust. Nested accesses record the
enclosing layouts on the observed access path. A separate by-value BTF graph
must then expand a changed declaration to **every** transitive containing
struct/union, including those whose known functions access only unrelated
sibling fields. The read-only census follows typedefs and arrays (including
flexible-array element layouts); pointer members are not embedding edges.
Union containment is a dependency, not support for choosing or migrating an
active arm. BTF IDs keep unrelated same-named declarations separate.

The current graph has 4,709 records and 5,566 embedding member edges. It adds
260,157 potential function/layout obligations across 12,860 functions beyond
the direct nominal user sets. For example, changing `list_head` reaches 653
containing records: its known users expand from 1,716 to 8,776. Changing
`wait_queue_head` reaches 64 containing records and expands known users from
169 to 2,333. The particular `pipe_inode_info` declaration has no by-value
container in this BTF and retains 38 known users; that does not establish all
its users or live objects. A complete update must resolve these potential
obligations against the actual layout edit. The graph does not assert that
every concrete edit changes every container, and it supplies no write
authority or migration proof. Raw:
`results/m2-embedding-layout-census-20261007.tar.gz`.

These counts are partial access users, not a certified update set: 76,577 recognized read
sites remain unresolved; the address inventory leaves 138,659 sites unknown
and 16,299 with alloca bases. Escaped-reference residence, sizeof-only layout
constants, assembly,
integer/conflicting-or-cyclic-merge/indirect or ABI-erased call-result pointer flow,
actual stack storage/liveness and escaped references are outside the resolved
subset. The local debug-aggregate supplement below adds nominal layout users,
not a stack-object or escape proof. No function may be excluded
on the basis of those omissions.

## Kernel views and object-owned implementations

P10 in [design.md](../design.md#per-process-kernels) adds concurrent kernel
views. A task's entry table selects its view at syscall, fault and other
user-mode entries; an object's existing operations select its creating
implementation when another task reaches that object. These two bindings
have different lifetimes. Changing a task's view at a task quiescent point
does not retag its existing objects, replace their operations, or establish
that their old frames, callbacks and references have drained. Fork inherits
the view; exec selection and task-view removal need the same explicit entry
and lifetime contracts. No compiled implementation of these contracts is
admitted yet.

Write authority remains the original function's source-written fields,
including its inlined bodies, for every compiled instance. Layout identity
also includes the ownership domain: shared types have one live version
system-wide per epoch; a view-private type has one live version in its
view/ownership domain. A matching type name or BTF layout alone proves
neither private reachability nor permission to mix layouts on a shared
object. A passed descriptor remains behind its object's operations and
opaque layout; the receiving task cannot use its own view's field offsets
to access that object. An exported or passed object therefore adds users
from other task views to discovery, even when its layout stays private to
the object implementation.

For a private layout update, `G` includes every actual layout user and
compiled code instance that can reach the affected object domain, including
other-view callers through object operations and registered waits, timers
and work. The update must close those entries, preserve incoming operations,
drain those users and migrate every affected live object before rebinding.
Task-only quiescence cannot substitute for object-domain drain. For shared
types or shared global implementation changes, the same obligations span
all views and the default interrupt/kernel-thread view. Taskless registered
callbacks retain the registering frame's implementation through the effect ledger;
unregistered taskless entries use the default view. Both must be included
when their dependencies change. A registering frame may be operating on a
passed object from another view: its version need not be the registering
task's current entry view.

Direct calls inside a view remain bound at publication. A compiled code
instance may be shared by views only while its direct-call targets and layout
assumptions agree. If targets differ, separately linked instances are needed:
one shared executable call site cannot concurrently point to two targets.
Patching that shared site for one view would change the other view's calls
and can tear an old frame's epoch. This requirement adds no per-call version
lookup or counter. Code retirement waits for every view, object operation,
continuation and effect that can still reach that instance.

The three permitted kinds of difference have distinct obligations:

| Difference | Required evidence before concurrent publication |
| --- | --- |
| Same-source specialization | Preserve source behavior under recorded assumptions; an assumption change retires or recompiles every affected instance through the switch protocol |
| Different private algorithm or layout | Complete ownership/reachability and object-operation interface proof, abstract-state-preserving migration and domain-wide drain |
| Different implementations over shared global state | Same layout and lock protocol plus an interleaving proof preserving shared invariants; otherwise retain one implementation for all views |

The level-3 obligation is additional to the whole-call switching obligation:
every permitted mixed instruction/effect trace of both variants must preserve
the common invariant and source observable behavior, including completed
operation multiplicity. Correct separate runs and individual verifier
admission cannot discharge it. The [formal model](switching-preservation.md#concurrent-views-and-the-level-3-obligation)
states the joint-step premise beside the domain drain and publication premises;
its composition lemma assumes that premise rather than proving it for Linux.

The read-only [pipe view census](../../experiments/m2-busybox-set/VIEWS.md)
finds allocation/holder candidates for `pipe_inode_info` and `pipe_buffer`,
actual syscall/file-operation/buffer-operation bindings and shared global
roots. Their nominal/GEP users number 30/13 inside the selected pipe envelope
and 34/20 outside it. Splice/tee/vmsplice users outside the envelope,
erased file payloads, inode unions, user accounting and page referents are
positive ownership/update obligations. None of these BTF types is certified
private; task-only discovery or a task-entry view change cannot establish
complete object-domain drain. Raw:
`results/m2-pipe-views-20261007.tar.gz`.

Linux's mutable static-call keys are shared source state unless their private
ownership domain is established. Per-task entry selection does not privatize
such a key or permit ignoring updates made by another view. Same-source
specializations must preserve its update semantics and invalidate dependent
assumptions across every affected instance. A different implementation of a
shared binding/update protocol additionally needs the level-3 interleaving
proof. The static-call fixture proves separately selected compiled targets,
not live publication, domain ownership or concurrent view-specific rebinding.

Rollback restores task entries, object bindings, direct links and effects
from the post-drain checkpoint, preserving already completed operations,
arrivals and notifications. It does not undo unrelated progress by other
views or change existing objects merely because their creating task changed
view. A successful task-view change and an object-layout migration are
separate transitions unless the publication plan explicitly proves them
together. Switching shared scheduler/runtime dependencies still requires
the independent compiled handover described below.

The existing single-epoch trace lemmas and private scalar migration pilots
do not prove concurrent shared-state interleaving. The current partial
field/address/reference inventories do not establish a private ownership
domain. There are zero compiled view-switch tests. The function denominator
continues to count original configured-image functions once, rather than
counting view-specific clones; admission records must identify their tested
entry and object domain before supporting a view-specific execution claim.

## Verify before making the update visible

Compile the replacement, its full dependencies, migrations, undo routines,
restart continuations and handover code. Admit them in their actual entry
contexts with the unchanged stock verifier. Compiled exports link by BTF
signature, context and layout version; an external native implementation is
not a completed dependency. No permission kfunc registers a Linux callee.

Construct a publication plan containing the direct call relocations, changed
types, live-object roots, registration effects and migration defaults. It must
establish, statically, that every visible call target is admitted and typed,
that all layout users move together, and that the handover has the authority
it needs. Stock verification of individual programs alone does not establish
these global composition facts; the compiler/linker proof and protocol proof
are separate obligations. Prepare memory and code before quiescing; failure
here leaves the active epoch unchanged.

## Quiescence, direct calls and whole-call epochs

Steady-state calls are direct: no lookup, wrapper, per-call counter or epoch
check. Within a component they are BPF calls; across components their compiled
call sites bind directly to compiled exports at publication. Text patching
is publication of verifier-approved relocations, not post-codegen rewriting
to evade admission. Executable text changes require an instruction-publication
KOperation protocol valid for every CPU and execution context.

There is a crucial ordering constraint. **Rebinding a shared callee and then
waiting is insufficient**: an old caller may call that new callee after the
rebind. An atomic entry store also does not atomically change all call sites,
callbacks and layouts. The design's "rebind entries, then wait" wording needs
this distinction: closing admission to affected entries may precede drain;
exposing the new binding graph may not precede drain of calls using the old
shared graph. With a layout change, no old layout user may coexist with a new
layout user. Keeping two runnable layouts is not the protocol here.

The general update sequence is:

1. At existing hardware-entry/scheduling/step boundaries, park new work that
   could enter `G`. This is a temporary update rendezvous, not an ordinary-call
   trampoline. Unaffected work continues. Queue arriving input in order.
2. Drain active calls through `G`. Every task/CPU reaches a certified boundary
   outside `G`; task stacks, saved registers, interrupt/softirq/NMI frames and
   suspended continuations carry no executable return into retired code.
   Stack/continuation metadata comes from the compiler. An empty CPU sample
   alone is insufficient: a preempted task may still hold an old frame.
3. While admission is closed, migrate state and prepare all direct call-site,
   ops/callback/timer and layout bindings. No running reader observes this
   partially prepared graph.
4. Publish the consistent graph and one type-version set; perform the required
   instruction/data visibility synchronization on every CPU. Commit, then
   release parked work into the new epoch.
5. Retire old executable code, state storage and ledger records only after all
   old execution/address references are proven absent. A final grace period
   may protect publication metadata; it does not substitute for step 2.

A whole call is an entry-to-return execution segment, including nested calls,
preemption and interrupts within that segment. No segment crosses step 4.
An interrupt/NMI cannot be assumed parked by a task scheduling boundary: its
entry and outstanding frames need their own compiled rendezvous/KOperation
argument. Updates involving an unquiesceable context are unsupported until
that argument exists. The update cannot wait for a CPU while disabling the
very progress it needs to reach the boundary.

The [conditional transition argument](switching-preservation.md) states the
complete-discovery, drain, migration, publication, arrival-serialization and
handover premises, then proves preservation by induction over arbitrary
finite traces. The view and field-dispatch extensions give 32 conditional
symbolic lemma negations UNSAT and 21 omitted-premise controls with
counterexamples, including the original 16/10 queries. Task/object/callback selections have
separate lifetimes; task-only drain or retirement can miss other-view frames,
live object bindings and callbacks. A shared executable call-site patch can
change the other view's target, and two serially correct increments can lose
an operation without joint synchronization. Dispatch controls expose new
values published before their target set, unverified targets and removal of
still-live targets. Current raw:
`results/m2-dispatch-switching-20261007.tar.gz`; prior view-only checks:
`results/m2-switching-views-20261007.tar.gz`. A current-CPU sample cannot
exclude a suspended old task, and two arrivals appending from one shared
snapshot lose an event unless acceptance is serialized. These are abstract
preservation results, not a proof of frame discovery, hardware visibility,
liveness, the compiled runtime or the intended Cordis extension. No KVM
switch or source admission is added.

U `528a3cb1` also removes a misleading source-context diagnostic: extracted
`_raw_spin_lock` and `_raw_spin_unlock` bodies no longer appear balanced when
callee/machine effects are unresolved. The read-only declared-preemption
summary is not a complete lock, IRQ or source-counter proof, and even a
balanced declared-call result cannot certify a quiescent boundary or sleeping
permission. Unknown assembly/callees remain obligations. The producer's
eighteen host controls and byte-identical IR comparisons add no execution or
admission credit. [Recorded scope](../../experiments/u-imports/CONTEXT-DIAGNOSTIC.md);
raw: `results/u-context-diagnostic-20261007.tar.gz`.

## Waits as restart points

A blocking call is split only at a source-defined wait boundary, where it
holds no nontransferable lock and its live continuation can be represented as
typed state. Before parking it, preserve pending input, completed output,
consumed bytes, return value/error progress and the wait-queue registration.
A pipe write that already published bytes resumes after those bytes; rerunning
the entry from byte zero would duplicate them. Restart is a continuation,
not permission to replay earlier observable effects.

The old code frame drains at that boundary. Its wait registration points at
a published restart entry, which is rebound/migrated with the same epoch.
Wakeups racing the switch remain recorded events; they are neither lost nor
consumed twice. Recheck the source wait predicate after restoration. Every
operation identifier is assigned once by the test/input source, not by a
per-call switchability counter. An operation with an unrepresentable stack,
lock state or irreversible partial effect must finish before switching.

The [canonical scheduling-call census](../../experiments/m2-busybox-set/WAIT-CONTINUATIONS.md)
records 200 selected direct-call sites in 183 original IR functions, with
1,423 syntactically live-across SSA occurrences (1,128 pointers). The pipe
envelope contains 54 sites; `anon_pipe_read`/`anon_pipe_write` retain 20/26
local SSA values, including 17/23 pointers, at their scheduling calls.
Partial labels include iterator, wait-registration and already-completed
progress state. The read-only LLVM pass handles PHI predecessor edges and
loop definitions, excludes future call results and records dominating
allocas separately. It does not establish memory liveness, stack escape,
sleep permission, a continuation ABI, a supported restart boundary or a
complete drain set. Unknown indirect/transitive suspension and callers parked
above the observed frames remain obligations. No restart lowering, admission
or concurrent switching execution is inferred from this inventory.

The follow-up [caller census](../../experiments/m2-busybox-set/WAIT-CALLERS.md)
records 275 call boundaries in 66 of 95 selected pipe/file-operation and
switching-related source callers. Of these, 265 call helpers with a known
direct path to a scheduling API, retaining 2,228 caller-local SSA occurrences
and 1,683 pointers. `anon_pipe_write` retains 29 values/23 pointers across
its page-allocation call; `anon_pipe_read` retains 20/17 at one mutex helper
boundary. The future helper result is separate state. These caller frames
cannot be excluded from drain merely because they do not name a scheduling
API at that call site. Recorded paths include allocation/error/panic paths
without feasibility or context analysis; none certifies actual suspension.
Indirect/callback/assembly targets, live memory and source progress/effect
semantics still require analysis. No generated continuation, admitted runtime
or switching execution follows. The direct-only canonical JSON remains exactly
identical to its prior 200-site inventory; nineteen host controls pass.
Raw: `results/m2-wait-callers-20261007.tar.gz`.

The [wait-operand census](../../experiments/m2-busybox-set/WAIT-EFFECTS.md)
adds 86 registration-candidate calls and 85 cleanup calls in 84 source
functions. Seventy-six candidates share exact cast-stripped head/entry
operands with a same-function cleanup; 51 have an individual matching
CFG-postdominant cleanup. The pipe dependency envelope contains 24 candidates,
22 with nominal pairs and sixteen with individual postdominant pairs; all
24 have alloca entry-base hints. In particular, the four pipe wait examples
have nominal pairs without one postdominant cleanup. `prepare_to_wait_event`
can itself remove an interrupted entry, so this absence is not a leak finding.
It prevents treating register/unregister names alone as unconditional inverse
semantics. Source predicates, partial progress, wake races and waiter-owned
stack lifetimes still need proofs in the compiled restart/drain closure.
Loop iterations may reuse the same SSA operands for distinct runtime effects.
Eight host controls pass and fixture bitcode is unchanged. No ledger,
continuation, admission or KVM execution follows. Raw:
`results/m2-wait-effects-20261007.tar.gz`.

The [wait-handover argument](wait-handover.md) distinguishes task-readiness
notifications, which can coalesce, from preserved source inputs and completed
operation progress. Its scoped non-exclusive predicate/registration ordering
argument and ten symbolic formulas assume the source synchronization; four
omitted-premise controls expose lost notifications and duplicate resume owners.
It does not simplify exclusive wake quotas, callback keys, signals or timeouts.
All ten reviewed wait/wakeup source-operation closures remain open: the
`try_to_wake_up` direct envelope has 203 names and `wait_woken` has 1,184.
No compiled restart/handover, memory-ordering proof, admission or KVM switch
follows. [Source counts and witnesses](../../experiments/m2-busybox-set/WAIT-HANDOVER.md);
raw: `results/m2-wait-handover-20261007.tar.gz`.

## Abstract-state-preserving migration and one layout version

For an admitted migration `mu`, establish
`alpha_old(x) = alpha_new(mu(x))` for the supported source state. For pipes,
the abstraction includes ordered unread bytes, endpoint/lifetime state,
completed partial operations, waiting continuations and wakeup/registration
obligations. Copying all scalar fields is not by itself this theorem.

BTF describes offsets and widths, not semantic field identity or defaults.
Supported migration changes require retained-field identity, declared defaults,
valid widening rules and ownership/lifetime facts. Reorder/add/remove/rename
cannot erase externally meaningful state. Removing meaningful state requires
an abstraction/refinement argument, not just a generator flag. The current
[BTF migration compiler](../../tools/componentizer/migrate/README.md) supports
unchanged byte-aligned fields at moved offsets plus zeroed additions or declared
constant integer defaults, with explicit equal-type retained-field renames; it does not yet prove
this protocol or all of the design's supported changes.

The [retained-value argument](migration-values.md) now gives the conditional
byte/frame induction and integer conversion domain for the current emitter.
Thirty-nine symbolic lemma negations are UNSAT; five omitted-premise controls
have counterexamples. They rely on valid disjoint extents, complete member
mapping, stable source and specified memory operations. Correspondence to the
emitter is manual; this does not verify the C++ generator, emitted LLVM,
reference rebasing or `alpha_old = alpha_new`. No new KVM execution or admission
is credited by those checks.

Enumerate every live object, including per-CPU globals and objects reachable
only through waits/registration effects. Growing or relocating an object must
preserve identity and rewrite every typed reference/root before release;
unknown interior pointers or escaped addresses prevent that migration.
The [reference-graph argument](#reference-graph-preservation-and-relocated-objects)
below distinguishes named subobjects from raw offsets and separates graph
preservation from observable pointer comparisons.
Inactive old storage may be retained for abort, but it is not a second live
layout in the same ownership domain. Every released function/continuation
sees exactly one layout version for each domain it accesses. Concurrent
view-private layouts require the ownership and opaque-operation conditions
above; shared types still have one live version system-wide per epoch.
Lazy migration requires a separate verified typed access mechanism and its
cost/proof; this first protocol uses eager migration during drain.

## Registered entries and effect ledger

Compile paired registration/unregistration idioms into version-owned ledger
records. Each record names its typed published entry, its context, the concrete
registration and its inverse. Include ops-table methods, callbacks, timers,
work items, notifiers, IRQ handlers and sysfs entries. A raw code address
without a rebinding/retirement path blocks replacement.

Rebind existing registrations to the new compiled entries under the same
closed epoch as direct calls. Preserve pending timers/work, deadlines, ordering
and exactly-once execution; cancel/requeue cannot discard a firing already in
flight. Inverses undo registrations made by a failed version. They do **not**
undo bytes already sent to a device or returned to a user. External events
arriving during drain must remain represented before reopening entries.

## Commit, abort and switching back

Until publication commits, affected input is parked and no replacement
operation has become externally visible. Any failure restores the old graph,
old layout/state, parked continuations and old ledger bindings, then resumes
old work. Prepare or journal migration changes so partially migrated state is
recoverable. Failure of instruction publication must leave a runnable old
graph on every CPU; an assumed infallible multi-site patch is not a proof.

After commit, going back is a **new update**, with a new drain and reverse
migration of the current state. Restoring a pre-commit snapshot after new
operations ran would lose those operations. Reverse migration must preserve
new committed progress and reject any information-losing layout change it
cannot translate. If an inverse effect cannot be made total, the unsupported
update must be refused before publication. Safety does not assume reversing
irreversible I/O.

## Switching the switch's dependencies

The runtime, scheduler, allocator, verifier and JIT follow the same rules.
Before drain, admit a small handover closure with all its dependencies and
reserve its memory, code and journal. It executes outside the affected code
and layouts, uses only already admitted stable exports/KOperations, and
performs no allocation or admission through the component being replaced.
Any dependency cycle joins `G` or needs a separately admitted independent
handover closure. If no such closure exists, self-replacement remains blocked;
there is no permanent native island to break the cycle.

The handover continuation must itself return/restart into the new admitted
runtime after commit, or into the unchanged old runtime after abort. Updating
the scheduler also transfers suspended tasks and prevents deadlock in drain;
updating the allocator transfers all object/lifetime metadata; updating the
verifier/JIT preserves the validity of the already admitted handover code.
Verifying a replacement using the old compiled verifier is preparation, not
concurrent use of retired verification code after publication.

## Proof and differential experiment

### Admitted migration prerequisite (2026-10-07)

The existing C++ BTF migration compiler now has a bounded eBPF execution
pilot. It reads the canonical `chacha_state` declaration (`x[16]`, 64 bytes)
and a BTF-generated successor retaining that field and adding an unused
zero-default 64-bit `migration_epoch` at offset 64 (72 bytes total).
The generated migration copies the retained field and defaults the addition;
no migration-generator, kernel or verifier rule was changed for this pilot.

The [test caller](../../experiments/m2-busybox-set/migration_closure_driver.c)
establishes source/target extents inside one private 192-byte allocation.
Ordinary LLVM O2 inlines the generated migration into this caller, retaining
its observable copies/defaults; the final graph has one entry and no external
callee. The allocation spans are statically known. This does not turn its
null/size/overlap checks into authority for an unknown pointer, and does not
establish a separately callable migration over arbitrary kernel objects.

The exact object is admitted by the canonical stock verifier in four-vCPU
KVM. A separate native guest executes the x86 compilation of the same
generated algorithm; the eBPF execution uses the retained stock test kernel
whose syscall test-run supports execution (the canonical configuration does
not). Both guests report four CPUs. Native and eBPF return values and forty
full-width post-state words match in **768 paired cases, zero differences**.
The post-state contains every byte of the source/target allocation and its
guards, plus the result of an independent fixture specification: preserve the
64 retained bytes, zero the addition, and leave all other bytes unchanged.
Both guests satisfy that specification in every case. The 12 interval forms
cover 320 valid migrations (disjoint, exact adjacency in both directions,
one-byte gaps) and 448 invalid cases (short sizes, null, alias, overlap), with
invalid requests returning `-22` without modifying storage.

Raw records and reproduction commands are in
`results/m2-migration-closure-20261007.tar.gz`;
[orchestration](../../experiments/m2-busybox-set/run-migration-closure.py)
produces no source/IR/ELF and records the generator output, final call graph,
exact object, guest releases, image/config/compiler identities and stock logs.
The canonical image is `20261006-2d3e88d9f`; execution uses the separately
identified `7.1.8-00303-g48cdc9785170` test image. Both stock logs report
101,504 analyzed instructions under the unchanged 1,000,000 limit.

For this schema, the fixture abstraction is precisely the retained 16-word
state, and the added field is not observed by a source operation. The result
supports this generated copy/default body in this caller context. It is not
a theorem over all migrations, a native Linux subsystem comparison, live
object/reference migration, rollback or a concurrent switching test. Reverse
migration was unsupported at this point; the subsequent retained-field
projection below does not supply a general semantic removal policy.
No configured-image source function or generally handled idiom is added to
the closure headline; complete subsystem and switching admissions remain zero.

### Remaining protocol proof and full experiment

The next migration prerequisite is a generated **retained-field reverse
projection** for an already supported additive layout change. If forward
`mu` copies each old field `f` to its new offset and defaults the additions,
the reverse `rho` copies each retained field at its current new value back to
its old offset. For any valid new object `y`,
`rho(y).f = y.f`; hence `rho(mu(x)).f = x.f`. Padding and new fields are not
retained, so this is not a bytewise inverse. This property follows from the
generator's nonoverlapping, byte-aligned field spans, identical retained field
types/sizes and disjoint source/target allocations. Neither direction changes
the source. Invalid null/size/overlap inputs leave the target unchanged.

Projection is not authorization to remove meaningful state. Switching back
requires the caller's abstraction/refinement argument that the omitted fields
are unobservable or represented in the old abstraction, and the full set of
layout users and live references must move together. BTF alone cannot establish
that argument. The generator should report every omitted field; it must not
accept arbitrary forward field deletion, reinterpretation or information-losing
casts merely because a reverse-output option is requested. In particular,
restoring the old pre-switch snapshot is wrong after new operations commit:
the reverse must preserve the current retained values, including that progress.

The C++ generator now emits this projection only with `--reverse-llvm-out`;
the original additive plan must still pass all forward checks. It emits the
inverse retained-field offsets/sizes and reports each omitted addition.
The old forward bitcode is byte-identical to the preceding pilot. Changed
types, removed old fields, overlaps and bitfields remain refused; no semantic
removal policy is inferred from BTF or this flag.

The [bounded private fixture](../../experiments/m2-busybox-set/migration_round_trip_driver.c)
updates the actual retained array after forward migration, then applies the
generated reverse. It also changes the explicitly ignored new tail, which
remains in the untouched source allocation. A separate native execution of
the generated algorithm and an independent complete 240-byte allocation
specification catch restoring the old snapshot, copying wrong offsets,
losing current retained values or touching guards.

The exact program is stock-admitted on the canonical four-vCPU KVM image;
separate native/eBPF four-vCPU execution on the identified test image matches
**768 returns and forty-word post-states, zero differences**. All 768 cases
perform forward migration and the retained-state mutation; 320 valid reverse
projections preserve that current state, while 448 invalid requests leave the
post-mutation state untouched. The cases include both adjacency directions,
one-byte gaps, null, short sizes, alias and overlap. Both stock logs record
208,091 analyzed instructions under the unchanged 1,000,000 limit. Host tests
also exercise moved retained fields, padding, tagged field types and rejection
of unsupported changes in both output modes.

Raw: `results/m2-reverse-migration-20261007.tar.gz`. This adds no kernel source
function admission or general idiom coverage. It does not exercise concurrent
publication, object identity migration, layout-user quiescence or an admitted
kernel subsystem; full switching and complete subsystem admissions remain zero.

Required inductive invariants are: closed admission until all old frames
leave; a complete typed binding graph at release; one live layout per type;
abstract state and queued input preserved; committed operation progress
monotone; no retired code/data reference; reversible unpublished effects;
and a handover that does not call the changed dependency set. Compose these
with the unchanged verifier's local safety/termination guarantees. A formal
concurrent proof of quiescence, text visibility and ledger races is still
required. Following the design, the intended proof extends the Cordis composition model with quiescent in-flight frames, versioned state and verifier-admitted bodies; that extension has not been formalized here. The finite model below is not such a proof.

The [transition preservation argument](switching-preservation.md) supplies a
conditional trace induction and symbolic array/sequence lemmas beyond these
bounded scenarios. It assumes correct complete drain, typed state preservation,
visibility and effect separation; it does not discharge the implementation,
composition calculus or progress obligations above.

[Switch model tests](../../experiments/m2-busybox-set/test_switch_model.py)
exercise old-call drain, partial wait progress, reverse migration and abort,
and include counterexamples to early patching and snapshot rollback. They
are bounded host diagnostics, not stock admission or execution evidence.

### Arrivals during migration, partial rebinding and abort

An abort journal must distinguish **update-owned changes** from **accepted
external events**. Restoring state and bindings from before preparation is
valid only for the affected, quiesced state. Restoring the input/event queue
from that snapshot would erase a timer or wakeup accepted after preparation.
The journal therefore reverses the candidate's registrations and partial
binding changes while retaining those accepted arrivals. Queued work names a
stable registration/entry identity, not the concrete address of the old code.
Once work is released, it resolves through the wholly published binding set.
The parking queue must use unaffected handover storage/layout while arrivals
are appended; changing that queue's own layout requires a separate complete
drain/migration argument. The model's binding dictionaries are notation for
the typed code-reference locations to rebind, not a proposed runtime lookup
or ordinary-call dispatcher. These are protocol requirements; their compiled
implementation remains open.

The [event model](../../experiments/m2-busybox-set/switch_events.py) and
[controls](../../experiments/m2-busybox-set/test_switch_events.py) enumerate
**1,061 states and 3,050 transitions** in an explicit finite scenario: two old
task calls, one source wait/restart point, one timer firing, one wakeup, a
forward layout change and at most one reverse change. Four binding slots
(entry, callee, timer and wait restart) patch in every order while admission
is closed. Arrivals can occur during drain, migration, any partial patch or
after publication. Abort is considered after preparation, migration and
every patch subset in either direction.

The twelve terminal states cover four observable output orders each for a
successful forward/back update, forward abort and backward abort. Every one
retains both arrivals, delivers each once, and completes exactly the four
specified operation/progress pairs. The waiter resumes after its already
completed first step. Reverse migration preserves progress made after the
forward commit. The two retained scalar fields start with unequal values and
change differently, so a swapped or stale migration cannot pass merely
because their values happen to match. Candidate registration records are
gone at every terminal state; the released bindings agree on one epoch.

Counterexample controls reject queue-snapshot rollback, an old callback
address used after publication, reopening a partially patched graph and
restoring pre-forward state after new effects. Further controls require
drain/admission before migration and prohibit dispatch while closed.

This model assumes the quiescence certificate, layout-independent wait
continuations, admission facts and a closed publication rendezvous. It does
not implement or prove SMP/NMI rendezvous, physical instruction visibility,
real registration inverses, arbitrary timer multiplicity, object/reference
migration, the compiled handover closure or progress at unbounded concurrency.
It is a host protocol diagnostic, not a KVM switch, native differential
execution, a proof in Cordis or a replacement runtime. No production code,
per-call accounting or synthetic BPF switching route is introduced. Raw:
`results/m2-switch-events-20261007.tar.gz`.

The real experiment must boot a four-vCPU KVM closure test with both compiled
variants, the complete callee/handover/migration closure, and an eBPF test
driver creating inputs through the subsystem's exports. Drive concurrent
identified pipe operations, blocked readers/writers, short/partial transfers
and timer/work effects. Switch old→new with a genuine layout addition/reorder,
inject a failure before commit, then switch committed new→old. Compare complete
ordered outputs, return/error values and final abstract state with a separate
native Linux run on the same inputs. Record per-operation commit multiplicity,
version of each call segment and retired-entry reachability. No mixed-version
segment, missing/duplicated operation or output difference is allowed.
Instrumentation is test-only and does not implement steady-state dispatch.

P10 additionally requires two processes using two compiled views concurrently:
one creates objects through the specialized subsystem's exports while the
other uses the compiled Linux variant. Pass or inherit a descriptor across
the view boundary and verify that its operations retain the object's own
implementation. Change only the first process's view at a task quiescent
point, then exercise an explicitly planned private-domain layout migration
and switch back under blocked and concurrent operations. The other process
must retain its bindings and progress. Include taskless registered callbacks,
abort during partial publication and assumption invalidation. Compare the
same identified operation streams and abstract results with native Linux
run separately. Per-view trace labels are test instrumentation. Until the
complete compiled subsystem, ownership analysis and handover runtime exist,
this is a required experiment, not an execution result.

**Current blocker:** no complete pinned subsystem candidate is admitted.
The source functions recorded with scoped stock admissions in private caller fixtures
([measurement](../../experiments/m2-busybox-set/STATUS.md)); they do not admit
their larger caller/subsystem contexts or the handover runtime. The BTF writer
census now identifies 818 member declarations written by multiple source groups,
with 34,366 recognized IR write sites unresolved. The access census adds
49,624 exact read spans and known users of 1,388 containing layouts; 76,577
read sites remain unresolved. These are declaration-level
observations across possible object instances, not all readers, exact ownership
or a complete object/migration-root inventory. In particular, pipes have 145 unavailable bodies and 423 functions with unresolved
indirect calls in their measured MC-expanded callback envelope. The retained host runtime
uses pthread synchronization and per-call accounting; it is a reference model,
not the compiled quiescent/direct-patched runtime required here. The component
linker supplies host checks and the migration generator now has the private
copy/default pilot above; neither admits publication, drain, typed-reference
migration or self-handover closures. `/dev/kvm` exists,
but exercising native substitution or a synthetic map-only switch would not
prove the requested milestone. No KVM switching result is claimed.

## Access-user census input correction (2026-10-07)

The persistent canonical `vmlinux` was replaced: its observed hash no longer
matches the published input, and reading its BTF changed declaration IDs and
lost previously measured facts. The saved raw BTF, linked IR and guest image
remain unchanged. The access runner now reads that saved BTF and checks its
identity against the linked-IR pin. On those inputs, generic direct-return
tracking adds 1,982 resolved reads and 1,098 writes across 793 functions while
retaining all earlier member/layout facts. `pipe_inode_info` gains three known
writer functions, showing why a partial census cannot freeze a drain set.
These are nominal declaration users, not proof of all object instances or
verified pointer access. Raw: `results/m2-call-layout-census-20261007.tar.gz`.
No additional source admission or concurrent switching proof follows.

## Tagged-reader evidence and switching scope (2026-10-07)

The configured-image closure headline is now 18 after the two private tagged
readers in V `a80d659b`. The published ELF remains replaced; a replay of the
archived C++ extractor against the matching saved raw BTF and linked IR
reproduces the selected source bitcode, graph and fixture declarations byte
for byte. A fresh canonical four-vCPU stock load retains all six program bodies,
and the separate native/eBPF logs match 64 cases. The audit is in
`results/m2-tagged-source-join-20261007.tar.gz`; this is a selected-input
correction, not validation of the rest of the changed ELF.

These admissions concern nonescaping private, read-only tagged producers.
They supply no proof of concurrent publication, RCU/reference acquisition or
reclamation, pointer escape tracking, complete layout-user drain or migration
of live references. The candidate subsystem envelopes still have six scoped
admitted members each, and no complete subsystem or concurrent switching proof.

## Coalesced writes and switching scope (2026-10-07)

U `01dadd73` adds two min/max roots and their shared callee: the scoped
headline becomes 21/21,462. The original extraction from matching saved IR
is byte-identical, with matching raw-BTF declarations; all four final bodies
pass a fresh canonical four-vCPU stock load. Separate native/eBPF runs match
1,024 cases, each with eight full source-state updates and returns. Raw:
`results/m2-minmax-join-20261007.tar.gz`. This preserves private source layout
and intact coalesced stores; it proves neither authority over live shared
fields nor ownership transfer, layout migration or publication. Complete
subsystem and concurrent switching proofs remain zero.

## Unanimous pointer merges and drain inventory (2026-10-07)

The read-only C++ census now retains a nominal source-BTF layout through a
PHI/select only when every incoming pointer resolves to the same declaration
with zero incoming offset. This includes unrelated object instances of the
same declared layout; it does not infer object identity, bounds, authority,
lifetime or verifier trust. Conflicting folded source types, null/unknown
alternatives, interior offsets and cyclic flow remain unresolved. Analysis
also bounds recursion and visits; a flow beyond either bound stays unknown.
No source instruction or program is changed.

On the matching original IR/raw BTF, mapped reads increase by 669 and writes
by 254 across 244 functions, retaining every previous member/layout fact.
`pipe_inode_info` gains `put_pipe_info` as a known reader (25 total); its five
known writers and four reader/two writer groups are unchanged. Known members
with readers outside writer groups rise from 1,190 to 1,206. Such new users
must be included before freezing an update plan; the remaining 76,577
unresolved reads prevent a complete drain certificate. The 21 scoped source
admissions, candidate subsystem admission count zero and concurrent switching
proof count zero do not change. Raw:
`results/m2-merge-layout-census-20261007.tar.gz`; 71 host controls pass.

## Private counters and unchanged switching obligations (2026-10-07)

U `4b1785df` contributes `refcount_dec_if_one` and `refcount_warn_saturate`;
the scoped source headline becomes 23/21,462. Original source extraction from
matching saved IR is byte-identical, raw BTF matches the pin, and all three
source/driver bodies pass a fresh canonical four-vCPU stock load (84 analyzed
instructions). Separate native/eBPF runs match 1,024 returns, counter
post-states and full-width guards. These sequential private numeric fixtures
do not prove live-object references, race-safe acquisition, destruction,
quiescence or migration. The subsystem envelopes retain six scoped members
each and no complete admission; concurrent switching remains untested. Raw:
`results/m2-refcount32-join-20261007.tar.gz`.

## Pure retained-field reorder prerequisite (2026-10-07)

The C++ migration planner now accepts a genuine retained-field reorder with
no added field. Both forward and reverse emission use the existing field copy
algorithm; deletion, type/width changes, bitfields and overlapping members
remain refused. The prior additive forward/reverse bitcode is byte-identical.
This enables the supported layout-change case without an unrelated addition.
It supplies no semantic field-identity, lifetime or publication authority.

A libbpf C++ test schema builder reads the saved canonical raw BTF and swaps
`t` and `v` in `minmax_sample`: both are retained four-byte integers, the
extent remains eight bytes, and neither direction omits a field. A generated
migration preserves the named field values at their new offsets. The private
[test caller](../../experiments/m2-busybox-set/migration_reorder_driver.c)
is fully inlined with both generated bodies; the final graph contains one
entry and no external callee. Its known allocation does not prove migration
of arbitrary/live kernel objects or separately callable unknown-pointer code.

The exact program passes the canonical stock verifier in four-vCPU KVM,
with 2,796 analyzed instructions under the unchanged 1,000,000 limit. Separate
native and eBPF execution on the identified `7.1.8-00303-g48cdc9785170` test
image matches **768 returns and forty-word post-states, zero differences**:
384 complete forward snapshots, then 384 requests with changed current values
and reverse projection (160 valid, 224 invalid). The report independently
checks all 240 allocation bytes, guards and interval metadata in both phases.
Alias, overlap, short sizes and null requests leave current state untouched;
valid reverse projection preserves changes instead of restoring an old snapshot.

The initial all-byte specification loops inside the driver reached the stock
analysis limit; an unrolled diagnostic exceeded the BPF stack limit. Both
failure logs are retained. The final driver returns complete storage snapshots
for checking outside the verified body; no verifier budget/semantics, emitted
migration body or codegen rule changes. Raw:
`results/m2-reorder-migration-20261007.tar.gz`. Saved raw-BTF/image/config
identities still match; the replaced persistent ELF is not used for field
layouts. The generator's native ELF supplies only the known 64-bit pointer ABI.

After U cleanup `33cec24b`, the full configured/cohort idiom and candidate
joins rerun: **23/21,462 scoped source closures, unchanged**, candidate
complete subsystem admissions zero, concurrent switching proofs zero. Raw:
`results/m2-reorder-measurement-20261007.tar.gz`. All 72 measurement/model
host controls and native migration/refusal controls pass; removed Python
implementations present 0/82. This pilot does not close live-object enumeration,
layout-user drain, concurrent text publication, registered-effect rebinding,
rollback or self-handover; the requested switching experiment remains blocked.

## Private record cursor and unchanged switching scope (2026-10-07)

V `3437d229` supplies `rb_iter_head_event` with the original compiled decoder;
M2 repeats exact-object stock admission on the canonical four-vCPU image and
reproduces its selected original bitcode, graph and fixture declarations
byte-for-byte from matching saved IR/raw BTF. The same four source/fixture
bodies remain in the verified program (1,334 analyzed instructions). Recorded
separate native/eBPF four-vCPU runs match 1,024 returns and complete forty-word
post-states. The scoped source headline becomes 24/21,462; the decoder was
already counted. Raw: `results/m2-record-closure-join-20261007.tar.gz`,
`results/m2-record-source-replay-20261007.tar.gz`,
`results/m2-record-canonical-load-20261007.tar.gz`.

This pilot establishes the reader in a real private 96-byte source allocation
with a persistent 64-byte destination, not live ring-buffer publication or
reclamation. Its three compiler memory barriers survive compilation; sequential
differential results do not prove concurrent producer ordering. The smaller
64-byte source context still fails at a byte-copy range relation, and the
separate validator still fails at cursor alignment. Those rejected contexts
are now retained by the generic census report rather than described as
unmeasured or projected as global function failures. No generally handled
idiom, live-object migration authority or reader-drain completeness follows.
Candidate subsystem envelopes still have six scoped admitted members each;
complete subsystem admissions and concurrent switching proofs remain zero.

## Nominal address-reference inventory (2026-10-07)

A read-only LLVM/libbpf census adds address obligations to the known access
users. It records GEP results, non-intrinsic call pointer arguments,
returned/stored pointer values and pointer-to-integer inputs, following only
the existing nominal source-BTF roots. Of 247,229 sites, 92,271 retain a
nominal declaration; 138,659 remain unresolved and 16,299 have alloca bases.
Read/write mappings are unchanged. Combined lists cover 1,627 layouts rather
than the 1,388 with mapped reads/writes; 24,005 additional function/layout
pairs across 10,290 functions would be omitted by read/write lists alone.

These are conservative potential update obligations, not an exact census of
layout-sensitive execution: pointer passing does not prove a dereference or
escape. A known nominal root survives negative/out-of-range constant offsets
without establishing bounds or inferring the enclosing object of container-of.
Known nested byte positions add enclosing layouts. No residence/lifetime
analysis, stack source layout, sizeof-only constants or hidden assembly is
claimed. Lack of a mapped use cannot justify leaving a function out of a
layout-change epoch. No declaration grants field authority or an admission.

After V `05ca9496`, the two postorder tree source closures still fail stock
admission: caller-owned stack pointer return and the original parent/color
mask. They add no source admission or generally handled traversal/tag idiom.
The new inventory changes no compiled code. The existing headline remains
29 scoped source closures; complete subsystem admissions and concurrent
switching proofs remain zero. Raw census and join:
`results/m2-address-layout-census-20261007.tar.gz`,
`results/m2-address-layout-round-20261007.tar.gz`.

The subsequent U `2bfa58d4` descriptor-copy/query evidence joins three new
scoped source closures: 29→32/21,462. Fresh canonical four-vCPU stock load
retains six original source bodies plus the driver (573 analyzed instructions,
unchanged limit); recorded separate native/eBPF guests match 1,024 returns,
descriptor/query state, payload words and guards. Three constructor/setter
controls were already admitted. This private non-owning alias copy and clear
does not establish shared publication, reference consumption or destruction;
no generally handled layout/ownership idiom follows. The additional nominal
address obligations above remain unresolved before drain selection. Complete
subsystem admissions and concurrent switching proofs stay zero. Raw:
`results/m2-clone-write-source-20261007.tar.gz`,
`results/m2-clone-write-canonical-load-20261007.tar.gz`,
`results/m2-clone-write-round-20261007.tar.gz`.

## Pipe-limit and inode-accounting prerequisites (2026-10-07)

The two smallest structurally closed pipe entries,
`too_many_pipe_buffers_soft` and `too_many_pipe_buffers_hard`, now retain their
original source global definitions in one admitted object. Fresh canonical
four-vCPU stock admission retains both source bodies and the driver (340
analyzed instructions). Separate native/eBPF guests match 2,048 returns and
forty-word post-states, zero differences. This tests private sequential limit
storage, not live shared sysctl/pipe accounting, quiescence or rebinding. It
adds two source closures without a new compiler lowering. [Pilot](../../experiments/m2-busybox-set/PIPE-LIMITS.md).

U `04b9d739` supplies three additional original-source singleton closures:
`inode_set_bytes`, `__inode_add_bytes`, `__inode_sub_bytes`. Matching saved
IR/raw-BTF/write records replay byte-for-byte; the exact object passes a fresh
canonical four-vCPU stock load (6,690 analyzed instructions, all three source
bodies and driver). Separate producer guests match 1,024 integer accounting
and guard cases. The fixture has a private unpublished inode; shared locking,
lifetime, concurrent observation and ownership transfer remain open. The
locking `inode_get_bytes` closure is neither selected nor admitted.

Full closure/idiom/milestone joins move the scoped source lower bound
32→34→37/21,462, with no generally handled idiom or traced BusyBox gain.
U’s subsequent native-adapter removal (`a4c18aed`) changes no admission; full
joins are repeated after it. Pipes
have nine scoped admitted members in their envelope; other candidate envelopes
still have seven. These are private caller proofs, not completed subsystem
work. Complete subsystem admissions and concurrent layout-changing switching
proofs remain zero. No part of the requested switching experiment has been
replaced with native substitution or a synthetic switch. Raw:
`results/m2-pipe-limit-round-20261007.tar.gz`,
`results/m2-inode-count-source-20261007.tar.gz`,
`results/m2-inode-count-canonical-load-20261007.tar.gz`.

## VMA closure evidence (2026-10-07)

After V `57687ac4`, the two original VMA predicate roots and shared
`vma_fs_can_writeback` callee qualify in one private compiled caller. M2's
saved-IR/raw-BTF replay, actual verified-body join and exact paired/canonical
object comparison pass. V's four-vCPU stock load analyzes 1,563 instructions
under the unchanged limit; its separately run native/eBPF guests match 4,096
returns and forty-word post-states with zero differences. The source globals
retain their original initialized values, not general CPU-dependent later
initialization. Actual compiled callback identities are installed in private
ops objects, but the Linux source does not invoke those callbacks. The file
is absent or readonly with NULL mapping; inode writeback, shared MM lifetime
and public pointer contexts remain unmeasured.

These three source admissions move the scoped lower bound 37→40/21,462,
including one previously traced source. That intersection does not prove
its actual BusyBox caller context. Candidate envelopes retain their previous
sizes and open dependencies; scoped member counts are now eleven for pipes
and nine for the other envelopes, without any completed subsystem proof.
No union, pointer, callback rebinding, layout migration or quiescent switching
idiom is marked generally handled. U's inventory-only `d8a84517` changes no
admission. Full joins after both landings retain zero completed subsystem
admissions and zero concurrent switching proofs. [V pilot](../../experiments/v-verifier/TYPE-CLOSURE-VMA-NOTIFY.md).
Raw: `results/m2-vma-notify-round-20261007.tar.gz`.

## Declared integer defaults: migration prerequisite (2026-10-07)

The C++ LLVM generator now accepts repeated `--field-default NAME=DECIMAL`
declarations for added, byte-aligned, full-width BTF integers of 1, 2, 4 or
8 bytes. It checks the signed/unsigned range, including signed minima and
unsigned 64-bit maxima, and restricts booleans to zero or one. Defaults cannot
name retained fields, repeat a name, or initialize pointers, arrays, records,
enums or bitfields. Unspecified additions and target padding still initialize
to zero. The report records the declarations; no Python emits migration code.

The field-value argument is local to this supported transformation. Validated
member ranges are disjoint and within the target extent. Target initialization
happens before copies, so each retained field receives exactly its current
source bytes. Explicit stores then touch only added integer ranges, leaving
retained values intact. Range-checked magnitudes fit their BTF integer width;
signed negative values use the corresponding two's-complement bits. Invalid
allocation intervals return before any target write. Reverse projection copies
current retained fields without reapplying defaults or copying omitted fields.
This is an argument for retained values and declared initialization, not a
mechanized theorem over all layouts or a proof of `alpha_old = alpha_new`.
The component contract must establish the semantic meaning of each default and
whether additions can be omitted on reverse projection.

For the saved canonical `chacha_state`, a test layout adds an unsigned 64-bit
`migration_epoch` at offset 64, initialized to 18364758544493064720
(`0xfedcba9876543210`). Original 64-byte state is retained; the target is 72 bytes.
The forward-only caller tests disjoint and adjacent intervals, unaligned
starts, overlap, NULL and insufficient extents. The round-trip caller checks
**all forward allocation bytes before mutation**, then changes current retained
state and the added field before reverse projection. This repairs a diagnostic
gap: checking only after that mutation could conceal wrong defaults. The
Python report independently reconstructs every final allocation byte and checks
all return/interval metadata; common-mode corruption controls fail.

Both generated migration closures compile and stock-admit in their private
caller contexts in four-vCPU KVM: 111,363 analyzed instructions for forward-only
and 220,616 for round-trip, under the unchanged 1,000,000 limit. Separate native
and eBPF testbed guests match 768 cases/forty-word post-states per caller with
zero differences (320 successful requests and 448 invalid requests each). All 768
round-trip cases additionally check the forward state before mutation. The
actual canonical image, separate testbed image and verifier source identities
are recorded in the raw inputs. Native execution here is the generated
migration algorithm, not a Linux subsystem oracle. No live object migration,
layout-user drain, reference rebinding, publication, self-handover or concurrent
switch is established. Omitting defaults reproduces the prior additive
forward/reverse bitcode byte-for-byte. Scoped source compilation/admission stays
43/21,462; complete subsystem and KVM switching proofs stay zero.

Raw: `results/m2-declared-default-forward-20261007.tar.gz`,
`results/m2-declared-default-round-trip-20261007.tar.gz`,
`results/m2-declared-default-round-20261007.tar.gz`. Reuse the
[migration orchestration](../../experiments/m2-busybox-set/run-migration-closure.py)
with `--nonzero-default` and optional `--round-trip`.

## Potential residences of code addresses (2026-10-07)

The read-only C++ LLVM/source-BTF census now supplements the registered-entry
obligation with observed code-address locations. It walks constant initializer
leaves using LLVM struct/array offsets and records store/atomic/cmpxchg new
values, callback arguments, returns and pointer-to-integer uses. Direct aliases
and acyclic PHI/select alternatives retain known names; unknown alternatives
and cycles keep the target set incomplete. Integer/address arithmetic retains
known seeds as encoded, incomplete references. A pointer to a table is not its
entries. Ordinary loads are not resolved by assuming an initializer is still
the runtime value. Resolved scalar source-BTF callback members also retain unknown assignments
and NULL clears, even when no named target is recoverable.

On the pinned minimal BusyBox configuration:

| Observation | Count |
| --- | ---: |
| Non-metadata initializer slots / containing globals | 12,339 / 7,654 |
| Instruction operand sites / distinct known target names | 2,798 / 11,392 |
| Callback store sites / mapped BTF callback member declarations | 1,142 / 195 |
| Store bases unresolved / alloca bases | 334 / 230 |
| Declared callback operand sites with no known target | 248 |
| Partial sites retaining known seeds / encoded sites | 89 / 88 |
| Compiler metadata initializer slots, excluded above | 275 |

The partial/encoded/unknown diagnostics overlap. There are 1,640 call-argument
sites, 11 returns and 5 explicit pointer-to-integer sites in addition to the
stores. One instruction can contribute several operand sites. For example,
`__put_task_struct_rcu_cb` occurs in one initializer slot and 120 instruction
sites in 102 holder functions across 27 source groups;
`autoremove_wake_function` has one initializer and 55 instruction sites in 52
holder functions across 32 groups. Those known holder functions belong in the
reference investigation even if a component's entry list mentions neither.

The [partition report](../../experiments/m2-busybox-set/PARTITION.md#potential-code-address-holders-for-switching)
and raw target reverse index enumerate the known sites, offsets, nominal fields
and holder groups. This is not an effect ledger or proof that an address is
retained in a live registration. Constant slots are source declarations, not
immutable runtime-state claims. Alloca holders are call-drain obligations, not
persistent bindings. Unknown residences, unresolved copy flows, assembly, erased BTF,
indirect loads and live-object lifetimes prevent a complete retirement/rebind
set. No site grants a published-entry address, write permission or exclusion
from drain. The runtime must still derive paired registration effects and
establish complete residence and lifetime facts before replacement.

All prior field-access rows, totals and by-value containment facts reproduce
exactly. Source grouping/call locality is unchanged. The 175 host controls
include aliases, table arrays, metadata, NULL clears, conflicting/unknown/cyclic
target flow, integer encodings and separation from ordinary data-table pointers.
This analysis supplies no new KVM evidence or source admission. The accompanying
V head-page evidence join raises scoped source admissions43→44/21,462;
complete subsystem/KVM switching proofs stay zero. The original source and
saved-BTF replay is byte-identical and the paired object equals the recorded
canonical four-vCPU stock-admitted object (744 analyzed instructions). Separate
recorded native/eBPF guests match2,048 returns and forty-word states. Only the
private head-page/same-address caller context and decoded[0,3] tag base count;
no general pointer/lifetime or switching coverage follows. Two earlier rejected
caller contexts remain recorded controls. See the [V pilot](../../experiments/v-verifier/TYPE-CLOSURE-PAGE-ADDRESS.md)
and [current round](../../experiments/m2-busybox-set/STATUS.md). Raw:
`results/m2-code-reference-census-20261007.tar.gz`.

## Declared retained-field identity through renaming

A spelling change is not an added field plus a default. The C++ BTF migration
compiler accepts explicit `--field-rename OLD=NEW` declarations, pairing only
equal source type/width declarations. The old spelling must disappear; the
new spelling must be fresh in the old layout. Each source and destination is
unique. Mapped targets belong to the retained set and cannot receive an added
field default. All existing extent/overlap, bitfield, type/tag and deletion
refusals remain. This restricted declaration language excludes spelling reuse
and rename cycles; neither is inferred from byte offsets.

For each accepted pair `(a,b)`, the generated migration copies every byte of
`a` to the BTF offset of `b`, after zeroing target padding. Nonoverlapping
source/target allocations and nonoverlapping declared members establish that
each retained value is preserved independently. A rename-only layout also
changes its BTF type version. Reverse projection reads the **current** `b`
value and writes `a`; it never restores an old snapshot. This establishes
retained byte values under the declared identity, not their semantic meaning:
the update contract must prove that the rename preserves abstraction, and
that the paired field's type equality covers the supported layout. No change
grants live-object roots, publication authority or general switching safety.

The private prerequisite renames canonical `minmax_sample.t/v` to
`ticks/value` while reversing their offsets, then changes retained state
before projecting it back. Independent byte/state comparison must include
forward snapshots, current-state reverse values, target padding and invalid
request guards. It supplies no source-function admission or subsystem-switch
credit.

Actual four-vCPU canonical and testbed KVM stock admission succeeds: 2,796
analyzed instructions, unchanged1,000,000 limit, max/total/peak states4/42/42.
Separate native-generated-algorithm/eBPF guests match768 returns and forty-word
post-states, zero differences:384 full forward snapshots, then384 reverse
requests after current retained-state changes (160 valid/224 invalid). The
report independently reconstructs every240 allocation bytes. Forward/reverse
bitcode is byte-identical to the prior final pure-reorder pilot; only the
declared identity/BTF version changed. Generator host controls cover spelling-only
changes, current-state reverse projection and missing, duplicate, colliding,
malformed, wrong-type and default-over-retained declarations. The175 M2 host
controls pass. This is not a native Linux subsystem oracle, live migration,
quiescence, publication, rollback or switching proof; headline gain0. Raw:
`results/m2-renamed-migration-20261007.tar.gz`. Reproduce the existing migration
orchestrator with `--rename` and a fresh result directory.

The accompanying U time-output join independently raises scoped source
admissions44→46/21,462. Original source, write records and saved-BTF declarations
reproduce byte-for-byte; the exact paired object passes fresh canonical
four-vCPU stock load with both source bodies and driver present (1,809 analyzed
instructions). Recorded native/eBPF guests match1,024 cases including all
output/padding/guard bytes. The producer deleted its post-lifting intermediate;
that intermediate is not replay-validated. Neither private normalization nor
calendar output establishes shared clock state, general write authority,
live-object migration or switching. [Latest measurement](../../experiments/m2-busybox-set/STATUS.md).

## Callback declaration spans copied through memory

Schema6 of the read-only LLVM census adds memcpy/memmove intrinsic sites.
For a constant length and a known source global, it intersects the copied byte
interval with each declared function-address leaf span. The destination uses
the copy's base plus the relative overlap offset; nominal source BTF identifies
a scalar callback destination only when that exact span resolves. Partial
leaf copies retain their overlap width and stay separate from full copies.
Dynamic lengths, oversized intervals, unknown bases and metadata sources do
not inherit initializer target names. Volatility is recorded, not normalized
away. Analysis leaves source instructions unchanged.

| Pinned image observation | Count |
| --- | ---: |
| Memory transfers / memcpy / memmove | 2,123 / 1,801 / 322 |
| Dynamic or oversized lengths | 801 |
| Sites intersecting address declarations / leaf intersections | 23 / 199 |
| Partial leaf intersections in this image | 0 |
| Intersections with nominal BTF callback destinations | 159 |
| Unknown source / destination bases | 1,007 / 1,347 |
| Known copied target names / holder functions | 134 / 20 |
| Complete runtime target sets from copies | 0 |

For example, `tty_default_fops` copies272 bytes of `tty_fops`, intersecting10
declared callback slots; `n_tty_inherit_ops` copies136 bytes of `n_tty_ops`,
intersecting12; `unix98_pty_init` copies272 bytes of `tty_fops` to `ptmx_fops`,
intersecting10. These sites belong in the replacement residence investigation
even though the instruction has only data-pointer operands. The reverse index
keeps their declaration seeds separate from direct code-address operands.

Every copy's runtime target set remains incomplete, including full copies from
constant source globals. An initializer is not a current-value, execution,
registration or lifetime proof. Known byte spans do not prove the copy executes,
the source remains unchanged or the destination later retains that value.
No ordinary load target, whole callback-region enumeration, call-based copy,
assembly flow, persistent binding or inverse registration is inferred.
Unknown flows continue to block a complete retirement/rebinding proof.

All prior access rows, BTF containment facts, initializer declarations (apart
from added leaf byte widths) and direct instruction sites reproduce exactly.
The179 host controls include full/slice/partial copies, dynamic and unknown
sources, volatility, metadata exclusion, zero lengths and the separate reverse
index. The first host run's rejected dynamic BPF C fixture is retained in the
raw archive; the dynamic instruction stays in the LLVM analysis fixture, with
a supported C body supplying its BTF signature. No KVM experiment was executed
for this census. Scoped source admissions stay46/21,462 (change0); complete
subsystem and KVM switching proofs stay0. Raw:
`results/m2-code-copy-census-20261007.tar.gz` and
`results/m2-code-copy-round-20261007.tar.gz`.

## Explicit instance query admission and switching limits

The V pilot `arch_scale_cpu_capacity` adds one scoped singleton source
admission. Its source pointer slot is ordinary `.bss` storage whose BTF
referent is a `percpu`-tagged, sixteen-byte `arch_hybrid_cpu_scale` with
`capacity` and `freq_ratio` fields. The private driver initializes eight
whole instances, the source pointer slot and every offset-table entry before
calling the original query with a bounded explicit index. Its generic C++
private-global-facts pass preserves the source volatile key and payload
reads; no imported Linux object, fabricated pointer kind or current-CPU
selection service participates.

M2 replays the original selected bitcode, source graph and saved-BTF
declarations byte-for-byte. The exact paired object passes fresh canonical
four-vCPU stock admission with the source body and driver retained:169
analyzed instructions, unchanged1,000,000 limit, max/total/peak states0/2/2.
Recorded separate native/eBPF guests match2,048 returns and forty-word states;
M2 independently reconstructs the full-width result, both fields of all
instances, every sixteen-byte offset, key, pointer identity and zero tail,
with zero differences. Superseded eight-byte scalar-view fixtures are excluded.

This admission does not establish the real constructor/owner closure,
shared instance publication, current-CPU selection, preemption or migration
exclusion. `arch_set_cpu_capacity` and its write preconditions are unmeasured.
Consequently it supplies no live per-CPU object roots, safe array rebasing,
layout-user completeness, quiescence or switching proof. Changing a live
instance layout still requires every accessor and embedded-layout dependency
to join the type epoch, with every live allocation and reference migrated
before publication. A bounded explicit-index query alone cannot justify
publishing a mixture of old and new instance strides.

Scoped source admissions46→47/21,462; complete subsystems and KVM switches
remain0. Candidate envelopes and their admitted member counts are unchanged.
General per-CPU handling receives no coverage credit.179 host controls pass.
The producer archive retains the source, driver, generic pass and paired logs.
Raw:`results/v-percpu-capacity-2d3e88d-20261007.tar.gz`,
`results/m2-percpu-capacity-load-20261007.tar.gz` and
`results/m2-percpu-capacity-round-20261007.tar.gz`.

The same round joins U `1fb61c9c`'s private RTC constructor and consumers:
`rtc_time64_to_tm`, `rtc_tm_to_time64` and `rtc_valid_tm`. The reporting
collector replays the recorded C++ whole-source data selector before LLVM
extraction; selected source bitcode, twelve-byte month-table initializer,
nine field-write records and saved-BTF declarations reproduce byte-for-byte.
The final object/IR/header match producer identities. The producer removed
the post-lifting intermediate, so that intermediate is not replay-validated.
No compiler rule, initializer or source fixup is generated by Python.

Fresh canonical four-vCPU stock admission retains all three original bodies
and the private driver:2,949 analyzed instructions, unchanged1,000,000 limit,
max/total/peak states8/152/115. Separate recorded native/eBPF guests match1,024
cases, including all calendar/output/padding/guard bytes and sentinel tails.
The constructor writes its unpublished source-layout object and both consumers
use that same allocation. This is a checked export-to-consumer relation;
hardware RTC, shared clock state, arbitrary caller authority and type-epoch
publication remain unproven. The actual source validator/table checks remain.

Combined scoped source admissions46→50/21,462 (+4); twenty-four selections,
46,912 paired cases, zero differences. Candidate sizes stay unchanged; RTC adds3 scoped admitted members to each
configured envelope (pipes16/tmpfs15/ramfs and tty14), and removes1
remaining field-write candidate there. Complete subsystems and KVM switches
remain0. These leaf contexts do not establish admission within those subsystem
callers. General greedy
idiom coverage is unchanged.181 host controls pass, including the recorded
data-selection replay and refusal of incomplete pairs, mismatched inputs and
duplicate selected bodies. See [U's RTC pilot](../../experiments/u-imports/RTC-WRITE-CLOSURES.md).
Raw:`results/m2-rtc-write-source-20261007.tar.gz` and
`results/m2-rtc-write-load-20261007.tar.gz`, with the combined joins in
`results/m2-percpu-capacity-round-20261007.tar.gz`.

### Corrected pointer-slot rule replay (2026-10-07)

V `b982e099` fixes two observed recovery errors: a slot storing its own
address is an escape, and GEP sign-extends a narrow direct index (for example,
`i1 true` becomes`-1`). The final rule enumerates escaped addresses and proves
nonnegativity plus the positive pointer-index range. Neither exclusion is a
new runtime guard or a manufactured pointer kind.

M2 builds the committed C++ rule, checks its source against V's final archived
snapshot, and reapplies it to the archived whole-instance pilot before
recovery. The emitted object is byte-identical to the separately executed
native/eBPF pilot's paired object. Fresh four-vCPU canonical stock admission
retains both `arch_scale_cpu_capacity` and its driver:169 analyzed instructions,
unchanged1,000,000 limit, max/total/peak states0/2/2. The host regression matches
256 inputs/3,328 observations, with ten excluded controls and idempotence.
It executes the valid zero-index path of the narrow-index control; no invalid
negative-index execution is claimed. These finite controls support the
restricted recovery argument; they are not a general compiler proof.

This is a recheck of an existing result: source closures50→50/21,462,
twenty-four selections/46,912 recorded paired cases unchanged. No fresh paired
execution, additional function, general per-CPU handling or switching credit
is inferred. Full configured/cohort idiom and milestone summaries are unchanged;
complete subsystems and KVM switches remain0. Raw:
`results/m2-capacity-final-rule-20261007.tar.gz`,
`results/m2-capacity-final-rule-load-20261007.tar.gz`,
`results/m2-capacity-final-rule-round-20261007.tar.gz`.

## Declared integer widening and partial reverse projection

The migration policy `--field-widen OLD_FIELD` declares retained integer
identity with a larger representation. It supports full-width8/16/32/64-bit
BTF integers, strictly increasing widths and unchanged signedness. Typedefs
may wrap the primitive; qualifiers, type tags, character/boolean encodings,
enums, pointers, arrays, records and bitfields are refused. A declaration
must name one unique old member; rename declarations may independently map
its destination spelling. Undeclared type/width changes remain refused.

For unsigned `w`-bit value `x`, zero extension to `W>w` preserves the
mathematical value because `0<=x<2^w<=2^W`. For signed `w`-bit `x`, sign
extension preserves the two's-complement value in
`[-2^(w-1),2^(w-1)-1]`, a subset of the target range. The generator loads
the source width, extends according to BTF signedness and stores the target
width at its new offset. Existing nonoverlap/extents checks and member
overlap refusals apply; target padding is zero. Source bytes and target
guards are unchanged. These facts prove retained integer values for the
declared mapping, not equivalence of the old/new component algorithms.

Reverse projection uses the **current** wider value `y`. It succeeds only
if `extend(truncate_w(y)) == y`, then writes that truncated representation
at the old offset. After the ordinary pointer/extent/nonoverlap checks,
every widened field is checked **before** zeroing or writing any target
byte. A range failure returns`-22` with the target unchanged; it cannot
silently truncate progress or partially restore an earlier member. This
value-policy check is not a source-pointer trust or bounds assumption for
the verifier. Private pilots still need statically known pointer extents.

This projection is a partial inverse. Switching back after the wider
implementation creates an unrepresentable old value requires a different
abstraction-preserving migration or keeping the wider implementation active;
restoring a stale snapshot is forbidden. An update requiring unconditional
rollback must establish its narrower value invariant before commit. Type
epochs, all live roots/accessors, shared memory ordering, publication and
quiescence remain runtime obligations. No whole-subsystem or concurrent
switching claim follows from integer conversion alone.

The generator's value argument assumes live, disjoint source/target extents
and a source stable for the entire migration. A shared source concurrently
modified between validation and copying would invalidate that argument;
quiescence or private unpublished storage must establish stability. The
generator supplies no synchronization or live-object enumeration.

### Widening prerequisite in KVM (2026-10-07)

The C++ test schema builder reads saved canonical `minmax_sample` BTF and
widens both retained unsigned32-bit fields to unsigned64-bit fields, changing
the object extent8→16 bytes. There is no source-function rewrite, native
import, live object or runtime switch. The generated forward/reverse bodies
and private test entry have no external callee after linking and optimization.

The exact final object passes fresh four-vCPU canonical stock admission and
four-vCPU testbed admission/execution:3,325 analyzed instructions,
unchanged1,000,000 limit, max/total/peak states4/69/64. The canonical image
loads the program; the separately identified syscall test-run image executes
it. Separate native-generated-algorithm/eBPF guests match768 returns and
forty-word states, with zero differences. Native Linux subsystem equivalence
is not measured here. The report independently reconstructs all240 storage
bytes, so common-mode wrong extension, stale retained state, partial target
writes and altered guards cannot be hidden by matching return codes.

There are384 complete forward snapshots and384 reverse requests after
changing current values:80 successful projections,224 invalid
extent/null/overlap requests and80 nonrepresentable current-value requests.
Both early and later member range failures preserve every target byte.
Unsigned zero/maxima, exact adjacency and unaligned targets are included.
Host controls exercise signed/unsigned8→16,16→32 and32→64 extrema and
refused declaration/type changes. The earlier non-widened rename forward
and reverse bitcode reproduces byte-for-byte.183 report/accounting/model
controls and generator native/refusal controls pass.

Source closure headline50→50/21,462 (0.2330%); general idiom coverage and
candidate envelopes unchanged. Complete subsystems/KVM switches remain0.
The missing complete source subsystem and compiled quiescent/direct-patch/
effect-ledger/migration/handover runtime still block the requested concurrent
switch test; this prerequisite supplies neither. Raw:
`results/m2-widen-migration-20261007.tar.gz`, refreshed joins:
`results/m2-widen-migration-round-20261007.tar.gz`.

## Declared integer removal and reverse recreation

`--field-remove OLD_FIELD` explicitly declares that an old full-width plain
integer field is absent from the new layout. Unknown/duplicate declarations,
a surviving destination spelling, simultaneous rename/widen, qualifiers,
tags, character/boolean encodings, enums, pointers, arrays, records and
bitfields are refused. Other retained fields still require their declared
identity and supported type relation. No absence is interpreted as permission
to discard state. Removal supports shrinking the extent and relocating the
retained fields; source and target remain disjoint, live and stable throughout
the migration.

The generator copies only retained fields to their new BTF offsets and emits
defaults for additions, with target padding zeroed. Because member intervals
are disjoint and the source is unchanged, each retained field's final value
equals its source value (or its value-preserving declared widening); omitting
a removed field cannot alter another field's copy. This is a theorem about
the declared retained-value projection, **not** the full abstraction relation
between component implementations. A scalar can encode an owned handle,
published reference, pending operation or progress count. Its integer BTF
kind does not establish that it can be forgotten. The update contract must
prove that every discarded value is unobservable or reconstructed elsewhere,
and account for its effects and references before this policy is applicable.

When reverse output is requested, every removed field requires exactly one
`--reverse-field-default FIELD=DECIMAL`. C++ checks the old signedness and
integer range, then creates that field at its old offset. A default on a
retained or unrelated field, a missing default, malformed/out-of-range value,
or a reverse declaration without reverse output is refused. Retained fields
come from **current** new state, not the old snapshot. Recreated fields hold
their declared defaults, not their obsolete values. Reverse recreation is
therefore not a bytewise inverse. It needs its own abstraction-preservation
argument; a value whose former progress remains observable cannot be replaced
by a default. The generator supplies no destructor, ledger reversal, reference
rebasing, live-object enumeration, quiescence or publication protocol.

The private pilot uses the saved canonical `minmax_sample` geometry: retained
unsigned32-bit `t`, removed unsigned32-bit `v`, extent8→4 bytes, and reverse
default`v=2712847316`. It does not run or change the Linux minmax algorithm;
no semantic claim about removing its actual measurement field follows.
The exact closed private caller passes canonical and testbed stock admission
in four-vCPU KVM:3,035 analyzed instructions, unchanged1,000,000 limit,
max/total/peak states4/42/42. Separate native-generated-algorithm and eBPF
guests match768 returns and forty-word post-states with zero differences:
384 complete forward snapshots,160 successful reverse recreations after
changing current retained state,224 rejected extent/null/overlap requests.
An independent report reconstructs all240 allocation bytes; invalid requests
leave the target unchanged. Host controls cover undeclared removal,
conflicting field policies, missing/out-of-range defaults, unsupported types,
adjacent disjoint extents and signed recreation. The earlier widening forward
and reverse IR reproduce byte-for-byte. Raw:
`results/m2-remove-migration-20261007.tar.gz`.
This adds no kernel source admission, semantic minmax update or concurrent
switch proof; complete subsystem admissions and switching tests remain zero.

The same round joins U's caller-owned aggregate-return closure (`22a5d7f0`)
and V's owned CPU-instance setter/query (`dc19d427`). Original source/BTF
projections replay identically; fresh canonical four-vCPU stock loads retain
both bodies and the driver for each selection. Their recorded separate
native/BPF executions match1,024 and2,048 cases respectively; the instance
pilot also compares forty-word states. V's committed final rule re-emits its
executed object byte-for-byte. The new wrapper and setter move the scoped
source count50→52/21,462 (0.2423%); their repeated callees are not counted
again. No general aggregate, per-CPU concurrency, type-update or switching
coverage follows. Full closure-wide idiom/milestone joins stay conditional;
the candidate lifecycle envelopes and complete-subsystem count are unchanged.
Raw joins:`results/m2-remove-migration-round-20261007.tar.gz`;
RTC:`results/m2-rtc-return-source-20261007.tar.gz`,
`results/m2-rtc-return-load-20261007.tar.gz`;
instance:`results/m2-percpu-update-source-recheck-20261007.tar.gz`,
`results/m2-percpu-update-final-rule-20261007.tar.gz`,
`results/m2-percpu-update-load-20261007.tar.gz`.

## Local aggregate layout users and frame drain

A type's layout affects by-value locals and arguments as well as memory
accesses whose root can be recovered from a BTF prototype. A compiler may
scalarize such an object into registers or retain only debug fragments.
An old frame can therefore depend on a layout even when the original
read/write/address census contains no matched member access. For a changed
type `T`, add functions with local `T` values and with local values of every
by-value container of `T` to the potential layout-user set. Ordinary pointer
declarations do not embed their referents and are not this evidence.

The read-only C++ LLVM/libbpf [local inventory](../../experiments/m2-busybox-set/LOCAL-LAYOUTS.md)
examines source debug declare/value/assign locations in their actual containing
LLVM function, including inlined variables. It requires one complete matching
BTF tag/kind/size/member geometry and integer encoding; duplicate records and
wrong offsets stay unresolved. Qualifiers/typedefs do not change the underlying
layout. Pointer members retain nominal referent agreement without traversing
or adding the referent's layout users. Unsupported enum/bitfield/callback and
multidimensional-array members, anonymous roots and incomplete declarations
remain unknown. No folded LLVM struct spelling establishes source identity.

On the saved canonical IR/BTF,3,663/10,399 debug aggregate variables match
across2,156 functions and659 root layouts;6,736 remain unresolved.
196,469 pointer variables are excluded. Compared with the earlier access
lists, matched locals add2,444 direct function/layout pairs. Joining the
declared by-value containment graph adds3,909 potential layout-update pairs
across1,907 functions beyond the previous containment-expanded sets.
For example, `timespec64` gains83 functions, `fd`76 and
`trace_event_buffer`208. These are conservative compilation/quiescence
obligations; they do not assert that every edit affects each listed function.

The drain argument is unchanged: every frame that could interpret the old
layout must finish or reach its supported restart point before migration and
publication of the new layout. A restart continuation must preserve operation
progress in layout-independent state or migrate it with the same type epoch;
an escaped address of an old local cannot survive unnoticed. This census
neither identifies live frames nor proves restartability, stack escape,
object identity, reference residence or complete source users. Debug values
can be fragments, undef or optimized out, and missing debug records remain
gaps. Thus these additions cannot certify quiescence, authorize migration or
exclude an unresolved function from the update set.

Nine host controls cover distinct equal-geometry tags, qualified/nested/array
locals, recursive pointer members, unions, unsupported shapes, wrong offsets,
ambiguous records, scalarized debug values and containment accounting.
The194 host accounting/model tests pass. These are read-only analysis
diagnostics; no KVM execution or switching proof was added. Source count
52→52/21,462 (0.2423%), complete subsystem admissions/switches0→0.
The complete subsystem closure and compiled quiescence/direct-patch/ledger/
migration/handover runtime still block the concurrent test. Raw:
`results/m2-local-layouts-20261007.tar.gz`, refreshed joins:
`results/m2-local-layout-round-20261007.tar.gz`.


## VMA protection and inlined tree evidence (2026-10-07)

After U `6f324cda`, the exact original `vma_set_page_prot` closure with
`vma_wants_writenotify` and `vma_fs_can_writeback` has been joined. Original
selected source bitcode, retained global initializers, six write declarations
and fixture BTF layouts reproduce byte-for-byte against saved matching IR/BTF.
The recorded C++ section/instruction chain lifts two private non-LOCK bit
updates before write analysis. An initial orchestration attempt skipped that
chain and LLVM refused unlifted instructions; the repaired orchestration
retains the failure. The producer omitted hashes for several local pass
headers, so replay snapshots record their current hashes with historical
comparison explicitly unavailable. Deleted intermediate IR is not claimed
byte-identical. The exact paired final object is checked against its recorded
hash and reloaded independently on the canonical four-vCPU guest.

Stock admission retains the writer, both helpers, driver and compiled fixture
callback:10,352 analyzed instructions, unchanged1,000,000 limit, states13/413/114.
Recorded separate native Linux source/BPF KVM guests agree on1,024 returns
and forty-word normalized states, zero differences. The four callback-presence
profiles have256 cases each;760 cases change protection, with six initial and
five final values. The fixture checks pointer identity before normalization
and every private VMA/ops byte. Source globals are linked Linux definitions.
The file/mapping fields stay NULL; the source does not call the fixture's
callbacks. Public write authority, live mmap/page-table state, synchronization,
object roots, reference rebasing and a type epoch remain unproved. Only the
new writer adds source credit:52→53; repeated helpers count once.
[U scope](../../experiments/u-imports/VMA-PROTECTION-CLOSURES.md).

V `63448dd1` supplies another representation diagnostic: ordinary LLVM
inlining admits `rb_first_postorder` in its private whole-node owner. Its
recorded native/BPF four-vCPU guests match256 returns and forty-word states;
the exact executed object also matches V's canonical admission. M2 reproduced
the unchanged evidence check's rejection:the root has inline instruction/debug
scope evidence but no separately attested source-root body. Consequently this
result is retained in [closure-diagnostics.json](../../experiments/m2-busybox-set/closure-diagnostics.json),
outside confirmed source/idiom counts. This accounting limit does not prohibit
ordinary component-local inlining. Two earlier inlining attempts retain the
stock stack-return rejection; the ordinarily inlined successor still rejects
its original parent/color mask. All three failure contexts enter the census.
[Recorded scope](../../experiments/v-verifier/TYPE-CLOSURE-TREE-INLINING.md).

These joins give no complete subsystem, reference-holder migration, drain,
publication or handover proof. The concurrent switching experiment remains
blocked by those closures and the compiled runtime. No new switch or paired
execution is claimed; M2's fresh execution is canonical stock admission of
U's exact object.197 host accounting/model controls pass. Raw:
`results/m2-vma-protection-source-20261007.tar.gz`,
`results/m2-vma-protection-load-20261007.tar.gz`,
`results/m2-vma-protection-round-20261007.tar.gz`.

## Reference graph preservation and relocated objects

Scalar migration and drained code frames do not establish safe object
retirement. An unchanged object, global slot, per-CPU instance or parked wait
may still hold an address into the old storage. A holder belongs to the update
obligation even when it never dereferences the changed layout itself. Its
source field authority and synchronization remain necessary for rebinding.
The nominal access/local/copy censuses do not enumerate these live holders.

### Conditional argument for a known typed graph

This is a mathematical representation argument under explicit premises,
not the Cordis protocol proof, a proof of the current migration compiler or
an implemented reference-discovery mechanism.

Let `O` contain every live object involved in the edit. Let `R` contain every
reference cell in those objects and every external root pointing into them:
global slots, other objects, per-CPU roots, saved continuations and pending
effects. A non-NULL reference denotes an object identity `o` and a typed
subobject selector `p`; `addr_old(o,p)` is its concrete address. A selector
identifies a retained field/array element through the layout declaration,
not an old byte offset. Object identities are specification names for existing
lifetimes; they are not runtime handles, tags or an ordinary-call lookup table.

Assume all of the following before publication:

- Old/new object correspondence `phi` is a bijection, preserving distinct
  lifetimes and per-CPU instances. Every destination extent is established.
- Reference-cell correspondence `psi` includes cells whose own containing
  object moves. Roots in unchanged storage still need their values rebound.
  Retained selectors have an explicit type-compatible correspondence `pi`.
- All old layout users and holder mutations have drained or parked. Every
  live reference has been enumerated; no erased, encoded, interior, stack,
  assembly or device address is silently outside `R`.
- Scalar migration preserves the contract's retained values, and pointer
  migration writes, for every non-NULL cell `r`,
  `new[psi(r)] = addr_new(phi(o),pi(p))` whenever
  `old[r] = addr_old(o,p)`. NULL remains NULL.
- Every observer and entry that could use the changed graph stays parked
  until all cells, code bindings and type versions are consistently published.

Then each reference edge in the old typed graph has exactly one corresponding
edge in the new graph with the same logical target. Substitution of the
cell/object correspondences establishes this separately for every cell.
Two cells denoting the same object/selector still denote the same target;
distinct object identities stay distinct. Applying the relation to every
edge also preserves cycles and self references: no acyclic traversal premise
is needed. Allocate all destination objects and establish `phi` first, then
write their scalar state and rebase cells. Recursively copying a target before
recording its identity can duplicate an aliased object or fail on a cycle.

An interior reference requires the new selector offset:
`base_new(phi(o)) + offset_new(pi(p))`. Merely adding
`base_new(phi(o)) - base_old(o)` to the old pointer retains the old offset
and therefore fails on a field reorder. `container_of` paths, array strides,
flexible extents and union arms need their own complete correspondence;
this argument does not manufacture it. A live reference to a removed field
has no retained selector unless a separate contract supplies a valid target.
Keeping its old numeric address is not a migration.

If `R` really is exhaustive and old frames are absent, the released graph
has no edge into retired storage. This conclusion fails immediately when
one external alias is omitted. Reference counts, ownership tokens, allocator
metadata, RCU grace periods, MMIO/DMA addresses and address-bearing integer
values need additional lifetime/encoding arguments; BTF names alone supply
none. Preserving a pointer field's bytes in the scalar migration does not
establish the required rebasing relation.

### Pointer observations, arrivals and reverse updates

Graph preservation alone is weaker than `alpha_old = alpha_new`. For
example, moving a member to offset zero can make its address compare equal
to its containing object's address when converted to a common pointer type.
That equality may have been false before the edit. Preserving every named
target and scalar value still leaves an observable change. The abstraction
and implementation contract must account for allowed pointer equality,
ordering, subtraction, hashing, integer encodings and externally published
addresses. An edit that cannot preserve the required observations is not
justified by the graph argument. The host control below deliberately shows
this case passing graph preservation while changing cross-selector equality.

The read-only [original-IR observation census](../../experiments/m2-busybox-set/POINTER-OBSERVATIONS.md)
records explicit comparisons and syntactic integer address flows in 10,821
of 20,965 definitions. Excluding bodies with only syntactic NULL comparisons
leaves 5,858 bodies, including 437 traced BusyBox functions. In the recorded
3,066-name pipe dependency envelope, 1,058 bodies have records beyond NULL-only
comparisons; 584 contain pointer equality and 275 pointer ordering. Shared
core bodies are included. These are potential semantic-contract obligations,
not identified changed-type observers, live roots or admission failures.
The pass follows integer SSA data flow but stops at memory and callee returns;
assembly results, stored encodings and externally published addresses can be
missing. Absence of a record therefore cannot justify relocation. Eleven host
controls exercise the observations and these deliberate analysis gaps; no
product lowering, KVM execution or switching proof is added.
Raw: `results/m2-pointer-observations-20261007.tar.gz`.

A reference accepted into a parked input/effect after preparation must join
the candidate's reference set before commit. This enrollment must serialize
with publication through the existing closed rendezvous; no work may dispatch
against a partial graph. On abort, retain the newly accepted old-layout root
and revert only the candidate's changes. Restoring a pre-prepare root snapshot
would erase that accepted reference. The compiler/runtime must provide the
actual typed enrollment, storage and lifetime argument; the symbolic set in
the diagnostic is not a proposed dispatcher or runtime identifier scheme.

After a successful forward update, switching back maps the **current** objects,
values, references and pending roots through a new correspondence. Restoring
old pointer bytes or a pre-forward scalar snapshot loses new state or exposes
retired storage. Rebinding roots must include unchanged-layout holders outside
the named component, and the relevant quiescent update set must include their
users. This does not expand any function's field-write authority.

### Bounded diagnostic and remaining execution obligation

[Model](../../experiments/m2-busybox-set/switch_references.py) and
[controls](../../experiments/m2-busybox-set/test_switch_references.py) enumerate
5,138 states and 31,259 transitions for four logical objects: two ordinary
objects and two distinct per-CPU instances. Nine initial reference cells
include two global/holder aliases, a two-object cycle, a self reference,
per-CPU field references, a parked interior wait reference and NULL. One
additional root can arrive before preparation, during any rebase subset or
after publication; it is delivered once. Forward and reverse layout edits
move fields and allocate disjoint diagnostic addresses. A mutation after the
forward commit changes retained state before the reverse edit. Every rebase
order and abort point is included; three terminal results cover forward abort,
backward abort and successful forward/back publication.

Controls detect a stale interior offset, omitted alias, coalesced per-CPU
identities, root-snapshot loss, incomplete rebinding and publication before
drain/admission. Another control records changed pointer equality despite a
preserved graph. Eleven controls pass. They assert the model's assumed
completeness and publication premises; they do not discover kernel roots or
establish hardware visibility, actual storage bounds, reference ownership,
unbounded concurrency, semantic equivalence or a compiled switching closure.
This diagnostic changes no production migration/lowering and adds no KVM
execution or source admission. The separately joined global pilot below moves
scoped source compiled/admitted to 55/21,462; complete subsystem/switch tests
remain zero. The real concurrent KVM experiment still requires the
complete subsystem, reference migration and compiled handover runtime.
Raw: `results/m2-switch-references-20261007.tar.gz`.

### Joined source-global pilot (2026-10-07)

U `29770186` supplies the original `do_timer` → `calc_global_load` closure
with its actual initialized source globals. M2 replays the source selection,
five scalar write declarations and saved-BTF fixture types byte-for-byte.
The saved symbol map also matches its published and producer hashes: the
linker uses it only to establish that the source data declaration `jiffies`
aliases the initialized `jiffies_64` definition of the same storage shape.
No native function or object is imported at execution.

The exact object passes fresh canonical four-vCPU stock admission: both source
bodies and driver, 430 analyzed instructions, unchanged 1,000,000 limit,
states 2/28/28. Recorded separate native-source/BPF KVM guests match 1,024
returns and all eight observation words, zero differences. Both source exports
run in each case; each call order has 512 cases. Independent report checks
confirm the clock increment and unchanged active counter on every case.
The linked source globals belong to one isolated fixture instance; no shared
timer, interrupt/scheduler context, SMP ordering or live-object relocation
is proven. In particular, the build-time alias witness is not an inventory
of runtime pointer holders. It supplies neither `R` nor the reference
correspondence required above.

Only this source pilot changes the headline: 53→55 (+2); recorded source total
28 selections/52,032 paired cases. The eleven new reference controls and
208 total host accounting/model tests pass; complete subsystem/switch counts
remain zero. [U scope](../../experiments/u-imports/GLOBAL-LOAD-CLOSURES.md).
Raw: `results/m2-global-load-source-20261007.tar.gz`,
`results/m2-global-load-canonical-20261007.tar.gz`,
`results/m2-switch-references-round-20261007.tar.gz`.

## Joined original load tick and migration lemmas (2026-10-07)

U `f0751fd6` adds the original `calc_global_load_tick` alongside the previously
admitted `do_timer` → `calc_global_load` pair. M2 reproduces the source/data
selection, recorded C++ section/instruction chain and eight write/BTF leaves.
Selected source bitcode, fixture declarations and write records match exactly;
deleted intermediate IR is not claimed equal. The saved data-alias map matches
the pin and producer. The recorded fixture source is read from the archive,
not from the producer's later working edits.

The exact object passes fresh canonical four-vCPU stock admission: all three
source bodies and driver, 16,452 analyzed instructions, unchanged 1,000,000
limit, states 10/763/168. Recorded separate native-source/BPF KVM guests match
1,024 cases with sixteen reported words and zero untouched flags. Independent
report checks cover twelve words per case: current/initial accounting values,
both queue deadlines, unchanged input leaves, final clock and guard. Each
order has 272 first due ticks, 130 nonzero first deltas, 19 negative deltas
and 192 clock wraps; timer-first has 312 second due ticks. The original LOCK
ADD64 stays one atomic RMW in private coherent storage. No scheduler-created
run queue, shared authority, IRQ/SMP ordering or reference migration is proved.

The tick body adds one scoped source function, 55→56/21,462 (0.2609%);
29 source selections retain 53,056 recorded paired cases. Candidate-envelope
counts and zero completed subsystems/switches are unchanged. The
[migration argument](migration-values.md) adds 39 symbolic lemma checks and
five missing-premise counterexamples with manual emitter correspondence, no
KVM or source credit. Four new common-mode accounting controls bring the M2
host suite to 223 passing tests. Python restoration remains 0/82. The full
concurrent experiment still requires complete subsystem and compiled
reference-migration/drain/publication/handover closures.
Raw: `results/m2-load-tick-source-20261007.tar.gz`,
`results/m2-load-tick-canonical-20261007.tar.gz`,
`results/m2-migration-lemmas-20261007.tar.gz`,
`results/m2-tick-migration-lemmas-round-20261007.tar.gz`.


## Joined original load exports (2026-10-07)

U `fbefa687` links original `calc_load_fold_active`, `get_avenrun` and
`calc_load_n` with the repeated tick/timer/average closure. M2 reproduces the
original source/data selection, twelve write leaves and saved-BTF fixture
declarations exactly, and replays the recorded C++ section/instruction chain.
The data-alias witness matches the pin and producer. Archived fixture source
matches its recorded identity; later shared driver edits are not substituted.

Fresh canonical four-vCPU KVM admits the exact object with all six source
bodies and driver: 21,572 analyzed instructions, unchanged 1,000,000 limit,
max states 17 / total 957 / peak 257. The 1,024 recorded separate native-source
and BPF cases match 24 reported words with zero untouched flags. Independent
word review checks 20 values per case, including both folding deltas and
modular export/power arithmetic. Export checks use the reported global
averages; absolute averages remain the separate native/BPF oracle comparison.
All 64 defined shifts and 44 repetition values occur; eight cases per order
require 32 original power-loop iterations. No loop cap or source guard was
added. These are input coverage observations, not exhaustive arithmetic tests.

The three new configured-image bodies are outside the historical BusyBox
trace. Scoped credit moves 56→59/21,462 (0.2749%); 30 selections retain
54,080 paired cases. Candidate-envelope member counts do not change. All
228 M2 host controls pass; restored product Python remains 0/82. The queue,
source globals and guarded export buffer are isolated private instances.
This supplies no scheduler construction, shared-object authority, IRQ/SMP
ordering, reference-holder inventory, migration, quiescence or publication
proof. Complete subsystem/switch counts stay zero; the actual concurrent
switching experiment remains blocked by those compiled closures.

Raw: `results/m2-load-export-source-20261007.tar.gz`,
`results/m2-load-export-canonical-20261007.tar.gz`,
`results/m2-load-export-round-20261007.tar.gz`.

## Assembly leaf and static-call measurement scope (2026-10-07)

The [assembly/binding join](../../experiments/m2-busybox-set/ASSEMBLY-CLOSURES.md)
confirms two more configured assembly bodies in a private scalar closure,
raising scoped source coverage to 75/21,462. It retains 374 compiler binding
nodes and their incomplete target sets. The subsequent typed-field correction
restores missing candidate dependencies for 4,945 roots; only 53 of the earlier
4,998 unavailable-to-unresolved shifts remain, with no caller admission. Current
raw: `results/m2-static-field-correction-20261007.tar.gz`. The compiler
callback envelope and original IR/MC envelope are reported separately in
MILESTONE.md. Neither exact target selection nor population-count leaf
admission supplies runtime quiescence, direct-call publication, callback
rebinding, migration, rollback or self-handover. Complete subsystem admissions,
concurrent KVM switches and two-view executions remain zero. The original
partition and pipe ownership census retain their measured scope; no type is
certified private by this join. Raw:
`results/m2-assembly-bindings-round-20261007.tar.gz`.

## Nested source calls and scheduling-context prerequisites (2026-10-07)

The [assembly-call review](../../experiments/m2-busybox-set/ASSEMBLY-CALL-REVIEW.md)
replays V's committed C++ lowering and repeats canonical stock admission of
a five-body compiler fixture. Separate recorded native/BPF four-vCPU guests
match 2,048 cases and all forty reported words per case. The compiled source
callee performs each counter effect. These artificial bodies add zero
configured Linux admissions.

The original `preempt_schedule_thunk` retry still refuses its unbound clear
direction-flag state at the C ABI boundary. Its real `preempt_schedule`
dependency remains. A compiled scheduling/RCU/drain runtime needs this source
call context and its complete callee/storage/lifetime closure established.
The fixture supplies sequential register/call-effect evidence only; it does
not establish quiescence, whole-call epochs, callback retirement, migration,
view interleaving or direct-patch publication. Complete subsystem admissions,
concurrent migration-and-back tests and two-view tests remain zero. Raw:
`results/m2-assembly-calls-review-20261007.tar.gz`.

## Original module-store prerequisite (2026-10-07)

The [module-store review](../../experiments/m2-busybox-set/MODULE-STORE-REVIEW.md)
qualifies `int3_selftest_callee` in a private32-byte buffer closure, after
committed C++ replay, fresh four-vCPU canonical stock admission and1,024
separate recorded native/BPF pairs. All eight store positions and surrounding
words agree. This raises scoped configured coverage to86/21,462. Its INT3
exception caller, no-op body retention and arbitrary kernel contexts remain
unqualified;47 source-attributed weak aliases add no admission.

The original partition/view and nominal field-user inventories retain their
source scopes. The newly lifted assembly bodies need their own complete
object-domain, field authority and migration-user analysis when included in a
switch. A private buffer store establishes no concurrent ownership, retired
code-reference drain, abstract-state migration or level-3 interleaving proof.
Complete candidate closures and the compiled scheduler/publication/handover
runtime remain open, with zero full concurrent switch or two-view KVM tests.
Raw: `results/m2-module-store-round-20261007.tar.gz`.

## Fill and callback-flow prerequisites (2026-10-07)

The [fill/source-effects review](../../experiments/m2-busybox-set/FILL-SOURCE-EFFECTS-REVIEW.md)
adds `memset_orig` in one private buffer closure, after byte-identical committed
C++ replay, fresh canonical four-vCPU stock admission and complete buffer
checks across1,024 separately recorded native/BPF pairs. The earlier
zero-quotient countdown object still rejects on the canonical stock verifier.
The source-equivalent guard lowering establishes that caller context; it
does not prove arbitrary object access, shared field authority or migration.

The independent callback graph join resolves eight configured roots' indirect
barriers but admits none: seven retain unavailable callees and one has an
unverified closed graph. All permitted targets remain compiled-code
dependencies. Typed callback encoding/dispatch is not live publication or
retirement. For views, task entries still select the task view, object
operations retain their creating implementation, and callbacks retain the
registering version until their complete saved/queued/executing/rearm domain
drains. Every reachable dispatch target must be verified and included in
that binding domain before publication.

A level-3 per-view implementation additionally needs the joint proof of
layout, lock protocol and shared invariants under interleaving; sequential
fill or callback fixtures supply none of those premises. The original
partition and view censuses retain their original-IR scopes. Complete pipe
and compiled switching-runtime closures remain open; complete subsystem,
concurrent migration-and-back and two-view KVM tests remain zero. Raw:
`results/m2-fill-source-effects-round-20261007.tar.gz`.

## Borrowed FIFO storage and inlined layout users (2026-10-07)

The [original FIFO closure](../../experiments/m2-busybox-set/KFIFO-REVIEW.md)
qualifies four source roots in one private producer/consumer context, including
an ordinarily inlined constructor. Source-to-object replay, stock admission
and sequential paired states establish that context only. They discharge no
runtime publication, drain, storage-domain ownership or shared-state premise.

For element size1, let `n = in - out` in source unsigned arithmetic and
`c = mask + 1`. Under the source invariant `0 <= n <= c`, the queued bytes
are `data[(out + i) & mask]`, for `0 <= i < n`. A migration must preserve
this ordered queue, the allowed capacity/element-size observations and every
other observation the actual interface exposes. Copying the descriptor
without discovering its borrowed data referent does not preserve the queue
or establish lifetime. Conversely, a queue-only repacking that changes cursor
values, inactive bytes or pointer identity is allowed only when those
observations are proved hidden from every source user. The fixture observes
those additional values; its passing sequence is not such a hiding proof.

The type update domain therefore includes the descriptor, complete backing
span, retained aliases and all functions/frames that use either layout or
operation binding. An erased `void *` BTF field is not a proof of that domain.
The constructor's cloned layout operations belong to the containing function
and its in-flight frame: a separate function name in the source census is not
a separate loaded retirement unit. Any affected call must drain or have a
verified continuation translation preserving both partial-copy progress and
borrowed references before a layout publication; restart must not repeat a
cursor advance or a consumed operation. A valid continuation translation
does not itself prove the update reaches quiescence in finite time.

Task-view changes still leave existing object operations bound to the object's
creating implementation. Registered callbacks retain their registering
version until their complete domain drains. A private FIFO implementation
requires complete level-2 reachability; any shared descriptor/backing storage
used concurrently by different versions requires the level-3 joint layout,
locking and interleaving invariant, alongside the switching obligations.
Sequential source fixtures establish neither condition. Complete subsystem
and compiled runtime closures remain open, with zero full concurrent switch
or two-view KVM tests. Raw:`results/m2-kfifo-round-20261007.tar.gz`.

## Allocation and address facts during migration (2026-10-07)

The [original copy/fill closure](../../experiments/m2-busybox-set/COPY-REVIEW.md)
adds the original copy leaf in a private caller context. Both source bodies
remain compiled subprograms. A fresh canonical load succeeds; that image's
syscall test-run operation returns `-EOPNOTSUPP`, so differential execution
uses the separately identified existing test image. No full subsystem,
concurrent migration or view switch is inferred from these sequential states.

The test exposes an allocation obligation relevant to migration: an LLVM or
BTF alignment declaration is not itself a guarantee about a live allocation.
The earlier non-mmapable BPF backing did not satisfy its fixture's requested
alignment. The admitted fixture obtains actual page-aligned mmapable storage,
and its libbpf observer checks that allocation. A generated migration must
similarly satisfy the destination representation's real allocation, extent
and lifetime requirements before publishing any reference to it. Typed field
declarations alone neither allocate memory nor establish the live referent.

Address projections passed to private compiled callees are exact facts about
their actual pointer values. Reallocating/rebasing an object requires deriving
those facts from its new references; cached low address bits cannot be copied
from the old base. The abstraction must retain every permitted pointer/address
observation or prove that the interface hides it. Any alignment-dependent
source path, overlapping range or fault/exception behavior remains a separate
source-semantic obligation. The copy fixture tests disjoint buffers and cannot
discharge those obligations for kernel callers or migrations.

A suspended copy's continuation includes the original operation identity,
completed byte progress, remaining count, source/destination referents and
source ordering obligations. After rebase, each cursor must represent the
same logical offset in a valid destination domain. Restarting the entire copy
instead of preserving progress can repeat an externally observed write, and
neither a scalar recurrence identity nor a passing private buffer test permits
that replay. Live aliases, layout users, source bindings and callbacks in all
views still participate in the complete drain or verified continuation
translation. Level-2 reachability and level-3 common-layout/synchronization
interleaving remain unproved premises. Existing34 conditional model queries
and23 missing-premise controls are unchanged.

The complete compiled allocation, publication, quiescence and handover
closures remain required for updating the runtime's own dependencies. The
private copy/fill leaf supplies none of those closures; complete switch and
two-view KVM tests remain zero. Raw:`results/m2-copy-round-20261007.tar.gz`.

## Record boundaries during migration (2026-10-07)

The [original record FIFO closure](../../experiments/m2-busybox-set/FIFO-RECORD-REVIEW.md)
adds sequential private source evidence, not a compiled migration or drain.
Its abstraction distinguishes a queued empty payload from an empty queue:
the former still owns a record header. A consuming truncated read removes
the entire record after copying its prefix; a peek removes nothing and a skip
removes the whole record. Migration must preserve those operation meanings,
the ordered payload sequence and every permitted header, cursor, inactive
backing and reference observation. A header-format change cannot reinterpret
live old bytes under the new representation without a verified translation.

A suspended record copy therefore retains the operation identity, record
boundary, completed payload progress, referents and whether consumption has
already committed. Restart cannot advance the cursor twice, drop the uncopied
part of a pending operation or turn a queued zero-length record into absence.
The logical queue alone is sufficient only if the actual interface hides all
other representation observations. Sequential constructor/consumer fixtures
prove neither that hiding condition nor concurrent header/payload publication.
The tighter32-byte byte-FIFO context also grants no general borrowed extent
or storage-domain proof; its16-byte control still rejects.

Task-entry view selection, existing object-owned operation bindings and
registering-version callbacks retain their previous obligations. Private
record layouts require complete level-2 domain ownership; shared descriptors
or backing require the level-3 common-layout, synchronization and invariant
proof under interleaving, in addition to migration and whole-call quiescence.
Runtime allocation, drain, publication, inverse effects and independent
handover closures remain open. The34 conditional model queries and23
missing-premise controls are unchanged; full switch/two-view KVM tests remain
zero. Raw:`results/m2-fifo-record-round-20261007.tar.gz`.

## Linear outputs and computational assembly callers (2026-10-07)

The [linear FIFO closure](../../experiments/m2-busybox-set/LINEAR-SHA-REVIEW.md)
exposes two additional migration observations. Ordinary byte-linear output
writes `out & mask`, including for an empty queue; record-linear output leaves
its optional tail unchanged when empty and otherwise writes unmasked
`out + header_bytes`. Returning the same length while masking the latter or
introducing an empty-tail write changes source behavior. The fixture observes
the integer tail without dereferencing it; it grants no contiguous pointer
or referent authority beyond the source protocol. A migration that repacks
the ring must preserve these permitted observations or prove their complete
users hidden/translated, alongside record boundaries and operation progress.

The original SHA-NI computational leaf also passes a private buffer context.
This supplies no admission or switching premise for its source wrapper's FPU
acquisition/release, current-CPU state, fallback closure or execution context.
Implicit machine context and suspended frames must be included in complete
user discovery and drain; nominal BTF field inventories cannot exclude them.
The private source count in the fixture is an admission context, not an
assumption permitting other source callers to discard their branches.

Task entries retain task-view selection, existing objects retain their own
operation implementations and callbacks retain their registering versions.
Whole-domain ownership for level2 and the joint layout/synchronization/
invariant proof under interleaving for level3 remain required. Neither leaf
result supplies compiled publication, quiescence, migration, rollback or
independent runtime handover. Existing34 conditional model queries and23
missing-premise controls are unchanged; full switch/two-view KVM tests remain
zero. Raw:`results/m2-linear-sha-round-20261007.tar.gz`.
