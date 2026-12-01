# Frozen compiler build assets and matching source controls

## Question

Can the shared compiler snapshot retain its build assets, repair older incomplete caches and supply published source repairs and target-image KOperation binding to the ladder inputs?

## Setup

The declared matching-rung compiler predates the published optional-native-import repair (`3026ec9cc9`) and original IRQ-source repair (`832db53688`). IMAGE rebuilds the existing shared compiler modules from committed source `75a1683bcb4655f59545630919b5336064022bdb`, using the existing snapshot and whole-image compiler builders. This builds compiler tools, not the configured kernel source population. MEASURE's active source pipeline is unchanged.

The snapshot helper originally filtered filenames by selected source extensions. It omitted the command registry, CMake inputs and upstream patches. The real frozen compiler command therefore stopped with `invalid choice: whole-kernel`, and the initial upstream backend build failed before code generation. These are host preparation failures, not compiler or verifier decisions about a kernel function. An existing completion marker also prevented repair of an incomplete snapshot.

The shared helper now retains every tracked tool asset. When a completed cache lacks inputs, it restores the missing files from the same committed source while preserving retained source patches. The focused unit runs the real compiler dispatcher for fresh and older incomplete snapshots and checks preservation of the existing patch.

The rebuilt producer uses the installed LLVM SDK and the pinned upstream LLVM BPF target, with the project's published patches. Exact versions, source revision, library and backend identity are in `config.json`. The AOT packaging helpers come from the same committed snapshot. Tested binaries and the build library are retained under `/workspaces/IMAGE-inputs/compiler-20261031`; the previous producer remains unchanged.

The existing source KVM tests use the saved matching native32 Linux 7.1.8 image, the production image exporter and the rebuilt compiler. The guest's retained source includes the dynamic native-callee storage repair and earlier recorded changes; it is not a clean pinned kernel tree. The optional-global and optional-function-address guards compile, pass through the actual upstream verifier/JIT and export, link into their native objects, and execute with matching native results. The IRQ fixture retains its original instructions and exports in its original init section.

The later published compiler change `71a2b57d61` moves target-image
KOperation binding into LLVM before BPF instruction selection. The earlier
frozen backend fails the existing binding unit with
`unsupported codegen argument: --koperation-bindings=...`. This is a producer
interface mismatch, not a native-function exception. IMAGE builds the existing
upstream target from that committed snapshot and retains it in the separate
`compiler-20261031-koperations` profile. All frontend modules, AOT helpers and
libbpf remain the tested `75a1683bcb` artifacts. The composite identity is
explicit in `config.json`; the earlier profile is unchanged.

The focused binding unit checks target BTF IDs and declared payload fields,
keeps an ordinary scalar literal unchanged and retains malformed-codec
failure. The production preparation API uses the new backend to regenerate
BPF from retained LLVM. The execution control obtains BTF from the existing
compiler test guest, then runs its upstream JIT/export and replaces the native
fixture body before comparing native and AOT results. An initial attempt with
the minimal rung's saved BTF stopped before boot because it lacks the fixture's
`tzcnt64` operation. That result is retained and carries no execution credit.
The compiler guest is a separate prepared Linux image, not a replacement for
the minimal rung oracle.

The next integration attempt exposed a defect in retaining the compiler itself:
`reemit.pin` fell back from a cross-filesystem hard link to a byte-only copy.
The backend at its workspace path therefore lacked execute permission. The
earlier binding execution used the node build path and did not catch this
handoff defect. The shared fallback now preserves file metadata as well as
bytes. A focused unit forces the cross-device path, removes the producer and
executes the retained tool. The existing binding KVM test also passes with
the repaired workspace backend itself. Its bytes are unchanged; the repair
record retains the earlier and corrected modes. This was a host input failure,
not a compiler, verifier or native-tier decision.

The next published compiler change, `c3866fa6f0`, moves constant-pool BTF
construction into LLVM. The prior binding-capable backend fails its new
`--aot-pool-namespace` option. IMAGE builds the existing upstream target and
packaging helpers from that committed source and retains them under
`compiler-20261031-pools`. Source compiler frontends still come from `75a`;
this is a composite producer. Object controls retain source copy permissions,
allocation extents, data relocations and distinct allocations. Python's data
linker leaves the emitted BPF and BTF bytes unchanged. Actual workspace
binaries pass constant-table and target-binding native/AOT KVM execution on
the separately recorded compiler guest.

Repackaging the retained early PIC source class exposes a loader defect.
LLVM emits valid address-only extern descriptions, but these direct native
entries need no source 32-bit integer type. libbpf's DATASEC compatibility
rewrite uses a missing integer type ID, producing invalid variable BTF before
JIT export completes. The original failed KVM output is retained. This is
neither a compiler failure nor a reason to keep the function native.

The existing libbpf extern preparation now supplies its bookkeeping integer
when absent, before borrowing BTF pointers. It preserves original extern
types during collection and the existing address-only role; it adds no
memory permission or call-path operation. Focused real-object units reproduce
the defect for address, typed-variable and function externs and then pass,
including the scalar-role distinction. A new frozen exporter uses this
userspace fix; the matching native32 kernel and oracle remain unchanged.

With that exporter, the entire captured startup class passes trusted JIT
export, an ordinary Kbuild link and a real first-C AOT boot. The refreshed
class is combined with the earlier same-native32 dispatcher companions,
whose producers remain unchanged. BusyBox, block-device and configured
file/setup streams match native, and the production runner also compares the
exact host console bytes. New image, BTF and exported objects are retained
separately. Only packaging and backend emission are repeated for this
existing source class; no full configured compilation or measurement runs.

SECTION subsequently publishes physical BTF descriptions for definitions
without source debug records, plus source-import refresh and constant-copy
permission repairs. The earlier frozen census packager omits the definition
record in the focused regression. IMAGE builds only that existing packager
from committed `f2841798fc`; the tested backend, constant-name helper and source
frontends are reused. The new `compiler-20261031-physical-btf` profile records
these separate identities and the updated SDK archive. The earlier profiles
and image receipts retain their actual producers.

The source/packaging units pass except an initial alias-fixture setup failure:
that test needs static SDK objects beside its archive, while the frozen
profile retains only the archive. Its corrected retry uses the same matched
SDK build and passes. No passing case is replayed for this setup correction.
Initial KVM fixtures then stop because their legacy program hint names no
entry in the emitted object. The shared fixture preparation now reads each
actual component entry with the existing ELF reader, for every fixture
object. Direct and legacy host controls pass. On the unchanged matching
native32 guest, both the no-source-debug native-call fixture and the imported
constant fixture pass trusted JIT export, native-object replacement and
native/AOT execution. Init-section placement remains correct. Physical ABI
records supply no recovered C pointee contract; the constant read folds in
LLVM, so this control supplies no dynamic-pool claim. This refresh rebuilds
no kernel image and runs no configured source population.

The published volatile-memory rule in `359006ef58` is integrated by rebuilding
only the existing memory-loop pass. Other frontend modules, the backend and
packager are reused under the separate `compiler-20261031-volatile` profile.
The earlier pass leaves a large volatile intrinsic in the focused unit.
The refreshed pass preserves volatile accesses and ordinary neighbors, passes
host byte-semantics controls and emits BPF through the existing compiler path.

This build first reveals a snapshot omission: shared compiler readers now
include a freestanding header under `kernel/include`, while the snapshot
retains only the tools SDK. The compiler build cannot find that header; no
source-function verdict is supplied. The shared snapshot helper now retains
the committed ordinary kernel include tree alongside its SDK, using one
archive loop for both repositories. Completed caches repair missing files
in either tree without overwriting retained source/header patches. The
extended existing unit compiles and executes a real C context reader from
fresh and repaired snapshots, including a missing-header-only retry.

The new workspace memory pass also passes actual KVM execution on the retained
compiler guest and its matching module SDK. The source declares the aggregate
objects and initializes the complete input allocation. Volatile C aggregate
copy and the existing ordinary overlap moves match native memory and returned
results. This is ordinary-RAM trusted execution; volatile memset/memmove have
host/IR controls rather than dedicated KVM cases, and no MMIO claim is made.
No configured source population or image is rebuilt for this pass integration.

The older staged network recipe still names the original positional-only
packager after current packaging begins supplying `--native-entry`. Its
retained input stops at usage output before verification. The terminal
recipes now consistently select the already-tested frozen packager, backend,
pool helper and exporter, including the earlier rungs. Their source compiler
fields and completed compilation inputs stay unchanged. The existing supplied
compilation unit confirms that post-stages consume saved source results.

The actual retained failing input packages and emits with the refreshed
helper. Export in its original older network guest then fails with `EINVAL`
in both verified and trusted loads, before JIT export; that raw failure is
preserved as a separate guest/producer compatibility obligation, without a
native-tier verdict. The observed failing symbol is a representative of the
interface mismatch, not a special case in the repair. The existing source-
results unit also passes with the actual frozen helper. Its final scalar
source, matching native fixture and prepared BPF then pass real JIT export,
linking and trusted-tier native/AOT execution in the matching minimal guest
(ordinary verification returns `-22`). This control
exercises the production `--native-entry` path but supplies no complete old-
network export or full-rung boot claim. No configured source compilation is
repeated. The initial local test invocation lacked pytest and supplies no
unit credit; the explicit test environment passes. An initial local package
invocation passed a missing source argument and is retained separately from
the corrected actual-input result.

The published SECTION fix `7dd6d9f244` distinguishes compiler-derived helper
placement from an original LLVM definition's section. The frozen census helper
predates its `.BPF.derived_sections` record. The old workspace helper reproduces
that omission in the existing compiler unit. A separate frozen profile rebuilds
only the shared census packager from that committed revision, retaining the
same library and all other frontend/backend binaries. Its metadata and caller-
join repackaging unit passes. Existing shared collection and placement code
consume those records; no separate placement implementation is introduced.

The actual new workspace helper then passes the existing mixed-lifetime KVM
control in the matching minimal guest. Init and ref callers are independently
packaged and exported, and their common derived helper joins to `.text` before
linking. The linked callers and retained native branches execute with matching
native results. The control uses the retained production exporter and remains
trusted execution, not a static safety proof. No configured source compilation
or image is rebuilt. Old frontend outputs and historical receipts retain their
own metadata; this integration supplies no retroactive repair claim for them.

The published callable-alias extractor fix `b0eea25978` is integrated in a
separate frozen profile by rebuilding only `units`. The source reader maps
callable aliases in each selected unit instead of loading unrelated bodies
before replacing aliases across the whole module. The existing extraction
unit passes with the actual workspace binary: eager, lazy and default modes
produce identical selected products and retain source contracts. The unit's
synthetic resource comparison supplies no full-rung memory bound or explanation
for MEASURE's extractor SIGKILLs. Other frontend, packager and backend binaries
remain unchanged; no active producer or configured source population is rerun.

That build first exposes another shared-header location: the source reader
includes the kernel's internal function-layout header outside `include/`.
The existing snapshot helper now retains tracked kernel headers throughout
the repository, plus the complete include and tools SDK trees. The old helper
fails the extended fresh/completed-cache C-reader controls for subsystem and
architecture headers; the repair passes while preserving cached patches.
The actual completed source snapshot is repaired, its dependency scan passes,
and the extractor builds from the committed source. A resource-guard refusal
and an expired scratch library remain separate failed attempts. The final
build uses the same SDK archive retained in the durable prior profile.

The actual frozen extractor, unchanged assembly pass and backend then pass the
existing split-product KVM control on the retained Linux 7.1.8+ compiler guest
(#10, October 30). An alias-bearing module is split and reconstructed; ordinary
BPF verification and native scalar comparisons pass. Host controls also compare
independent source/assembly/static/per-CPU instruction forms; the synthetic
per-CPU address is not executed. The initial invocation points its wrapper
compiler at a source-only SDK and lacks generated `bpf_helper_defs.h`, stopping
before a guest. The passing invocation uses the existing prepared SDK for that
wrapper and the durable frozen library. This is finite compiler/guest evidence,
not full configured extraction, whole-rung boot or general alias equivalence.

Operator storage cleanup also retires unused native frontend objects from the
sole retained-native Kbuild. That link consumes its saved `native.o`, bypassing
these frontend archives through the existing builder. The operation releases
0.237 GiB of uniquely allocated blocks while keeping SDK/tools, generated
headers, arch boot inputs, init, command receipts, cited historical archives
and every raw result. Concurrent shared-volume writers prevent attribution
of the filesystem-wide free-space change. The exact removed paths and block
accounting remain in the retirement receipt.

## Results

| Check | Result | Raw output |
| --- | --- | --- |
| Original frozen CLI and upstream target build | Host preparation fails because command metadata is absent | `results/rung1-minimal/current-source-snapshot-command-before.log`, `current-source-producer-build.log` |
| Snapshot units before repair | Fresh and completed-cache cases reproduce the missing-command failure | `results/rung1-minimal/source-snapshot-build-assets-before-unit.log` |
| Shared snapshot and selection units after repair | Pass, including retained source-patch preservation | `results/rung1-minimal/source-snapshot-focused-unit.log` |
| Shared compiler and AOT helper rebuild | Complete | `results/rung1-minimal/current-source-producer-fixed-build`, `current-source-aot-tools-build.log` |
| Optional native import guards in KVM | Actual source/JIT export, link and native/JIT execution pass | `results/rung1-minimal/source-snapshot-focused-kvm/weak-global`, `weak-function` |
| Original IRQ instructions in KVM | Actual source/JIT export passes and retains the init section | `results/rung1-minimal/source-snapshot-focused-kvm/native-irq-region` |
| Refreshed early PIC source and actual AOT boot | Shared compile/package/JIT export, normal Kbuild and both output streams pass | `results/rung1-minimal/refreshed-startup-aot-kvm` |
| Earlier backend with published target-binding API | Host unit fails on unsupported backend argument | `results/rung1-minimal/koperation-producer-before-unit.log` |
| Target-binding backend from committed source | Build and binding unit pass | `results/rung1-minimal/koperation-producer-build.log`, `koperation-producer-unit.log` |
| Minimal saved BTF fixture prerequisite | Stops before boot: fixture operation absent; no execution claim | `results/rung1-minimal/koperation-producer-kvm.log` |
| Composite producer target binding in KVM | Trusted JIT export, native-object replacement and native/AOT scalar results pass | `results/rung1-minimal/koperation-producer-compatible-kvm` |
| Workspace compiler before copy repair | Cannot execute retained backend; cross-device unit reproduces permission failure | `results/rung1-minimal/pool-producer-before-unit.log`, `pinned-tool-before-unit.log` |
| Shared retained-input copy unit | Pass; copied executable survives producer retirement | `results/rung1-minimal/pinned-tool-unit.log` |
| Repaired workspace compiler in KVM | Actual workspace backend emits BPF and native/AOT linked results agree | `results/rung1-minimal/pinned-tool-kvm` |
| Prior backend with LLVM pool API | Host unit fails on unsupported option | `results/rung1-minimal/pool-producer-before-api-unit.log` |
| LLVM pool producer and object controls | Backend/helper build and focused units pass | `results/rung1-minimal/pool-producer-build.log`, `pool-producer-unit.log` |
| Frozen pool producer in KVM | Constant-pool and binding JIT export/link/native-AOT results pass | `results/rung1-minimal/pool-producer-kvm` |
| Startup class before extern metadata repair | Guest records invalid BTF variable type ID; no native verdict | `results/rung1-minimal/pool-startup-export-kvm` |
| Missing bookkeeping type units | Fail before repair; pass afterward with scalar-role distinction intact | `results/rung1-minimal/ksym-int-before-unit.log`, `ksym-int-unit.log` |
| Startup class with repaired exporter | Actual trusted JIT export succeeds on matching native guest | `results/rung1-minimal/pool-startup-export-fixed-kvm` |
| Refreshed startup image | Ordinary Kbuild and native/AOT workload/host-console comparison pass | `results/rung1-minimal/pool-startup-boot-kvm/comparison.csv` |
| Earlier packager without source DI | Unit reproduces the missing definition record | `results/rung1-minimal/physical-btf-before-unit.log` |
| Updated packager source/import units | Pass with the matched SDK fixture correction recorded separately | `results/rung1-minimal/physical-btf-unit.log`, `physical-btf-sdk-unit.log` |
| Shared fixture entry selection | Direct and legacy units pass; prior missing-entry failure retained | `results/rung1-minimal/physical-btf-entry-unit.log`, `physical-btf-kvm` |
| Updated frozen packager on native32 KVM | Physical BTF/native-call and constant-import export/link/native-AOT execution pass | `results/rung1-minimal/physical-btf-entry-kvm` |
| Snapshot without ordinary kernel headers | Build and C-reader unit reproduce missing headers | `results/rung1-minimal/volatile-producer-build.log`, `volatile-snapshot-before-build-unit.log` |
| Snapshot header repair | Fresh/completed-cache readers execute and retained patches survive | `results/rung1-minimal/volatile-snapshot-unit.log` |
| Refreshed volatile-memory pass | Compiler flags, host semantics and BPF emission pass | `results/rung1-minimal/volatile-producer-unit.log` |
| Refreshed memory pass in KVM | Declared volatile aggregate copy and ordinary moves match native | `results/rung1-minimal/volatile-producer-kvm` |
| Old terminal packager interface | Positional usage error precedes verifier/JIT | `results/rung1-minimal/network-package-interface-repair/before-command.json`, `before.log` |
| Refreshed terminal helper | Retained failing input packages/emits; existing source-results and reuse units pass | `results/rung1-minimal/network-package-interface-repair/package.log`, `codegen.log`, `unit-fixed.log`, `resume-unit.log` |
| Original older network guest | Verified and trusted load both fail `EINVAL`; export remains unresolved | `results/rung1-minimal/network-package-interface-repair/kvm` |
| Matching minimal guest interface control | Actual frozen helper, JIT/export/link and native/AOT scalar execution pass | `results/rung1-minimal/network-package-interface-repair/matched-kvm` |
| Previous frozen helper metadata | Existing compiler unit reproduces missing derived record | `results/rung1-minimal/derived-helper-producer-before-unit.log` |
| Refreshed frozen helper metadata | Original/derived sections and repackaged caller join pass | `results/rung1-minimal/derived-helper-producer-unit.log` |
| Refreshed helper in matching-minimal KVM | Shared helper joins to permanent text; linked native/AOT execution passes | `results/rung1-minimal/derived-helper-producer-kvm`, `derived-helper-producer-kvm.log` |
| Kernel headers outside include/SDK | Old snapshot fails real build and C-reader controls; generic repair passes | `results/rung1-minimal/lazy-extractor-producer-build.log`, `lazy-extractor-snapshot-before-unit.log`, `lazy-extractor-snapshot-unit.log` |
| Repaired actual extractor snapshot | Dependency scan and frozen helper build pass | `results/rung1-minimal/lazy-extractor-dependencies-status.json`, `lazy-extractor-producer-build-durable.log` |
| Frozen lazy alias extractor | Existing mode/contract/product controls pass | `results/rung1-minimal/lazy-extractor-producer-unit.log` |
| Frozen extractor KVM integration | Ordinary verification and reconstructed split-product/native comparison pass | `results/rung1-minimal/lazy-extractor-producer-sdk-kvm`, `lazy-extractor-producer-sdk-kvm.log` |
| Intermediate self-address packager | Existing structural block-address unit fails before export | `results/rung1-minimal/packager-entry-integration/candidate-unit.log` |
| Final self-address packager | Existing address, alias, structural-use and literal-name unit passes with the pinned producer | `results/rung1-minimal/packager-entry-integration/ready-unit.log` |
| Production A/B command orchestration | Fresh compilation/build output consumption passes | `results/rung1-minimal/packager-entry-integration/orchestration-unit.log` |
| Retained failing-source export | Existing matching KVM verdicts reused successfully; no new guest | `results/rung1-minimal/packager-entry-integration/source-export-status.json` |
| Full preparation with `43df0040b1` | Heap corruption and segmentation fault; identical inputs pass the previous packager | `results/rung1-minimal/package-constant-crash/` |
| Constant-aware packager | Pinned producer passes the existing address unit; COMPILER's actual-input emission and matching KVM export pass | `results/rung1-minimal/package-constant-crash/pinned-repaired-unit.log`, `experiments/p-compiler/constant-address-users/analysis.md` |
| Complete-corpus preparation resumed | Pass through the existing reuse path; successful preparation and source compilation retained | `results/rung1-minimal/constant-use-repair/1-status.json` |
| Matching Native49 production preparation and export | Full preparation, binding and KVM export pass; aggregate selects the corrected CPU self-call object | `results/verifier-rung1-current/1-status.json`, `3-status.json`, `4-status.json`, `results/rung1-minimal/native49-image/aggregate-cpu-selection.json` |
| Matching Native49 production image | Link passes; native workload completes, but AOT image #50 resets before the Linux banner | `results/verifier-rung1-current/function-check/link-01-minimal/0-status.json`, `boot-01-minimal/00-aot-serial.log.gz` |
| Actual Native49 early-frame diagnosis in KVM | Stored descriptor uses aligned local frame; carried `lgdt` reads zeros through incoming frame and loads a zero GDT | `results/rung1-minimal/native49-early-boot/gdt-break/`, `gdt-step/after-lgdt.txt` |
| Qualified transfer-frame backend integration | Retained IMAGE producer passes packaged address/output and frame controls; actual focused native/JIT execution both return the expected high-byte result | `results/rung1-minimal/native49-frame-memory/integration-unit.log`, `results/test-20261101T034927Z/`, `results/asm/native-local-base-transfer-v5-kvm/` |
| Full v5 re-emission and export | Binding passes; real verified and trusted loads reject duplicate BTF line offsets, and the remaining export is deliberately interrupted without an aggregate or B run | `results/rung1-minimal/native49-frame-memory/v5-line-info-failure/`, `results/test-20261101T041304Z/` |
| Line-info repair integration | Retained producer controls and complete-corpus re-emission pass; same-input executable bytes remain identical and focused Native49 load/export passes | `results/rung1-minimal/native49-frame-memory/line-info-integration-unit.log`, `results/test-20261101T042735Z/`, `results/asm/native-line-info-v6-kvm/`, `results/rung1-minimal/native49-frame-memory/bind-status.json` |
| Inactive Native32 input retention | Relocated to durable workspace storage, releasing 9.90 GiB on the node while preserving cited paths and all raw results | `results/rung1-minimal/node-input-relocation/status.json` |
| Superseded native frontend outputs | Retired; 0.237 GiB uniquely allocated blocks released, evidence retained | `results/rung1-minimal/unused-native-frontend-retirement.json` |

The refreshed producer also passes a real kernel startup control. Every
captured non-LTO early PIC source module is compiled, packaged and JIT-exported
through the existing shared tools on the matching native32 guest. The ordinary
Kbuild link installs those bodies alongside the earlier same-native32
dispatcher companions. Separate native/AOT boots match BusyBox and virtio
stdout and stderr. The image and BTF are frozen separately from the earlier
controls; the companion bodies retain their original producer. This extends
the focused validation to the first C entry, while the complete configured
source image remains pending.

The complete matching rung source compilation and preparation subsequently
finished, but actual KVM export exposed self-function addresses represented
as local BPF function references. COMPILER's
[original-entry address repair](../../../../p-compiler/native-self-addresses/analysis.md)
preserves their original native symbols and passes actual retained source
load/export on the unchanged native32 guest. IMAGE now pins the final
`43df0040b1` packager separately from the source compiler and selects it in
every production rung's census command. The source command remains the UNITS
compiler with its shared cache; its completed outputs are reused.

The initial full preparation continuation used an intermediate candidate.
The existing focused address unit then showed that candidate producing
invalid block-address bitcode, while the final committed producer preserves
structural function operands and literal definition names. IMAGE stopped only
that incomplete packaging attempt, retained its raw interruption, and started
normal all-body census preparation with the final producer. The original
prepared tree was archived completely and its gzip integrity check passed
before this producer change. No original compilation result is reassigned.

The current pinned producer passes that existing unit, and the production
A/B orchestration unit passes. The actual retained failing-source export
command also succeeds using the existing shared matching KVM cache. This last
check starts no new guest; COMPILER's cited raw runs supply the actual load
and export evidence. The full production repackage, export, image link and
native/AOT boot sequence started under
`results/rung1-minimal/self-address-repair/`; its failure and resumed path are
recorded below.

That full preparation then exposed the constant-user regression in
`43df0040b1`: retained `acpi_mp_setup_reset` aborts with heap corruption and
`common_cpu_up` segfaults, while the prior packager succeeds on the same
inputs. Both contain constant aggregates holding function addresses.
COMPILER's [constant-aware replacement repair](../../../../p-compiler/constant-address-users/analysis.md)
uses LLVM's replacement API instead of mutating uniqued constant operands.
Its focused units, actual failing-input emission and matching native32 KVM
export pass, retaining the original-entry address repair.

IMAGE pins that tested producer separately and selects it for every rung's
production census command. The existing address unit passes against the
pinned binary. The original successful preparation is retained through the
existing `--reuse-prepared` path over the same complete compiled corpus;
there is no function selection or source-compilation replay. Preparation,
binding, full KVM export and production image linking complete under
`results/rung1-minimal/constant-use-repair/`. Its Native32 AOT image fails the
paired boot as described below. The completed source
manifest is retained beside the canonical inputs, and the rung config names
the actual current compilation and preparation directories. These are
producer integration and preparation results, not a completed rung boot.

## Limits

The KVM controls cover the observed source classes. Optional-function coverage is limited to its absent-address guard. The privileged IRQ fixture is emitted and exported but is not executed in userspace. Trusted-tier output has no verifier safety proof. The operation-binding execution control is trusted: ordinary verification returns `-22`, followed by successful privileged JIT export. It checks a fixed scalar operation and unchanged literal; other payload layouts have object-level controls. It does not establish a complete minimal-rung boot.

The supplied future rung recipes now name the composite producer with the new binding-capable backend; older control receipts retain their original compiler. The earlier binding control uses committed `71a2b57d61`; the subsequent pool controls use committed `c3866fa6f0` backend/packaging helpers and the repaired exporter. Source frontends remain `75a`. Each receipt retains its actual producer. No completed source compilation or measurement result is reassigned. Complete source compilation and build-time verification remain with MEASURE. The complete matching rung 1 export, AOT link and native/AOT boot comparison are still pending; these focused controls do not finish the rung.

Native32's later actual recursive-source export exposes a separate kernel JIT
bug: it reports success but names `bpf_jit_alloc_exec_limit+4` instead of the
original direct self-call. The constant-user repair does not correct that
kernel bug. The full Native32 KVM export and production Kbuild link succeed,
but AOT image #41 panics before guest init while its native control completes.
The NULL write at `bpf_jit_alloc_exec_limit+2`, reached from
`do_clear_cpu_cap+0x76`, matches the exported object's PLT32 relocation at
offset `0x72` to that helper with addend `-2`. The original native body calls
itself. Thus the wrong target precedes final image linking. Raw boot output,
relocations and the native disassembly remain in
`results/rung1-minimal/constant-use-repair/`; the original diagnostic is not
replayed. Successful export alone does not establish correct code or a
repaired rung. The
[matching Native49 candidate](../self-reference/current-rung.json) has its own
native object, source, oracle, exporter and existing A/B recipes. TEST's
fresh Native49 load/export of the actual recursive source passes with the
correct self-call and `_printk` relocations; raw
`results/test-20261101T005651Z/` supplies that finite evidence. Its sole full
UNITS source compile, full preparation, binding and production KVM export
complete successfully. The final aggregate selects the same corrected CPU
object checked in the full production batch. The existing B continuation
links AOT image #50, but its boot resets before a Linux banner while the
matching native workload completes. The separately saved B command is not
launched, and no source compilation is repeated.

Hardware breakpoints in that actual AOT image reach its decompressed kernel
entry and first compiled C body. Before `lgdt`, descriptor stores use
`R12-20`, the aligned BPF local frame, while the carried native instruction
reads `RBP-20`. The first location contains the initialized descriptor and
the second contains zeros. Stepping the actual instruction loads a zero GDT.
The JIT realigns native frames to at least sixteen bytes, whereas the
backend's existing assembly-memory address materialization only covers
LLVM frames aligned above eight bytes. This observed frame-contract mismatch
has been handed to COMPILER and VERIFIER for a generic repair. The complete
failing image and original source-class inputs are preserved in the existing
IMAGE build directory; `native49-early-boot/retained-failing-inputs.json`
records their paths. Native32 and Native49 remain separate, and neither
cohort establishes a complete rung boot.

COMPILER's [transfer-frame repair](../../../../p-compiler/native-transfer-frame/analysis.md)
now supplies a published, versioned backend. Its compiler-owned transfer
storage shares one aligned arena, high-byte memory addresses use encodable
legacy registers, and a zero-byte compiler liveness marker keeps addresses
separate from output captures. The same production-packaged high-register
input and existing frame controls pass. Actual Native49 export, ordinary
linking and focused native/JIT execution both return the expected result.
Earlier allocation, encoding and execution failures remain separate; none
becomes a native exception.

The earlier IMAGE binding owner disappeared without a terminal receipt.
The resumed first candidate was deliberately cancelled after its broader
compiler regression, with SIGTERM recorded. Rebuilding that producer also
mutated a hardlinked retained executable. The shared publisher repair
`d37641b87a` replaces its output inode atomically; IMAGE retains the qualified
v5 under a new versioned path. The existing complete-corpus binding/export/B
commands now resume under a detached owner with file-backed output and no
source or preparation replay. Original failure images, inputs and cancelled
receipts remain retained. This integrates a qualified producer; the complete
repaired image still needs its actual export and boot result.

That full v5 export subsequently exposes duplicate BTF line offsets. Both
ordinary and trusted loads reject the metadata with `EINVAL`; this is not a
trusted-tier fallback or native-function exception. The same retained LLVM
input emits ordered line offsets with the prior producer and duplicate
offsets with v5. IMAGE retains the completed failed guest and deliberately
interrupts the remaining export; no aggregate or repaired B image is published.

The [generic upstream BTF repair](../../../../p-compiler/native-line-info/analysis.md)
skips zero-size non-inline-assembly instructions when recording lines. The
zero-byte allocation marker remains, and actual executable section bytes for
the failing input remain unchanged. Focused host controls and fresh Native49
load/export pass; the privileged source body is not invoked by that control.
IMAGE retains the qualified v6 under a separate versioned path and re-emits
the complete retained corpus again. That binding succeeds, and the same
export/cache and production B continuation consume its separate
`full-export-line-info` manifest. Source compilation and preparation are
reused; complete repaired export and boot remain pending.

During that retry, node scratch exceeds the workstream limit. The inactive Native32
lowered archive and prebinding compiler inputs move to durable workspace
storage, with symlinks preserving their original paths. The relocation
releases 9.90 GiB on the node; IMAGE scratch is then 34 GiB. This preserves
the old diagnostic inputs and all raw output while leaving the active
Native49 input set unchanged. The config records the durable archive and
input locations for recovery.

## Conclusion

The shared snapshot retains the compiler's build assets and can repair an older incomplete cache without replacing retained source. The resulting producer builds and passes focused source/JIT KVM controls. The supplied ladder inputs can use the already published repairs through the existing pipeline. Target-image KOperation binding and constant-pool BTF emission now run in the frozen LLVM backend. The generic libbpf metadata fix also lets the refreshed startup class JIT, link and boot with matching native workload and console output. The subsequent [complete rung-1 comparison](../analysis.md) now passes with matching Native49/AOT51: the final all-root v6 export and production link complete, and KVM BusyBox, block and console outputs match. Earlier focused controls and failed cohorts retain their original scope.
