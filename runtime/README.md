# L1 component runtime

The unified cohort driver is documented in [UNIFIED.md](UNIFIED.md). It runs
C++ compiler passes and records outcomes; it generates no product code in
Python. Its new direct-entry execution result is currently unmeasured.

## Typed export integration contract

The coordinator's current requirement is a native typed export, not the
context/u32 export used by the earlier scalar experiment. I's LLVM passes
emit `ebpfos_function_entry` with the source's actual native LLVM argument and
result types and ABI attributes. Its BTF FUNC and `ebpfos.route.entry`
metadata identify that export. Private-call ABI packing must preserve it.

`ebpfos-route-publish-entry` adds a separate `ebpfos_program` in
`fentry/<native-function>` solely to present unknown native arguments to the
stock tracing verifier. Load with that matching native BTF FUNC ID and never
attach it. The load entry decodes the stock argument layout, directly calls
the typed export, and returns zero; it does not publish or stage a native
result. L1 must select the verified typed export within this program and call
it using its actual C signature, with the published epoch, invocation count
and stock run scope held across the call. Calling the load entry is not this
native-entry interface. L1 must reject an ABI or argument-authority mismatch;
verification of the load entry is not authority for stronger native inputs.

The compiler's native binding pass calls the following L1 lease API:

```c
int ebpfos_component_typed_enter(struct ebpfos_executor_root_slot *slot,
    u64 role, u32 native_func_id, struct ebpfos_component_call *call,
    void **typed_entry);
int ebpfos_component_typed_exit(struct ebpfos_component_call *call);
```

`call` is opaque to generated code; its size comes from matching binary BTF
and its L1 layout has eight-byte alignment. Enter returns zero only after
selecting a compatible, stock-verified typed export and acquiring the full
invocation scope. A failed enter calls no program and releases its resources.
Exit returns zero for a successful typed result, a negative fault after
releasing the scope, or one to retain the same epoch/scope and call the same
typed export again for a resumable step. The compiler uses the actual LLVM
function type and native ABI attributes for that call, with no argument or
result tuple. This API is implemented in the compiler against a host service
mock; its L1 implementation and KVM execution are still outstanding.
`native_func_id` is filled by standard kernel `resolve_btfids` in `.BTF_ids`,
so it names the final image, not the earlier compiler input image.

The native result remains the typed return value. A dispatch miss calls the
ordinary `void bpf_ebpfos_component_fault(s32 error)` service, which records
fault status separately in the current L1 invocation. Zero/void on that path
is an unwind placeholder, never a successful native result. No result kfunc
is needed by the typed export. Native replay after earlier effects can
duplicate them and does not establish a safe composed result. The current
context-marshalling implementation and result service described below are
an intermediate implementation, not completion of this contract. The typed
export selection, fault service and real KVM integration remain outstanding.

`include/ebpfos_runtime.h` is a userspace control API. Register each stable
object handle with a contract and schema, then replace its 1..N-program package
with `ebpfos_runtime_replace`. The registry mirrors the published epoch for
control and diagnostics; live object calls use the kernel routing table.
`ebpfos_runtime_replace_at` accepts any target epoch greater than the expected
epoch, matching kernel compare-and-publish. `ebpfos_runtime_replace` selects
the next integer epoch for callers that do not need a gap.
Contract ID zero is valid; object handle zero remains reserved by the control
gate's empty-session sentinel.

Replacement runs the package `admit` callback, closes the kernel handle gate,
waits for calls to drain, exports an opaque state chunk, imports it into the
candidate, and invokes `publish` for one compare-and-publish transaction. The
schema hash is an application migration check, not a kernel privilege check.
On an import or publish failure, `abort_import` handles partially imported
state and `resume` reopens the old epoch. Optional `abort_candidate` releases
candidate package resources after any pre-publication failure, including a
partial `admit`, failed quiesce or failed export. The caller owns that cleanup
when the hook is absent. A package that published remains live even if resume
reports an error; its candidate cleanup hook is not called. The control FD
also reopens its gate on close.
The `component-runtime-replace` KVM guest connects these callbacks to the real
admission, gate and publish ioctls. Its verified toy provider imports the state
chunk through its own entrypoint after admission. A faulting V3 import invokes
`abort_import` and `abort_candidate`, leaving V2 live while both caller loops
continue.
The two-role runtime guest seals two independently verified entrypoints in one
`admit` callback and publishes them together through `ebpfos_runtime_replace_at`.
Its companion guest checks the same package through `ebpfosctl publish-at`.
The runtime guest also injects a failed second-role seal after the first role
was sealed. Candidate cleanup closes the first grant; the handle remains at
epoch 0 with no route. It then loads fresh provider programs and publishes
both roles. The already sealed program FD cannot be sealed again after its
grant closes (`EALREADY` in the guest), so retry uses a new load.
If `quiesce` fails, replacement calls `resume` to release any gates it may
have acquired; the callback must also tolerate no gate being held.
If `resume` fails, replacement returns its error. A publication that already
committed stays at its new epoch in the control registry; recover the gate by
retrying resume or closing its control FD before starting another migration.
For a stateless contract, pass a null schema hash at registration and omit all
four state hooks (`export_state`, `import_state`, `abort_import`,
`release_state`); replacement then moves directly from quiesce to publish.
`ebpfos_runtime_call` is only a test and diagnostic entry. A control-plane
client may omit `ops.call`; a diagnostic call then returns `ENOTSUP`.

`ebpfos_runtime_kernel_quiesce` and `ebpfos_runtime_kernel_resume` are ioctl
adapters for `/dev/ebpfos`. `ebpfosctl gate-run <handle> <expected-epoch>
<command> [args...]` holds the gate while the migration command runs. Root
quiesce accepts epoch 0 before the first bundle is published, so the same
control callback can stage an initial publication. The root gate drains root
calls only; it does not drain calls still entering native file operations.
`ebpfosctl publish <handle> <expected-epoch> <role>:<admission-fd>...`
publishes one to 64 admitted roles as the next epoch. Admission FDs must be
inherited by the CLI process. For example, `ebpfosctl publish 42 0 0:7 9:8`
publishes roles 0 and 9 at epoch 1 for handle 42.
`ebpfosctl publish-at <handle> <expected-epoch> <target-epoch>
<role>:<admission-fd>...` selects any greater epoch, for example epoch 7
from an empty epoch 0 handle.
Root publishes an entire role bundle through `EBPFOS_IOC_ROOT_PUBLISH`; each role
names an admitted provider FD. The ioctl copies a bounded request, verifies
root privilege, stages the bundle, then swaps the handle's active pointer.
The target epoch must exceed the expected epoch; the CLI selects the next
integer epoch by default.
Only the first `role_count` entries participate; reserved fields and unused
role slots carry no publication condition. Publish request flags and the
legacy version slot are ignored.
Role and method IDs may be zero; object handles remain nonzero because the
control session uses zero to mean no handle is quiesced.
No BPF publisher program or manifest is involved.

An admitted provider may reference several state maps. Open or create every
map before loading the program, pass each map symbol and FD through
`ebpfos_program_load_opts.maps`, then seal with `map_count` and `map_fds` in
`struct ebpfos_ioc_admission_seal`. `map_fds` points to an array of `int32_t`
FDs that remains valid for the ioctl. The array must name every map the
verified program actually uses, once each; the kernel leases all of them as
one admission. For a provider with one map, `map_count = 0` retains the
existing `map_fd` form. A provider with no maps uses `map_fd = -1`.
The inactive map FD form and seal request flags are ignored.
There is no policy activation step: root seals and publishes directly.
The call-provider descriptor supplies the typed invocation ABI. Compiler
tooling produces package metadata and import bindings; the guest loader uses
the matching kernel BTF. The descriptor carries no package identity or digest
fields.
The 1024-byte descriptor still has reserved wire space at the old metadata
offsets so existing ioctl records keep their layout; admission reads only the
ABI ID, ABI version, context size and program type fields.
The former descriptor flag, code-format and verifier-profile declarations are
also reserved bytes; the actual loaded BPF program type governs dispatch.
Admission status keeps the same ioctl sizes. Former digest and map-rehash
output slots and the synthetic grant ID are reserved and zeroed; program/map
IDs and invocation counters remain available for diagnostics.
An admission FD holder may read those status records without root privilege;
sealing, gate control and publication still require root.

## Kernel dispatch boundary for E3

An object stores its stable handle, not a provider pointer. At the object's
operation boundary, native kernel code fills `struct ebpfos_component_call_frame`
and calls `ebpfos_fops_route_call(handle, role, &frame, &epoch, &provider_id,
&status)` (declared in `include/linux/ebpfos_fops_route.h`). The generic route
looks up the handle's immutable role bundle, acquires an epoch lease, enters
the admitted provider, and releases the lease after the provider returns.
The caller interprets the frame and provider status according to its contract.
E3's pipe file operations use this path; no userspace call is on the live data
path. BPF callers may use `bpf_ebpfos_executor_root_call` for the same root.
Only the `EXPECT_EPOCH` flag bit changes root-call behavior; other bits are
ignored.
This entry runs a sleepable syscall-type provider and its gate may wait. It is
for process/faultable context, not softirq, hard IRQ or NMI. Those contexts
need a separate non-sleepable entry with an IRQ-safe gate and effect surface.
The shared gate now offers `ebpfos_component_gate_try_enter`: it saves IRQ
state and returns immediately when migration has closed the gate. An IRQ
boundary must handle that result as part of its contract, for example by
quiescing the source or retaining an event for replay; silently falling back
to native code could mutate state after export. The generic IRQ call entry
uses this gate; no live object boundary uses it yet.
`ebpfos_executor_root_lease_try_begin` pairs that gate with the per-handle
bundle lookup and holds RCU until `ebpfos_executor_root_lease_end`, keeping a
retired bundle alive through a non-sleepable call. It must be ended in the
same context. A non-sleepable provider uses `BPF_PROG_TYPE_RAW_TRACEPOINT`
with the component flag and a separate 96-byte frame of twelve read-only
`u64` arguments; its `u32` return value is the status. Root can seal and
publish this ABI. A native boundary calls `ebpfos_irq_route_call(handle, role,
&frame, &epoch, &provider_id, &status)` and handles `-EAGAIN` if the gate is
closed. A KVM hrtimer test confirms hard-IRQ entry, `-EAGAIN` during
quiesce, the old epoch working again after resume, and epoch 2 after a
quiesced provider replacement. A V3 candidate import hook returns `-EFAULT`;
resume still routes to V2. A live boundary must preserve events across the
closed gate. The continuous hrtimer oracle queues events on `-EAGAIN` and
drains them after resume: generated and delivered counts match, and both
epochs use their expected provider. This IRQ provider is stateless; the
separate component replacement oracle tests state export/import. A live
object boundary and a context-safe effect set still need testing.

The per-handle gate blocks new leases and drains old calls before export.
Publication atomically swaps just that handle's bundle; abort resumes its old
bundle. Other handles continue independently. For the first Linux-to-component
handoff through a file route, attach the route and quiesce its target FD with
`EBPFOS_FOPS_ROUTE_IOC_QUIESCE` before exporting native state. Publish epoch
0 to 1 while that native gate is closed, switch the route to component with
`EBPFOS_FOPS_ROUTE_IOC_SWITCH`, then resume both gates. On an export, import or
publish fault, resume the native route without switching it. The runtime's
`quiesce` and `resume` callbacks own this two-gate sequence for epoch 0;
`export_state` receives a null old package to identify the native donor.
A real 4-vCPU KVM run exercised this order on live-open `/dev/null`,
`/dev/zero` and `/dev/full` FDs with source-derived providers; each passed
read/write/seek after takeover without new native route entries. A continuous
`/dev/null` writer also survived a failed epoch-0 publication: native entries
resumed after both gates reopened, and stopped increasing after the successful
retry while over 1,000 further writes completed. The run does not observe a
call held inside the native route at the instant quiesce begins.
A separate routed pipe test holds a blocking native read inside the gate
without the wait bridge. In real 4-vCPU KVM, quiesce remained pending while
that read waited, completed after byte A released it, and held a second read
with byte B queued until resume. This is a bounded execution check of drain
and gate closure, not a proof over all scheduling interleavings. The test
also closes the pipe's write route and the epoch-0 root gate, observes one
buffered byte, rejects a first publication with no admitted provider, and
reads that same byte after abort and resume. It tests native state retention
during rollback preparation; no pipe provider is published.

A BTF-derived upstream struct_ops route comparison for mem devices and dummy,
including real KVM feasibility probes and per-call timing, is in
`structops-eval/README.md`.

## Ordinary direct function calls

`tools/componentizer/function_route/generate.py` reads the matching image's
vmlinux BTF and emits a typed native stub for each selected function. It
supports integer arguments and results through 64 bits, void results, and
typed pointer arguments and results. By-value aggregates and functions with
no BTF prototype still need an ABI rule. The generated stub receives the
original caller's arguments through ftrace IP redirection. Pointer arguments
stay in an invocation-scoped, type-specific kfunc; the verifier sees their
actual BTF type. The non-sleepable L1 root carries scalar arguments and an
invocation token in the 12-slot IRQ frame. A result kfunc returns the full
width value, and missing output or failed dispatch executes the native
function. The original source and its direct call sites are unchanged.

`runtime/select_verified_routes.py` takes a matching-image verifier coverage
table and that image's `vmlinux` BTF, then lists verified functions whose
scalar and pointer ABIs the stub generator can represent. It records every
unsupported BTF signature. The canonical-set composed KVM result and the
distinction between ABI eligibility and live execution are in
`runtime/composed-canonical.md`.

For a read-only `void *` argument, `pointer_refinement.py` can infer a single
concrete struct from direct source IR GEPs and require that struct in the
matching image's BTF. Passing its JSON to both `generate.py` and `entry.py`
keeps the native `void *` ABI while giving the provider a typed accessor.
The source cannot pass the argument elsewhere or use it as another type;
the stock verifier still checks each dereference. The `should_flush_tlb`
four-vCPU result is in `runtime/composed-canonical.md`.

`entry.py` links a real-argument raw-tracepoint entry to the lowered source
function in a matching-image ABI module and removes the former zero-argument
load probe. It uses the generated type-specific kfuncs for pointers and
promotes a local source definition only for linkage to the entry module.
With `--abi-plugin PATH`, it runs the existing `ebpfos-lower-const-tables`
pass on the linked source before BPF codegen; this keeps constant lookup
semantics while avoiding an unsupported BPF map relocation. The canonical
KVM result is in `runtime/composed-canonical.md`.
Add `--lower-wide-arithmetic` with that plugin to run the census's generic
wide multiplication comparison and shift passes on the real-argument body.
They preserve both product words where needed; no arena rebinding is used.
For a normal source unit, `--section-plugin PATH --section-features PATH`
applies boot-patched section conventions before `--machine-plugin PATH`.
Use features captured from the running guest with
`tools/componentizer/sections/capture-features.sh`; these describe the text
variant selected at boot. `--x86-plugin PATH` then runs P's instruction
lowering, using its usual `P_X86_TABLE` environment. The volatile register-MOV
rule preserves the selected integer value; memory clobbers and other volatile
instruction streams retain their existing lowering. The four-vCPU composed
result is in [composed-section-entry.md](composed-section-entry.md).
For pointer arguments used only as numeric addresses, build
`tools/componentizer/function_route/address_arguments.cpp` as an LLVM pass
plugin and pass it with `entry.py --address-plugin PATH`. Its use analysis
follows pointer offsets and integer address calculations, rejecting memory
access, pointer escape and conversion back to a memory pointer. The entry
passes the original call-frame bits to the unchanged source, including null;
other live pointer arguments keep their typed accessors. The stock verifier
checks the resulting scalar arithmetic and every remaining memory access.
The real-argument KVM result and build command are in
[composed-address-entry.md](composed-address-entry.md).
Its output still passes through the stock verifier. Root loads,
seals, and publishes that provider with the existing IRQ ABI.
`entry.py --nullable-checked-pointers` lets a source body receive null through
a typed pointer accessor when its IR explicitly checks that argument for null.
The stock verifier must prove every later dereference; output pointers keep
their nonnull guard and native fallback. Other pointers keep the nonnull guard.
This is an optional entry variant; the stock verifier must admit it before
publication. A verifier rejection leaves the guarded variant available.
The privileged
`EBPFOS_IOC_FUNCTION_ROUTE` ioctl enables a pre-registered symbol for a root
handle and role; disabling it stops new redirections and drains active calls.
The ioctl returns compiled-call, native-fallback, epoch and provider counters.
`ebpfosctl route-on SYMBOL HANDLE ROLE` and `ebpfosctl route-off SYMBOL`
expose those controls and print the counters.
For replacement, disable and drain the route, quiesce the root, publish or
abort, resume the root, then re-enable the route. Calls while the root is
unpublished or unavailable execute natively. The current raw-tracepoint ABI
reports dispatch failures but has no separate channel for a provider's
semantic fault. The composed BusyBox oracle compares native and substituted
output; each candidate still needs a compatible live pointer and effect
contract. Stock verification permits reads of borrowed BTF pointers but
rejects direct writes to them.

For a typed pointer result that is exactly a `void *` argument, use
`identity_contract.py` on the matching-image BTF and source IR, then pass its
JSON to `generate.py --identity-contracts` and `entry.py --identity-contracts`.
The analyzer requires the source to return the original `returned readnone`
argument directly. The generated result kfunc accepts the verifier's pointer
representation and L1 compares its bits with that original argument in the
active invocation. A mismatch or missing result executes the native function.
The source body remains subject to the stock verifier. The four-vCPU proof
and the current coverage limit are in `runtime/composed-identity.md`.

For a single write-only pointer, `output_contract.py` can derive a bounded
output contract from matching-image BTF and source IR. It requires
`nocapture writeonly` and either a struct of 8–32 bytes whose final block
writes every 64-bit word, or a 64-bit scalar whose every return predecessor
writes it. Scalar results are supported. Pass the JSON file to both
`generate.py --output-contracts` and `entry.py --output-contracts`. The entry
passes BPF stack storage to the unchanged source. Generated kfuncs stage each
word in the active invocation; L1 copies the complete output to the original
argument only after successful dispatch. A missing word or failed call runs
native without committing a partial output. If the source has paired
constant-step loops, the entry bounds signed 64-bit inputs and sends values
outside that range to native. The stock verifier still checks the loop body.
The first four-vCPU result is in `runtime/composed-writeback.md`.

For a directly read and written scalar pointer, `output_contract.py` also
derives a copy-in contract when the source has one nonvolatile store, no other
stores or external effects, and does not pass the pointer elsewhere. The BTF
type sets its byte width. `entry.py` copies the typed native value to BPF
stack storage and stages the result through a generated kfunc. L1 commits it
only if the native value still matches the copy-in snapshot; otherwise it
runs the native function. An unchanged result needs no write. The four-vCPU
BusyBox result is in `runtime/composed-canonical.md`.

The same copy-in route handles a source-checked span of two to four 64-bit
words. The scanner requires direct, nonvolatile reads and writes of every
word, constant offsets, and no other stores or effectful calls. BTF-generated
accessors return one typed native word at a time; the unchanged source body
runs on a BPF stack copy. L1 stages the resulting 16–32 bytes and checks the
native snapshot before committing. The `fast_mix` KVM result is in
`runtime/composed-canonical.md`.

For a source function with direct scalar stores to one field of a
nonescaping BTF struct argument, `field_contract.py` derives the argument,
byte offset, and width from the matching image's IR and BTF. It accepts
multiple stores to that field, and rejects other stores, reads after a store,
effectful calls, pointer escapes, and non-byte-aligned fields. An empty inline
assembly template with a memory clobber is accepted as a compiler barrier;
the source IR keeps it, and nonempty assembly is rejected. Pass its JSON
to both `generate.py --field-contracts` and `entry.py --field-contracts`.
The compiler lowers those stores to a generated, route-specific effect kfunc;
all source reads and arithmetic remain in the provider and pass the stock
verifier. L1 stages the field value in the active invocation, commits it to
the native object after successful dispatch, and runs native on a failed
call without a partial field write. The `bprm_stack_limits` and
`d_flags_for_inode`, and `shmem_file_open` four-vCPU BusyBox results are in
`runtime/composed-canonical.md`.

`generate.py` also accepts a by-value BTF struct containing exactly one
integer field at offset zero when the field fills the complete 1-, 2-, 4-,
or 8-byte struct. The generated x86-64 stub carries that field in its scalar
argument or result register, matching the linked LLVM prototype. Larger,
multi-field, pointer-field, and union values remain unsupported. ABI
eligibility alone does not imply stock-verifier admission; the KVM trial is
recorded in `runtime/composed-canonical.md`.

For a by-value BTF struct of exactly two 64-bit integer fields at offsets
zero and eight, the x86-64 stub carries each argument word in its own register.
For such a result, L1 stages both words through the existing writeback kfuncs
into a stub-local return value and commits them only after a successful call.
The linker uses LLVM's inliner because the BPF backend cannot emit an aggregate
subprogram return; the original source body and its verifier-visible
instructions remain intact. The four-vCPU `timestamp_truncate` result is in
`runtime/composed-canonical.md`.

When a source function has more than five scalar or pointer arguments, the
entry linker asks LLVM to inline its body into the single-argument BPF entry;
this preserves the source operations while avoiding BPF's five-register
subprogram call limit. It also calls the source at its actual LLVM return
width, zero- or sign-extending a narrow integer into the route's 64-bit result
word. BTF still determines the native stub signature. Compilation does not
imply stock-verifier admission; the six-argument trial and verifier log are
recorded in `runtime/composed-canonical.md`.

The linker also matches every source parameter against the BTF stub. A C
boolean passed in an 8-bit ABI register is truncated to LLVM `i1` before
calling its source body; other type disagreements stop linking. This rule
preserves the real source call type for `can_vma_merge_right` and
`is_mergeable_anon_vma`.

BTF `TYPE_TAG` wrappers (including user and per-CPU annotations) do not
change a C argument's register layout. Stub generation preserves that ABI
but exposes tagged pointers as opaque `void *` values to BPF argument
helpers, so they cannot be mistaken for trusted kernel struct pointers. Run
`tools/componentizer/function_route/select_verified.py --canonical
experiments/m2-busybox-set/canonical.json --bpftool <bpftool> --output <dir>`
to audit the pinned image's BTF ABI. Add `--coverage <coverage.tsv> --inputs
<inputs.json>` only after M2's complete matching-image census; the selector
then writes the supported verified names to `selected.txt` for one composed
package run. It rejects an incomplete census or an image/IR mismatch.

For U's per-function cut, `entry.py --indirect-plugin <pass.so>
--native-addresses <matching-addresses.tsv>` lowers typed imported calls
before BPF codegen. It packs the resulting defined-call ABI and keeps the
native-import counter map. The composed guest loader seals exactly the maps
reported as used by each loaded program and reports native-import calls
separately from whole-function fallbacks. A one-register by-value wrapper or
union whose alternatives are pointers uses the same native pointer register
and an opaque BPF accessor; forward-declared pointees remain opaque.

Extract those route units with `runtime/extract_route_units.py`, which runs
whole-LTO callback discovery before the native cut. Use the same matching
image's address table for extraction and `entry.py`; callback comparisons
must use the image being executed. See [the callback route result and
handoff](composed-callback-route.md): 30 composed functions, 27 exercised,
1,128 compiled calls, zero fallbacks/imports, identical output in four-vCPU
KVM. The route image remains a labelled variant of the native census image.

For a completed cut census, run `runtime/select_verified_routes.py
--coverage <selected/coverage.tsv> --vmlinux <matching-vmlinux>
--bpftool <bpftool> --objects <flat-route-object-dir> --out <selection>`.
The `objects/` directory then contains every verified name with both a
representable BTF signature and a compiled route object. After one guest
diagnostic, add `--enabled-log <console.log>` with the same arguments to
produce `admitted-objects/` for the all-admitted composed run. The diagnostic
must still be read for stock-verifier and load failures; selecting an object
does not claim admission.

When generating a route image for many objects, `runtime/prune_unused_route_kfuncs.py
--generated <generated-stubs.c> --objects <flat-route-object-dir>
--output <trimmed-stubs.c>` drops generated accessor definitions and BTF IDs
that no selected object references. It leaves the BPF objects untouched and
checks that every retained registration has a matching definition. The stock
kernel registration limit still applies to the combined kfunc sets.

`runtime/share_route_arg_kfuncs.py --generated <generated-stubs.c>
--output <shared-stubs.c> --mapping <shared-names.json>` groups generated
pointer accessors by their exact BTF-derived C return type and argument slot.
Use `entry.py --shared-arg-kfuncs <shared-names.json>` when compiling each
provider for that image. A shared accessor tries only routes whose argument
has that type at that slot; the existing L1 accessor also checks the active
route and call token. The provider receives the same typed kernel pointer
in place and the stock verifier checks its uses. This does not turn staged
pointer writeback into direct writes; that requires a verifier-provable
write interface.

## Native aggregate object bindings

`tools/componentizer/function_route/native_objects.cpp` replaces references
to externally linked native struct/union globals with typed accessor calls.
`generate_native_objects.py` checks the matching image's BTF and System.map
and emits the kernel accessors and BPF declarations. The accessor returns the
live object's address; source field reads remain ordinary verifier-checked
BTF accesses. No initializer snapshot, scalar-to-pointer cast or write grant
is involved. See [composed-native-objects.md](composed-native-objects.md) for
the build sequence, KVM result and current field-write transition constraint.
