# Configured startup C through eBPF and the image link

## Question

Can the configured non-LTO startup C retain its source address semantics through
eBPF compilation and upstream JIT export, replace its native bodies, and boot?

## Setup

The retained Linux source base and kernel repairs are recorded in config.json.
Kbuild uses tinyconfig with the BusyBox and AOT fragments, resolved with
allnoconfig. The tested resolved configuration is kernel.config. One Kbuild
directory is reused for the native and AOT links.

The existing source capture follows the configured vmlinux archive and its saved
Kbuild commands. It retains non-LTO C inputs separately and applies objcopy's
namespaces to their IR symbols and assembly references. These inputs use the
shared compiler command, packaging, production loader and upstream verifier/JIT.
The command sends each completed extractor output to its existing workers, so
compiler diagnostics no longer wait for the whole module to be extracted.
A unit fixture holds the real extractor open until its first output has compiled.
Verifier rejection routes to the trusted tier. The upstream JIT exports ELF
objects, which replace the native bodies through the ordinary Kbuild link.

Separate native and AOT KVM boots use the same static BusyBox initramfs and
virtio devices. The workloads compare shell output, the virtio console device,
the block input's known contents and its sysfs size. Raw commands, guest output
and comparisons are retained at the locations in results.csv.

The later build-time verifier guest uses this configuration with upstream
kernel repair `e2492c6ad`: trusted build-only source can retain its native
context without a resident entry. The earlier native oracle, pre-objtool
object and configured source IR remain unchanged. The separate native guest
supplies the upstream verifier and JIT for export. Its native BusyBox and
virtio outputs match the retained oracle, and focused KVM controls retain
the normal verifier rejection and live-attachment requirements.

## Results

| Case | Result |
| --- | --- |
| Compilation during extraction | Completed units reach the real backend before the extractor finishes |
| PIC and non-PIC compiler inputs | Source setting retained through packaging and emitted BTF |
| Startup source admission | Verified rejection retained; trusted upstream JIT export succeeds |
| Source global address relocations | PIC bodies use RIP-relative LEA with PC-relative ELF relocations |
| Ordinary constants and assembly | Keep their existing instruction encoders and relocations |
| Native and startup AOT image links | Complete through normal Kbuild |
| Unsupported named-register intrinsics | Original upstream backend diagnostic is a normal body failure; supported bodies still emit |
| Native capture and packaging storage | Durable inputs survive intermediate retirement and later producer replacement |
| Extracted source scratch | Node scratch holds immutable copies; rerunning the producer preserves the earlier input |
| Optimized shared passes | Configured non-LTO sources compile, package, export and boot with native output parity |
| Debug type sharing | Local type layouts and shared-global behavior retain their source meaning |
| Backend-only re-emission | Retained terminal IR is reused; source failures and earlier raw diagnostics survive |
| Current inline-assembly compiler on the minimal guest | Native/JIT value, memory, register and interrupt-state comparisons pass; module unloading is disabled |
| Separate native and AOT KVM boots | BusyBox and virtio output matches |
| Ladder exporter argument | Directory argument reproduces a host staging error; executable path passes focused export units and actual matched-source KVM verifier/JIT export |
| Both workload output streams | Real KVM stderr-only difference is rejected; BusyBox, virtio and nonempty diagnostic parity pass |
| Default transport without pagemap | Existing serial framing returns the original archive after RAM setup or helper failure |
| Existing RAM transport | Pagemap-enabled KVM control returns the exact binary payload through QEMU memory |
| Build-only source context | Normal verifier rejects the missing target; trusted JIT emits in the native context; live attachment still needs a target |
| Retained-native relink | Cached frontend inputs stay unused; objtool, BTF, kallsyms and boot-image generation complete; KVM matches native |
| Parallel retained-link fixture | Boot image depends on the completed kernel; focused unit, real retained link and native/AOT BusyBox and virtio KVM comparison pass |
| Native assembly declarations and function addresses | Shared physical metadata and symbol aliases pass unit and real upstream JIT export/link/native-value controls on the minimal guest |
| Repeated PIC packaging | Existing BTF tag survives; focused units, native/JIT KVM calls and addresses, and complete retained-input preparation pass |
| Matching native/source capture | Current native object and optimized/non-LTO IR retained together; native BusyBox and virtio match original oracle |
| Host C++ diagnostics | Actual BTF enum reader compiles with SDK flags and retains its invalid-index exception on host and KVM |
| Supplied full-source handoff | Source producer complete; reuse contract passes unit control and matched startup KVM export; full-source admission and boot pending |
| Coherent current startup pipeline | Committed tools compile all configured non-LTO modules; matching-image JIT export, ordinary Kbuild link and native/AOT KVM output agree |
| Committed x87 operand support | Unit controls and native/JIT value, memory, register and stack-state comparisons pass; module unloading remains unavailable |
| Committed backend build inputs | Existing source capture retains the complete build recipe and aliases; matching backend unit and KVM value comparisons pass |
| Reused package with source callees | New callees enter the emitted object; upstream JIT export, linking and native/JIT KVM values agree |
| Constant-pool sidecars | Shared object-to-export-label mapping retains source data through upstream JIT export and linked native/JIT KVM execution |
| Export guest alignment contract | Matching native/JIT execution succeeds; missing-frame rejection remains; module unloading remains unavailable |
| Resident native argument planning | Variadic and wide source entries reach the trusted JIT, export and link; native/JIT execution matches and live attachment stays rejected |
| Matching dynamic-callee capture, first C and dispatcher | All captured non-LTO PIC modules compile, JIT/export and boot with the compiled syscall dispatcher; BusyBox and virtio stdout/stderr match native |

The first startup AOT image reset before Linux printed output. An older saved
exporter had erased source-symbol relocation identity; rebuilding the current
shared SDK restored that identity. Its exported addresses were still absolute,
which is wrong for startup C executing before virtual mappings are installed.

Packaging now carries LLVM's source PIC setting as an `aot:pic` function BTF tag.
The upstream x86 AOT JIT uses that property only when emitting symbolic BPF
addresses. It emits the address relative to the instruction pointer, so the
linker and the early physical execution address agree. Literal integers, BTF
type IDs and explicit native assembly retain their existing meaning. No call,
wrapper or runtime check is added. The rule applies to every PIC definition.

The initial comparison attempt used the harness's default RAM result transport,
which the minimal kernel does not provide. That guest reached userspace but
could not return its result archive. The existing serial transport completed
the native and AOT comparison; the failed attempt remains in the raw evidence.

The shared launcher now retains that same archive through its existing serial
format when RAM preparation or its helper fails. Both legacy framing formats
use one serial formatter. The whole RAM attempt is covered, including mount
failure in retained scripts using shell `-e`. Completion through either
transport releases the guest through the existing completion marker. Host
controls exercise failure after a partial RAM header, archive preservation,
successful helper output and comparison-mode framing. Real default-launcher
native/AOT boots hit the missing-pagemap error, return the complete serial
archive, and match BusyBox and virtio output. A separate retained fuller image
at `/workspaces/inlineasm-inputs/transport/bzImage`, with pagemap enabled in
`/workspaces/asmjit-inputs/kernel.config`, still exports a binary input exactly
through QEMU memory. Its kernel version is retained in that run's output;
this control makes a transport claim, not an AOT execution claim.

The broader source run exposed an unsupported named-register intrinsic in the
upstream BPF target. LLVM's generic hook aborted instead of producing the same
normal body diagnostic as its other unsupported operations. The target now
reports that existing inability through the producer's emission-failure status,
keeping the original diagnostic. The focused controls exercise register reads
and writes and confirm that a following supported body still emits. Unexpected
internal crashes retain their separate outcome.

The existing source compiler command can re-emit every completed backend
attempt from its retained IR after a backend-only repair. Earlier source
failures remain failures, and previous backend logs are retained. The refreshed
startup objects pass export, image linking and the native/AOT KVM comparison.
This diagnostic repair does not make unsupported register intrinsics emittable;
those functions retain their whole native bodies when the backend refuses them.

The broad source extraction also retained a fresh copy of its debug type graph
for each root in the same LLVMContext. Destroying an output module did not
release those context-owned copies. The extractor now shares unchanged source
types and compile units, remaps function scopes and values, and attaches the
live compile units found in the output. Controls retain different function-local
record layouts with the same spelling and compare shared-global behavior with
native C. The startup KVM comparison still passes. The earlier broad run was
interrupted deliberately to use this repair; its raw diagnostics are retained.
This is not an OOM observation or a bound on future extraction memory.

Native source capture requests LLVM's saved stages, retains the optimized IR
and matching pre-objtool object, then removes the saved intermediate stages and
machine temporary. Later image links use the retained native object. Packaging
reuses the existing input-retention helper: a hard link keeps the lowered input
without another data copy on the same filesystem, with copying retained as the
cross-filesystem fallback. Replacing a producer or repeating packaging preserves
the earlier input inode and bytes. Focused controls exercise both properties;
the retained-input startup image still matches native in KVM. Superseded link
products and old compiler binaries were also removed from this workstream's inputs.
The active full source run and every raw result were retained.

The source compiler also puts its regenerable extracted copies under `TMPDIR`
(default `/var/tmp`) instead of duplicating the configured source set on the
shared workspace. Each invocation uses a fresh scratch directory, and each
unit's `source.bc` is a link to its immutable extracted input. The configured
modules, lowered inputs and emitted objects remain with the image inputs.
The unit control reruns the same producer and confirms that its earlier source
bytes remain unchanged. All configured non-LTO startup sources compile through
this path, export through the native KVM verifier/JIT and replace their bodies
in the ordinary image link. Separate native/AOT boots still match BusyBox and
virtio output. The active full source run continues with its earlier producer;
its closed source copies were relocated to node scratch while ongoing outputs
and raw results were preserved.

The newer upstream BPF backend also passes the shared inline-assembly C
fixture against this minimal native guest. This includes named registers and
scalar/vector operands, which have gained compiler support since the earlier
diagnostic control above. The fixture builds its native module against the
retained rung build and uses the same source for its BPF bodies. The module
loads and its checker succeeds. The existing harness subsequently reports a
cleanup failure: `rmmod` returns `Function not implemented` because this
configuration disables `CONFIG_MODULE_UNLOAD`. That harness failure is retained;
it is not a JIT rejection or a passing module-lifecycle test. This checks the
compiler/JIT combination, not the pending full configured-source image.

The ordinary shared compiler build recipe prepares optimized LLVM passes for
later image inputs. The completed pass and extractor builds, together with the
tested scalar/vector backend, compile every configured non-LTO C source in this
control. The refreshed production exporter admits and exports the bodies in
the native guest; the ordinary image link and native/AOT BusyBox and virtio
comparison pass. The active full source run keeps its earlier frozen tools.
The same tool-build attempt also reached an unfinished working-tree x87 edit:
its backend build failed on a C++20 string operation under the C++17 recipe.
That candidate is not used. Its build diagnostic is retained alongside the
successful pass-build commands; no complete tool-build success is claimed.

The committed x87 repair now builds through the same upstream target recipe.
The shared unit fixture acquired newer, uncommitted modifier-A cases during
that build; its initial failure is retained. Matching unit inputs from the
committed x87 change pass. The shared C fixture from that same change builds
against the minimal kernel and its actual JIT checker agrees with native,
including extended values and x87 stack state. The harness still reports
unavailable module unloading, as above. The startup class is re-emitted from
its retained lowered IR, packaged and exported through the updated guest.
KOperation IDs are rebound from the captured source BTF to that guest's BTF.

Reusing one Kbuild directory also exposed unused native recompilation when
the last input used another compiler pass path. The final link already reads
the captured `native.o`. The build command now runs from Kbuild's prepared
output directory and avoids its directory-printing re-exec, which drops the
input-reuse options. It retains cached native frontend outputs and finds
unused archive and object prerequisites in the saved native link command. A real GNU Make control
fails if those inputs or the whole-source frontend run, and confirms that
the output retains the original ELF function. The initial real attempt
exposed Kbuild's recursive Make behavior and was stopped with its log kept.
The corrected relink runs the normal final stages without recompiling the
unused kernel C objects. Its startup AOT image still matches native in KVM.

The shared committed-source capture also includes the native backend's CLI,
command manifests, shell and CMake recipes, patches and matching execution
fixtures. Relative source aliases retain their original layout and refer to
captured owners, without reading unfinished live files. An expanded cache
location leaves earlier captures intact. Host controls exercise the captured
CLI through a real CMake build after the live patch changes, and preserve a
relative alias after its live owner changes. The actual backend is rebuilt
from commit `b1fd5b959018956552945c1ae4ed27236ef6ee47` with the existing upstream
LLVM recipe. Its matching unit fixtures pass. The same revision's C fixture
runs in the minimal native guest: module insertion and the upstream JIT checker
succeed, including aligned frames, while value, memory, register and interrupt
observations agree with native. Module removal remains unavailable, so the
harness records that cleanup failure and supplies no lifecycle claim.

A retained successful AOT package originally ignored a newly supplied source
provider map. Both ordinary reuse and symbol-only refresh returned its earlier
object without the requested callee. The existing census packager now reuses
the retained source and repeats full packaging and backend emission when
providers are supplied. The source providers already have their native ABI
restored. A real compiler control keeps the earlier object unchanged while
the new object contains the helper definition. The focused KVM test uses the
production exporter and upstream verifier/JIT in the native export guest,
links both exported source bodies through the existing AOT linker, then runs
native and JIT executables in a second KVM guest. Their values agree. The
export takes the trusted tier after the normal verifier rejection; no verifier
proof is claimed. This fixture tests package reuse and callee closure while
the configured full-body image remains under preparation.

Closed terminal IR is also retained in workspace archives before its raw views
move to node scratch. The native source modules, oracle and image inputs stay
in place. Superseded compiler objects and link intermediates are retired;
uncited raw results are preserved.

The whole-source path also exposed a handoff kept inside the older batch caller:
prepared constant pools use object paths, while exported bodies use plan labels.
Preparation now writes the matching label map, and both export callers use one
shared mapping. Host controls create a real source constant pool and check its
export plan. A first KVM attempt exposed the same map receiving Path values;
normalizing paths and aliases fixes that form too. The corrected KVM test uses
the upstream trusted JIT, retains the data sidecar through the image link, and
runs the native and JIT functions in a separate guest. Their table reads agree.
The failed unit and first KVM attempt remain in the raw evidence.

The native export guest now includes published kernel repair
`75dc2045cd950d5ceffa1ad4571e42478aa4fcbe`, which accepts inline-assembly stack
alignment when the existing native frame contract supplies it. Its native
BusyBox and virtio output matches the retained oracle. Matching source fixtures
pass native/JIT values and the missing-frame negative load; unloading remains
unavailable in this minimal configuration. The source oracle and captured IR
are unchanged.

All-body packaging and source-callee closure have completed through the existing
commands. The first complete-source export attempt reached QEMU's initrd-size
limit before Linux started. It supplies no verifier, JIT or full-rung execution
result. The launcher must carry the complete source inputs before that test can
run; its raw failure is retained separately from compiler outcomes.

## Limits

This establishes the configured uncompressed startup C path, not the full rung.
Other C bodies still use their native implementations while their configured
source set is being compiled. Assembly source and the boot decompressor are
outside this focused replacement. The startup bodies use the trusted tier, so
this result makes no verifier safety claim. Matching these workloads is a
focused differential test, not a proof of all Linux behavior or a coverage
measurement.

## Conclusion

The configured non-LTO startup C bodies can run from the AOT image with their
source PIC address semantics preserved. Focused unit tests and the separate
native/AOT KVM comparison pass. Rung 1 remains open until the image containing
every emitted configured body boots and matches native.

The complete-source export reached the upstream verifier and JIT after its
inputs moved to the shared read-only disk transport and ramfs extraction.
It stopped during trusted resident variadic-entry preparation. The retained
export guest now includes the already published upstream shared argument
planner repairs `8c8e290d4a33d7103fa54475b7c9cd88d751be7e` and
`fd57345474332e14549de3dd2b5accd8ccaa8132`. Existing variadic and wide-frame
fixtures reproduce the old preparation failure and pass on the rebuilt guest:
normal verification rejects, trusted JIT emission and ELF export succeed,
linked execution agrees with native, and live tracing attachment remains
rejected. No memory-contract rule was relaxed. The complete-source export
and all-body boot remain pending; these controls do not complete rung 1.

The central test run `20261030T1637Z` also exposed an intermittent race in
the retained-link Make fixture. It gave `bzImage` and `vmlinux` independent
recipes that both copied to `vmlinux`; parallel make could fail with
`cp: ... File exists`. The requested isolated rerun passed, so it did not
reproduce the failure on that attempt. The fixture now follows Kbuild: the
boot image depends on the completed `vmlinux` target. Its poisoned frontend
and archive rules still reject any unused native rebuild. This changes the
fixture graph, not the production linker. Focused build-flag controls pass.
The real retained-input Kbuild relink also completed after the fixture fix.
Separate native and startup-only AOT KVM boots match BusyBox and virtio
output. This remains the startup control, not the all-body rung image.

The next complete-source KVM export passes the previous variadic-entry
preparation failure, then stops at a native assembly declaration without an
input BTF description. Published shared producer `9e23ad4b02` supplies physical
register descriptions without inventing pointee contracts. The retained
export guest also incorporates the published exact-name and scalar-address
alias repairs. Assembly-call export and final linked native/JIT values pass.
The original address fixture used `ftrace_stub`, which is absent without the
optional function tracer. Its raw setup failure remains. That fixture now
uses the required printk symbol; scalar address relocation, ELF linking and
final native/JIT comparison pass. The separate native guest still matches
the original oracle workloads. The existing census refreshes every retained
ABI-restored module with its compiled callees intact. Complete-source export
and all-body boot remain pending; these focused controls do not finish rung 1.

Refreshing the ABI-restored modules also exposed an annotation-reader bug
in the shared PIC tag carrier. BTF tags are metadata tuples, while LLVM
array iteration used here required each operand to be a `DINode`. GDB
identifies this reader and the repeat-packaging unit reproduces its assertion.
The existing reader now copies raw annotation operands and retains its
already-present PIC tag. PIC and non-PIC units emit BTF after repeated
packaging; the existing KVM call/address fixtures now package PIC input
again before actual upstream JIT export, linking and native comparison.
Those checks pass. The canonical complete-input retry retains prepared
objects and retries the failed class automatically; preparation completes.
The failed set never publishes a partial manifest. This changes metadata
traversal only and leaves all-body export, final linking and boot pending.

The refreshed complete-source export next stops on a private native data
name: the original source image retains `x86_clear_cpu_buffers.ds.11130`,
while the later build-time guest has `.11131`. Both actual allocations exist.
This is a cohort mismatch caused by changing the guest kernel after capturing
the original source, not a backend or JIT refusal. Its failed object, IR and
raw guest output remain. No suffix guessing, private replacement storage or
native fallback is used. The existing native capture now retains a fresh
object, actual optimized IR and every configured non-LTO module together;
this same native image will supply the verifier/JIT. The first capture was
stopped deliberately to include published native record-frame support before
freezing the cohort. The completed capture matches the original native
BusyBox and virtio oracle. New complete-source compilation and boot remain
pending, so this does not establish all-body execution.

The shared compiler-tool build also exposed an LLVM SDK flag conflict:
`llvm-config --cxxflags` disables exceptions, while the BTF enum reader uses
C++ exceptions for invalid input. The common host flag helper now restores
that existing project requirement after SDK flags. A real reader compiled
with the previous recipe fails; with the fix it reads a Clang BTF enum and
catches the invalid-index diagnostic. The same executable and its libraries
pass in KVM. This is host-tool diagnostic evidence, with no verifier rule
or kernel call-path change. The complete tool build will use the corrected
recipe before the next source compilation.

The complete committed tool set now builds successfully. Its configured
non-LTO startup class uses the new capture's source and native BTF, followed
by the existing packaging and pool preparation. This same captured native
image runs the upstream verifier/JIT. Export, normal retained-input Kbuild
linking and separate native/AOT KVM boots complete; BusyBox and virtio output
agree. The current rung recipe now points to this coherent capture. A fresh
complete-source compile is active with all configured modules and immutable
compiler inputs. The earlier closed prepared inputs, including their logs,
IR and BPF objects, were archived before their scratch trees were retired.
No raw result was deleted. The remaining limit is unchanged: this startup
control does not complete the full-source rung.

Reusing the prepared build for another rung exposed a separate configuration
error: a retained-object link ignored its requested saved config and later
recorded the work directory's different config beside the output image. The
existing build now restores a different requested config and runs normal
Kconfig synchronization before linking. Its captured native object and flags
remain the link inputs. A real Make fixture reproduces the prior error and
keeps unused frontend/archive rules fatal. The fixed focused tests pass.
The actual build directory was configured with the network fragment, then
linked the saved minimal startup manifest with its minimal config restored.
Separate native/AOT KVM boots still match BusyBox and virtio output. This
validates configuration switching, not a completed full-source boot rung.
The same retained minimal link also passes after completing the full corrected
network native build, rather than only configuring that work directory. Its
focused unused-archive controls pass, and separate native/startup AOT KVM boots
match both output streams for BusyBox and virtio.

The shared boot comparator previously saved stderr without including it in the
comparison. A negative control prints the same stdout in both boots and sends
`/proc/version` to stderr. The native and startup AOT build versions differ;
the old comparator incorrectly accepts them. The existing comparator now
compares stderr exactly in addition to its existing stdout comparison, including
when a timed workload selects stable stdout columns. Focused controls cover
mismatches in either stream. Real KVM reruns reject the stderr-only difference
and accept the ordinary BusyBox and virtio cases plus a matching nonempty
stderr diagnostic. This repairs the output comparison; it does not establish
full-source execution. Earlier comparisons checked stdout only. The repeated-cycle host fixture now
provides the same stderr file that a real guest exports; that focused control
and alternating-order native/AOT KVM boots also pass.

The shared ladder recipe also passed the exporter directory as `--driver`.
The actual staging attempt raises `IsADirectoryError` before starting QEMU;
this is an input-path failure, not a compiler or verifier decision. Every
ladder verification command now names that directory's `image_export`
executable. The existing matched startup batch passes focused export controls
and a real KVM upstream verifier/JIT export with the corrected argument.
No new wrapper, driver or pipeline is introduced. The preparation controller
reads its recipe on entry, so an already running controller uses the correction
on its next normal invocation. This argument repair supplies no new full-source
boot or coverage claim.

The complete configured-source producer has now exited and retained its result
and per-body raw outcomes. The existing supplied-input ladder recipe consumes
that result, with no compiler command, then uses the shared census packaging,
pool preparation and upstream verifier/JIT export. Stage publication is enabled
so an available compiler result need not wait for later preparation to succeed.
MEASURE owns that invocation and the resulting measurements; IMAGE consumes
the complete export manifest for the ordered boot comparison. The captured
native image, object, source modules and configuration remain together.
The original same-image KOperation tool has prepared its binding input.

A focused orchestration unit confirms that supplied results reach packaging
and verification without invoking the compiler. The existing matched startup
class also exports in real KVM with the recipe's executable and guest settings.
This checks the handoff envelope, not admission of the full source result.
Full-source verification, image linking and boot remain unfinished.

The completed source outputs and the same invocation's extracted inputs are
now retained in a closed, readable workspace archive. Recovery restores their
original node paths, including absolute source links; the current node inputs
remain available. This preserves the actual result for MEASURE without a new
extraction or native recapture. The archive check and recovery path are
recorded in the rung configuration and run data.

IMAGE has now run the shared full-cohort native-ABI packaging command using
that same supplied-recipe stage record. It completed successfully, so the
framework can resume from that record instead of repackaging it. The original
source compiler and whole-batch verifier were not rerun. IMAGE is preparing
the resulting pools and same-image bindings through the next shared stage.

The focused source-packaging/reuse units pass. A KVM control takes every
configured non-LTO C module from these new full-source packages and exports
that complete startup class through the actual upstream verifier/JIT. This
checks the new artifacts, not full-source admission or AOT boot. An initial
control setup omitted its local entries.json and failed before guest launch;
that raw setup error remains, and the corrected control supplies the file.
Full-source pool completion, verifier/JIT export, linking and boot remain open.

Full-cohort constant pools and same-image bindings have also completed through
the existing supplied stage record. MEASURE can now resume at whole-source
verifier/JIT export, reusing both successful preparation stages. Existing pool
unit controls pass, and the final pooled non-LTO startup class passes actual
upstream verifier/JIT export in KVM. The complete prepared inputs remain in the
workspace; this is input preparation and a focused artifact check, not a claim
that the full source has passed admission or booted. No source compilation or
whole-batch verifier run was duplicated by IMAGE.

The subsequent full-source KVM export stopped in the trusted JIT on an
unresolved compiler address alias inside carried assembly. The generic
[native binding repair](../native-asm-bindings/analysis.md) passes focused units
and exports that actual failing input through the original native guest. All
retained full-source load inputs have been re-emitted with the fixed backend,
and their constant pools and bindings are complete. No source extraction or
source lowering was repeated. That attempt later exposed an older loader and fixed native-callee storage.
The published repairs are integrated in the newer matching native/source capture
described in the [integration PoC](../dynamic-callees/analysis.md); full-rung
link and boot parity remain open.

The current matching native/source capture also passes the complete captured
non-LTO early PIC module class through the existing compiler, packaging and
upstream JIT export. Its compound control includes the compiled syscall
dispatcher, using the [native jump-table retirement](../native-jump-tables/analysis.md)
rule. The assembly entry calls the compiled `__pi_startup_64_setup_gdt_idt`
first; compiled `__pi___startup_64` and `__pi_startup_64_load_idt` retain their
source sections and address semantics. Separate native/AOT KVM boots match
BusyBox and virtio on both output streams. The tested compound image is frozen
as `01-minimal-dynamic-control/early-pic-aot.bzImage`; the earlier dispatcher-only
image is retained separately. This establishes the focused early-boot and
syscall paths, not the complete configured image. Full source compilation and
build-time verification remain with MEASURE through the updated supplied recipe.

The refreshed frozen producer (`compiler-20261031`) also compiles and JIT-exports
the complete captured non-LTO early PIC class from this same native32 source
capture. The ordinary retained-object Kbuild link and separate native/AOT KVM
boots pass BusyBox and virtio on both streams
(`results/rung1-minimal/refreshed-startup-aot-kvm/comparison.csv`). Its compound
control retains the earlier dispatcher companions from their original producer;
only the early PIC class is refreshed. The new image and BTF are frozen as
`01-minimal-dynamic-control/refreshed-startup-aot.*`, alongside the previous
controls. The saved build and boot exit receipts are both successful. This
checks the refreshed producer at the first C entry without establishing
complete configured-image execution. Complete source compilation and
build-time verification remain with MEASURE.
