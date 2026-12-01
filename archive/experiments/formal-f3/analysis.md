# F3: three running-system instances

One-buffer instances are merged in
`f1b173a7cbbe0e04f28d850a9d884315f3100f23`, integrated with maintainer
instructions by `ce720b79bed9e0be6c17f9057b554cefd3a1407d` before push.
The host's `InPlaceHost.growth_epoch/return_epoch` prove actual joined
transitions on the same heap. Source support, concrete format/defaults,
static plan values, distinct target cells and correct uncovered storage are
discharged for both directions. Accepted return copies current retained
fields and explicitly zeros retired capacity, preserving complete current
metadata. The finite owned arena's zero exterior, original operation
boundary and matching compiled formats remain stated conditions.

`EBPFOS.InPlaceCopy.plan_store` derives a one-current-heap step, complete
certified original STXW/EXIT execution and full original field authority.
The code map separates the proved portable algorithm from the product's
stopped snapshot implementation and names `rt_epoch_snapshot_write`'s real
managed-tail clear. Arbitrary in-place migration extraction and original
pointer/allocator, frontend/JIT and weak-memory correspondence remain
interfaces. `Rolling.InPlaceBatch.payload/current_return` concern stopped
local payload conversion, retaining separate distributed storage, delivery
and channel contracts rather than asserting a global distributed stop.

The native `inplace_records.c` receives just one word-array pointer and its
count. Its cold high-to-low growth, low-to-high compaction and explicit tail
clear add no ordinary-path checks or source snapshots. The new example
exercises counts 0 through 257 (33153 records), all retained fields, wrapping
current key updates, current private writes, unchanged exact zero-tail
return, added-field independence, untouched compaction capacity and guard
bytes. Native allocation, C/compiler extraction and pointer graphs remain
unproved; these finite executions are not the universal algorithm proofs.

`make formal`, strict static native compilation and the host illustration
pass. Final frozen proofs and native conversion pass together in real KVM
under `results/formal-inplace-instances/instances/`: formal=0
inplace_records=0. The recovered F1 full repository suite is reused; only
the movable formal project and example changed. Old fixtures were not
replayed. The push race integrated maintainer commits without replacing
pending W4 text or other workstreams' index entries. F4 next names these checked
results, exactness conditions and remaining interfaces in the paper and
supplied related-work positioning.


Finite-transfer instances and native examples are merged in
`b282f0b173d56eaf462cd41c54a98794eb1a2b8e`. The in-process host proves all
fields of every finite record, current-data return and exact unchanged byte
return. Its concrete two-word/three-word address map has a proved inverse;
`valid_plan`, `defaults` and `ready_arena` discharge the static plan and
untouched-storage obligations for a finite supported owned arena with a zero
exterior. `finite_epoch` then constructs a joined byte transition, with the
original operation boundary. Other live global data is not silently discarded.

`EBPFOS.FiniteCopy.plan_store` derives one finite-copy byte step, a complete
original STXW/EXIT execution and its full field authority from the exported
certificate and original borrow. `argument_data` proves exact 32-to-64-bit
argument transport. Concrete certificates are the actual old/new readers and
new writer. The code map names field generators, bounded snapshot population
loops, stopped publication, original verifier/JIT and current-data return.
It distinguishes failed-preparation backup restoration from accepted return;
no arbitrary C-loop, pointer/allocator, frontend or JIT correctness is inferred.
The distributed interpretation proves local finite batch payload conversion
and current-data return; storage/delivery/channel obligations remain separate.

The native cold `finite_records.c` loops reuse original forward/backward
payload helpers. The example checks sizes 0 through 257 (33153 records), both
retained fields, exact unchanged byte return, wrapping current key updates,
current private updates, independence from changed added fields and full
neighboring guards. It uses separate live arrays, with allocation and C-loop
extraction explicitly unproved. These are finite experiments, not universal
native proofs. No original hot-path leaf or runtime policy check changed.

`make formal`, the strict static native build and the host illustration pass.
Frozen proofs and the new native example pass together in real KVM under
`results/formal-finite-instances/instances/`: formal=0 finite_records=0.
The fresh full repository suite from F1 is reused unchanged; only the movable
formal project, example, code map and Lean toolchain lesson changed. Existing
unaltered native/JIT fixtures were not replayed. The new lesson records a
Lean 4.19 address-alias arithmetic failure and its plain-Nat helper repair.
F4 next integrates these checked statements and limits into the paper and
supplied related-work positioning.


The byte-layout instances and actual field-code experiment are merged in
`5d8e375720bd0bec58abb0f162c13173e85a7e53`.
`Plugin.ByteEpoch.return_after_private_field` constructs one byte execution
through proof promotion, factory upgrade, post-capture new-layout object birth,
stopped transfer, private word mutation and a complete five-transition return.
Both objects, their values and checked proof tiers survive. Source widths and
initial word bounds are proved. `EBPFOS.ByteEpoch` proves original readers
observe current retained data after transfer and original stores implement the
exact logical write. `Generated.EpochOldKey/EpochNewKey/EpochNewWrite` certify
actual LLVM/ELF bodies at old offset zero and new offset four. `Rolling.ByteEpoch`
interprets current local payload words without changing distributed storage or
transport semantics. Native ownership/artifact/allocator, pointer rewriting,
weak-memory, source extraction and JIT interfaces remain explicit.

The same original C leaf bodies compile natively and for BPF. A native
illustration and actual KVM driver exercise two finite payload layouts, added
private default, a real new-layout BPF write and return to old JIT code using
current data. The driver mutates live new-layout private data before return,
then takes its backward-transfer input from that live map value. Both returned
fields are checked against the required current values. The earlier initial
key-return fixture passed; it only mutated the private oracle locally, which
was corrected before the accepted final run. The initial binary/source and
raw run remain retained. Cold C transfer helpers are illustrations, not a
checked whole-function compiler theorem or general generated migration proof.
Test anchors/controls add no checks inside original leaves or Linux call paths.

`make formal` passes. The fresh root run initially passed 1606 host cases but
failed `test_native_kfunc_proto`: the isolated fixture lacked the hook enum
and lookup stub now used by its extracted current kernel helper. The existing
shared fixture correction passed its targeted retry and was landed separately
as prerequisite `6a19fd489ff0dff7502bd71b2dac3c74f072155f`; other workstreams' working
changes were preserved. Resuming `make test --old-file=host-test LIT_JOBS=8`
passed all 346 supported compiler tests, with 201 unsupported. Initial host
failure, successful retry and compiler completion are retained respectively in
`results/formal-byte-epoch-instances/host-initial.log`,
`native-prototype-retry.log` and `compiler-resume.log`; no failed run is hidden
or described as uninterrupted success.

The final frozen proofs, seven native illustrations, existing verified/JIT
field tests and new actual layout-transfer/return fixture all pass together
in real KVM under `results/formal-byte-epoch-instances/instances/`, with every
status zero. The initial kernel run under `formal-epoch-kernel-initial/epoch/`
also passed its stated key-return scope. `evolving-bytes-config.json` retains
the accepted source/build/certificate/launch inputs and `epoch-initial-config.json`
the initial executable. Native population traversal, per-format compiled code
availability and general migration/compiler/JIT correctness are not inferred
from finite comparisons. F4 next integrates these exact proofs and limits.

The three byte-word instance interpretations are merged in
`c38243e05d5d4fc4ec37d4f0256a26c251aa476f`. `EBPFOS.WordBridge` constructs
complete original reader/store instruction executions with exactly the running
byte model's effects/results. `read_action/store_action` construct admitted
byte-system actions from original source body, active operation, binding and
argument-resolution facts; selected-body admissibility and byte post-state
agreement are derived. Concrete public-reader/private-writer corollaries use
the actual generated LLVM/ELF certificate family. Void-store observations
record written data, not an invented C return value. Each rule maps the shared
exporter, original source, normal BTF argument checking and existing native
scope/boundary/return counterparts. General native extraction, lifetime,
operation footprint and JIT correspondence remain explicit.

`Plugin.Words` discharges the existing tenant source's width contract, lifts
its actual local-pair and scope evidence to byte runs, and rejects every byte
of another tenant's private cell. Shared flag acceptance, scope traces and the
same-byte fixed-configuration execution hold for arbitrary admitted histories.
`Rolling.Words.record_words` identifies the two serialized payload fields;
`queued_word_after_history` joins exact queued-word reading with the complete
reference message trace after arbitrary admitted format histories. It models
local payload bytes, retaining the existing distributed transport/storage
semantics and native serializer/progress contracts. Remote storage is not
silently replaced with shared memory.

`make formal` passes. The final frozen project, six native illustrations and
actual ordinary verified/JIT field load/store comparisons and interleavings
pass together in real KVM under `results/formal-word-instances/instances/`.
The status file and launch status are all zero. Existing original C functions,
LLVM/ELF data and fixture binaries are reused unchanged; no runtime guard or
lowering is added. `words-config.json` retains the current source and launch.
Fresh full host/compiler tests passed under
`results/formal-word-running/make-test.log`; only Lean/README/configuration
changed, so the unchanged suite is reused. F4 next states this precise
running-system representation result and the remaining native interfaces.

The original store certificates and three byte-resource interpretations are
merged in `a5691adf5267b3a6f9ca73b747f7445375225569`. The existing C++ LLVM
exporter now accepts one entire aligned ordinary i32 store of the original
second argument, through a constant field of the original first pointer,
followed by void return. It validates the complete ELF function fields in
Lean. The shared parser/layout/ELF path also continues to certify the readers.
No lowering, verifier, JIT, runtime interpreter or call-path guard was added.

`Generated.FieldSetKey32/FieldSetPrivate32` are actual whole-function exports.
`FieldStores.construct_record` constructs complete executions of both original
store primitives for every 32-bit retained/private value and arbitrary valid
original base and surrounding memory. The resulting eight-byte record decodes
correctly. `private_store` and the read/write and write/write theorems join
actual code and byte separation. This does not certify an arbitrary enclosing
encoder or queue publication protocol. Shared-memory and rolling byte
interpretations expose private-store history preservation; their native queue,
serializer and transport contracts remain explicit. The eBPFOS map names the
shared exporter, original sources, source field analysis, normal writable BTF
argument checks and upstream x86 JIT for each new rule.

The standalone native byte example calls the same original C store while its
other thread reads the retained field. The real KVM controller loads all five
original read/store functions through ordinary verified loading, observes JIT
code, compares both stored fields against native calls of the same bodies for
boundary/high-bit values, and interleaves actual private BPF stores with public
reads. It checks the exact final private word after joining the writer. The
writer no longer rewrites a whole record through host map updates. Test setup,
counters and joins stay outside the original leaf bodies and Linux call paths.
Finite executions are separate from universal ISA/byte proofs.

`make formal` passes. Focused tests pass (nine cases), including wrong store
destination, changed source value and lost second source store. The fresh
uninterrupted full `make test LIT_JOBS=8` passes: 1603 host tests, 10 skips,
83 deselections; 346 supported lit tests, 201 unsupported. Raw logs are under
`results/formal-store-instances/make-test.log` and
`store-certificate-tests.log`. The initial actual kernel/native run under
`results/formal-store-kernel-initial/field/` passes. The final frozen sources,
six native examples and actual verifier/JIT store tests all pass in one real
KVM run under `results/formal-store-instances/instances/`; the status file has
all zero results. `store-config.json` retains the current source, build and
launch. LLVM/frontend/ELF extraction, caller lifetime/ownership, native ABI,
JIT correspondence and general queue/encoder bridges remain explicit.
F4 next states these exact proved and executed results in the paper/positioning.

The real field-reader certificates are merged in
`316350c17097da190dd8595338fd2337ce0fdc02`. The existing shared LLVM tool now
exports --lean-field certificates for a complete one-pointer, constant-offset,
aligned ordinary i32 load with i32 return or i64 zero extension. It checks all
source instructions and derives layout offsets with checked nonnegative GEP
arithmetic, then exports the entire bpfel ELF function. Lean checks the exact
instruction fields and complete functional refinement. Volatile/atomic loads,
other effects and unsupported control flow are outside this class. The normal
kernel verifier remains the admission authority; no runtime checker is added.

The three generated exports cover public i32, public zero-extended i64 and
private i32 queries from the same original C bodies compiled natively and for
BPF. FieldRecords connects the public exports to byte-record compatibility
for every 32-bit key/private value. It also proves a correctly translated
private query cannot substitute for the public decoder. Plugin/rolling models
have finite-width byte interpretations. Whole-system queue/encoder, frontend/
LLVM extraction, argument decoding/lifetime and JIT interfaces remain explicit.
Function-local environment projection does not erase foreign whole-system I/O.

`make formal` passes. Because the shared exporter changed, full root tests were
rerun: 1,595 host passes, ten skips, 81 deselections, 346 lit passes and 201
unsupported. Four focused proof-export controls accept i32/i64 definitions and
reject wrong-field source/object pairing and an unmodeled source store, using
an otherwise matching pure object. Raw full tests are
`results/formal-field-instances/make-test.log`; the earlier byte-theory suite
remains at results/formal-byte-words. Native byte-fields and the controller
build with warnings treated as errors and static linkage (libelf also requires
-lzstd on this node).

Real KVM at `results/formal-field-instances/instances/` checks the complete
proof project, all six standalone native illustrations and actual standard-
verified/JIT field-reader programs. The BPF results match native compilation
of the same C bodies on all selected boundary/high-bit values. Concurrent
private-field map updates interleave with public-key calls; every retained key
remains 11. Raw logs report actual tier, JIT size, verifier instruction counts,
native/BPF results and interleaved updates. Load-anchor map/NULL handling is
test setup, never a guard inserted into reader bodies or patched into Linux.
The initial simpler KVM run is retained separately under formal-field-kernel-initial.
field-config.json records retained LLVM/ELF/native inputs, builds, proof exports
and final launch. These finite native/JIT tests do not prove the JIT or a full
native queue/ABI bridge. F4 next states the restricted checked result and its
remaining interfaces in the paper and supplied related-work positioning.

The queued-resource instances are merged in
`fdf3f64b4b30c5af6d05bad887a740453e66de76`.
`Rolling.Queued` joins captured node/request versions, queued decoder values,
local format admission and the stored/acknowledged-key invariant. Finite and
infinite histories retain one reference stream; drained rollback changes only
node selection while preserving current messages/storage and accepting every
pending value with the old retained reader. `Plugin.Queued` instantiates shared
records. `EBPFOS.Queued` proves the retained-field resource contract, with a
code map naming queue ownership, cold admission, producer shutdown and draining
counterparts. General native queue/serializer/compiler correspondence remains
explicitly open; BTF types alone are not logical compatibility proofs.

The new native queued_messages.c first exercises shared records across reader
threads, then submits old-producer bytes before new-reader deployment on an
existing TCP listening socket and submits new-producer bytes before old-reader
return. The separate storage service retains both acknowledged keys. Its
original decoder bodies are direct field reads without version discriminators.
The incompatible original decoder separately reproduces expected 11/decoded 12.
This unchanged-layout uint32 protocol is an illustration, not a C-to-Lean,
arbitrary serializer, crash durability or delivery-time proof.

`make formal` passes. Full root tests passed at
`results/formal-channels/make-test.log`: 1,581 host passes, eight skips, 76
deselections, 346 lit passes and 201 unsupported. Later owned changes are
Lean, documentation and the standalone formal C example; that new target
builds with -Wall -Wextra -Werror -static and passes real KVM. At
`results/formal-queued-instances/instances/`, the full proof project and all
five native illustrations exit zero; queued-messages.log.gz retains both
cross-version queued deliveries and the mismatch diagnostic. queued-config.json
records retained sources, binaries, build and launch. F4 next incorporates
these checked results and their explicit native/network limits in the paper.

The private-step instances are merged in
`ed2c073cb40f569411286f0c4214f8022004e905`.
`Plugin.Implementation` discharges the execution bridge and `PrivateProgress`
for a lower controller model with one private step between control advances.
Its concrete infinite run promotes an old read method while a request is
pending, consumes private work, aborts, consumes private work and responds.
`response_after_hidden_work` derives response before the weighted-fuel bound
and preserves the promotion and retained field value. The model's safety
predicate is source well-formedness plus its private bound. It is not a C
memory-safety or extracted pthread proof.

`EBPFOS.MixedTrust.certified_implementation_response` initializes the endpoint
from checked scalar source/ISA body contracts and remaining native contracts.
The code map names cold journal/publication/cleanup counterparts and states
that native simulation, finite private work and scheduling still need proofs.
The one-step plugin bound is not a numeric kernel-loop or native-wait bound.
The distributed instance retains its separate storage/delivery assumptions.

`make formal` passes. Full root tests for this continuation passed under
`results/formal-trust-hidden-progress/make-test.log`: 1,581 host passes, seven
skips, 75 deselections, 346 lit passes and 201 unsupported. Subsequent owned
changes are Lean and documentation only. Real KVM at
`results/formal-implementation-instances/instances/` checks the final proofs
and runs object-host, rolling, retained-fields and control-progress; every
status is zero. Existing native illustrations supply no new C-to-model bridge.
implementation-config.json retains the source and launch. F4 next puts the
conditional private-work endpoint and its checked instances in the paper.

The raw-trace instances are merged in
`768c213f53d28e40f1510a9483407cbe229a3909`.
`EBPFOS.Progress.certified_trace_response` derives local obligations from the
exported scalar source/ISA certificates and accepts an ordinary machine/event
stream. The core derives its response annotation. The code map names the cold
journal, switch, cleanup and invocation/return counterparts; native phase
refinement, productive scheduling and step termination remain explicit.

`Plugin.Progress.raw_run` constructs the actual history independently of watch
flags; `canonical_observation` identifies its unique derived observation.
`raw_response_with_reuse` applies the raw bounded theorem. `twice_run` completes
a second episode using the same identifier, and `reused_invocation_responds`
applies the invocation-suffix theorem to that second invocation. Its response
is strictly later, so the old response cannot satisfy it. Both aborts preserve
the original active object's field. The rolling instance keeps its independent
version-labelled storage/message guarantees; controller fairness does not
imply network delivery or manufacture a distributed request-phase model.

`make formal` passes. Full root tests for this continuation passed at
`results/formal-observe-final/make-test.log`: 1,581 host passes, seven skips,
70 deselections, 346 lit passes and 201 unsupported. Later owned changes are
proofs and documentation only. Real KVM at `results/formal-trace-instances/instances/`
builds the complete proof project and runs object-host, rolling, retained-fields
and control-progress; every status is zero. The native control illustration
executes two abort responses before releasing its original blocking operation.
It is not a C-to-Lean or native scheduling-bound proof. `trace-config.json`
retains inputs and launch. F4 next incorporates these checked results in the
paper and supplied related-work positioning.

The fair-response instance extension is merged in
`6b56df26c3ccd0534fdfc205c50d3ee06876de75`. PluginHost/Progress.lean constructs
a real direct old-object read between preparation and abort, followed by a
response and identifier reuse. Its chosen infinite schedule has gap two and
initial fuel three, so the observed response is before transition six. The
old call remains active at response and its field remains 11. Later execution
reuses the identifier while the first episode's ghost completion remains true.
This is a proved model schedule, not a bound on POSIX or Linux scheduling.

EBPFOS/Progress.lean derives the scalar body's obligations from existing
LLVM/ELF certificates while keeping native cold-step progress and scheduling
explicit. Each rule names its concrete controller counterpart or ghost
observation. The distributed resource instance retains separate drain/storage/
network assumptions; no eventual message delivery follows from controller
fairness in the shared-memory model.

The new native Examples/control_progress.c prepares and privately aborts twice
with the same identifier while an original blocking operation waits between
direct reads. Both responses occur before the host releases that operation,
which returns 22. Synchronization is part of this original workload; no version
or permission test is added to it. This is an execution illustration with an
explicit C/compiler interface, not a native controller instruction-count proof.

`make formal` passes. Full root tests passed under
`results/formal-fair-progress/make-test.log`: 1,579 host tests, seven skips,
67 deselections, 346 supported lit cases and 201 unsupported. No owned
host/compiler test path changed afterwards; the standalone native example
builds with -Wall -Wextra -Werror and passes KVM. Full current proofs and the
object/TCP/retained-field/control-progress examples pass together under
`results/formal-fair-instances/instances/`, with all five statuses zero.
control-progress.log.gz records both abort responses before operation release.
fair-config.json retains the source/runtime recipe and new native build.
No Linux scheduling bound, blocked-call termination or distributed liveness
claim is inferred from these runs.

The physical-memory instances are merged in
`bf4f07aa10028ae36b4c91f2ff72f172b2273619`. PluginHost/Memory.lean realizes
promotion, factory upgrade and newborn-object creation in one physical heap,
then adds a private field, writes it and constructs complete representation/code
return. The five-transition return restores the original format and factory,
retains both object descriptors and read values and keeps the old method's
promoted tier. The scalar instance constructs the actual exported instruction
run after transfer. Its no-access body needs no changed field instruction;
this is not a general kernel pointer or migration certificate.

The new native Examples/retained_fields.c has two concurrent readers of one
shared value. Workers drain before each transfer. Old and new struct value
offsets are 0 and 4 bytes. Transfer initializes private data to 99; later code
sets it to 123 and the retained value to 22. Return copies current value 22
into the original layout, instead of the original value 11. Methods are direct
loads with code/pointer selection once per phase. This is a native illustration,
not C trace extraction. Existing object-host and distributed illustrations
retain their separate platform contracts.

Every new eBPFOS rule names direct field code, CO-RE/migration counterparts,
stopped epoch routines or the retained entry journal. The map explicitly does
not turn a cold transaction snapshot into a delayed current-data conversion
proof, nor logical-provider residency into matching compiled artifacts. The
resource instance keeps its storage/message and delivery contracts.

`make formal` passes. The full root suite completed under
`results/formal-memory-refinement/make-test.log`: 1,578 host tests, seven skips,
66 deselections, 346 supported lit cases and 201 unsupported. Changed owned
host/compiler test paths are absent; the new standalone native example compiles
with -Wall -Wextra -Werror and runs in KVM. The final full proofs and native
object-host, TCP rolling and retained-field examples pass together under
`results/formal-memory-instances/instances/`, with
`formal=0 object_host=0 rolling=0 retained_fields=0` in status.txt.gz.
memory-config.json records source, toolchains, native build and runtime inputs.
Raw retained-fields.log.gz records the current-value return. No new kernel
migration execution or arbitrary-body bridge is claimed; earlier scalar and
object-table kernel evidence remains separate below.

The mixed-trust instance extension is merged in
`6b82b2a037423f6e8c8a56025c5794088be0dbc7`. `Instances/EBPFOS/MixedTrust.lean`
puts the actual exported scalar bodies beside an arbitrary native body
relation. It derives checked own/directed-peer contracts and checked effect
pairs from the scalar semantics, connects each verified leaf to its complete
LLVM/ELF instruction execution, and requires only still-unchecked native
contracts at initialization. The compiled-body classification is fixed
independently of proof tiers. It is not a runtime branch or a general bridge
for native code.

`Instances/PluginHost/MixedTrust.lean` promotes the old object's method in the
proof metadata, executes the real forward factory episode and new-layout
birth, then constructs the complete four-transition return. The old method
remains verified and its peer native; both descriptors and direct-read values
survive. A separate statement shows that the directed writer preservation
obligation becomes checked while a native-peer effect pair still needs its
contract. These are proofs for the abstract read-only host body, not a
mechanized C allocator or compiler bridge.

The eBPFOS rule map names kernel tier reporting, scalar proof export and cold
publication/return code, with their exact undischarged premises. The distributed
instance keeps its resource/storage/message contracts and native transport
assumptions; shared-memory proof promotion establishes no TCP or durability
property. No literature search, native example code or kernel runtime path was
changed by this extension.

`make formal` passes. The full root suite remains the completed run under
`results/formal-local-trust-endpoint/make-test.log`: 1,574 host tests, six
skips, 65 deselections, 346 supported lit cases and 201 unsupported. Subsequent
owned changes are proofs and documentation. The final proofs and native
object-host/TCP rolling examples pass together in real KVM under
`results/formal-mixed-trust-instances/instances/`, with
`formal=0 object_host=0 rolling=0` in status.txt.gz. trust-config.json retains
the source/toolchain/native-binary recipe. Earlier actual scalar and generated
kernel object-table executions retain their separate evidence below; the new
proofs do not expand the scope of those experiments.

The complete-episode instances are merged in
`c5cbe789eb6486503ded17cfa244aea78f0c71f1`. The plugin constructs a real
forward factory invocation, preparation, publication, new-layout object birth
and response in the joined machine. It then constructs a four-transition full
return, with required entries runnable before and after every step. The request
closes, the old factory is restored, both object layouts survive and their
direct-read values stay unchanged. The new-layout object did not exist at
checkpoint capture. Both code generations are loaded in this example; the
earlier live-call admission prefix separately covers a growing family.

The scalar eBPFOS specialization derives its body-side obligations from the
existing LLVM/ELF certificate family and constructs complete return without a
ready-request assumption. Its native boundary, dependency and ownership
contracts remain explicit. The source map names cold preparation, retained
handles, inverse publication/cleanup and response. The distributed instance
keeps its storage/message trace theorem: control-plane work does not bound
TCP retries or delivery, and no network liveness is claimed.

`make formal` passes. The full root suite passes in
`results/formal-controller-progress/make-test.log`: 1,568 host passes, five
skips, 63 deselections, 346 supported lit passes and 201 unsupported. The new
changes are Lean and documentation, not host/compiler changes. The full fresh
proof project and native object-host/distributed examples pass in real KVM
under `results/formal-complete-episodes-instances/`; episodes-config.json
records the inputs and recipe. Prior actual verified kernel cases remain
separate evidence below, not a source/JIT or native allocator proof supplied
by this proof build.

The joined instances are merged in `8085f62ba3d6bd84b423818a5f125ed4ede9b41e`
and `a51b6fb12a271002f1636e52afaab59a9e4312b4`. The plugin starts with only
generation one admitted and an old live object. A checked prefix begins an old
call, admits new factory and object code while it remains active, and permits
its original direct read afterward. The new code is absent from the initial
admitted family. The same prefix obeys checkpoint ownership, deriving residency
of its saved old factory. Arbitrary admitted continuations have the joined
fixed-operation and atomic-switch projections over the actual binding store.

The eBPFOS deployed scalar family discharges admission's own/peer obligations
from its LLVM/ELF certificates and constructs complete instruction runs and
source commands. Its joined running-system theorem requires only initial
structure, ownership, published membership and accepted data, plus actual cold
transitions under the stated native contracts. The rule map names loading,
object ownership, prepared publication, retirement and inverse-return code.
This is not an arbitrary-body compiler or native lifecycle proof. The existing
storage/message rolling instance remains resource-based, with its exact
node/version/response traces and explicit native implementation boundary.

`make formal` passes. The full repository suite passes in
`results/formal-evolution-theory/make-test.log`: 1,566 host tests, five skips,
60 deselections, 346 supported lit passes and 201 unsupported. These changes
are Lean definitions/proofs and instance documentation; host/compiler paths
remain unchanged. The complete accepted project builds in KVM, and native
object-host and distributed-worker executions pass, under
`results/formal-evolution-instances-accepted/`. The earlier source also passes
under `results/formal-evolution-instances/`. One guest was started prematurely
with missing Lean type annotations; its real failure remains in
`results/formal-evolution-instances-final/` and its source archive is retained.
The corrected host and guest builds pass; no failed build is credited.

The earlier actual verified scalar and object-table kernel executions below
remain separate implementation evidence. No new kernel behavior or C-to-Lean
bridge is inferred from the new proof builds.

The object-lifetime and distributed-trace extension is merged in
`e1d94289263684655ffb0d782755146275a6b21e`. The plugin instance constructs
creation under an old factory, a factory change, and creation with a different
layout. Its return theorem keeps both required newborn entries although neither
was present at capture; it preserves their layouts and direct-read results.
The general scoped certificate applies to arbitrary admitted read histories.
The logical field layout and ownership are checked; native C allocation,
initialization and compilation remain contracts.

The distributed instance now derives an exact live-to-fixed request trace,
including node, producing version and response labels, for finite and infinite
histories. The two native workers are separately compiled implementations;
selection occurs at deployment, without a per-message version guard. Retained
storage is read before new writes can hide its loss after worker replacement.

`make formal` passes. The final full `make test LIT_JOBS=8` passes with 1,566
host tests, five skips and 59 deselections; all 346 supported lit cases pass,
with 201 unsupported. The first attempt exposed a host ABI harness dependency
on newly added kernel aggregate-return helpers. The fix compiles the actual
kernel classifier and size resolver and translates libbpf's member indices
correctly; it does not replace safety behavior with a stub. Both attempts are
retained in `results/formal-objects-kernel-current/`.

The full current Lean project, the object host with different C field offsets,
and the distributed worker illustration all pass in a real KVM guest under
`results/formal-objects-instances-final/`. A separate kernel guest uses the
production component library and generated verified BPF operations tables.
Old and new objects keep their selected methods after factory return; a dup
keeps the new object alive after its original descriptor and version handle
close. Both versions remain callable after factory detach and handle release.
Final object close permits module removal. Raw observations, verifier logs and
exit statuses are in `results/formal-objects-kernel-current/`; build and launch
recipes are `object-host-config.json` and `object-kernel-config.json`.

That kernel case retains one object layout. The host case exercises two
layouts. Neither extends the scalar source/ISA certificate to the arithmetic
operations-table fixture or proves the native allocator, x86 JIT or Linux
ownership extraction. The source map names the new lifetime rules and these
concrete trust boundaries.

The instruction/source and scoped-entry bridge is merged on main in
`cd4d7e803f`. The previous blocked status was wrong: implementing that bridge
belongs to FORMAL. This item now has a checked instance in each requested
setting, with each instance's exact fragment and trust boundary stated.

The eBPFOS instance uses whole native-callable scalar leaves. The shared LLVM
effects tool reads a constant-return source definition and the complete ELF
function extent. It emits actual instruction fields and the source result;
Lean checks their correspondence. Scalar instruction histories preserve every
heap address and refine the source return. A constructive termination theorem
also gives the complete run. The entry bridge derives the selected body's
admissible scoped commands from instruction execution, then applies the
running-system theorem. It does not assume that body refinement as a premise.
Own/peer representation and effect certificates cover arbitrary accepted heaps,
not just the observed return values.

The two versions' source bodies and load anchors use ordinary Clang, llvm-link
and llc. The native entry link selects the named verified global subprogram;
its load anchor never runs on the patched Linux call path. The shared tool's
`scalar.py` command exports and proof-checks before deployment. The build recipe
is `scalar-build-config.json`; exact inputs remain under
`/workspaces/formal-inputs/scalar`. Generated Lean modules are included in the
movable project. Unsupported source effects/instructions obtain no certificate.

`make formal` passes, and the accepted current project builds with Lake in a
real KVM guest on the development kernel. Raw output is under
`results/formal-f3-scalar-proofs/`. A separate actual entry-link kernel run
loads and JITs four programs in the verified tier. It co-runs both versions in
separate cgroups, upgrades one scope, and returns it to retained old code.
The other scope remains at its selected generation; the native peer's results
remain unchanged. The programs report 56 JIT bytes each. The observed scoped
pairs are 63001/63002 versus 64001/64002, both new after upgrade, and the original
mixed pair after return. Raw verifier logs, observations and statuses are in
`results/formal-f3-scalar-callable/`; compiler identities are in `compiler.txt`.

The full `make test LIT_JOBS=8` passes: 1,558 host tests pass, five skip for
prepared inputs and 53 are outside the host selection. All 346 supported lit
cases pass; 201 remain unsupported. Raw output is retained with that KVM run.

Earlier failures remain visible. Lake segfaulted in the small entry-link kernel
before proof compilation, so proof checking uses the full development kernel;
actual BPF execution uses the entry-link kernel. Direct load anchors passed
the verifier but failed linking with EPROTOTYPE. The correction follows the
existing named-global-subprogram ABI rather than weakening its checks. These
failed raw runs are `results/formal-f3-scalar/` and
`results/formal-f3-scalar-execution/` and have CSV records.

The in-process plugin and distributed storage/message models, local contracts
and native examples were merged in `65682caa0b`. Their actual guest execution
and Lean build are retained under `results/formal-f3-checked/`. The plugin uses
direct private loads and identical shared stores with retained code through
return. The distributed example has separate TCP node and storage processes;
node replacement retains the storage service. Its checked model preserves
acknowledged keys and node request versions. No C/compiler bridge is claimed
for either native illustration, nor crash durability, consensus or partition
liveness for the distributed fragment.

The eBPFOS result is a verified-body fragment under explicit native platform
contracts: LLVM parsing/object extraction and the C frontend, the x86 JIT,
native kernel behavior, and cold ABI/boundary/publication/lifetime mechanisms.
It is not a formalization of every Linux instruction or arbitrary changed
body. The general source map names each rule's counterpart and remaining
obligations. Whole-kernel execution and arbitrary layout/weak-memory/compiler
proofs are not silently credited to this instance. These are stated scope
limits, not a reason to leave this workstream's implementation undone.
