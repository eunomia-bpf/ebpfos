# Switching: conditional transition preservation

This is an abstract safety argument for the eager switching sequence in
[component-switching.md](component-switching.md). It applies to arbitrarily
many frames, binding locations and finite accepted-input histories under the
premises below. It is not a proof of the compiled runtime, a formalization of
the Cordis extension, a hardware memory-model proof, a liveness theorem or a
KVM switching result. Complete subsystem admissions and switches remain zero.

## State and premises

An epoch selects a consistent graph of code, reference locations and one
layout-version plan for each affected type and ownership domain. Shared types
have one system-wide live version; private types have one in each proven
private domain. Different types have different BTF hashes; an epoch label
denotes a graph selection, not equality of those hashes or of all task views.
Let `G` include every affected implementation, inlined owner, layout user,
continuation, code/address holder and dependency that must move together.

The specification records active execution segments and their entry epochs,
the selected versions at every binding/layout location, accepted inputs,
pending continuations and completed observable output occurrences. These are
ghost descriptions of executions and source progress, not runtime per-call
counters, lookup tables, pointer handles or added version checks. Steady-state
calls remain directly bound.

The kernel-view extension adds ghost maps `V(task)` (task view),
`B(view, entry)` (task-entry code selection), `O(object)` (object-operation
code selection), `D(object)` (ownership domain), `L(domain, type)` (layout)
and `C(effect)` (registered callback selection). Task entries select
`B(V(task), entry)`; object operations select `O(object)` regardless of the
receiving task's view; callbacks select the version of the frame that
registered them. That frame may itself be executing another view's passed
object, so the registering version is not necessarily the task's current
view. A taskless unregistered entry uses the default view instead.

These are specification maps for source dispatch and ownership. An object
operation uses Linux's existing operation binding, not a new lookup on
ordinary direct calls. A frame retains its selected dependency graph until
return or a certified transferable restart. Objects and effects can outlive
their creating task or its view selection; code retirement quantifies over
all their holders across every task view. The type/ownership census supplies
positive candidates only, not the complete populations assumed here.

Assume these implementation obligations:

1. **Complete reachability and context accounting.** `G` and its holders are
   exhaustive, including inlined owners, task stacks, saved registers,
   interrupt/NMI frames, parked continuations and device/DMA-held references
   or operations. CPU quiescence alone does not drain deferred work or a device.
   An execution sample or
   absence of debug metadata cannot establish this premise. Source contexts
   and allowed boundaries are established; opaque machine effects remain
   unresolved. The current partial censuses do not discharge this premise.
2. **A real admission boundary and drain.** Closing affected admission prevents
   every new segment from entering `G`. Existing segments may finish or park
   at certified source wait/re-entry boundaries. Before changing any shared
   binding or layout, no old segment can execute or resume through `G`.
   Unaffected work cannot mutate or interpret affected state during preparation.
   A wait frame is absent only after its full transferable continuation is
   represented, with its completed progress and registration intact.
3. **Verified, consistent preparation.** The replacement's complete closure,
   migrations, inverses, restart entries and handover are stock-admitted in
   their actual contexts. Every link has its declared signature/context and
   expected type version; no external native implementation closes a callee.
   All live objects/references are known, every required binding is patched,
   and migration preserves the contract's abstract state. The scalar and
   reference arguments are separate premises, not consequences of this model.
4. **Publication and retirement visibility.** Admission stays closed through
   partial preparation. Release exposes a complete consistent graph and the
   same instruction/data selection on every CPU/context. No old code/data
   reference remains before retirement. This requires an implemented compiled
   rendezvous and KOperation publication argument, currently absent.
5. **Serialized observable progress and arrivals.** Each source operation has
   one execution owner at a time; its observable steps linearize with progress.
   Accepting an external occurrence appends it exactly once to stable parking
   storage. Concurrent arrivals linearize rather than overwriting a shared
   queue snapshot. Storage retains accepted inputs under the source's resource
   semantics. That queue's layout/code and synchronization are outside the
   affected set, or participate in a separately justified complete update.
6. **Separated undo and independent handover.** Unpublished update-owned
   changes have total inverses/journals. Undo preserves accepted arrivals and
   completed old progress. Its rollback state is the quiescent state after
   drain, not a pre-close snapshot: old segments may commit effects while
   draining. The handover closure has no executable/layout
   dependency on anything it is replacing and has its resources prepared.
   Callback/work/IRQ registration races obey these same boundaries. These
   effect inverses and separation facts are not established by a BTF name.
7. **View bindings and ownership domains.** Task-view changes require task
   quiescence and leave existing object and callback selections unchanged.
   Private-domain migration closes and drains every object/layout user,
   including other-view callers and taskless registered callbacks. Shared
   layout/implementation updates cover all views. A code instance shared
   between views has the same direct bindings and layout assumptions; if
   those differ, separately linked instances are required. Per-view names
   alone cannot permit concurrent layouts on one shared object.
8. **Level-3 interleaving, in addition to switching.** Independently admitted
   or separately correct implementations are insufficient for concurrent
   use of shared global objects. Both variants must obey the same layout,
   synchronization/lock protocol and common invariant `I`; every permitted
   instruction/effect interleaving must preserve `I` and refine the source
   observable behavior, including operation multiplicity. The current
   default is one shared implementation for all views. This obligation is
   not discharged by the single-epoch switching argument or private scalar
   migration tests.

Failure of a premise leaves the corresponding update unsupported. The source
kernel's ordinary execution is not rejected by this conditional argument.

The field-dispatch extension additionally assumes exhaustive target discovery
and compatible BTF prototypes, type versions and execution contexts. Every
reachable pointer cell selects a member of its published dispatch set, and
every member's complete compiled closure is admitted. Source stores selecting
existing members obey their original synchronization. Publication introducing
new callable values drains the affected code/dispatch/layout users and exposes
the new cells and target set together. All copied, saved and registered holders
are included before removing a target. These premises are not derived from
debug scopes, candidate symbol inventories or the symbolic checks below.

## Transition system

| Transition | Guard | Change |
| --- | --- | --- |
| Enter/resume | Admission open; complete selected graph | Start a segment in the current epoch; resume the saved source progress |
| Source step | One active owner; selected graph unchanged | Perform the source effect once and advance that operation's progress |
| Return/park | Source return or certified transferable wait boundary | Remove the active segment; retain wait progress/registration if parked |
| Close | Epoch open | Stop new affected entry; keep the old graph intact while old segments drain |
| Prepare/patch | Admission closed and every old segment absent | Stage migration, bindings, references and layout plans; partial preparation stays unavailable |
| Accept arrival | Valid external occurrence; stable synchronized parking storage | Append the occurrence to pending input in its linearization order |
| Abort | Update not committed | Restore old state/graph and discard the unpublished candidate, preserving current pending input and completed progress |
| Commit/release | Complete verified graph and state; no old affected segment/reference; instruction/data publication synchronized on all affected CPUs | Select the new domain epoch and release parked work |
| Reverse update | Current epoch open | Apply the same close/drain/prepare sequence to current state; no stale snapshot restoration |
| Fork / exec selection | Source inheritance or selected admitted entry graph | Inherit the parent's view, or select an explicit exec view; no implicit object retagging |
| Change task view | Task quiescent; replacement entry graph admitted and published | Change only `V(task)`; other tasks, `O`, `D`, `L` and `C` retain their bindings |
| Enter object operation | Object binding and full dependency/layout graph live and admitted | Select `O(object)` and its ownership domain even for another-view task |
| Register / enter callback | Source registration owns a live selected implementation | Capture that frame's version in `C(effect)`; taskless callback dispatch retains it |
| Migrate private domain | Complete domain-user drain, typed abstract-state preservation and effect/reference rebind | Change affected `O` and `L` together; preserve unrelated domains and task views |

The source step is an abstract linearization point, not permission to turn
multiple kernel instructions into a trusted atomic primitive. Its actual
source lock/atomic/wait semantics need their own compiled proof. CPU visibility
is similarly a premise; sequential transitions do not establish weak-memory
ordering, text-patch safety or IRQ/NMI exclusion.

## Concurrent views and the level-3 obligation

Changing `V(task)` cannot invalidate another task's entry binding, an existing
object's implementation or a registered callback. Domain drain excludes all
active users of that domain, rather than just the creating task. Consequently
partial domain migration has no observer under the complete-user premise.
Publication selects all affected object operations, layouts and code links
together; unrelated domain selections remain unchanged. Rollback restores
only update-owned draft bindings and representation from the post-drain
checkpoint, preserving unrelated-view progress and accepted input. These
are additional induction cases of the same close/drain/publish protocol.

For shared state, let each allowed concrete step of either variant preserve
the common invariant under the joint context: `I(s) => I(step_A(s))` and
`I(s) => I(step_B(s))`. Induction preserves `I` along every finite mixed
sequence, **if those premises have actually been proved**. Source refinement
and correct synchronization are additional obligations; invariance alone
does not imply equal results or absence of lost operations. Two increment
implementations correct in isolation can lose one increment if their
read/modify/write sequences interleave without common synchronization.
Their individually checked memory accesses do not supply the missing joint
protocol. No current Linux-variant pair has this interleaving proof.

The symbolic model checks view/map updates and a two-order composition lemma
under the joint-invariant premise. It does not model the actual Linux memory
model or prove that the premise holds. Frame, object and callback maps remain
ghost state; source context/ownership and compiled publication are separate
unfulfilled obligations. The older bounded single-epoch models remain scoped
to that protocol; they are not concurrent-kernel-view tests.

## Invariants and induction over finite traces

### Field-dispatch publication

Let `F` be the target set for one typed field in one published domain,
`P(c)` the pointer value in a live cell, and `A(f)` admission of a target's
complete context-compatible closure. Assume every live cell has `P(c) in F`
and every member of `F` satisfies `A`. A call selecting a live non-null cell
then selects an admitted target. Null handling remains the source's behavior;
this abstract membership argument creates no runtime validation.

Adding an admitted target `f` to `F` and storing it into a cell preserves
membership for that cell and all other live cells. The published program
closure includes every candidate, not only the target observed in a test.
While the coupled update is partial, complete admission closure and drain
exclude all affected observers. Release exposes the complete new graph.
Abort discards the unpublished extension and restores update-owned pointer
changes together, preserving unrelated source progress and pending input.
Removing a target without removing/rebinding every live holder breaks this
invariant; task quiescence alone does not discover those holders.

The checks add four conditional UNSAT lemmas and three SAT controls: storing
a value before its dispatch is published, adding an unverified target and
removing a target still held by a live object. Membership and admission are
ghost sets over function identities, not an implementation encoding. Prototype
agreement, source pointer/value-flow completeness, source update synchronization,
whole-call epochs, domain selection and weak-memory publication remain separate
premises. The model proves neither a compiler dispatch implementation nor the
actual Linux target population. Raw:
`results/m2-dispatch-switching-20261007.tar.gz`.

### Whole-call epochs

Whenever a segment is active, its entry epoch equals the selected binding and
layout plan of every dependency it can execute. Entry/resume establishes this
from the complete released graph. Source steps and preemption preserve it
because the selected graph is unchanged. Return/park removes a segment and
does not invalidate another segment's epoch. Closing admission changes no
binding and allows the old graph to drain.

Preparation and individual patches require all old segments absent and all
new affected entries closed. Thus a partially patched graph has no observer.
Commit also occurs with no active affected segment. Once the complete new
graph is selected and synchronized, entry/resume establishes the invariant
for the new epoch. Induction over these transitions proves that no active
segment sees a torn graph. Source waits delimit segments; an operation may
continue in a later epoch only with its saved logical progress preserved.

This is a safety induction for arbitrary finite traces and frame populations.
It assumes complete frame discovery and correct drain. It does not prove that
a task eventually reaches a boundary, that an NMI can be parked, or that
closing admission cannot deadlock the handover. A zero active-frame sample
on one CPU is compatible with a suspended old task on another.

### Accepted input and observable output

For every accepted occurrence, retain exactly one disposition: pending,
owned by one active/parked operation, or completed. Acceptance adds one pending
occurrence; starting or finishing source work transfers its disposition,
never deletes its identity. Preparation does not execute candidate source
work. Migration preserves dispositions and source progress through its
abstract-state premise. Abort restores update-owned state, leaving the current
pending history intact. Commit changes representation/bindings, not the
accepted histories or completed output.

For a single operation, let `p` be the next source effect position, initially
zero. Every previously emitted occurrence `(operation, q)` has `q < p`. A
source step emits `(operation, p)` and increases `p` by one. The next occurrence
is fresh; earlier occurrences still satisfy the invariant. Parking saves
`p`, and resumption restores that exact value. Restarting at zero after
emitting position zero violates freshness. A reverse migration likewise
preserves the **current** `p`, rather than a snapshot taken before new work ran.
Induction gives uniqueness and preservation of completed output occurrences.

These ghost occurrence identifiers do not add counters to ordinary calls.
They describe source operations and their observable progress. The proof
requires single ownership and linearized effects; it does not establish them
for a racy or incorrectly lowered source primitive. Prefix preservation does
not prove eventual delivery: an occurrence can remain pending forever unless
scheduling, wakeup and resource progress are proved separately.

Occurrence preservation is not equality of result values to native Linux.
Faithful lowering and each variant's refinement of the source contract remain
separate obligations. The required KVM differential test must compare the
actual output values and state as well as operation multiplicities; this
abstract argument supplies no replacement for that oracle.

### Retirement and switching the switch

Retirement excludes live code/data holders and future old-code producers;
the handover must also be independent of the code being changed. The timer
example below makes the holder and producer premises explicit.

### Queued effects, saved callbacks and rearm

For a callback-bearing source object, distinguish its queue membership `Q`,
its registration selection `C`, and executing/suspended holders `H` with
saved callable selections `S`. These are specification populations, not
runtime per-call counters. Pending occurrence/order state remains distinct
from the code address in the object's callback field.

The source expiry step transfers a selected occurrence out of `Q` into `H`
and captures `S = C` before invoking it. Subsequent changes to the stored
field do not alter that saved selection. Thus retirement quantifies over
both queued registrations and executing/suspended holders; `Q = empty`
does not imply absence of an old-code holder. Linux's pinned `expire_timers`
detaches the timer and saves its function locally before calling it.

A synchronized delete additionally leaves future producers as an obligation.
The pinned `timer_delete_sync` contract explicitly requires prevention of
concurrent restart. A producer which remains runnable can rearm the old
target after delete returns. Closing/draining or parking every affected
producer, including timer/work cycles, is required before retirement;
register/remove names or an empty queue snapshot cannot establish this.
Source shutdown-and-ignore behavior is not temporary switch parking.

At publication, assume complete holder/producer discovery, correct source
synchronization and context, whole-call drain and typed abstract-state
preservation. Rebinding a pending registration changes its selected code
without deleting or duplicating its accepted occurrence or changing its
source deadline/progress. Active saved holders drain first. Abort uses the
post-drain state and retains completed callback output and accepted arrivals;
it never treats unregister as undo of an already completed source action.
The obligation includes other-view object operations and taskless callbacks
bound to their registering version. Shared variants retain the separate
level-3 joint-interleaving premise.

Two added conditional assignment queries check saved-version capture and
pending-order preservation. Two SAT controls exhibit an executing old
callback after queue detach, and a rearmed old target after synchronized
delete with an open producer. These abstract states are allowed by the
pinned source contracts, not observed KVM failures. They establish no Linux
queue implementation, memory-ordering proof, liveness or compiled runtime.

### Complete retirement and independent handover

Complete rebind plus absent old frames excludes executable references to the
retired epoch. The reference-graph premise separately excludes old data
references, including external aliases and address-bearing values. Rebinding
only known initializer slots does not discharge that premise.

The handover's full dependency/layout set is disjoint from what it replaces.
Consequently the handover cannot execute a changing dependency while preparing
its replacement. A cycle joins the update set or requires an independent
admitted handover; this argument does not manufacture one. The runtime,
scheduler, allocator and verifier/JIT receive no special native exemption.

## Symbolic checks and counterexamples

The [test script](../../experiments/m2-busybox-set/check-switching-lemmas.py)
checks negated pointwise preservation formulas over integer-indexed arrays
and arbitrary finite sequences, rather than enumerating a fixed number of
tasks, slots or events. The output-freshness query instantiates the progress
invariant universally over effect positions. The trace induction and the
disposition/conservation argument above are written reasoning; the script
does not encode or mechanically prove the entire transition system.

The original Z3 5.1.0 run returned **16 UNSAT lemma queries and ten SAT
missing-premise controls**.
The controls expose early callee patching, partial graph release, a new layout
with an old reader, CPU-only frame sampling, stale arrival rollback, concurrent
arrival overwrite, wait replay, stale reverse progress, unsynchronized
instruction views and a handover that calls its changed dependency. The stale
progress control also explains why an abort cannot rewind old work completed
during drain. Raw
SMT-LIB, results, models and exact script snapshot:
`results/m2-switching-preservation-20261007.tar.gz`.

The kernel-view extension returns **28 UNSAT conditional lemma queries and
18 SAT missing-premise controls** (including the original queries). New
controls cover nonquiescent task-entry changes, object retagging from a
receiving task, callbacks incorrectly using the default view, task-only
drain/retirement missing other-view object frames and live object/callback
holders, shared code-site patching and lost interleaved increments. New raw
SMT-LIB, models, exact script and summary:
`results/m2-switching-views-20261007.tar.gz`. Zero KVM runs/admissions result.

With field-dispatch publication, the preceding script returned **32 UNSAT
conditional lemma queries and 21 SAT missing-premise controls**. Separating
queued effects, saved callback holders and open rearm producers brings the
current script to **34 UNSAT conditional queries and 23 SAT missing-premise
controls**. These host checks add zero KVM runs or source admissions.
Raw: `results/m2-effect-lifecycle-switching-20261007.tar.gz`, with pinned
timer source excerpts, exact script, SMT-LIB queries and counterexample models.

```sh
python3 experiments/m2-busybox-set/check-switching-lemmas.py \
  --z3-python /path/to/installed/z3/package/root \
  --out results/m2-switching-preservation-recheck
```

The solver and its array/sequence semantics are trusted here; no independently
checked proof certificate is provided. Each UNSAT formula is universally
valid under its supplied premises. That statement does not discharge complete
`G`/holder discovery, typed migration and abstract-state equality, actual
serialized arrival recording, compiled drain/publication/inverses/handover,
hardware visibility or progress. There is no new KVM run or source admission,
and no generally handled switching idiom. The required concurrent four-vCPU
complete-subsystem migration-and-back experiment remains unexecuted.

The [nested assembly-call review](../../experiments/m2-busybox-set/ASSEMBLY-CALL-REVIEW.md)
adds sequential five-body compiler-fixture evidence, with zero configured
Linux admissions or switching premises discharged. The original scheduling
thunk still refuses the unbound clear-direction-flag C ABI contract; its
source scheduler dependency remains open. Actual source call contexts,
current-CPU storage, scheduler closure and lifetime/progress are required
when refining `Drain` to compiled code. The fixture counter is outside that
refinement. The 34 conditional queries and 23 missing-premise controls above
are unchanged; no new proof or switching KVM execution is claimed.

The [original module-store closure](../../experiments/m2-busybox-set/MODULE-STORE-REVIEW.md)
adds one configured assembly root in a private buffer context. It preserves
the observed single write and surrounding state across1,024 separate
native/BPF cases. It does not discharge the model's complete user/holder
discovery, concurrent drain, migration, publication or interleaving premises.
The existing nominal IR/BTF inventories omit these assembly access semantics;
their inclusion requires a complete typed use analysis. Solver query/control
counts and full switching/view KVM test counts are unchanged.

The [original fill/callback join](../../experiments/m2-busybox-set/FILL-SOURCE-EFFECTS-REVIEW.md)
adds one private buffer root and retains every newly resolved callback target
as a compiled closure dependency. It supplies no implementation of `Drain`,
publication, migration, inverse effects or independent handover. The model's
task-view entry, object-operation and registering-callback bindings require
complete holder discovery and version-consistent dispatch; a closed compiler
target set alone does not discharge that obligation. Level-3 concurrent
views still require the joint shared-layout/lock/invariant interleaving
premise in addition to switching preservation. The34 conditional queries and
23 missing-premise controls are unchanged, and no full concurrent switch or
two-view KVM test is claimed.

The [borrowed FIFO closure](../../experiments/m2-busybox-set/KFIFO-REVIEW.md)
supplies one additional concrete obligation for `alpha` and the reference
graph: retain the ordered occupied ring bytes, capacity/element-size and all
other permitted cursor, storage and pointer observations. Its erased backing
pointer needs a complete storage-domain proof. Inlined constructor users and
their containing frames belong to the update set; surviving debug scopes do
not provide a distinct loaded retirement unit. A resumed partial copy must
retain its operation identity, progress and referent without a repeated
cursor effect. Continuation correctness is separate from finite update
progress. Level-2 domain closure and level-3 joint interleaving remain supplied
premises, alongside task/object/registering-callback bindings. The sequential
private KVM result discharges none of these premises; the34 conditional
queries and23 missing-premise controls are unchanged.

The [original copy closure](../../experiments/m2-busybox-set/COPY-REVIEW.md)
adds an allocation/address obligation to consistent preparation. Every
destination representation needs an actual allocation satisfying its extent,
alignment and lifetime; a declared alignment does not supply that premise.
Rebased pointer projections are computed from the new references, and `alpha`
must preserve all permitted address observations. A translated partial copy
keeps its operation identity, completed progress, logical cursor offsets,
remaining count, referents and ordering without repeating observable writes.
Disjoint private buffers do not prove overlapping, faulting or shared access
semantics. These are additional concrete premises of the existing argument,
not new executed migration/model queries. Whole-domain/view binding and
level-3 interleaving obligations still apply; the34 conditional checks and23
missing-premise controls remain unchanged.

The [record FIFO review](../../experiments/m2-busybox-set/FIFO-RECORD-REVIEW.md)
refines the concrete premises of `alpha`: preserve ordered whole records,
including zero-length payloads, and every permitted header/cursor/backing/
reference observation. Truncated consuming reads commit removal of a whole
record; peeks do not and skips do. A translated pending operation preserves
its identity, record boundary, payload-copy progress and consumption status,
without a duplicated cursor effect or lost operation. Header-layout changes
require verified representation translation before publication. These source
semantics do not establish concurrent header/payload visibility, complete
borrowed-storage reachability or drain. Task/object/registering-callback
bindings and the level-3 joint layout/synchronization/interleaving premise
still apply. No new model query or compiled migration is executed; the34
conditional queries/23 missing-premise controls and zero full switching/view
KVM tests are unchanged.

The [linear FIFO and SHA-NI review](../../experiments/m2-busybox-set/LINEAR-SHA-REVIEW.md)
adds concrete interface/context obligations to the supplied premises.
`alpha` preserves permitted unmasked record tails and the absence of an
empty-tail write, not merely returned lengths and queued payloads. A borrowed
tail integer establishes no physical referent or lifetime. The update user
set and `Drain` include source callers' FPU/current-CPU ownership and affected
suspended frames; a scalar computational assembly leaf establishes none of
their context premises. Task/object/registering-callback bindings and the
level-3 joint interleaving obligation still apply. No new query or compiled
switch is executed; the34 conditional checks/23 missing-premise controls and
zero complete switching/view KVM tests are unchanged.
