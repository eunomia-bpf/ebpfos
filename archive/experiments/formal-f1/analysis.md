# F1: local obligations and composition

The one-buffer transfer theory is merged in
`c42d9abe605a24ade993ca4de65fee67b6080378`. `InPlace.execute` reads and
writes the current byte heap; it needs no physical source snapshot.
`input_frame`, `refines` and `snapshot` derive exact immutable-source
specification agreement from a static no-earlier-write/later-read condition.
`terminates/remaining` count actual modeled word stores. The checked
wrong-order witnesses lose original values when snapshot order is reused
with overlapping source and target bytes.

`grow_safe/compact_safe` discharge ordering for arbitrary finite arrays,
high-to-low for expansion and low-to-high for compaction.
`grow_snapshot/compact_snapshot`, word/frame/length results and
`grow_bounds/compact_bounds` cover every field, every surrounding byte and
all source/target cells within the declared arenas. This remains a stopped
32-bit-cell algorithm; native machine-address fit, capacity/lifetime,
pointer graphs, compiler extraction, JIT and weak-memory correspondence
remain interfaces. Compaction preserves unused current tail capacity; it
does not implicitly restore that capacity to an old zero state.

Final `make formal` and frozen-source KVM compilation pass under
`results/formal-inplace-bounds/proof/`. The earlier order-only guest and
its source recipe are retained separately. The fresh root suite's host
phase passes 1615 tests (10 skips, 85 deselections), while its compiler
phase finds 10 missing-input failures: the catalog still named a retired
`.build/wk-link-image/image/vmlinux`. Input repair
`487c80eaf964178dcbc3612377347da2848df20b` selects the current full image
and retains original LLVM helper IR with copied BTF for the stock-helper
case. The affected-case retry passes nine runnable cases; its remaining
helper failure then passes with the proper source IR fixture. Together
with the unchanged initial 336 compiler passes, all 346 supported cases
pass; 201 remain unsupported. The original failure and both retry logs are
retained, not presented as an uninterrupted successful root command.
No compiler matcher, kernel rule or original source body was weakened.
F2 next connects one-buffer preparation, current-data return and explicit
clearing of retired capacity where a stronger old representation needs it.


Finite transfer code is merged in `9e4c489670d0d5f7be0ba97f8c66eead8a2e4826`.
`FiniteTransfer.written`, `unwritten`, `byte_frame`, `append` and `commute`
prove exact fields, surrounding bytes and disjoint immutable-source plan
composition. `terminates`, `remaining` and `completion_invariant` give a
finite copy cursor and exactly one modeled word store per move. Static
`Valid` and `Ready` facts let `epoch` derive the joined stopped byte epoch.
The latter requires correct untouched target storage; no infinite
initialization executes. Source snapshots are stopped and held separately.

`FiniteRecords.population_word` and `return_word` cover every field of
every record for arbitrary finite counts, offsets and 32-bit data. Distinct
destinations, exact three/two stores per record and byte frames around
both arenas are proved. This closes a pointer-free finite traversal case,
not allocation, source/target lifetime, arbitrary pointer graphs, compiler
extraction or weak-memory correspondence. No ordinary-path policy test
is added, and all finished theorems are checked without placeholders or
project axioms.

`make formal` and fresh full `make test LIT_JOBS=8` pass: 1610 host tests,
10 skips and 84 deselections; 346 compiler tests and 201 unsupported.
Raw tests are `results/formal-finite-records-return/make-test.log`. Final
sources build in real KVM under `results/formal-finite-records-return/proof/`.
The earlier plan and forward-only source/guest recipes are retained
separately; `finite-transfer-config.json` selects the final return source.
F2 next connects finite preparation to continuation and current-data return.

The joined byte realization is merged in
`651ece30e6dd9a26fc795e4e28645feff4d9f840`. `WordPacking.view_encode` and
`encode_view` prove exact word/byte round trips, including every individual
byte. `EvolvingBytes` retains one byte heap with the full object, request,
registry, binding, admission and trust metadata. Stopped epochs preserve
retained logical state and initialize private words; defaults and ordinary
writes have static 32-bit bounds. There is no ordinary-path fit or format test.

`physical_step`, `project_next`, `action_result`, `history`, `composition` and
`infinite_composition` derive scalar transitions and observations from actual
byte updates and carry the joined model's fixed-operation traces, atomic
switch histories, scope views and currently admitted representations through
object/reference/admission/promotion histories, transfer and private writes.
Post-state agreement is a theorem, not an admission premise. The finite and
infinite proofs are checked without placeholder proofs or project axioms.

This is the sequentially consistent 32-bit-cell representation model. Its
whole mathematical heap transformer is not an implemented native allocator,
population traversal, pointer-rewriting algorithm or general migration
compiler. Native boundary/ownership, weak memory, extraction and JIT contracts
remain explicit. A model epoch counts one transition, not constant native work.

`make formal` passes with warnings as failures. Fresh full `make test LIT_JOBS=8`
passes: 1606 host tests, 10 skips, 83 deselections; 346 supported compiler tests,
201 unsupported. The raw log is `results/formal-evolving-bytes/make-test.log`.
The frozen project builds in real KVM with zero launch status under
`results/formal-evolving-bytes/proof/`; `evolving-bytes-config.json` retains
source and toolchains. F2 next proves continuation realization and complete
retained return through the byte representation.

The whole byte-running theory is merged in
`b0c72f6174f584adf32a9d585c0bf9fb75591492`. `WordMemory` gives logical cells
disjoint four-byte physical fields. `view_write` and `direct_memory` prove
actual byte updates and results implement the original calculus for every
fitting 32-bit value. The width counterexample proves truncation would break
this simulation without the source obligation. `cell_visible` and
`physical_noninterference` protect all visible bytes, including read results.
No runtime width, permission or version check is inserted.

`WordRunning` keeps one byte heap plus original binding, operation and code
residency metadata. `project_step` derives the source transition from the real
byte update, rather than requiring post-state simulation as an admission
premise. `byte_trace_equivalence` constructs the fixed-configuration machine
on the same byte states, with the same complete observations and interleaving.
`infinite_byte_consistency` proves this for actual infinite streams as well.
Both also project to the original version-consistency results. Ordinary effects
stay interleaved. The fragment has nonoverlapping 32-bit cells and sequential
consistency; arbitrary overlapping C objects, pointer lifetime/allocation,
weak memory and native source/JIT extraction remain outside it.

`make formal` passes with warnings as failures. Fresh full `make test LIT_JOBS=8`
passes: 1604 host tests, 10 skips, 83 deselections; 346 supported compiler tests
and 201 unsupported. The raw complete log is
`results/formal-word-running/make-test.log`. The final frozen project builds
in real KVM with zero launch status under `results/formal-word-running/proof/`.
`words-config.json` retains the source and toolchains. F2 next joins scope and
mixed-trust certificates to these derived byte transitions.

The byte-effect theory is merged in `113b3b85f980540ac38dc11673daea553ac376cf`.
`Core/ByteEffects.lean` proves full-byte store commutation, retained-load
preservation, visible-byte framing and observation-preserving read/read,
separated read/write and separated write/write independence. Actual byte heaps
and both original results are preserved; different same-field writes fail the
condition. A checked overlapping-store example changes the retained read,
although the starting addresses differ. No runtime access guard is introduced.

`resource_certificates` derives the existing resource theory's own/peer
obligations from separated source write footprints; `version_composition`
preserves every admitted version's retained value through arbitrary interleaved
byte-command histories, keeping the commands and results in the trace.
`protected_history` and `protected_infinite` cover finite/infinite sequences
of separated stores. Read authority, original argument lifetime and actual
compiler/ISA correspondence remain separate obligations.

`make formal` passes. The full root host prerequisite passed (1598 tests,
10 skips, 83 deselections); its tool session ended during lit. Resuming the
unfinished Make prerequisite with `make test --old-file=host-test LIT_JOBS=8`
passed all 346 supported compiler tests, with 201 unsupported. The completed
host result was reused without repeating unchanged tests. Both parts and the
resume command are in `results/formal-byte-store-composition/make-test.log`.
The final frozen sources build in real KVM with zero launch status under
`results/formal-byte-store-composition/proof/`; `store-config.json` retains
that source/toolchain recipe. Earlier KVM snapshots under `formal-byte-effects`
and `formal-byte-local-effects` also passed before the resource-composition
extension; the final snapshot is the accepted current proof. F2 next closes
the restricted store instruction/source interface.

The finite-width byte-field extension is merged in
`bf974f3dd6db382f9b0f0b8ed1b7a71cd5343624`.
`Core/Bytes.lean` proves little-endian 32-bit extraction and direct loads,
four-byte store/load round trips, read/store frames and retained-field decoding
independent of a producer-private word. The byte representation supplies the
queued-format compatibility contract for every 32-bit value. The address and
field-extent results derive nonwrapping pointer arithmetic and containment of
all four read bytes from an original readable-object contract. These are proof
conditions, not executable bounds or version tests.

`make formal` and full `make test LIT_JOBS=8` pass: 1,584 host passes, eight
skips, 78 deselections, 346 lit passes and 201 unsupported. Raw tests are
`results/formal-byte-words/make-test.log`. The frozen complete Lean project
builds in real KVM under `results/formal-byte-words/proof/`, using
byte-config.json. Actual pointer lifetime, concurrent environment and
compiler/ISA correspondence remain instance obligations. F2 next connects a
restricted field-reader instruction class to these byte semantics, observing
the loaded value at its read rather than rereading memory at return.

The queued-format calculus is merged in
`ad00babf770a93763cd07ee19ba1b1eb14771ddf`. `Core/Channels.lean` separates
active producers, retained format contracts, retained readers and queued wire
data. Admission checks the new reader against every retained producer format,
including stopped producers with in-flight messages, and the new writer
against retained readers. Format forgetting requires producer shutdown and
queue draining. Provenance and logical values are ghost history; no version
tag, decoder guard or per-message compatibility check is introduced.

Preservation derives correct queued decoding from these static conditions.
Finite actual decoder traces and logical-value reference traces coincide in
both directions; infinite actual traces refine the same reference across
arbitrary admission, shutdown, delivery order and drained format retirement.
`make formal` and full `make test LIT_JOBS=8` pass: 1,581 host passes, eight
skips, 76 deselections, 346 lit passes and 201 unsupported. Raw tests are
`results/formal-channels/make-test.log`. The final frozen proof project builds
in real KVM under `results/formal-channels/proof/`; channel-config.json records
retained inputs and launch. These are resource-level safety/refinement proofs,
not network delivery, crash durability or arbitrary serializer/compiler proofs.
F2 next derives retained-reader delivery after arbitrary later history and
exhibits failure of checking only a neighboring active version.

The mixed-trust/hidden-work extension is merged in
`b80f150274b6789a89be2af34ea6702d35ef0f90`.
`Core/EvolutionTrustProgress.lean` proves fair response and all joined infinite
guarantees across admissions and promotions. Checked obligations persist from
any trace position; admissions and promotions cannot masquerade as productive
request work. Its bounded response theorem retains the explicit scheduling gap.
`Core/HiddenProgress.lean` proves fair/bounded primary completion when productive
steps may consume only private implementation work. The ghost rank while pending
is F*(B+1)+R. Abstract progress can reset private work within B; otherwise that
work must not increase. Neither counters nor checks are inserted into execution.

`make formal` and full `make test LIT_JOBS=8` pass: 1,581 host passes, seven
skips, 75 deselections, 346 lit passes and 201 unsupported. Raw tests are at
`results/formal-trust-hidden-progress/make-test.log`. The frozen complete Lean
project builds in real KVM at `results/formal-trust-hidden-progress/proof/`;
trust-progress-config.json retains its source and launch. This proves finite
hidden work under explicit certificates, not arbitrary native termination.
F2 next transports those certificates through an executing-code bridge.

The canonical-observation extension is merged in
`8279aeed3b70695a55da37aa88bff4819724de74`. `Core/EvolutionObserve.lean`
classifies every actual retained step of an outstanding episode as productive
work or interference preserving the request without responding to it.
Productive work is equivalent to strict decrease of the finite request measure.
The trace alone determines the completion observation: `seen_iff`,
`observe_run`, `observe_equivalence` and `observation_unique` prove exact
lifting, erasure and uniqueness, including arbitrary later identifier reuse.
Without held checkpoints every running-system step also lifts directly.
No annotation premise, runtime flag or scheduler assumption is needed for
these safety statements.

`make formal` and full `make test LIT_JOBS=8` pass: 1,581 host tests,
seven skips, 70 deselections, 346 supported lit passes and 201 unsupported.
Raw tests are `results/formal-observe-final/make-test.log`. The final frozen
source builds with Lake in real KVM under `results/formal-observe-final/proof/`;
`observe-config.json` records the retained inputs and launch. The earlier guest
under `results/formal-observe/` checked the initial lifting fragment. These
are proof-checking runs, not a general native scheduler or compiler proof.
F2 next derives response guarantees directly from ordinary running traces.

The fair-controller extension is merged in
`df883f2938915330d623d6ed5cc90ef7cee96b83`. Core/FairProgress.lean proves
finite descent under weak fairness and a total-transition bound under bounded
scheduling gaps. Core/EvolutionFair.lean applies these results to real joined
controller work interleaved with arbitrary foreign operations, admissions,
objects and other controllers that preserve this episode's request.

Every outstanding request has enabled work: private abort while calls run, or
response after a decision. Weak fairness gives eventual closure. A gap of G
model transitions gives initial work fuel times G; N pending edits have N+2
fuel. The same infinite stream retains fixed operation traces, atomic switch
history, scope projections and all joined invariants. A fresh invocation after
response is a different episode. Fairness is an explicit scheduler assumption,
not a runtime guard or a proof of Linux scheduling/native-step completion.
Commit is not guaranteed; completion may abort.

`make formal` and full `make test LIT_JOBS=8` pass: 1,579 host tests, seven
skips, 67 deselections, 346 supported lit cases and 201 unsupported. Raw output
is `results/formal-fair-progress/make-test.log`. The full new proof project
builds with Lake in real KVM under `results/formal-fair-progress/proof/`;
fair-config.json retains the recipe. This proves model liveness under stated
scheduling assumptions, not a native timing bound. F2 next identifies the
actual response event and handles tracking through later identifier reuse.

The joined physical-memory extension is merged in
`2d4a8f72e66d20103508f1e51d166b17008effb5`. `Core/EvolutionMemory.lean` gives
the mixed-trust evolving system one physical heap. Formats inject retained
logical cells into physical addresses and initialize other fields from declared
defaults. The proof derives heap changes and read results from the actual
operation/object/dependency/switch rules, then proves the relocated command is
a direct physical instruction with the same result and retained effect.

Global quiescent epochs and internal private-field writes preserve the same
joined finite/infinite guarantees. All metadata, including objects, leases,
requests and proof tiers, survives transfer. The constructive continuation
result realizes every accepted logical history in the new physical format;
this is behavioral transfer, not only initial-state agreement. Ordinary source
actions and outputs are not erased. Formats describe static code relocation,
not executable per-access checks.

`make formal` and full `make test LIT_JOBS=8` pass: 1,578 host tests, seven
skips, 66 deselections, 346 supported lit cases and 201 unsupported. Raw output
is `results/formal-memory-refinement/make-test.log`. Final proof sources,
including constructive continuation, build in real KVM under
`results/formal-memory-refinement/proof/`, using memory-refinement-config.json.
The earlier incremental guest is retained under `results/formal-evolving-memory/`.

The model uses scalar cells and global operation quiescence. Pointer rewriting,
alias/allocator correspondence, selective epochs, first-access migration and
arbitrary generated migration/compiler bridges remain explicit instance work.
General behavioral representation certificates retain their separate scope.
F2 next connects retained code return with representation return and current data.

The mixed-local-trust extension is merged in
`1d29dfbe72294b52e0fac22c5993a5a90e3498d2`. `Core/LocalTrust.lean` splits
own preservation, directed peer preservation and two-body effects. A verified
writer proves its native reader's declared invariant; effects with an
unverified peer retain an explicit assumption. Promotion takes no obsolete
native assumption: it reuses old checked proofs, requires proofs for newly
checked obligations and assumes only those still unchecked. Admission requires
evidence only for newly relevant obligations.

`Core/EvolutionTrust.lean` combines this evidence with the actual evolving
machine. Finite and infinite histories preserve the joined guarantees across
admissions and promotions. Previously checked obligations never become assumed
again. Promotion changes only ghost annotations and projects to a stutter; it
adds no runtime call-path work. The conditional verified endpoint requires an
actual execution bridge, not merely a verified tier label. Structural, scope,
compiler, native boundary and lifetime contracts remain explicit.

`make formal` and full `make test LIT_JOBS=8` pass: 1,574 host tests, six skips,
65 deselections, 346 supported lit cases and 201 unsupported. Raw output is
`results/formal-local-trust-endpoint/make-test.log`. The final proof sources,
including the joined verified endpoint, build in real KVM under
`results/formal-local-trust-endpoint/proof/`; trust-endpoint-config.json records
the retained recipe. The earlier incremental KVM proof run is retained under
`results/formal-local-trust/`. These runs check Lean proofs, not a general
Linux compiler or native-memory bridge. Mixed-trust retained return is next.

The joined-controller progress extension is merged in
`39725841a7f1da331773d6e44491dd4a57928394`. Core/EvolutionProgress.lean counts
actual labelled transitions, including silent preparation. It constructs
invocation and response, and exactly one preparation step per remaining edit
in the evolving machine. All private states preserve the actual running system,
admitted providers and unrelated requests, so required entries stay resident
without requiring operations to be quiescent during preparation.

`work_bound` covers every scheduled work history of one invoked episode:
remaining edits plus commit-or-abort and response. It includes early abort and
ends before a fresh invocation reuses the request identifier. Foreign threads,
scheduler stutters, source waits and eventual quiescence are not bounded.
These counts are proof witnesses, not added runtime counters.

`make formal` and the full `make test LIT_JOBS=8` pass: 1,568 host tests,
five skips, 63 deselections, 346 supported lit cases and 201 unsupported.
Raw output is `results/formal-controller-progress/make-test.log`. The complete
fresh project also builds with Lake in real KVM under
`results/formal-controller-progress/proof/`; progress-config.json retains the
recipe. This validates the mathematical controller theorem, not native
publication latency. Complete retained return from fresh invocation is the
next F2 extension; source/compiler and physical migration limits remain as
stated below.

The combined evolution theorem is merged in
`b6d9b13032f63f9a1dee2385d885ff07c973c518`. `Core/Evolution.lean` joins growing
code families, typed object creation/draining, dependency leases and staged
switches over one binding store. Finite and infinite composition simultaneously
provide fixed-configuration operation histories, atomic switch histories with
explicit object-lifecycle interference, per-scope refinement, all currently
admitted representation invariants, call lifetime and layout validity.

Only a newly admitted version supplies its current-state invariant and local
pairs; no unproposed code's invariant is assumed at initialization. Old pair
certificates are reused. Retained readers accept current data across later
admissions, and selected methods still expect the surviving object's layout.
Actual controller and publication steps are constructible. Object lifecycle
patches in the atomic specification cannot change a process/global factory;
`factory_change_is_commit` identifies such a change with a successful commit.

`make formal` and the full `make test LIT_JOBS=8` pass: 1,566 host tests,
five skips, 60 deselections, 346 supported lit passes and 201 unsupported.
`results/formal-evolution-theory/make-test.log` retains the full output.
The fresh complete project builds with Lake inside real KVM under
`results/formal-evolution-theory/proof/`; `evolution-config.json` records the
build recipe. This validates the checked mathematical development, not a
compiler or concrete kernel simulation. Retained checkpoint ownership is the
next combined-model extension; behavioral migration and native/extraction/JIT
contracts keep their separately stated scope.

F1 is merged on main in `49c5a9f7ac`. `make formal` passes. The full,
unmodified `make test` also passes after installing the declared test
dependencies: 1,553 host tests pass, five require prepared inputs and are
skipped; the lit run passes all 346 supported cases, with 201 unsupported cases
left explicit. An earlier completed command used the workspace test
interpreter; the later default-interpreter command is retained in
`results/formal-f1-accepted/make-test.log`.

The current Lean project also builds with `make formal` in a real KVM guest.
Its compiler identity is Lean 4.19.0. Raw output is under
`results/formal-f1-accepted/`; the exact guest build output is
`proof/formal-build.log.gz`, with the compiler output in
`proof/lean-version.txt.gz`. Earlier development guest builds are retained
under `results/formal-f1/`, `results/formal-f1-final/`,
`results/formal-f1-admission/` and `results/formal-f1-composition/`.
The reusable runtime and source bundles remain under `/workspaces/formal-inputs`.
The configuration is `config.json`; the workstream extract is `formal/results.csv`.

The code adds local own/peer representation obligations and the
identical-or-independent effect alternative. Existing pairs are reused when
a new version is admitted. A new version must establish its representation
invariant on current data; future versions are not silently assumed valid in
the initial state. Finite and infinite execution results preserve the active
representations, fixed operation configurations and scope-projected traces.
The staged theorem connects actual operations, dependency leases and atomic
switch histories through one table. The resource-parametric theorem separates
the composition argument from physical shared memory.

There are no project axioms or placeholder proofs in these results. This KVM
run checks Lean compilation and proof checking. It does not execute an eBPFOS
component replacement and is not a kernel source-to-model or weak-memory proof.
Those instance obligations remain separate.

## Object lifetime extension

The extension is merged on main in `7ef9a1e04c`. `Core/Objects.lean` adds
creation, retained method/layout descriptors, reference transfer and release,
and final destruction. It derives creation quiescence from the active-call
invariant, rather than requiring a new allocation-time stack scan. Existing
objects keep their table and layout across caller-view changes; their code
stays resident, and active calls prevent destruction after external references
are released. Typed histories require certificates only for newly allocated
objects and prove that every selected method expects its retained layout.

Finite and infinite versions of the scoped local-to-global theorem cover these
lifetimes. `Core/ObjectSystem.lean` couples them to dependency leases through
one binding store. Fresh objects cannot already have active dependents; this
is derived from the registry invariant. Physical allocation, field initialization
and stale native pointers are not magically proved by method-table lifetime.
They retain the explicitly stated native/verified interface obligations.

`make formal` and the full `make test LIT_JOBS=8` pass. The latter passes 1,560
host tests, with five prepared-input skips and 57 tests outside the host
selection. All 346 supported lit cases pass; 201 remain unsupported. Raw output
is `results/formal-objects-theory-layouts/make-test.log`. The complete updated
Lean project builds in real KVM with the actual Lake command, recorded in
`results/formal-objects-theory-layouts/proof/formal-build.log.gz`. The source
archive is retained under `/workspaces/formal-inputs`, named by
`object-config.json`. Earlier incremental guest builds remain under
`results/formal-objects-theory/` and `results/formal-objects-theory-accepted/`.
This is guest proof compilation, not execution of a kernel allocator.
