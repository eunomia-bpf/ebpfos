# In-process shared memory

`Guarantees.lean` binds a plugin closure to a tenant. Its captured private pointer
is part of the binding; the same code may serve both tenants. Either code
version can run in either tenant. `tenantScope` proves that commands only access
that tenant's private cell or declared shared memory. It is not an access test
in the running plugin. `localCertificates` proves own/peer preservation of the
shared flag representation and observation-preserving command independence.
`tenant_guarantees` applies the general composition theorem to any admitted
history. `cross_tenant_read_rejected` rules out the other private cell.

`Model.lean` retains the earlier explicit overlapping trace, address relocation
and unsafe-switch counterexamples. They remain checked.

The native implementation is in `../Examples/plugin.c` and `plugin_host.c`.
The plugin performs a direct atomic private load and shared store. The host
holds the tenant pointer and function pointer, starts concurrent batches,
changes bindings only after joining the old batch, and retains both loaded
objects until after rollback. Joining is cold boundary coordination, not an
added guard in plugin calls. The three phases co-run old/new, new/new, then
old/new while keeping current shared data.

Build/run with `make -C ../Examples run` (or from that directory `make run`).
The host compares aggregate observations after batches finish. This executes
native C and POSIX threads; it is not verified eBPF and has no checked C/compiler
bridge. The Lean result proves the stated abstract protocol; the KVM run tests
the concrete illustration. General C memory safety and compiler correctness
are explicit trust assumptions. No weak-memory theorem is claimed; the example
only loads fixed private values and stores an identical shared atomic value.

## Object layouts and draining

`Objects.lean` instantiates the new lifetime calculus. Its concrete history
creates an old object, changes the factory, and creates a new-layout object.
Both required object entries are absent from the checkpoint;
`return_preserves_newborn_objects` still constructs an actual factory return
that keeps their methods, layouts and runnable entries. `localContracts` and
`object_host_guarantees` give scoped direct-read and representation guarantees
for arbitrary admitted histories, rather than only the finite witness.

`../Examples/object_host.c` uses separate C structs with different value-field
offsets and immutable operation tables. Two workers retain borrowed references
while the factory returns to its original constructor. The creator releases
its references; an old object drains on its worker's final release, while a
transferred reference keeps the new object usable. A third object is created
by the returned factory. The read methods have no permission, version or layout
test. Reference counting is the host's ordinary ownership protocol, outside
the method call loop; the theory adds no per-call accounting.

The model's factory entry denotes selection metadata, not a verified allocator
or native pointer-return trace. The C allocator, constructor field initialization
and compiler are native trust
interfaces. The logical field addresses encode object identity and selected
layout; this is not a mechanized C memory-layout or allocator proof. The
distributed instance remains separate and retains its earlier message/storage
contract and explicit crash/partition limits.

## Joined evolution

The module Evolution.lean uses the joined admission/object/controller model.
Its initial state has an old live object and admits only generation one.
It constructs an old object call, admits generation-two factory and object
code while that call is active, and proves the old method still reads its
original field. The new code was absent from the initial admitted family.
The same prefix also follows the cold residency rules while holding a saved
factory checkpoint; saved_factory_retained derives its code residency.
The local read-only body obligations are discharged in the instance.
Continuing histories, including later factory switches, births and draining,
retain the common-table fixed-operation and atomic-switch projections.

This is a checked prefix and a theorem over arbitrary admitted continuations,
not a C trace extraction. The native illustrations above continue to exercise
factory return and overlapping layouts under their explicit platform contracts.

The module Episodes.lean constructs a forward factory invocation, preparation,
publication, new-layout object birth and response in the joined machine.
Its two_layout_complete_return then constructs a whole four-transition return
episode. Required entries remain runnable on every return step, the request
closes, and both object layouts and direct-read results survive. This example
starts with both code generations loaded; the live-admission prefix above is
the separate growing-family instance. Neither claims to extract C allocation.

`MixedTrust.lean`, `promoted_two_layout_return`, first promotes the old object's
method in the proof metadata, then executes that forward factory/birth episode
and the complete return. Both layouts and direct-read values survive; the old
method remains verified and the new method remains native in the model.
`native_peer_effects_explicit` shows that verifying the old writer discharges
its directed preservation obligation but does not erase an effect obligation
involving the native peer. The model's read-only body supplies these semantic
proofs. This does not certify the C host: its compilation, allocation, offsets,
ownership and memory-model interfaces keep their explicit contracts. Promotion
adds no operation or metadata check to the native method path.

`Memory.lean`, `upgrade_and_transfer`, realizes that promotion/factory/birth
history in one physical heap, transfers retained addresses to a new format
with a default private field and then directly writes that field.
`return_after_private_field` constructs a five-transition representation/code
return. It restores the old format and factory while retaining both current
object descriptors, direct-read values and the old method's promoted tier.
The epoch counts as one model transition, not a bound on copying or migration
latency. Typed pointer rewriting and C allocation remain explicit interfaces.

The native `../Examples/retained_fields.c` uses original and extended C structs
with different value offsets. Concurrent readers drain before each transfer.
After the new field is initialized, the example changes its private value and
the retained value, then returns by copying the current retained value into
the original layout. The method bodies perform direct field loads; pointer
and code selection happens once at the phase boundary. Its C trace is an
illustration alongside the Lean witness, not an extracted compiler proof.

`Progress.lean` constructs an infinite observed episode with a real old-object
read between controller preparation and abort. `bounded_turns` proves a model
scheduling gap of two; `observed_abort_with_reuse` derives an actual response
before the fuel-times-gap bound. The old call is still active and its direct
read value survives. Later execution reuses the same identifier while the
first episode's completed observation remains true. This is one chosen model
schedule, not a bound on POSIX scheduling.

The native `../Examples/control_progress.c` has an original blocking operation
with two direct reads and ordinary barrier waits as its workload. Private
preparation and abort respond twice, reusing the identifier, before the host
releases that operation. No version or permission check is added to the
operation. The run illustrates available private control while source work
is blocked; it proves neither a C/compiler bridge nor a native scheduling bound.

`raw_run` constructs the same actual machine history without using observation
flags. `canonical_observation` proves the earlier explicit annotation is exactly
the one derived from the raw trace. `raw_response_with_reuse` obtains its first
response from the raw-trace bounded theorem. `twice_run` extends the history so
the reused identifier also responds; `reused_invocation_responds` applies the
invocation-suffix theorem at the second invocation, giving a later response
while retaining the old object's field. Its earlier response cannot satisfy
this strict ordering. These scheduling witnesses are mathematical schedules,
not guarantees of pthread barriers or the host scheduler. The existing native
control example independently exercises both abort responses before releasing
the original blocking operation; no C-to-model progress bridge is claimed.

`Implementation.lean` discharges the new private-work certificate for a lower
controller model. One private step precedes each control transition; foreign
steps may include admissions or proof promotions. Its actual bridge projects
private work to a source stutter and preserves the source invariant and the
private bound. A concrete infinite witness promotes the old read method while
a request is pending, performs private work, aborts, performs private work and
responds. `response_after_hidden_work` derives the response bound and retains
the promotion and old field value. The bridge's safety predicate is the stated
model invariant, not a physical C memory-safety proof. This is a semantic
implementation witness, not extracted pthread/C code; the existing native
control illustration retains its independent compiler and scheduling limits.

`Queued.lean` instantiates static channel compatibility with shared records:
producers may vary a private word while every retained consumer reads the
common field directly. `histories` and `retained_reader` retain current queued
records through later admission/return histories. The shared-memory part of
`queued_messages.c` keeps producer-owned records until another module's reader
thread completes; both directions use ordinary join/ownership ordering.
It is a concrete illustration, with no extracted compiler or allocator proof.

`Queued.byte_histories` gives the retained-format trace result on explicit
32-bit little-endian bytes. The standalone `byte_fields.c` links the original
`field_readers.c` bodies and checks native record representation and both
public readers, with the private query distinct. This fixed-layout example
retains its native ABI/compiler interface; the general queue/allocator bridge
is not supplied by the field-load certificate.

`Queued.byte_private_stores` proves retained-byte interpretation survives
arbitrary statically separated private-store histories. The shared byte theory
also proves observation-preserving read/write and write/write commutation.
The in-process `byte_fields.c` now executes original store bodies concurrently
with retained reads; the eBPFOS fixture separately validates those same bodies.
This does not extract the distributed queue/storage implementation or infer
its network, publication, native ownership or serializer contracts.

`Words.lean` discharges source widths for the existing tenant body and applies
its proved local pairs and scope certificate to actual word-cell byte
executions. `tenant_byte_guarantees` keeps the same-byte fixed run, accepted
shared flag and each scope's reference trace. `cross_tenant_byte_rejected`
protects every byte of the other tenant's private cell. This covers the model;
the native host still has explicit compiler/ABI/ownership contracts.

`ByteEpoch.upgrade_and_transfer` and `return_after_private_field` realize the
promoted two-layout object host on actual byte words. Promotion, factory
publication, post-capture object birth, transfer, private word mutation and
complete retained return form one proved execution; both objects, retained
values and current proof tiers survive. Source body width and initial word
bounds are proved, with no native safety inference from a model tier.
The new `epoch-words` native illustration exercises two finite payload layouts
and current-data return. Its cold C helpers/allocator are not extracted proofs.

`FiniteTransfer.lean` now proves all fields of every finite host record in
`FiniteCopy.live_record`, current retained data in `current_return`, and every
byte of an unchanged return in `unchanged_return`. `record_inverse` proves
the actual two-word/three-word address map. `valid_plan`, `ready_arena` and
`defaults` discharge the finite arena's static transfer obligations, including
untouched storage; `finite_epoch` derives an actual joined byte epoch. This
case has a zero-filled exterior and a source supported on its finite owned
arena, rather than assuming arbitrary global data can be discarded.
`finite_records.c` illustrates cold conversions on separate live arrays;
`finite_records_example.c` checks both retained fields, added-field changes
and complete surrounding guards. Source/target ownership, native allocation,
C/compiler extraction and weak-memory interfaces remain explicit.

`InPlace.lean` proves joined `InPlaceHost.growth_epoch/return_epoch` on the
same byte heap, keeping all current metadata. `growth_ready`, `return_values`
and `return_ready` discharge the actual plan and untouched-storage facts;
finite supported owned arenas and original operation boundaries are explicit.
Return copies current retained values and really zeros retired capacity;
it does not assume that compaction restores unused words. The host's global
exterior is zero in this concrete model, while the general algorithm separately
proves arbitrary ambient byte frames. Matching code/format artifacts, native
allocation, pointer ownership and extraction remain interfaces.
`inplace_records.c` illustrates the cold algorithm without a source buffer;
its driver compares zero-tail exactness, current data and surrounding bytes.

## Native allocated pointer graph

`NativeGraph.lean` defines the exact three-field source and extended layouts
used by `Examples/native_graph.c`: scalar, next pointer and interior pointer.
`typed` proves the plan's field kinds and `prepare` derives successful native
allocation, graph conversion, zero private fields and the older-memory frame.
The source layout is contiguous; the extended layout inserts one private word.
The general graph proof allows cycles and shared targets and rewrites the
complete stopped root set. `native_graph_example.c` uses ordinary C pointer
loads/stores after publication, then returns current modified data into the
retained allocation without a new allocation. The native arena's initial
reserved ownership and compiled-C correspondence remain the ordinary platform
interface; no allocator implementation axiom or hot forwarding guard is added.

`Examples/x86_publication.c` tests release/acquire completion and instruction
serialization between stopped native operations. Its two entries are ordinary
compiled functions, not generated code or an alternative JIT. The checked TSO
history proof is `Replacement.X86Switch.switch_linearizability`.

## Late-bound outer decisions

`RuleSelection.lean` uses the same plugin body relation with arbitrary
operation-context rules. `histories` proves fixed-root trace consistency,
including queued continuations after rule update/removal. Providers have no
scope or owner attachment; `same_object_different_choice` demonstrates two
stable sampling contexts for the same task, cgroup and object selecting
different versions. `deferred_after_update` constructs a complete history
whose parent ends before its old callback resumes on another thread after a
rule change; `deferred_consistent` proves guarantee 1 for that trace.

The creation-pinned object examples remain a draining policy specialization.
Compatible cached table selections may change at original quiescent
boundaries in the general model. The native `late_rules.c` example uses
current shared data, direct cached method pointers and retained callback
function pointers through update, removal and child work. Work without a
parent resolves at its own outer boundary. No rule/epoch check is inserted
in an ordinary plugin method; compiled-C correspondence stays explicit.

## Rule changes and moving graphs

`RuleTransfer.lean` joins the native graph executor to the rule machine.
`cache_quiet_not_drained` proves that the earlier complete queued-after-update
history permits cache invalidation but not graph movement. `prepare_epoch`
and `return_epoch` derive the concrete native transition, fresh policy epoch,
well-formed decisions, graph and roots; accepted return keeps the allocation
cursor. The stronger cold boundary includes queued descendants as well as
active callers. Old caches become stale, so a new root must resolve again.

`late_graph.c` uses the existing native graph implementation and real POSIX
callbacks. Old/new ordinary methods directly update scalars and follow native
pointers. After parent and child drain, migration uses their latest data;
return uses current new data and retained original storage, without allocation.
Cold controller accounting is illustrative. Native source compilation and
complete production lifecycle coverage remain explicit interfaces.
