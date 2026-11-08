# F2: rollback, transfer and mixed trust

One-buffer continuation and return code is merged in
`ae844f713cf78b34b6eb25861c346738633b57ab`. `InPlace.prepared_eq/epoch`
derive the whole stopped epoch from actual current-heap reads/writes and
static safe-order, plan, default and uncovered-storage conditions.
`future/available_epoch/available_future` preserve enabled source histories,
required entries, current tiers and admitted code. Metadata, object references
and bindings use the same joined state; no physical source buffer or ordinary
memory guard is added.

The smaller `compact` operation preserves current retained data and leaves
unused tail words current. A stronger `returnAndClear` explicitly clears
exactly the retired capacity. `return_safe/return_length` give static ordering
and three modeled stores per record; `return_retained`, `retired_zero`,
`return_untouched/return_frame` prove current fields, zeros and every ambient
byte. `round_trip` restores all bytes when the old spare tail was zero.
`return_ignores_added` equates complete returns when retained fields and
ambient storage agree; added fields and retired-tail contents may differ.
The checked nonzero-spare witness explains why full byte exactness needs its
zero-tail premise. Accepted current data and past I/O are not rolled back.

`make formal` and the final frozen-source KVM build pass under
`results/formal-inplace-return/proof/`, using `inplace-config.json`.
The recovered complete F1 host/compiler suite is reused unchanged; this step
changes only Lean, README and source recipe. Native machine-address fit,
allocation/capacity/lifetime, pointer graphs, C/compiler extraction, JIT and
weak-memory interfaces remain explicit. The bound counts model word stores,
not native instructions, scheduling or elapsed time. F3 next instantiates
one-buffer field steps and finite arenas and runs the new native algorithm.


Finite-copy continuation and return code is merged in
`93824f6a511c514aa473eff9ba8ef991828643ec`. `FiniteTransfer.prepared_eq`
and `preserves_state` derive the whole stopped epoch from static plan and
uncovered-target facts. `future` and `available_future` realize accepted
source and counted available continuations after the actual finite result.
`available_epoch` preserves required-entry availability and current tiers;
objects, references, admissions and other metadata are unchanged.

`round_trip` proves every byte returns exactly when retained data is
unchanged and the original buffer is reused. `return_word` covers current
data after accepted writes instead. `source_agreement` and
`return_ignores_added` prove all return bytes are independent of added fields
and other unread source bytes. These are general proofs for arbitrary finite
populations and 32-bit values, not bounded native experiments. They retain
stopped, separate source/target buffer lifetime and compiler contracts; no
allocation, weak-memory or arbitrary migration-extraction theorem is claimed.

`make formal` and the final frozen-source KVM build pass, with raw output
under `results/formal-finite-return/proof/`. The fresh complete repository
suite from F1, `results/formal-finite-records-return/make-test.log`, is reused:
only Lean definitions and proofs, their README and guest recipe changed.
F3 next supplies the three concrete finite-transfer interpretations.


Byte continuation and complete retained return are merged in
`c9ee62f6ce1b45c1ec74efcf722dbe26a104629a`. `EvolvingBytes.running_width`
derives width from source bodies through object, registry, admission and trust
wrappers. `realize_history` and `migration_future` construct every accepted
logical continuation as byte steps, including after a representation transfer.
`private_default` proves exact private-word initialization; `representation_return`
proves retained-state round-trip correctness with fitting captured defaults.

`complete_return` constructs the stopped captured-format epoch followed by the
whole retained-binding invocation/preparation/response episode after arbitrary
joined byte histories. Required entries remain runnable at every step, current
objects/references and proof tiers survive, and the current admitted family,
retained words and untouched bindings are preserved. The inverse-edit count
plus four includes a model epoch and does not bound native migration
instructions, population traversal, blocking waits or wall-clock time. Native
compiled-artifact availability, pointer/allocation ownership, source extraction
and JIT correspondence remain explicit implementation interfaces.

`make formal` passes with warnings as failures. Final frozen sources build in
real KVM with zero launch status under `results/formal-evolving-byte-return/proof/`;
`evolving-bytes-config.json` records inputs. Fresh complete host/compiler tests
passed under `results/formal-evolving-bytes/make-test.log`. Only Lean/README
changes follow that suite, so it is reused. F3 next instantiates physical byte
transfer/return on the promoted two-layout host and actual field instruction
families, with a native/JIT payload-layout experiment.

The byte-system certificates and return are merged in
`7ee8838f66c136fe3635296573088ac40aa65e33`. `WordRunning.certified_history`
derives certified logical histories from actual byte transitions and static
scope/provider membership facts. `mixed_guarantees`, `local_pair_guarantees`
and `infinite_mixed_guarantees` keep fixed-configuration byte runs, accepted
representations and per-scope reference traces together. Native/trusted
contracts remain the original explicit evidence; no memory-safety fact is
invented from the tier. `Widths` and `source_action` discharge scalar width
once from a source body, with no executable fit test.

`reify_cold` gives current-byte implementations for silent core publication,
load and retirement. `byte_rollback_available` derives an actual byte-state
return under original scope, quiescence and retained-code conditions.
`byte_rollback_exactness` restores touched bindings while preserving all
current bytes and untouched bindings. `byte_rollback_runnable` retains
required entries when saved touched targets and current untouched targets are
runnable. This is the core byte-word fragment; it does not extract native
pointer/lifetime, arbitrary object layouts, weak memory or JIT correspondence.

`make formal` passes with warnings as failures. The final frozen project
builds in real KVM with zero launch status under
`results/formal-word-guarantees/proof/`; `words-config.json` retains inputs.
The fresh complete host/compiler suite already passed under
`results/formal-word-running/make-test.log`. F2 changes only Lean/README, so
the unchanged root suite is reused. F3 next connects actual exported field
instructions, the shared-memory tenant body and distributed payload words.

The original field-store model is merged in
`6c42f1fc43d19f1a2490a304f28629a4a711ede2`.
`FieldWriter.source_refinement` proves whole STXW-from-second-argument/void-EXIT
traces, retaining the actual address and low 32-bit value while arbitrary
foreign writes interleave. `field_execution` constructs complete execution;
`store_then_environment` keeps current foreign memory at return, rather than
replaying the store or restoring a snapshot. The model adds no call-path test.

`access_authorized` covers original writable extent and source field authority
for all four bytes. `instruction_effect` derives the complete byte update and
silent EXIT from the actual decoded instruction. `instruction_scope_frame`
preserves all scope-visible bytes when original authority is private;
`retained_value` joins complete instruction execution with the byte separation
contract. These are restricted sequentially consistent ISA/source-model proofs,
not an extracted LLVM frontend, native caller/lifetime or JIT theorem.

`make formal` passes with warnings treated as failures. The final frozen project
builds in real KVM: `results/formal-field-writer/proof/launch.rc.gz` is zero,
and the proof log is retained beside it. `store-config.json` records the
source and toolchains. The unchanged root host/compiler prerequisites passed
under `results/formal-byte-store-composition/make-test.log`; only Lean and
its README changed, so that suite is reused. F3 next exports original whole
store definitions and executes the actual verifier/JIT and native bodies.

The complete field-reader model is merged in
`0355dc4f2386a1765c5b6369b6ac85ce5e3099fe`.
`Instances/EBPFOS/FieldReader.lean` proves a whole LDXW-from-first-argument/EXIT
class for nonnegative signed-16-bit offsets. Reads are observed at the actual
load. Source refinement and complete execution retain the captured result
through interleaved environment writes instead of rereading memory at return.
The environment rule is the called function's local projection; whole-system
bridges must still preserve foreign observations.

The original readable-object contract supplies bounded nonwrapping addresses,
alignment and stable ownership. Readability covers all four bytes; byte-level
non-interference protects invisible memory. Read-only local own/peer and
commuting-read certificates and a general-calculus read-result connection are
proved. Native argument decoding/lifetime, actual LLVM/ELF extraction and JIT
correspondence remain separate instance certificates, with no runtime guards.

`make formal` passes. Full root tests passed at
`results/formal-byte-words/make-test.log`: 1,584 host passes, eight skips, 78
deselections, 346 lit passes and 201 unsupported. Later owned changes are Lean
and documentation only. The final project builds in real KVM at
`results/formal-field-reader/proof/`; field-config.json retains source/runtime
and launch. F3 next exports certificates for the restricted real LLVM/ELF
class and exercises actual verified/JIT field-reader subprograms.

The retained-reader delivery extension is merged in
`9d70cfbef45e9f36ce526864ac3abc443e9ae051`.
`Core/ChannelRecovery.lean` proves reader retention through arbitrary admitted
histories and delivery of any current message by an old held reader, including
messages sent after capture. Only the delivered slot is cleared; other queued
wire data, formats, producers and readers remain current. It is an available
model step, not a network progress or latency claim.

The checked neighbor counterexample has a well-formed state with an inactive
old producer's queued message. Version pairs 1/2 and 2/3 pass in both directions,
and every active producer passes the new reader, yet the retained oldest
format fails: reader 3 interprets logical 11 as 12. The full retained-format
admission obligation therefore refuses an unsafe deployment that active-only
or immediate-neighbor comparisons would miss. These are original version
bodies, not added per-message guards.

`make formal` passes. Full root tests passed under
`results/formal-channels/make-test.log`: 1,581 host passes, eight skips, 76
deselections, 346 lit passes and 201 unsupported. Later owned changes are
Lean and documentation only. The final frozen project builds in real KVM at
`results/formal-channel-recovery/proof/`; channel-config.json retains inputs
and launch. F3 next joins queued decoding to node/request versions and durable
acknowledgements and runs a native queued-upgrade/return illustration.

The executing-code progress endpoint is merged in
`a6e519bd399a4694463be9099b993ea7d5f278dc`.
`Core/ExecutionProgress.lean` extends an actual execution bridge with
`PrivateProgress`: bounded ghost private work, stability between abstract
advances and strict lexicographic decrease on productive implementation steps.
The endpoint assumes scheduling of those implementation steps, including steps
that leave the abstract machine unchanged. It does not assume abstract fairness.
`fair_endpoint` transports actual response events together with bridge safety,
all joined mixed-trust guarantees and checked obligations from any trace point.
`bounded_endpoint` places the response before initial hidden rank times the
implementation scheduling gap. Later identifier reuse remains allowed.

These are conditional execution results. Actual machine simulation, safety,
finite private work and productive native steps remain certificates to supply;
verifier admission and ordinary CPU fairness do not prove them. There are no
new runtime counters or tests. `make formal` passes. Full root tests passed
under `results/formal-trust-hidden-progress/make-test.log`: 1,581 host passes,
seven skips, 75 deselections, 346 lit passes and 201 unsupported. Subsequent
owned changes are Lean and documentation only. The final frozen source builds
in real KVM at `results/formal-execution-progress/proof/`, using
execution-config.json. F3 next supplies a finite private-step model instance
and the scalar mixed-body specialization, keeping native/compiler limits.

The raw-trace progress extension is merged in
`53284df5b87129c6574c75b449c192565e6fd9c7`.
`Core/EvolutionTraceProgress.lean` proves fair and bounded response events on
ordinary machine/event streams, deriving rather than assuming the annotation.
The productive predicate is strict decrease of the existing request measure
before the first matching response. Joined infinite invariant, operation,
atomic-switch and scope guarantees use the same actual stream. Suffix results
track any pending state; invocation results derive that state from a real
invocation and place its response strictly afterwards. Repeated identifiers
are distinguished by trace positions, without runtime generation checks.
Each suffix has its own explicit productive scheduling assumption. Completion
may abort; native step termination and CPU scheduling remain separate.

`make formal` passes. The full root suite passed for this continuation in
`results/formal-observe-final/make-test.log`: 1,581 host passes, seven skips,
70 deselections, 346 lit passes and 201 unsupported. Later owned changes are
Lean proofs and documentation only. The final frozen proof project builds in
real KVM at `results/formal-trace-progress/proof/`, using trace-config.json.
F3 next applies this raw-trace interface to the executable instances.

The observed-response extension is merged in
`298d7140647303c717106e4a9ad0cc64016ae14d`. Core/EvolutionResponse.lean tracks
one episode with a ghost response observation. After its actual response,
arbitrary actual execution continues, including identifier reuse. Weak
fairness guarantees a success-or-abort response event, not merely absence of
request metadata. A bounded scheduling gap places that event before initial
work fuel times the gap. Joined invariant, fixed-operation, atomic-switch and
scope guarantees hold over the same infinite stream.

The completed observation persists through later episodes. It is not a runtime
flag, generation guard or call counter. A checked counterexample constructs
an admissible infinite run that starves a pending request; static safety alone
does not imply liveness. Fairness is per tracked episode. The concrete
controller also needs progress-preserving step refinement: forward safety
simulation alone proves neither native termination nor fair CPU scheduling.
The completion result may abort and does not promise commit.

`make formal` passes. Full `make test LIT_JOBS=8` passed under
`results/formal-fair-progress/make-test.log`: 1,579 host tests, seven skips,
67 deselections, 346 supported lit cases and 201 unsupported. Subsequent owned
changes are proofs and documentation only. The full current proof project
builds with Lake in real KVM under `results/formal-fair-response/proof/`,
using fair-config.json. This is model proof checking, not a Linux scheduling
or native instruction bound.

The joint representation/code return is merged in
`f366919ab5dd3f4328945547e3f845081e5d8561`. `Core/EvolutionMemoryRecovery.lean`
constructs a global representation epoch followed by the complete retained
binding return. It returns to the captured format while keeping current
retained values, object descriptors/references, proof tiers and admitted code.
Required entries remain runnable on every transition; untouched bindings frame.
The result follows arbitrary physical histories with migration, internal
private writes, live admission, switches and promotion.

The extra epoch makes the model count inverse edits plus four transitions.
It does not bound field-copy instructions, population traversal or migration
latency. A successful return still requires global operation quiescence,
released affected dependency leases, held saved providers and required saved
bindings. Private bytes are initialized by the selected format, not rewound to
old snapshots. The observational inverse and default-initialization lemmas are
checked. Matching compiled artifacts and general native migration extraction
remain explicit interface obligations.

`make formal` passes. The full root suite completed under
`results/formal-memory-refinement/make-test.log`: 1,578 host tests, seven skips,
66 deselections, 346 supported lit cases and 201 unsupported. Subsequent owned
changes are Lean and documentation only. The final full proof project builds
in real KVM under `results/formal-memory-return/proof/`, using memory-config.json.
No real kernel migration or native instruction bound is inferred from this
proof compilation.

The mixed-trust complete-return extension is merged in
`5c3ab8d4a654295589bad732818716a8fe14d8f4`. `Core/EvolutionTrustRecovery.lean`
constructs the retained return after arbitrary live admission and promotion.
It keeps the current admitted family and current tiers at every transition,
while restoring saved touched bindings. No former native assumption or old
heap snapshot is reinstated. Required entries remain runnable; current objects,
references, layouts, data and untouched bindings survive. The complete private
abort preserves the same current evidence while operations run.

The proof derives its actual retained history from the mixed-trust history.
It needs neither a pre-prepared request nor post-state safety as a premise.
The existing retention, affected boundary, dependency release and required
saved-provider conditions remain explicit. The bound counts scheduled model
work, not native instructions, source waits or wall-clock time.

`make formal` passes. The full `make test LIT_JOBS=8` completed during this
extension's theory work: 1,574 host tests, six skips, 65 deselections, 346
supported lit cases and 201 unsupported. Its raw output remains
`results/formal-local-trust-endpoint/make-test.log`; subsequent owned changes
are Lean and documentation only. The final source, including per-transition
tier/family preservation, builds in real KVM under
`results/formal-trust-return-availability/proof/`, using
trust-availability-config.json. The earlier incremental proof run remains
under `results/formal-trust-return/`. These runs check proofs; they do not
supply a general native/compiler or physical allocator bridge.

Complete return and abort episodes are merged in
`9daef2828d2bfa6c3a4070b799e49432e635ddda`. Core/EvolutionEpisodes.lean no
longer requires an already prepared request. After a held-checkpoint history,
`complete_return` constructs a fresh invocation, private preparation, actual
inverse publication and response in inverse-edit count plus three transitions.
Runnable-entry facts are proved before and after every constructed step, rather
than imposed as ordinary-call checks. The return preserves current objects,
references, data and untouched bindings, including required newborn entries.
Publication still requires the affected boundary and released dependency leases.

`complete_abort` constructs a whole request/abort/response path in three
transitions without requiring publication quiescence. Its private steps keep
the whole running system and admitted family unchanged. Bounds count scheduled
controller work, not source waits, scheduler stutters or native wall-clock cost.

`make formal` passes. The full repository suite passes under
`results/formal-controller-progress/make-test.log`: 1,568 host passes, five
skips, 63 deselections, 346 supported lit passes and 201 unsupported. These
new definitions and proofs do not change host/compiler paths. The complete
fresh proof project builds with Lake inside real KVM under
`results/formal-return-episodes/proof/`; episodes-config.json records the input
and launch recipe. That is proof execution, not a native publication simulation.
The earlier transfer, mixed-trust and native-interface boundaries remain below.

The combined ownership/return extension is merged in
`8ae2cbda3fb803104ac5cd0fc9de5c10a13bc4f2`. `Core/EvolutionRetention.lean`
adds explicit cold keep/load/retire forms: retirement requires that a provider
is absent from held checkpoints. Finite and infinite preservation derive saved
code residency through code admissions, object lifetimes and staged switches.
Checkpoint capture is the initial running table of the episode; later code
families remain monotone, so old providers retain their admission facts.

`return_after_evolution` constructs an actual prepared successful switch after
an arbitrary such history. Its scope/provider facts follow from capture and
framing, rather than a target-safety premise. The return preserves current
memory, object descriptors and references, their expected layouts, required
runnable entries and all untouched bindings. Required objects born since
capture need no checkpoint entry. Existing old-reader acceptance follows from
the combined representation theorem. Private abort remains constructible in
one step while object calls run. Retaining a checkpoint does not imply eventual
quiescence or reverse completed I/O.

`make formal` passes. The full repository suite for this combined-model step
passes under `results/formal-evolution-theory/make-test.log`: 1,566 host tests,
five skips, 60 deselections, 346 supported lit cases and 201 unsupported.
These pure Lean additions do not change its host/compiler code paths. The full
new proof project builds with Lake in actual KVM under
`results/formal-evolution-retention/proof/`; `evolution-config.json` records the
fresh source and guest recipe. No kernel execution claim is inferred from that
proof build. Behavioral migration and native extraction/compiler/JIT interfaces
retain their separately stated assumptions.

The theory is merged on main in `053335ebe3`. `make formal` passes.
The full `make test LIT_JOBS=8` passes with the default Python interpreter:
1,554 host tests pass, five skip for unavailable prepared inputs, and 48 are
outside the host selection. All 346 supported lit cases pass; 201 remain
unsupported. Raw output is `results/formal-f2-accepted/make-test.log`.

The accepted Lean sources also build inside a real KVM guest with Lean 4.19.0.
Raw proof and compiler output is under `results/formal-f2-checked/proof/`;
`formal-build.log.gz` records the build and `launch.rc.gz` its zero status.
The reusable runtime and exact source archive are under `/workspaces/formal-inputs`;
`config.json` records the guest recipe. Earlier invalidated recipe output remains under `results/formal-f2/` and
`results/formal-f2-accepted/`. The corrected run executes Lean proof checking,
not a kernel replacement.

`Capabilities.lean` makes retained rollback code an invariant of checkpoint
ownership. A checkpoint protects only programs saved at affected keys. After
any allowed history, quiescence permits an actual return step, preserving
current heap data and unrelated bindings. Complete saved configurations leave
required entries runnable. The system theorem also requires dependency
consumers to release affected keys. Releasing retained code makes return
impossible in the checked model; the corresponding theorem states this limit.

The controller bounds scheduled work after boundaries, not scheduler fairness
or termination of arbitrary source code. Transfer now permits arbitrary changes
to an added private field while retaining the old abstract trace. Mixed-trust
proofs remove the assumption for a newly verified component and require an
explicit environment contract for whole-system safety. A checked counterexample
shows why verification of one component cannot constrain an arbitrary native
writer. General Linux execution, compiler and weak-memory bridges remain F3
instance obligations, not hidden premises discharged by these proofs.

Correction: the original F2 guest recipe ran Make above the prefixed project
and did not invoke Lake. Its zero status is invalidated as proof-build evidence.
The retained source archive was rerun successfully in `results/formal-f2-checked/`
with `/proof/formal` as the working directory. The wrong-directory output is
preserved. F1 used a root archive and its original actual Lake build is valid.
See `archive/lessons/guest-image-without-build-tools.md`.

## Return with objects born after the checkpoint

The extension is merged in `e6d12a74e0`. `Core/ObjectRecovery.lean` proves an
actual coupled-system return to the old factory while preserving every current
object, reference, object layout and current heap value. Required entries born
after checkpoint capture need no old snapshot binding: the old saved-provider
premise is needed only for restored keys. The proof derives runnable entries
from restored factory keys and framed current keys. It reuses the retained-code
capability and dependency ordering proofs; no old heap snapshot is reinstated.
Final removal is also available in the joint system after references, callers
and dependency consumers drain. Native ownership facts remain explicit.

`make formal` passes. The existing full repository test completion for this
proof-only extension is `results/formal-objects-theory-layouts/make-test.log`:
1,560 host tests pass, with five skips and 57 outside selection; 346 supported
lit cases pass and 201 remain unsupported. The complete project, including
the return and removal results, builds with the actual Lake command inside
real KVM: `results/formal-objects-return/proof/formal-build.log.gz` and
`launch.rc.gz`. `object-config.json` records its retained source and runtime
inputs. This is proof checking in the guest, not a kernel allocator claim.
