# Scoped live replacement in Lean 4

A self-contained Lean 4 development about running systems with concurrent,
scoped code versions and direct shared-memory access. The general definitions
and theorems are in `Core/`, with no dependency on any instance. The
application source map is in `Instances/EBPFOS/`; the second, in-process
shared-memory instance is in `Instances/PluginHost/`. The storage-and-message
instance is in `Instances/RollingUpgrade/`; executable native illustrations
are in `Instances/Examples/`.

This directory can be copied into its own repository unchanged under the MIT
License ([LICENSE](LICENSE)): downstream MIT projects may copy and adapt the
`Core/` modules directly. It requires only the pinned Lean toolchain; it has no
dependency on parent files, kernel sources, Python tools or downloaded proof
libraries.

Build with Lean 4.19.0, without third-party proof libraries or project axioms:

```sh
lake build --wfail
# or: make check
```

The toolchain is installed under `/workspaces/elan`; the release was fetched
from Lean's GitHub release because elan's release-server TLS connection failed.

## Paper abstract: four concurrent-model claims

The current paper-facing entry point is [Core/PaperClaims.lean](Core/PaperClaims.lean).
It composes the existing captured selector, migrating logical-thread scheduler,
one shared TSO memory and prepared switch controller. A commit updates the
controller bindings and selector rule in the same model step. Active/queued
tasks retain their original captures. All proof premises are explicit; none
adds a production check. The implementation dependencies are trusted as stated
in the [four-row paper mapping](mapping.md#paper-abstract-four-claims).

| Abstract claim | Top-level theorem | Supplied proof premises |
|---|---|---|
| One configuration per logical operation | `PaperClaims.claim_1_configuration` | `wf`, `linked`, `history` |
| Each scope behaves as its own system | `PaperClaims.claim_2_scope_system` | `wf`, `linked`, `history`, `footprint`; declared `regions` |
| Other scopes are reached only through declared shared data | `PaperClaims.claim_3_shared_only` | `wf`, `linked`, `history`, `footprint`; declared `regions` |
| Atomic switching and retained rollback | `PaperClaims.claim_4_atomic_rollback` | `wf`, `linked`, `history`, `disjoint`, `current`, `found`, `pending`, `prepared`, `inverse`, `retained` |

The scope view is an execution of the original TSO machine over that scope's
private and declared shared addresses, with forwarded reads and physical CPU
FIFOs preserved. All of the scope's own memory observations are retained;
foreign shared effects are environment observations. Footprints are static or
mixed-trust component/environment contracts. Each work observation's scope is
derived from the actual pre-step captured logical owner (global outside a
captured operation); it is not a supplied event-attribution function.
Rollback restores saved bindings
after independent foreign patches and retains the current shared memory,
buffers, logical contexts, active/queued work and origins. It requires a
prepared retained inverse; it does not promise arbitrary-controller progress
or rewind data/I/O. Hardware/JIT/compiler/loader/verifier-C correctness,
allocator/root discovery and translation validation are outside this task.

Progress (2026-10-28):

| Step | Checked statement or remaining work |
|---|---|
| 1 | Definitions: components, versions, global/process/object scopes, finite link journals and saved inverses, operation boundaries, direct shared-memory commands, arbitrary component bodies and interleaved threads. |
| 2 | Defined: exact observable trace equivalence to the fixed-configuration machine, including scope, provider and memory results; infinite-run consistency also stated. |
| 3 | Defined: source write authority, observation-preserving shared-effect independence, coexistence certificates, fixed object bindings, operation-boundary publication, dependency snapshots and quiescent code retirement. `WellFormed` is an initial invariant, not a step premise. |
| 4 | Proved: core preservation, scope isolation, finite and infinite soundness, write confinement; layout soundness for bijective address changes at a quiescent epoch, direct relocated loads/stores, and exact inverse migration. |
| 5 | Proved: exact patch rollback; accumulator recovery across arbitrary independent foreign steps; scoped registry preservation, dependency ordering, fixed resolution throughout an installation episode and refusal of stale preparation; joint thread/registry soundness. |
| 6 | The [rule/check map](Instances/EBPFOS/README.md) lists current checks and unmet obligations. Examples include a tenant-scoped shared-memory plugin, an unsafe switch and the safe call boundary. The [formal workflow](../.github/workflows/formal.yml) runs `lake build --wfail`. |

`Step` deliberately allows unsafe switches. `AdmissibleStep` restricts
that relation; the reference machine resolves from a snapshot
for the entire operation. An operation can take any number of memory steps;
operations on different threads remain interleaved. The snapshots and thread
maps describe execution history, not added runtime lookups or counters.

That original calculus uses sequentially consistent command interleavings.
The current PaperClaims entry point above uses the existing TSO shared-memory
and migrating-thread model. Neither is a formalization of Linux, LLVM, the
verifier C implementation or hardware correctness.
A successful `lake build` checks mathematical proofs, not kernel execution.

The core proof (`Soundness.lean`) derives the fixed-view simulation from the
initial invariant and patch/stack conditions. It does not take consistency
as a premise. Shared-effect commutation protects coexistence; it is not needed
to reorder memory steps in this theorem, since their order is retained.

The layout extension (`Layout.lean`) proves transport through a bijection on
addresses. Its command lemma shows the transported update is a raw physical
load/store, with identical results. Layout epochs require all threads to be
outside operations and install relocated code together with memory. This is
an extension for field relocation, not a proof of the BTF migration generator.
General added/deleted-field and width-change generators, selective per-type
epochs and first-access migration remain open; the retained-state/default-field
instance in `Transfer.lean` is checked. Object method/layout lifetime and code retention now
have a separate creation/draining extension in `Core/Objects.lean`; physical
allocation, byte initialization and allocator reuse still need instance proofs. Core object
bindings are fixed for the modeled object lifetime.

Cordis connection: [arXiv 2608.25512](https://arxiv.org/pdf/2608.25512),
Sections 4.1–4.3, especially Theorems 68, 70 and 71, was read from the PDF.
`Recovery.lean` supplies the inverse-accumulator argument and proves its
independence premise for disjoint finite journals. `Lifecycle.lean` extends
dependency views with scopes: preparing leases can become stale, active and
unloading leases pin their dependency keys, and stale preparation cannot
iterate or activate. Private preparation aborts without changing bindings;
applied effects use `episode_recovery`. This is a scoped journal fragment,
not a transcription of all nine Cordis rules or its instantiation tree.
`System.lean` couples the thread machine and dependency registry through one
binding table and proves joint soundness and preservation.

Recovery is conditional on inverse correctness and independence; the concrete
patch lemmas discharge both for disjoint key journals, including duplicate
writes within one journal. Conflicting/entangled journals require additional
commutation proofs and are not silently admitted. Ordering is a safety result:
providers are present at begin and cannot withdraw a depended-on key while
an active/unloading consumer remains. No fairness, termination of arbitrary unloading, serializability or confluence theorem is claimed; scheduled controller progress is proved separately.

The implementation mapping exposed a required distinction: `Body` and the
write-authority certificate carry the source function/entry as well as the
component version. Being grouped in a component grants no additional writes.
`active_code_resident` and `object_binding_execution` also make code retention
and fixed extant-object binding explicit proved statements.

## Proof entry points

| File | Main checked statements |
|---|---|
| [Soundness.lean](Core/Soundness.lean) | `preservation`, `core_soundness`, `static_soundness`, `infinite_soundness`, `scope_isolation`, `write_confinement`, `active_code_resident`, `object_binding_execution` |
| [Layout.lean](Core/Layout.lean) | `direct_memory`, `migration_preserves_state`, `migration_exact_inverse`, `layout_soundness` |
| [Recovery.lean](Core/Recovery.lean) | `patch_exact`, `inverse_commutes`, `recovery_exactness`, `episode_recovery`, `patch_episode_step`, `rollback_keeps_data` |
| [Lifecycle.lean](Core/Lifecycle.lean) | `registry_preservation`, `begin_ordering`, `withdrawal_ordering`, `resolution_coherence`, `stale_cannot_activate`, `stale_cannot_iterate`, `prepared_abort_exact` |
| [System.lean](Core/System.lean) | `system_simulation`, `system_soundness` |
| [Plugin.lean](Instances/PluginHost/Model.lean) | `checks`, `interleaved_execution`, `consistent`, `swap_twice`, `unsafe_boundary_rejected`, `mixed_has_no_fixed_action`, `independence_not_transitive` |

## Running-system results

The following modules extend the original foundation without adding checks to
`execute`:

| Module | Checked results and exact scope |
|---|---|
| `Core/Separation.lean` | `per_scope_refinement` projects entire traces to a system containing only the chosen scope's threads/bindings and its own plus shared memory. Foreign private actions stutter; only declared shared writes are external transitions. `local_noninterference` proves equal results and visible post-heaps when invisible memory changes. |
| `Core/Admission.lean` | `admission_composition` supports admitting future versions while operations continue, requiring the new invariant on current data and new local pairs without re-proving old code. Loading is an explicit cold transition. |
| `Core/Resources.lean` | `resource_composition` proves representation preservation for arbitrary resources, including storage and messages; `memory_resource_certificates` connects the direct-memory calculus to it. |
| `Core/TwoVersion.lean` | `TwoVersionObligations` states own/peer representation preservation and identical-or-independent effects. `extend_local_certificates` reuses old proofs and checks new coexisting pairs; `extend_accepted_state` requires the new invariant on current data. `two_version_composition` derives the running-system guarantees. |
| `Core/Staged.lean`, `Core/CertifiedStaged.lean` | `local_staged_composition` couples operations, dependency leases and staged switches through the same table, deriving atomic switch histories together with the scoped and representation guarantees. |
| `Core/Composition.lean` | `extend_covered` retains the predecessor's common invariant envelope; `system_invariant` and `backward_acceptance` compose data contracts across arbitrary members/interleavings. `running_system_guarantees` combines version consistency, invariant preservation and per-scope refinement. Trusted/native contracts are explicit; promotion reduces assumptions. |
| `Core/Availability.lean` | `controller_bound`, `preparation_completes`, `abort_available`, `controller_runnable`: bounded scheduled controller work and no missing required resident entries. `rollback_available`: an actual admissible return step at quiescence while old providers are retained. Current heap data remains current. |
| `Core/Capabilities.lean` | `capability_preservation` derives retained-code availability from cold checkpoint ownership; `return_after_history` restores touched bindings after any allowed history at quiescence; `retained_return_runnable` preserves required entry availability and current data; `retained_system_return` includes dependency lease release. `unretained_return_impossible` proves why retaining old code is necessary. |
| `Core/Trust.lean` | `promoted_coverage` removes the assumption for a newly proved component. `verified_with_environment` states the surrounding-code contract; `unverified_environment_counterexample` refutes an unconditional whole-system claim. |
| `Core/Linearization.lean` | `switch_linearizability` refines interleaved staged invocation/preparation/commit/response histories to an atomic switch specification. This is a protocol model, not a text-patching implementation proof. |
| `Core/Transfer.lean` | Generic transfer preserves decoded state; one-step simulations lift to traces. Concrete field addition initializes its default and preserves retained future histories; `private_field_history` allows arbitrary changes to the new private field while preserving the old retained-state history; the earlier module covers reversible address relocation. |
| `Core/Verified.lean` | `verified_tier_end_to_end` transports actual execution through an explicit compiler/verifier bridge, retaining memory safety and running-system guarantees under stated tier contracts. The general Linux bridge remains open; the restricted scalar instruction/entry bridge below is checked. |

The updated observation includes the scope on completion events, so a scope
trace is an ordinary filter of the original history. Local certificates are
a proof method for the whole running system, not a claim that compatibility
is transitive between adjacent concrete versions. They preserve an inherited
accepted-state envelope. All theorem assumptions remain explicit.

## Instances

`PluginHost.tenant_guarantees` proves scoped private-memory refinement and shared representation preservation from local certificates, with either version in either tenant. `Rolling.rolling_composition` instantiates resource composition over storage and replies; `Rolling.rolling_history` also keeps node request versions fixed across rolling changes. Their native C illustrations exercise overlapping operations, upgrade and retained return. They have no mechanized C/compiler bridge. The eBPFOS scalar-leaf instance checks actual LLVM/ELF instruction data, proves source/ISA and scoped-operation refinement, and derives its local contracts. Its native kernel/JIT and cold lifecycle interfaces remain trusted; arbitrary kernel bodies still need further bridges.

## Object creation and draining

`Core/Objects.lean` extends the fixed-object fragment with creation, reference
transfer/release and final removal. Calls borrow an existing reference. New
objects may use a new layout and table; a live object's descriptor cannot be
rebound by a caller-view switch. Its methods retain resident code, even after
its last external reference is released while an operation is still running.
Final removal requires references and operations to have drained.
`CallsLive` is preserved from a safe initial state. Fresh object creation
derives the absence of callers and active dependencies from that invariant;
it requires no new allocation-time stack or dependency scan. References
and descriptors are ghost descriptions of existing ownership, not new call
counters or access checks.

`preservation`, `version_consistency`, `running_system` and
`infinite_running_system` prove fixed-configuration traces, local representation
composition and isolated scope traces across these lifetimes. `descriptor_history`,
`selected_method`, `method_resident`, `object_prevents_retirement` and
`active_keeps_descriptor` state the object guarantees directly.
`TypedStep` checks only newly allocated tables against their methods' expected
layouts. `layouts_history` and `method_layout_after_history` prove that method
selection agrees with the object's retained layout across caller-view changes.
`Core/ObjectRecovery.lean`, `factory_return`, proves return to an old factory
without changing existing objects, references, layouts or current data. Required
object entries created since the checkpoint need no old snapshot value; only
the factory keys actually restored need saved providers. Coupled final removal
is available after callers, references and dependency consumers drain.
`Core/ObjectSystem.lean` couples the same bindings to dependency leases and
proves `object_system_guarantees`. Neither module claims a byte allocator,
a stale-pointer recovery mechanism or correctness of arbitrary generated
migrations; the native/verified lifetime contracts still have to match reality.

## One evolving running system

`Core/Evolution.lean` joins code-family admission, typed object lifetimes,
dependency leases and staged switches over one binding store. It records only
the controller request map, deriving its switch view from the actual running
table. `composition` and `infinite_composition` prove fixed-configuration
operation traces, atomic switch histories with explicit object lifecycle
interference, private-scope refinement, current admitted representations,
call lifetime and method/layout preservation. Future versions acquire their
invariant on current data at admission; they need no initial-state invariant.
`backward_acceptance` and `selected_layout` retain the old reader and object
facts across later admissions. `publication_available` constructs a real
prepared commit from the actual cold publication; `protocol_available` supplies
private invocation/preparation/abort/response transitions while calls run.

The atomic specification includes object-only binding patches for birth/death.
`factory_change_is_commit` proves these cannot hide a process/global factory
change: every such changed key identifies an atomic commit. These are ghost
proof conditions, not extra ordinary-call checks. `Core/EvolutionRetention.lean` adds the cold keep/load/retire ownership rules.
`captured_retention` and `infinite_retention` derive saved-code residency across
the combined history. `return_after_evolution` constructs an actual successful
prepared return, preserving current data, object ownership/layouts and required
newborn entries. Its scope and provider facts come from capture and monotone
admission, not post-state safety premises. Private abort remains available in
one step even during object calls. Behavioral state transfer retains its
separately stated general simulation results. The retained-address and private-field
extension below now joins this machine; arbitrary migration generators remain open. Concrete allocator, weak-memory
and general compiler bridges retain their stated instance obligations.

## Controller progress in the evolving machine

`Core/EvolutionProgress.lean` counts actual labelled transitions, including
silent preparation. `preparation_completes` constructs exactly one private
step per remaining edit in the joined machine. Those steps preserve its whole
running system, admitted providers and other controller requests; existing
operations need not be quiescent. `private_runnable` preserves required resident
entries throughout such private work. Invocation and response have actual
constructive steps as well.

`work_bound` bounds every scheduled work history of one invoked episode by
its remaining preparation count plus commit-or-abort and response. Reusing a
request identifier after response begins a new episode. Foreign threads,
scheduler stutters and waits for boundaries are outside the counted work;
no fairness or source termination theorem is claimed. Counted histories are
proof witnesses, not call-path counters or permission checks.

`Core/EvolutionEpisodes.lean`, `complete_return`, removes the ready-request
premise from return availability. After any allowed held-checkpoint history,
it constructs fresh invocation, private preparation, inverse commit and response
in exactly inverse-edit count plus three transitions. `AvailableStep` records
proved runnable-entry facts before and after each constructed step; it adds no
runtime checks. Objects, references, current data and untouched bindings survive,
including required object entries created after capture. Publication still
requires the affected boundary and released dependency leases.

`complete_abort` constructs invocation, private abort and response in three
steps without publication quiescence. Its whole path preserves the running
system. These are controller-work bounds in the same evolving machine, not
wall-clock guarantees or proofs of eventual scheduling.

## Completion with interleaved work

`Core/FairProgress.lean` proves eventual termination of a finite decreasing
work measure under weak fairness, and a transition bound under bounded
scheduling gaps. `Core/EvolutionFair.lean` applies it to the actual joined
controller: ordinary threads, admissions, object work and other controllers
may interleave while preserving this request. A new invocation with the same
identifier starts a separate episode after closure.

`work_enabled` constructs a private abort for any pending request and a
response for a decided request, even while calls run. `fair_completion` proves
eventual closure under the explicit fair-scheduling assumption.
`bounded_completion` gives initial work fuel times the maximum scheduling gap
as a bound on total model transitions, including foreign work. With N pending
edits the fuel is N+2. `fair_running_system` keeps the same infinite fixed
operation, atomic-switch, scope and invariant guarantees alongside completion.

These are assumptions about the scheduler, not extra call-path counters or
checks, and no bound on Linux scheduling, blocked native work or wall-clock
time is supplied. Completion may abort; fairness does not promise commit.

## Observed responses and identifier reuse

`Core/EvolutionResponse.lean` records the chosen episode's response as a ghost
observation. Arbitrary actual execution continues afterwards, including reuse
of the same request identifier. `fair_response` proves an actual success-or-abort
response occurs; `bounded_response` places that event before initial fuel times
the scheduling gap. `completed_step` preserves the observation through later
episodes, and `fair_running_system` keeps the full joined infinite safety
guarantees over this same stream. No observation flag is added to runtime code.

`Core/EvolutionObserve.lean` removes an annotation premise. `actual_partition`
classifies every actual retained step of an outstanding episode as work or
request-preserving interference. `observe_run` derives the observation from
ordinary traces; `observe_equivalence` proves exact erasure and lifting, and
`observation_unique` proves every valid watch has that same response history.
`seen_iff` identifies the latch with an earlier response event. These statements
are proved, without runtime observation storage or a scheduler assumption.

`Core/EvolutionTraceProgress.lean` states liveness directly on ordinary machine
and event streams. `trace_fair_response`, `trace_bounded_response` and
`trace_fair_running_system` derive their annotation rather than assume one.
`traceWork` is strict decrease of the existing request measure before its first
response. `suffix_fair_response` and `suffix_bounded_response` start a new
observation at any pending state; `invocation_fair_response` and
`invocation_bounded_response` derive that pending state from an actual
invocation. Thus repeated identifiers are tracked by trace positions. Each
suffix retains its explicit productive scheduling assumption. These are proved;
no native scheduler, step termination or eventual commit is inferred.

`unfair_stutter` constructs an admissible infinite run that never schedules an
outstanding controller. This checked counterexample rules out unconditional
liveness from static safety alone. The executing-code interface would also
need progress-preserving native controller steps; the existing forward safety
bridge does not prove native termination or scheduler fairness.

## Local obligations under mixed trust

`Core/LocalTrust.lean` separates own preservation, directed peer preservation
and two-body effect comparisons. A verified writer proves preservation of a
native reader's declared invariant. Comparing effects with an unverified peer
still requires an explicit assumption about that peer. The semantic proof of
a verified body's contract is required; a verifier load alone does not provide it.
`mixed_certificates` reconstructs the local two-version certificates from
these separately stated proofs and assumptions. `extend_evidence` requires
evidence only for newly relevant obligations at admission and reuses every old
obligation. This is a proof interface, not an extracted automatic checker.

`promotion` takes old checked proofs, proofs for newly checked obligations and
only the assumptions still needed afterwards. It does not take the promoted
provider's former assumptions. `assumptions_shrink` and
`native_peer_still_assumed` state the exact distinction. Representation
invariants remain declared specifications; promotion does not prove an unknown
native body's behavior.

`Core/EvolutionTrust.lean` joins this evidence with the evolving machine.
`composition` and `infinite_composition` preserve its fixed operation traces,
atomic switch histories, scope refinement, object layouts and current admitted
representations across admission and promotion. `history_checked` proves that
previously checked obligations never become assumed again. Admission can add
new obligations. Promotion is a ghost reclassification with a stuttering
projection, not executable work or a new ordinary-call check. Structural,
scope, native boundary, lifetime and compiler contracts remain explicit.
`verified_end_to_end` also transports a concrete execution bridge into this
joined endpoint, including memory safety. Supplying such a bridge for general
kernel bodies remains instance work; the theorem does not infer it from tiers.

`Core/EvolutionTrustRecovery.lean`, `complete_return`, constructs the whole
bounded return episode after an arbitrary mixed-trust history. It restores
saved touched bindings while keeping the current admitted family and its
current proof tiers throughout the path. Objects, references, current data and
untouched bindings survive, with required entries runnable at each step.
Returning to old code does not restore obsolete trust annotations or require
new evidence for an unchanged admitted family. `complete_abort` gives the
corresponding private three-step episode while operations run. These results
still require retained code, affected publication boundaries and released
dependency leases for a successful return.

## Direct memory across representation epochs

`Core/EvolutionMemory.lean` gives the joined system one physical heap and all
its running metadata. A format embeds retained logical addresses injectively
into physical addresses; other addresses may hold private fields with declared
defaults. `direct_memory` proves each statically relocated command has the
same retained effect and result. `running_memory` derives heap changes and
observed results from the actual operation, object, lease, switch and tier
rules; neither is assumed as an extra post-state certificate.

Ordinary steps perform that raw physical command. An epoch transfers retained
data, initializes private fields and installs relocated code at a global
operation boundary. Internal private-field writes touch only addresses outside
the retained embedding. They are separate silent implementation steps; no
ordinary source action or output is erased. `history`, `composition` and
`infinite_composition` preserve the joined mixed-trust guarantees through all
these steps. Epochs retain bindings, ownership, descriptors, leases, controller
requests and proof tiers. Representation changes do not rewind retained data.
`realize_history` constructs a physical run for every accepted logical
continuation; `migration_future` applies this after a transfer. Thus the model
retains enabled histories as well as projecting physical executions safely.

The format describes static code relocation, not an accessor or version check
on the call path. The model still needs a concrete compiler/migration bridge;
it does not prove selective per-type epochs, first-access migration, deletion
of retained fields or arbitrary generated migrations. General behavioral
transfer certificates in Transfer.lean retain their separately stated scope.
Cells contain scalar values; physical pointer rewriting, alias correspondence
and allocation/reuse need concrete compiler and migration certificates.

`Core/EvolutionMemoryRecovery.lean`, `complete_return`, adds a representation
epoch to the complete retained-binding episode. After a global operation
boundary it returns to the captured format and restores saved touched bindings,
keeping current retained values, objects, references, proof tiers and the
admitted family. Required entries stay runnable throughout. The count is the
inverse-edit count plus four model transitions, including the one epoch; it
does not bound the work inside a real migration or the population size.
`representation_return` states observational inverse correctness, and
`private_default` proves initialization of unmapped fields. Extra private bytes
are not restored to an earlier snapshot. Logical-provider residency still
needs an implementation contract for matching compiled artifacts in each
returned format; the theorem does not construct arbitrary native code.

## Checked eBPFOS fragment

`Instances/EBPFOS/Scalar.lean` proves instruction-level trace refinement, heap
preservation, termination and an execution bridge for certified scalar leaves.
`Leaf.lean` derives their local two-version obligations. `Entry.lean` proves
`certified_entry_guarantees`, connecting instruction runs to scoped operation
traces without assuming admissibility of the selected body. `Generated/`
contains actual LLVM/ELF exports; `CertifiedLeaves.lean` covers the deployed
family. The shared compiler tool emits and checks those proofs before deployment.
Native kernel/JIT behavior and cold boundary/lifetime contracts remain explicit.
This is a restricted verified-body instance, not whole-kernel verification.

## Remaining instance and liveness obligations

- Extend the scalar eBPFOS bridge to general bodies, complete source/inline/indirect
  footprints, concrete stack/lifetime correspondence and the Linux memory
  model. The sequentially consistent calculus alone cannot establish them.
- Instantiate the stronger results on real kernel changes and evaluate static
  check cost. A code map is not such a certificate and Lean builds are not KVM
  execution evidence.
- Generalize supported migrations beyond the proved address relocation and
  retained-state-plus-default-field instances; connect generated migrations,
  selective epochs, first-access migration and object allocation/free/draining.
- Controller bounds count scheduled controller transitions after the relevant
  boundaries/leases permit publication. They do not prove fairness or
  termination of arbitrary source waits. Old providers must remain retained.
- Automatic effect summaries must be sound for the real compiled bodies. The
  representation/invariant and translation certificates are not inferred from
  a passing verifier load or finite differential comparisons.

The host project maintains the LaTeX paper using RELWORK's supplied sources.
The library has no dependency on that paper or on the host repository.

## Validation

`make formal` runs `lake build --wfail` for the pinned toolchain. Repository
tests and actual guest runs are separate validations. The original F2 guest recipe used the wrong Make working directory and did
not invoke Lake; that original claim is invalidated; the corrected recipe successfully builds
the retained source archive in KVM. F1 used a root archive and did run Lake correctly.
The corrected F3 guest run builds the Lean project and executes the native
plugin and TCP rolling examples, including upgrade and return. Those executions
do not supply a compiler or Linux execution proof.

The joined model has a plugin-host admission prefix in
`Instances/PluginHost/Evolution.lean`: old code runs while future factory and
object code is admitted, followed by the old object's direct read. New code is
absent from the initial admitted family. `continuing_guarantees` covers later
admitted histories. `Instances/EBPFOS/Evolution.lean` discharges deployed scalar
admission obligations from actual LLVM/ELF certificates and applies the combined
running-system theorem under the same explicit native cold-transition contract.

The object extension also has an explicit plugin-host allocation/return witness
and scoped direct-read contracts in `Instances/PluginHost/Objects.lean`. Its
native example co-runs different live layouts. The kernel object experiment
uses production generated operation tables and tests code retention after
version/link-handle closure. The kernel case has one layout; the C host has
two. Neither observation is promoted into a missing allocator/source proof.

`Instances/RollingUpgrade/Consistency.lean` now also derives exact node/version
labelled request traces in a fixed-configuration reference machine, for finite
and infinite histories. Its live actions select current code; agreement with
the captured request version follows from preservation, not a step premise.

`Instances/PluginHost/Episodes.lean` now constructs forward factory publication,
new-layout object birth and response, then a complete return episode with
required-entry availability at every step. Both layouts and direct-read values
survive. The deployed scalar instance also specializes complete return while
deriving its body contracts from the LLVM/ELF certificate family. The distributed
instance retains its separate storage/message model and unbounded delivery;
controller-work counts are not network liveness claims.

`Instances/EBPFOS/MixedTrust.lean` derives the checked local obligations for
actual exported scalar leaves beside an arbitrary native body relation,
requiring only still-unchecked local contracts and the native platform facts.
`Instances/PluginHost/MixedTrust.lean` proves a promotion followed by actual
factory upgrade, new-layout birth and complete return; both object observations
and current proof tiers survive. These are semantic mixed-trust instances,
not a new compiler bridge for the native peers. The distributed instance keeps
its separate proved storage/message contracts and explicit native assumptions.

`Instances/PluginHost/Memory.lean` adds a physical witness through promotion,
upgrade, newborn object creation, private-field transfer/write and complete
representation return. Both retained object reads survive. The native
`Examples/retained_fields.c` illustrates conversion of current retained values
back to old offsets after concurrent readers drain. The eBPFOS
`Memory.certified_after_transfer` proves the actual exported no-access leaves
still run after transfer; it claims no general kernel pointer migration.

`Instances/PluginHost/Progress.lean` constructs a scheduled episode with an old
object read interleaved between preparation and private abort, derives the
response bound and continues through identifier reuse. The new native
`Examples/control_progress.c` executes private abort responses while its
original blocking operation is still active. `EBPFOS.Progress.certified_fair_response`
discharges the scalar bodies' contracts while retaining the external scheduling
and native cold-step assumptions. The rolling instance keeps its separate
drain, storage and network progress scope.

The raw-trace instance results are also proved: `Plugin.Progress.raw_run`,
`canonical_observation`, `raw_response_with_reuse`, `twice_run` and
`reused_invocation_responds` track two responding episodes without treating an
earlier response as the reused request's completion. The scalar instance's
`EBPFOS.Progress.certified_trace_response` derives the annotation from actual
running traces. Each instance still states its native step/scheduling bridge.

## Mixed-trust progress and hidden implementation work

`Core/EvolutionTrustProgress.lean` proves `fair_composition` on actual infinite
mixed-trust runs, including admission and promotion during an outstanding
request. Response, joined safety and monotonic checked obligations hold on one
stream. `checked_later` keeps proofs established at any chosen position;
`bounded_response` retains the total-transition bound. Admissions and proof
promotions are proved nonproductive for request work. Scheduler fairness is
still explicit and is not implied by proof-tier promotion.

`Core/HiddenProgress.lean` proves finite descent when productive steps can
consume private implementation work without advancing the abstract request.
For primary fuel F, private bound B and remaining private work R, its ghost
rank is F*(B+1)+R while pending and zero after completion. Abstract progress
permits a private reset within B; otherwise private work must not increase.
`fair_completion` and `bounded_completion` prove eventual primary completion
and the rank-times-gap transition bound. These statements are proved; the
private measure is proof data, not a runtime counter or guard. A concrete
implementation must still supply the bounded private work and progress facts.

`Core/ExecutionProgress.lean` proves `implementation_history`, `fair_endpoint`
and `bounded_endpoint`. `PrivateProgress` adds a bounded ghost private-work
measure to an actual execution bridge, proves nonincrease between abstract
advances and proves lexicographic decrease on productive implementation steps.
The scheduling predicate is on those implementation steps, including private
ones; abstract productive scheduling is not assumed. The response event is
transported with the joined infinite guarantees, initial bridge safety and
monotonic checked obligations. The bound is the initial hidden-work rank times
the implementation scheduling gap. These statements are proved, conditional
on the actual bridge and progress certificate. They do not assert that generic
kernel/JIT code supplies either certificate, nor bound wall-clock waits.

The private-work interface has a checked model instance in
`Instances/PluginHost/Implementation.lean`: `bridge`, `progress`, `run`,
`bounded_turns` and `response_after_hidden_work` cover source stutters and a
promotion during a pending request. Its safety predicate is the model's source
invariant and finite private bound, not an extracted C memory proof.
`EBPFOS.MixedTrust.certified_implementation_response` initializes the endpoint
from scalar/native body evidence, leaving native implementation/progress and
scheduling certificates explicit. Distributed storage/delivery progress is not
inferred from this shared-memory witness.

## Queued messages and retained format contracts

`Core/Channels.lean` defines version-selected original encoders/decoders,
queued wire data, producer shutdown, local version admission and drained
format retirement. Logical values and producer identities are ghost history;
implementations need carry only the wire data. A stopped producer's format
contract remains until all of its queued messages drain. Admitting a reader
checks all retained producer formats, including those no longer active;
new writers also preserve every retained reader's interpretation.

`preservation`, `queued_value`, `reference_step`, `live_step`, `composition`,
`trace_equivalence` and `infinite_composition` are proved. From a well-formed
initial state, finite actual decoder histories equal logical-value reference
histories in both directions; arbitrary infinite actual histories refine that
same reference. Receiving performs only the selected decoder, with no added
compatibility or version check. These are resource-level statements, not a
network delivery, crash durability or arbitrary serializer/compiler proof.

`Core/ChannelRecovery.lean` proves `history_reader_retained` and
`delivery_after_history`: a held old decoder can consume any current queued
value after arbitrary later admissions and sends, without restoring an old
queue or replaying completed I/O. The delivery is one available model step;
it implies no network scheduling or delivery-time guarantee.
`NeighborCounterexample.stopped_wellFormed` and
`neighbor_only_is_insufficient` are checked. Adjacent pairs 1/2 and 2/3 pass
in both directions, and the active producer passes the proposed reader, while
a stopped producer's queued value would be misinterpreted. The full retained-
format admission condition refuses that missing obligation statically.

All three queued-resource interpretations are checked: `Plugin.Queued` uses
shared records, `EBPFOS.Queued` proves the stable retained-field contract with
an explicit open native queue/compiler bridge, and `Rolling.Queued` joins
captured request versions, queued logical keys and acknowledged storage.
`Rolling.Queued.rollback_after_history` keeps current messages and storage
while restoring old code selection. The standalone `Examples/queued_messages.c`
illustrates cross-version shared records and bytes queued before TCP reader
deployment in both upgrade and return directions. Its fixed-layout native
protocol and incompatible-reader diagnostic are execution examples, not a
C extraction, generic serializer or network progress proof.

## Finite-width byte fields

`Core/Bytes.lean` proves little-endian 32-bit byte extraction and direct loads,
load bounds, four-byte store/load round trips, store/read frames and retained-
field decoding independent of a producer-private word. `record_compatible`
lifts this byte representation into the queued-format contract for every
32-bit value. `address_no_wrap` and `field_extent` prove the field address and
all four accessed bytes stay within an original readable-object contract.
No executable bounds or version test is added. These statements are proved;
actual pointer lifetime, concurrent environment and compiler/ISA correspondence
remain separate obligations for a field-reader instance.

`Core/ByteEffects.lean` proves byte-heap commutation for disjoint four-byte
stores, retained-load preservation and framing of every scope-visible byte
outside original write authority. Finite and infinite histories of separated
stores preserve the retained field. These are static semantic effect
certificates; the stores themselves execute directly. Different starting
addresses alone do not imply disjointness: a checked overlapping-store example
changes the retained read. The direct byte-command independence relation
preserves both commands' observations as well as the final bytes; read/read,
separated read/write and separated write/write obligations are proved.
Different values written to the same field fail that relation. A concrete field-writer ISA/source and native
authority bridge remains open at this layer.

`ByteEffects.resource_certificates` derives the resource model's own/peer
obligations from separated write footprints. `version_composition` applies the
existing local-to-global theorem to arbitrary admitted byte-command histories,
preserving every live version's declared retained value and retaining actual
commands/results in the trace. This is invariant composition; read authority
and native implementation correspondence retain their separate obligations.

`Instances/EBPFOS/FieldReader.lean` proves functional refinement for the complete
LDXW-from-first-argument/EXIT instruction class with a nonnegative constant
offset. `source_refinement`, `field_execution` and `read_then_environment`
observe the read at the load and retain that captured value through later
environment writes. The class's original readable-object contract supplies
field bounds, alignment and stable ownership; `access_readable` covers all four
bytes and `read_noninterference` protects invisible bytes. `local_certificates`
discharges the read-only body's own/peer and commuting-read obligations;
`compiled_read` produces the general calculus's direct-read result.
These are proved ISA/source-model statements. Actual LLVM/ELF extraction,
argument decoding, native ownership and JIT correspondence still need instance
certificates. No runtime bounds, permission or version guard is introduced.

The restricted field class now has actual whole-definition LLVM/ELF proof
exports: the shared effects tool's `--lean-field` command and
`effects.scalar --kind field` emit and check the full signed instruction fields
and source layout offset. `Generated.FieldKey32/FieldKey64/FieldPrivate32` are
checked exports. `FieldRecords.byte_contract_and_code` connects the public
exports to the byte-record format for every 32-bit value; `compiled_private`
and `private_is_not_public` distinguish a correctly compiled private query
from the public decoder contract. The same original C bodies compile natively
and for BPF. Native queue/encoder, argument lifetime, frontend/extraction and
JIT/ABI interfaces remain explicit. Function-local environment traces project
other work; whole-system bridges must retain foreign observations.

`Instances/EBPFOS/FieldWriter.lean` proves the whole ordinary STXW-from-second-
argument/void-EXIT class. `source_refinement`, `field_execution` and
`store_then_environment` retain actual store addresses/values and current
foreign writes; return never replays an earlier store or restores an old heap.
`access_authorized` covers both writable extent and original field authority
for every touched byte. `instruction_effect` derives the exact byte effect
from decoded instructions; `instruction_scope_frame` proves that original
private-field authority protects every visible byte. `retained_value` joins
complete code execution with the separated retained-load contract. These are
checked restricted ISA/source-model results; actual LLVM/ELF store exports,
native caller lifetime and JIT correspondence remain instance obligations.

The store class now has complete source/object exports through the same shared
LLVM tool (`--lean-store`, `effects.scalar --kind store`).
`Generated.FieldSetKey32/FieldSetPrivate32` certify the original two-argument
void functions. `FieldStores.construct_record` gives complete executions of
both functions and the resulting eight-byte retained/private values, in any
surrounding heap; caller/publication ownership remains separate.
`private_store` joins actual code execution with retained-field preservation;
`public_read_private_write` and `public_private_writes` discharge byte-level
observation-preserving commutation. Wrong destinations, changed values and
lost second source stores are rejected. The native example and BPF fixture
use the same original C leaf bodies; concurrent BPF private stores preserve
both retained readers. The two other byte-resource interpretations expose
`Queued.byte_private_stores`. General native queue/encoder, frontend/ELF,
caller/lifetime and JIT contracts remain explicit.

## Running systems on byte words

`Core/WordMemory.lean` supplies a proved representation for nonoverlapping
four-byte cells in one little-endian byte heap. `view_write` and `direct_memory`
derive actual load/store effects and results for every fitting 32-bit value.
Different logical cells occupy disjoint complete fields. `cell_visible` assigns
all four bytes the declared cell scope; `physical_noninterference` preserves
results and updated visible bytes. Word width is a static source obligation;
`wide_write_is_not_source_write` proves it cannot be omitted. No fit, permission
or version test is executed on a memory access.

`Core/WordRunning.lean` defines byte executions with original bindings,
operations, publication, residency and retirement, without a second logical
heap. `project_step` derives the calculus's transition from the actual byte
update; post-state agreement is not an admission assumption.
`byte_trace_equivalence` constructs a fixed-configuration run on the same byte
states and complete trace, and also derives the original calculus's version
consistency. `infinite_byte_consistency` proves both readings for infinite
interleavings. The current fragment uses nonoverlapping 32-bit cells and
sequential consistency. Arbitrary unaligned/overlapping C objects, native
allocation/lifetime, weak memory and source/JIT extraction stay outside it.

`Core/WordGuarantees.lean` proves `certified_history`, `mixed_guarantees`,
`local_pair_guarantees` and `infinite_mixed_guarantees`: the derived byte
transitions carry fixed-configuration byte runs, accepted representations and
per-scope reference traces, using the original local-pair or explicit mixed-
trust evidence. `Widths`/`source_action` discharge source scalar width once,
without a runtime guard. `reify_cold` implements silent publication/load/retire
on current bytes. `byte_rollback_available` derives an actual retained return
under boundaries and retained-code facts; `byte_rollback_exactness` keeps every
current byte and untouched binding. `byte_rollback_runnable` keeps required
entries provided when saved touched targets and current untouched targets are
runnable. These are conditional byte-model guarantees, not a claim of native
pointer safety, actual allocation/lifetime or general compiler/JIT soundness.

The byte-running bridge has three instance interpretations.
`EBPFOS.WordBridge.read_primitive/store_primitive` prove that the exported ISA
classes realize the byte model's effects and results. `read_action/store_action`
construct both actual complete instruction executions and admitted byte-system
actions from original body/binding/pointer facts; the byte post-state and
selected-body admissibility are derived. `public_reader/private_writer` use
the actual generated family certificates. A void store's observation records
the value written; no C return value is invented. Caller argument resolution,
valid lifetime and whole native kernel boundary/JIT contracts stay explicit.

`Plugin.Words.source_widths` discharges the existing tenant body's width
obligation. `tenant_byte_guarantees` uses its actual local-pair and scope
certificates on byte executions; `cross_tenant_byte_rejected` covers each of
the four private bytes. `Rolling.Words.record_words` identifies both serialized
payload words, and `queued_word_after_history` joins retained-decoder word
reading with exact logical queue traces after arbitrary admitted histories.
The distributed storage/message model keeps its own transport semantics;
this byte interpretation supplies no native serializer, network-progress or
shared-RAM implementation of remote storage.

## Bytes in the joined evolving machine

`Core/WordPacking.lean` proves `view_encode` for statically bounded words and
`encode_view` for every byte heap, with exact individual-byte preservation.
`Core/EvolvingBytes.lean` gives the joined object/request/admission/trust
machine one byte heap, using the existing retained-field formats. Transfers
preserve decoded state and initialize declared private words; defaults and
ordinary writes have static 32-bit bounds. No fit or format check runs on the
ordinary memory path. Formats describe compiled addresses, not accessors.

`physical_step`, `project_next` and `action_result` derive scalar transitions,
all running metadata and original observations from actual byte updates.
`history`, `composition` and `infinite_composition` carry fixed-operation
traces, atomic switch histories, scope views, growing object/reference state,
currently admitted representations and mixed-trust evidence through byte
operations, stopped transfers and private implementation writes. Post-state
agreement is a theorem, not an admission premise. This is a 32-bit-cell,
sequentially consistent representation model; it does not implement native
allocation/population traversal, pointer rewriting or a general migration
compiler. Native boundary/ownership, weak memory, extraction and JIT contracts
remain explicit. Epochs count as model transitions, not constant-time native
migrations or population-size bounds.

`Core/EvolvingByteReturn.lean` derives ordinary write bounds from the source
body through all object/system/admission/trust wrappers. `realize_history`
and `migration_future` construct a byte realization for every accepted logical
continuation, including after a transfer. Thus the representation preserves
enabled histories as well as projecting byte runs. `private_default` proves
the initialized private word exactly; `representation_return` gives the
retained-state round trip with fitting captured defaults.

`complete_return` constructs the stopped representation epoch and whole
retained-binding request/preparation/response episode after arbitrary joined
byte histories. Required entries remain runnable at every step; current
objects, references, admitted family and proof tiers survive, together with
current retained words and untouched bindings. The count is inverse-edit
length plus four model transitions, including the epoch. It does not bound
native population traversal, migration instructions, waits or wall-clock time.
Native compiled-artifact availability for each format, allocation/lifetime,
pointer rewriting, extraction and JIT correspondence remain interfaces.

The joined byte model has three instance extensions. `Plugin.ByteEpoch`
constructs promotion, factory upgrade, new-layout object birth, a real private
byte-word write and complete representation/code return. Both objects and
checked proof tiers survive with their retained values. `EBPFOS.ByteEpoch`
connects original field instructions to retained reads and exact logical writes
after transfer; actual old/new-offset reader and writer LLVM/ELF certificates
are checked in `Generated/Epoch*`. `Rolling.ByteEpoch` interprets current local
payload words through transfer/return without changing remote storage semantics.

`Examples/epoch_words.c` supplies the same original native/BPF leaf bodies for
two payload layouts and one new-layout writer. The native example and KVM
controller exercise stopped transfer, a real new-layout BPF update, current
private data and return to retained old code across high-bit/boundary words.
Cold C transfer helpers are finite native illustrations, not claimed whole-
function compiler certificates or a general verified migration generator.
No check or version discriminator is added inside a leaf. Native allocation,
all-population/pointer migration, operation ownership and JIT correspondence
remain explicit interfaces.

Finite stopped transfers are now executable in `Core/FiniteTransfer.lean`.
`written` and `unwritten` prove every planned word and every untouched word;
`byte_frame` preserves all bytes outside the target fields. `append` composes
plans; `commute` proves disjoint plans on immutable sources can run in either
order with exactly the same bytes. `terminates`
constructs exactly one modeled four-byte store per move. `remaining` and
`completion_invariant` describe every copy step. `epoch` derives the joined
byte epoch from a static `Valid` plan, distinct destinations and `Ready`
uncovered storage. Source words are a stopped immutable snapshot, held in a
separate buffer; constants initialize new fields. This is a finite transfer
algorithm proof, with no policy checks in the copy loop. Allocation, finite
arena discovery, source/target lifetime and compiler correspondence remain
implementation contracts. `Ready` requires correct untouched storage; it does
not execute an infinite initialization or prove arbitrary allocation correct.

`Core/FiniteRecords.lean` constructs plans for any finite population of
records with two retained 32-bit words and an added word. `population_unique`
and `population_length` discharge destination separation and the complete
three-stores-per-record bound. `population_word` proves all fields of every
live record for arbitrary input bytes, base offsets, added values and counts;
`population_frame` protects every byte outside the target arena. This is a
pointer-free sequentially consistent layout case; no native allocation,
pointer rewriting, compiler or weak-memory result follows from it.

The same module constructs `returnPopulation`: `return_word` copies both
current retained words of every record, `return_unique` and `return_length`
give distinct destinations and two stores per record, and `return_frame`
protects all bytes outside the original-layout arena. The current snapshot,
rather than the saved pre-upgrade data, is the source of a return.

`Core/FiniteReturn.lean` connects finite copying to the joined running system.
`prepared_eq` and `preserves_state` derive the complete epoch state;
`future` realizes any accepted logical continuation from the finite result.
`available_epoch` and `available_future` preserve required-entry availability,
current proof tiers and admitted code through that epoch and an available
continuation, including existing retained-binding return witnesses.
`round_trip` restores every byte after an unchanged forward/return transfer
into the original buffer. After data changes, `return_word` instead retains
current data. `return_ignores_added` proves equality of all return bytes for
two current snapshots that agree on retained fields, regardless of their
added fields. These proofs keep stopped source/target lifetime and compiler
correspondence as explicit implementation assumptions.

The three `Instances/*/FiniteTransfer.lean` files connect the finite case to
each interpretation. The host discharges its concrete address inverse,
finite arena support, defaults, plan values and uncovered target storage to
derive a joined epoch. The eBPFOS instance derives a plan store and full field
authority from actual certified original code. The distributed instance keeps
finite local payload conversion separate from remote storage and delivery.
`Instances/Examples/finite_records.c` and its example are cold native
illustrations, with no claimed C-loop extraction or allocation proof.

## In-place finite transfer

`Core/InPlaceTransfer.lean` executes every input read and four-byte write on
one current byte heap. `Safe` is a static order condition: an earlier store
cannot overwrite an input used later. There is no dependency test in the
executor and no saved physical source buffer. `refines` and `snapshot` prove
exact equality with the immutable-source specification; `input_frame` proves
the actual retained read survives each allowed store. `terminates` constructs
one modeled store per move, and `remaining` proves strict remaining work.
`wrong_order_loses_input` checks that omitting order can destroy source data.

`Core/InPlaceRecords.lean` discharges that order for arbitrary finite arrays.
`grow_safe` copies high fields first, including both retained words before
initializing the added field; `compact_safe` copies low records first.
`grow_snapshot/compact_snapshot` derive equality with the existing field
specification; `grow_word/compact_word` prove all record fields and
`grow_frame/compact_frame` preserve surrounding bytes. `grow_length` and
`compact_length` give three/two modeled stores per record. The checked
`forward_order_loses_fields` example loses both original words if the
out-of-place forward order is reused in place. This is a stopped 32-bit-cell
algorithm proof. Native allocation capacity, lifetimes, pointer graphs,
compiler extraction, weak memory and JIT remain explicit interfaces.

`InPlace.grow_bounds/compact_bounds` prove every retained input and every
stored cell lies within the declared finite source/target extents. Native
machine-address fit, allocation capacity and lifetime remain original caller
obligations. Compaction alone preserves unused tail words as current bytes;
it is not an exact restoration of the old allocation's unused capacity.

`Core/InPlaceReturn.lean` derives a joined epoch and source/available future
from the actual one-buffer result (`prepared_eq`, `epoch`, `future`,
`available_epoch/available_future`), under static plan/order/default/readiness
and original boundary facts. Current metadata, object references, admitted
code and proof tiers are kept. `returnAndClear` adds an explicit finite clear
of retired capacity after compaction: `return_safe/return_length` prove the
order and three modeled stores per record, `return_retained` preserves current
retained words, `retired_zero` establishes zeros and `return_untouched/return_frame` keep
every ambient word and byte. `round_trip` restores every byte when the old spare tail
was zero. `return_ignores_added` equates complete returns when retained fields
and the ambient frame agree, despite different added fields.
`clearing_changes_nonzero_spare` checks why the zero-tail premise is needed.
There is no implicit clearing, old-data replay, source-buffer copy or added
ordinary-path policy test. Native lifetimes, capacity and compiler/JIT/weak
memory interfaces remain explicit.

The `Instances/*/InPlace.lean` interpretations now include joined same-heap
growth and cleared return epochs in a concrete supported host arena, an exact
current-heap step from certified original eBPF field code, and local rolling
batch payload conversion. Host plan/default/untouched-storage facts are proved;
its zero exterior and original boundaries are stated. The eBPFOS code map
names the portable algorithm and product snapshot/tail-clearing counterparts
separately. `inplace_records.c` and its example use one reserved word array;
no general native allocator, pointer graph or C/JIT bridge is claimed.

## Pointer allocation and x86 ordering follow-up

`Core/NativeArena.lean` proves concrete bump allocation within an owned native
word arena: successful bounds/nonoverlap, 64-bit address fit, zero initialization,
old-memory frames, failure and unpublished-cursor return. The initial reserved
range is an ordinary native memory ownership contract, not an allocator axiom.
`Core/NativePointer.lean` encodes NULL, every retained interior byte and one-past
values as actual 64-bit addresses for arbitrary finite injective field layouts.
Raw pointer equality is preserved through rewriting. Address-dependent integer
output is not claimed unchanged when objects move.
`Core/PointerTransfer.lean` proves actual current-heap field copying, native
allocation plus initialization, all typed graph edges (cycles/aliases allowed),
roots and private defaults, older-allocation frames, direct native dereference
and write, and return using a retained allocation without another allocation.
The root set and pointer field schema must describe the complete owned graph;
opaque external words and the older native memory frame stay unchanged.
These are source/machine-word algorithm results, not compiler/JIT correctness.

`Core/X86TSO.lean` gives normal coherent atomic-location FIFO buffers, newest
own-store forwarding, asynchronous flushes, fences and locked exchanges.
`store_buffering` contains the relaxed behavior. `Core/X86Stop.lean` maps acknowledgments to locked TSO steps and derives
empty buffers after stopped processors' locked acknowledgments.
`Core/TSOPublication.lean` proves that observing the unique final marker from a
drained reader implies all preceding writes have reached global memory, even
with store issuance and flushes interleaved. Its steps are actual TSO steps.
`Core/X86Switch.lean` derives the requested patch from those effects and proves
switch linearizability with operation/call observations, after architectural
instruction-view synchronization. Normal functions gain no checks or wrappers.
The model is x86-TSO on normal coherent aligned atomic locations plus the
architectural serializing instruction-view action, not MMIO/non-temporal or
arbitrary instruction-encoding semantics. Compiler and JIT proof work remains
outside this follow-up.

`X86Switch.stopped_publication` joins the actual stopped memory and pending
stores to the publication proof. `PointerTransfer.follow` proves two actual
native loads follow graph edges. `Instances/PluginHost/NativeGraph.lean`
discharges the exact source/extended layouts and pointer-kind plan and derives
successful allocation/conversion for arbitrary finite typed host graphs.
`Instances/Examples/native_graph.c` implements that cold arena/graph algorithm;
ordinary methods use raw pointers and return copies current data into retained
storage. `x86_publication.c` exercises the stopped release/acquire and
serialization protocol with direct calls to compiled native functions. These
are native/trusted illustrations with explicit initial arena ownership and
compiled-C correspondence, not a proof of libc, slab allocation or a JIT.
The eBPFOS rule map names the existing locked stop acknowledgments,
text-poke completion, sync_core and entry publication code. The paper's
`native-pointer-tso.tex` names each checked theorem and its supported scope.
The general allocator and weak-memory interfaces on older pointer-free
fragments above are therefore narrowed by these additional supported models;
hidden pointers, arbitrary allocator internals, full Linux memory semantics
and compiler/JIT extraction remain outside the claims.

## Late-bound rules and queued operation decisions

`Core/RuleSelection.lean` models unbound providers, arbitrary context rules,
logical epochs, lazy table caches, quiescent invalidation, outermost decisions,
inner calls and transitive queued continuations. `Scope.policy` adds arbitrary
observation/ownership domains; providers have no scope field. Scope describes
an operation's observation/access contract, not a permanent version owner.
The live action reads its actual operation table. The reference action reads
the immutable root decision; no root lookup occurs in the live interpreter.

Proved: `preservation`, `outer_selection`, `origin_step/origin_history`,
`inner_choice`, finite `consistency/guarantee_one`, `infinite_consistency`,
`queued_resident/queued_blocks_retirement`, `selected_memory_projection` and
`mixed_composition`. The last result reuses the original local/mixed-trust
certificates with current raw heap effects. Queue lineage survives outer
completion, rule update/removal, cache replacement and another thread's
resume. Root records are ghost history; only real cache/active/queued choices
hold code resident. Standalone work starts a new root from its own context.

All three `Instances/*/RuleSelection.lean` files instantiate this model.
The plugin includes a complete nonempty deferred-after-update history. The
restricted eBPFOS leaf still executes its original certified MOV/EXIT code.
The rolling instance joins the same root consistency with durable storage
and acknowledgments, preserving its separate distributed resource semantics.
The native `late_rules.c` example contains direct version methods and actual
POSIX callbacks after update/removal; it is a native/trusted illustration,
not an extracted C or compiler/JIT proof.

Older fixed-scope tables, creation-pinned descriptors and deployment-selected
rolling nodes remain restricted policy instances. They no longer define the
general selection model or guarantee 1. Original type/layout compatibility,
complete queued reference ownership, boundary coverage and fresh epochs
remain application contracts. Full L6 Linux lifecycle integration is still
open in its workstream; it is not inferred from the new formal model. The paper's
`late-rule-selection.tex` names the new checked statements and these limits.

## Rule decisions across native graph epochs

`Core/RuleTransfer.lean` joins the actual native arena/fill/copy/root executor
with inherited operation decisions. `Drained` includes active and queued work;
cache `Quiet` alone is insufficient. Proved: `publish_preserves`,
`caches_stale`, `queued_blocks_transfer`, `preservation`, `reference_step`,
`consistency/infinite_consistency`, `allocated_graph`, `retained_graph` and `failure_available`.
The fixed-root trace includes concrete allocated migrations, current-data
return without another allocation and failures with the entire state intact.
Publication advances the rule epoch, making old cached selections stale.
The executor reads current words and root bits; logical graphs only state
its source/target representation relation.

`Instances/PluginHost/RuleTransfer.lean` proves `cache_quiet_not_drained` for
the actual earlier queued-after-update history and instantiates successful
transfer/return with the checked scalar/next/interior layouts. `late_graph.c`
drains inherited parent/child work before moving their current writes and
pointers, then returns current new data into retained old storage after the
arena is full. It adds no checks to ordinary methods. Global drain coverage,
complete roots, retained native ownership and method/layout compatibility
remain stated original contracts. No callback termination, arbitrary Linux
queue discovery, compiler or JIT theorem is inferred.

## Shared state across scopes

`Core/StateContract.lean` supplies finite scalar checks for mutual writes and
initial-state implication, permitting different accepted intervals. It proves
mutual peer preservation, admission of current data, family coverage, and
coverage across separately supplied component fragments sharing an object
domain. `checkDomain` and `checked_grouped_cross_scope_noninterference` connect
the finite domain check to guarantee 3 for their combined source-user set.
It proves guarantee 3 for finite and infinite
interleavings. The private-memory theorem is relational. The source/BTF
reader and runtime integration are documented in
[`runtime/link/state_contract.md`](../runtime/link/state_contract.md).
Native/trusted bodies, complete writers, initialization, original locks,
lifetime and the compiler/JIT connection remain explicit premises. The C
checker is an implementation of the Lean specification, not extracted code.

## Execution context typing

`Core/ContextTyping.lean` checks finite function and CFG certificates for task,
softirq, hard interrupt, NMI and boot entries. Its state records blocking
permission, interrupt flags, owned resources and saved interrupt scopes.
`checked_step` and `checked_execution` preserve the typed call stack without
checking actions at run time. `checked_calls_respect_context` establishes the
callee's complete precondition at every reached call. The primitive and Native
sleep-entry theorems discharge the declared resource and blocking obligations.
`checked_irq_shared_exclusion` proves local interrupt exclusion for declared
IRQ-shared locks, including intermediate states within a block.
`checked_inherited_token_continuity` prevents release and recreation of a token
promised unchanged across a function, including through local and Native calls.
The original owner supplies actual entry contexts, source/call coverage and
resource identities. Opaque Native effects and code-generation correspondence
remain premises. The [runtime certificate](../runtime/link/context_contract.md)
uses the same rules; its C implementation is trusted rather than extracted.

`Core/DerivedContext.lean` connects source bindings and their call graph to
the context assignment: a closed finite assignment covers every reachable
call, including recursion. The Clang producer and image join in
[derived obligations](../runtime/link/derived_obligations.md) now supply source
CFGs, field users and entry contexts; resource and lifetime inference for P7
and F7 is still in progress. No per-type owner premise is claimed discharged
by the source-facts stage alone.

`Core/DerivedResources.lean` checks must-held resource requirements across source
CFG edges and proves continuous protection when no reached action releases a
token. The producer binds direct-call resource summaries and emits supported
context certificates; unknown effects and aliases retain obligations. Source
identity, CFG completeness and action transfer remain explicit proof premises.
