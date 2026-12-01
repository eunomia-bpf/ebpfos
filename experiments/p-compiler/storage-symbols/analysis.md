# Original kernel storage

Can compiled eBPF use the original kernel allocations through ordinary symbol
references, both when loaded at runtime and when linked back into the native
object? The focused controls pass, and the STORAGE mechanism is complete.
Full-image integration and the rung-1 AOT boot are handed to IMAGE (IMAGE dir
RUNG1). The module controls below establish runtime and AOT storage binding;
they do not establish a full configured-source image boot.

Predecessor `53a77345a6` removed the allocation refusal and introduced the
untyped fallback. The remaining IR refusals in the storage pass were removed
separately in `8db86d52a8`, before the name and export mechanism below.
The common storage pass emits external references when a typed native view is
unavailable. A truly missing symbol reaches the ordinary linker. The common
native producer retains local ELF symbols for original data, including
anonymous constants, and preserves native linkage names in debug records.
Source declaration identity recovers renamed statics. Names are assigned as a
complete batch, so an exchanged compiler suffix cannot bind the other static.
The native producer also rebases function statics onto the function’s retained
C debug scope. Name recovery accepts the same declaration through retained
linkage or its C function scope. When native debug data has no file checksum,
ordinary address binding uses the normalized absolute source path, name, line
and scope instead. Existing native checksums remain authoritative; this path
does not replace a mismatching checksum or supply a typed storage proof.
Unique allocation requirements apply only to typed views. Ordinary name
binding uses a retained native linkage name independently of debug locations,
aliases, section flags and extent. It does not require equal storage
representations or grant a typed memory view.

The maintainer's design check also found preparation stops outside the source
importer. The retained-refresh stops were deleted in `f0ba302396`; fresh
extent and dangling-variable-annotation stops were deleted separately in
`586c26452b`, before the further native-name mechanism. Both paths now omit
unusable allocation descriptions and preserve ordinary source references.
The pass and its command-line consumer both call `importKernelStorage`, which
always runs `importNativeSymbolRelocations` after optional typed matching;
the typed status rows are diagnostics, not native-tier or component verdicts.
The historical `--require-bound` flag does not restore a storage refusal.

| Case from the design check | Ordinary binding and remaining limit | Focused evidence under `results/storage-symbols/` |
|---|---|---|
| Computed debug value | Recover the recorded original linkage name; omit an unproved whole-allocation type description. No source-body refusal. | `exceptional-storage-publication-unit.log`; modified debug input is host-only |
| Split or fragment location | Recover the recorded original symbol independently of the fragment description. No guessed allocation or reconstruction of unrelated objects. If no corresponding original symbol exists, linking reports that missing symbol. | `exceptional-storage-publication-unit.log`; fragment input is host-only |
| TLS | Preserve TLS semantics and the original symbol. Storage succeeds; the actual BPF backend then fails to emit `GlobalTLSAddress`. The current production wrapper reports this abort as a pipeline error, not a native-tier verdict. No TLS execution or successful BPF relocation is claimed. | `exceptional-storage-tls-backend.log`, `exceptional-storage-native-tls-backend.log`, `tls-current-backend/codegen.log`, `tls-current-backend/codegen.pipeline-bug.json` |
| Executable section | Emit the original-symbol relocation; no allocated-data typed view is asserted. The section flag does not reject the source function. | `exceptional-storage-publication-unit.log`; altered section flags are host-only |
| Nonallocated section | Emit the original-symbol relocation without inventing a runtime allocation. The real final link determines whether the reference can be resolved. | `exceptional-storage-publication-unit.log`; altered section flags are host-only |
| Interior alias | Use the declaration's original linkage name rather than selecting the overlapping alias as backing storage. No typed bounds are inferred from the alias. | `exceptional-storage-publication-unit.log`, `kvm-exceptional-before/`, `kvm-exceptional-publication/` |
| Exact alias | Use the original named symbol even when allocation-based type matching is ambiguous. Alias ambiguity withholds only the typed view. | Same unit and KVM controls as the interior alias |
| Incompatible extents | Emit the original symbol without claiming matching representations. Fresh and retained preparation omit unusable allocation cells; annotations attached to removed VARs are also removed. | `prepare-refusal-after.log`, `refusal-deletion-retained-unit.log`, `exceptional-storage-publication-unit.log`, `kvm-exceptional-publication/` |
| Truly missing symbol | No symbol-existence precheck. Retained native linkage still names the undefined original symbol; the actual link reports it missing. | Stripped-symbol host control in `exceptional-storage-publication-unit.log`; actual exported-body link in `kvm-exceptional-publication/missing-native-storage.log.gz` |

Native linkage recovery still requires the matching C declaration and original
translation unit; it does not guess a different declaration's symbol. Without
that evidence, the source symbol remains an ordinary external reference and
can fail at link time. Malformed inputs, I/O failures and tool crashes remain
real tool errors; none supplies a storage-based native decision. The typed
encoder's optional-description restrictions remain because they prevent an
unproved allocation, offset or access permission from becoming a type fact.
They do not suppress the ordinary relocation fallback.

The existing libbpf loader binds complete ELF names through kallsyms,
including static data. A separate `storage_global.llvm.743` definition cannot
compete with the exact public `storage_global` name. Source BTF records retain
the symbol name through loading; the upstream verifier treats its untyped
address as a scalar. The existing x86 JIT exports a relocation against that
name. The final linker resolves it against the original allocation, including
when that allocation moves. No extra check or helper runs on the reader's
ordinary call path. The compiler mechanism is pushed in `c502018083`; kernel
support is pushed in `fc10e2e47`, with exact-name binding in `0980b8f43`.

The setup uses the retained Linux source snapshot based on
`ea90a38f04a0c4ba64b53e93e6501d4cf06a4474` under
`/workspaces/STORAGE-inputs/source`, with the storage kernel changes. This is
not a clean build of current shared kernel HEAD. The single build directory
is `/workspaces/STORAGE-inputs/build`. Its configuration enables CGROUPS for
an existing kernel-rule build dependency, EBPFOS, KALLSYMS and KALLSYMS_ALL.
The kernel records Clang and LLD 18.1.3. The retained modified BPF backend is
`/workspaces/compile2-inputs/native-word-memory-codegen`.
[config.json](config.json) records the paths and controls;
[results.csv](results.csv) records the outcomes. Raw commands, compiler and
verifier diagnostics, exported ELF objects and guest output remain under
`results/storage-symbols/`.

The shared fixture header is compiled as native kernel C and eBPF. Its reader
uses a public global, a renamed file static, a renamed function static,
per-CPU data, explicitly placed data, a named read-only pool and an anonymous
string. The native producer preserves the string's original ELF symbol. The BPF test
input exchanges the file and function static labels while keeping their C
declarations. Different arithmetic weights make a swapped binding observable.
The storage pass reads the native object directly. Its debug relocation
retains the owning ELF section as well as the offset, so unrelated static
allocations at section offset zero remain distinct. DWARF 4 direct address
expressions and DWARF 5 address-table entries use the same allocation lookup.
Earlier controls used a linked host identity ELF; the current object control
uses the original native module object without that preparation link.
The native driver changes original values between reads, and the runtime
reader must match native execution. The actual exported JIT body is then
merged into the original native object, its objtool records are rebuilt,
and a normal module link moves the data with a preceding data section. A
separate KVM boot executes that linked body against the native oracle. The
KVM guests use the host CPU, a BusyBox initramfs, four vCPUs and one GiB of
memory.

| Control | Result | Evidence under `results/storage-symbols/` |
|---|---|---|
| Storage declarations without native type information | BPF emission retains ordinary original-symbol references | `focused-unit.log`, `compiler-final.log` |
| Renamed statics and unequal untyped representations | Original allocation names recovered without granting a typed view | `focused-unit.log` |
| Full-LTO original sections and anonymous pools | Native symbols survive; BPF pool names occur in that same native object | `paired-pools-unit.log`, `focused-before-publication.log` |
| Exchanged static suffixes with and without native type records | Old readers reference the other allocation; batch binding restores the native references | `static-cycle-before.log`, `static-cycle-final-unit.log` |
| Function statics across native and BPF frontends | Original C scope survives native debug rebasing; matching succeeds with either available debug spelling | `static-cycle-final-unit.log` |
| Central storage regressions | Individual lit cases pass with ordinary references carrying no typed field permission; function comparison projects recovered names for typed and untyped references | `central-fresh_storage-fixed.log`, `central-retained_storage-fixed.log`, `central-source_static_variables-fixed.log` |
| Native DWARF 4 without file checksums | Ordinary references recover file and function static names through their recorded source paths; different paths remain unresolved | `dwarf4-publication-unit.log` |
| Original relocatable native object | Renamed file/function statics and equal offsets in different sections recover original symbols directly from native debug relocations | `original-object-final-unit.log` |
| Header statics in separate C files | Each retained header instance selects its original C file and matches the native body's symbol operands; missing-instance controls remain unresolved | `header-unit-before.log`, `header-unit-after.log`, `header-storage-lit.log` |
| Existing pool regression | Original emitted name and ELF symbol retained; function and data byte comparisons pass | `named-pool-regression-v2.log`, `focused-before-publication.log` |
| Runtime reader of original allocations, including the anonymous string | Native and trusted eBPF outputs match in KVM | `kvm-static-cycle-final/native-runtime/` |
| Address-only program | Ordinary verification succeeds; AOT export refers to `storage_global` | `kvm-static-cycle-final/native-runtime/address/` |
| Reads through untyped addresses | Ordinary verifier rejects the access; trusted execution matches native | `kvm-static-cycle-final/native-runtime/verifier.log.gz` |
| Missing original storage | The real linker reports an undefined `storage_global` | `kvm-static-cycle-final/missing-native-storage.log.gz` |
| AOT body linked into its original object with moved data | Module loads and compiled reader matches native in KVM | `kvm-static-cycle-final/aot/`, `kvm-static-cycle-final.log` |
| Central regression execution control | Runtime and AOT native comparisons pass again in KVM | `kvm-central-regressions/`, `kvm-central-regressions.log` |
| Public symbol beside an unrelated LTO-suffixed static | Old lookup falsely reports ambiguity; exact-name lookup passes | `kvm-collision-before/`, `kvm-collision-after-v2/` |
| Retained rung source integration | Pushed storage export changes applied after its native build finished | `rung-export-patch-apply.log` |
| Rung-1 native inputs | Refreshed with the storage kernel changes; IMAGE native BusyBox and virtio KVM controls pass | `../rung1-minimal/native-module-allocator-build.log`, `../rung1-minimal/native-module-control/` |
| Startup AOT kernel boot | IMAGE native/startup-AOT BusyBox and virtio outputs match in KVM after its upstream PIC address repair | `../rung1-minimal/startup-pic-native-aot-serial/` |
| Storage reader on the startup AOT kernel | Runtime and moved-data AOT module reads agree with native in KVM using the rung configuration and DWARF 4 | `kvm-rung-startup-aot-publication/`, `kvm-rung-startup-aot-publication.log` |
| Native-object binding on the startup AOT kernel | Runtime and moved-data AOT module outputs match native with the original `.o` as the storage input | `kvm-original-object-final/`, `kvm-original-object-final.log` |
| Local data built into the startup AOT kernel | Ordinary verified address load matches that boot's kallsyms value; AOT export retains the original kernel static name | `kvm-core-static-address/native-runtime/kernel-address/`, `kvm-core-static-address.log` |
| Prepared optimized shared storage pass | Its IR matches the prior tested input; real runtime/AOT KVM comparisons pass when the fixture loads this prepared module | `prepared-storage-plugin-host.log`, `prepared-storage-plugin-unit.log`, `kvm-prepared-storage-plugin/` |
| Retained allocation metadata that cannot be refreshed | No preparation abort; stale allocation cells are omitted, nominal IDs survive and source bodies retain ordinary symbol references | `refusal-deletion-retained-unit.log`, `kvm-retained-refusal-deletion/` |
| Fresh allocation metadata with incompatible ELF extents or variable annotations | Omit the optional VAR and its attached annotations; preparation succeeds and ordinary references compile | `prepare-refusal-before.log`, `prepare-refusal-after.log`, `kvm-exceptional-publication/` |
| Exceptional storage names | The original linkage survives computed/fragment descriptions, TLS, section flags, aliases and unequal extents; source bodies compare unchanged | `exceptional-storage-publication-unit.log`, `exceptional-storage-publication-lit.log` |
| Alias-bearing original storage in KVM | Earlier allocation-only lookup reads wrong values; direct original linkage restores runtime and moved-data AOT native agreement, including verified address controls | `kvm-exceptional-before/`, `kvm-exceptional-after/`, `kvm-exceptional-publication/` |
| TLS backend decision | Storage succeeds; actual upstream backend attempts emission and aborts on `GlobalTLSAddress`; current production pipeline records its abort as an error | `tls-current-backend/` |
| Current IMAGE backend with the shared storage pass | Native/runtime, verified addresses and moved-data AOT comparisons pass in KVM using `bpf-codegen.complete` | `kvm-image-current-backend/`, `kvm-image-current-backend.log` |
| Committed native address backend | Focused original-name cases and runtime/verified-address/moved-data AOT comparisons pass with `bpf-codegen.committed` | `committed-address-backend-storage-unit.log`, `kvm-committed-address-backend/` |
| Full rung-1 AOT kernel boot | Pending; full configured-source AOT boot not yet established | Inputs under `/workspaces/IMAGE-inputs/01-minimal/` |

These finite controls establish the tested storage behavior, not a safety
proof for trusted reads or whole-image coverage. An untyped address provides
no pointee type, bounds, lifetime or write authority. A boot of the linked
module is not a boot of the rung-1 AOT kernel. The retained rung source now
contains the storage metadata and JIT changes. Its native ELF, linked IR and
guest image have been refreshed through the existing build, and IMAGE has
passed its native BusyBox and virtio KVM controls. IMAGE also booted its
startup AOT control after preserving source PIC addresses in the upstream
JIT (`d3a60bf5c`); native and AOT workload outputs match. This control contains
startup bodies. Compilation and integration of all configured source remain open,
and the full rung AOT image and boot remain open. No separate image pipeline
was added.

Workspace interruptions at 07:38 and 08:26 UTC killed running jobs and removed
node-disk test environments. A zero-filled uncommitted CSV record is retained
in `damaged-csv-post-crash.bin`; its replacement explicitly records that no
outcome was recovered. Empty interrupted logs supply no verdict. Completed
KVM evidence survived, and the current focused unit and KVM controls passed
again before publication. An earlier full suite exposed the old private-pool
assertion and shared fixture metadata drift. The storage regression is fixed.
Under the maintainer's updated rule, the workstream's queued full retry was stopped;
the maintainer now owns full-suite validation centrally. No full-suite pass
is claimed here.

The later weighted KVM control exposed an orphaned native function-static
debug scope after the initial cycle rule. Its failed output remains in
`kvm-static-cycle/` and `kvm-static-cycle-v2/`; the shared producer repair and
the final strict-link fixture pass in `kvm-static-cycle-final/`. These failures
received no passing execution credit.

The generic storage mechanism and focused execution controls are delivered.
Full-image integration and the rung-1 AOT kernel boot belong to IMAGE
(IMAGE dir RUNG1); they are not remaining STORAGE work.

The central test run at `20261030T0941Z` exposed stale expectations in the
fresh-storage, retained-storage and source-static tests. Their individual
reruns reproduced the failures. Unbound original globals now become untyped
external references, so their source initializers cannot grant field write
permissions. Completed matching native descriptions still produce the
expected typed writer declarations. The function comparison also needs to
project recovered native names for untyped references, including the unequal
extent case. The same field-analysis executable finds the expected record
field on the original source input, isolating the changed storage input from
concurrent uncommitted edits. Only test expectations changed in this repair;
the individual lit reruns and the runtime/AOT KVM control pass.

The additional integration control uses IMAGE's startup AOT kernel, copied to
`/workspaces/STORAGE-inputs/rung-startup-aot.bzImage` with SHA-256
`cf0a3634eb44eb51c9ea4cb054375032fad4cb9112a1c19e4e9eea7d12628135`.
Module inputs use `/workspaces/aotinit-inputs/source` and the matching
`/workspaces/IMAGE-inputs/build`. Ordinary `modules_prepare` supplies the
module linker script; `KBUILD_EXTRA_SYMBOLS` supplies its actual
`vmlinux.symvers`. The fixture uses the same header path for native and BPF
compilation, as the same-translation-unit rule requires. Each module lives
in a separate guest, so the control needs no module-unload configuration.
The existing serial result transport is used for this minimal kernel.

The first integration attempts lacked the export table and module linker
script. A cached module carried a different `struct module` layout; those
attempts establish no storage execution result. After preparing and rebuilding
the module, `kvm-rung-startup-aot-v4/` exposed a real weighted-read mismatch:
native DWARF 4 lacks the checksums required by the old static-name matcher.
The shared matcher now recovers ordinary addresses through exact recorded
source paths when native checksums are absent. The focused path controls,
existing storage lit regressions and final runtime/AOT KVM comparisons pass.
This is still a startup-AOT kernel integration control, not the full
configured-source rung boot. Superseded STORAGE kernel-link intermediates were
removed; the current build, reusable inputs and raw results were retained.

The direct native-object control initially failed because the allocation
index accepted only linked ELF images. The shared index now retains each
allocation's ELF section coordinate for relocatable input. The shared debug
reader carries that section through the actual debug relocation, including
plain function statics without a retained linkage-name attribute. An early
attempt lost DWARF 4 relocations because `getLocations` owns a copy of its
expression; direct expression blocks now use the original debug section.
Earlier failing unit and guest attempts remain under
`original-object-before-unit.log`, `original-object-unit.log`,
`original-object-section-unit.log` and `kvm-original-object/`. The final
focused unit, existing storage lit and real runtime/AOT KVM controls pass.
The common fixture now binds directly against its original native object;
there is no extra identity-image link. Absolute address queries continue to
use linked-image coordinates. This change establishes the direct-object
storage mechanism; the full configured-source rung boot remains open.

The common address fixture also names `calc_load_update`, the file static in
`kernel/sched/loadavg.c`, inside the startup AOT kernel. The guest reads that
boot's native address from `/proc/kallsyms`; the existing driver compares it
with the loaded program's address result. This complements the module-local
storage controls by exercising a static built into the AOT image. The address
program passes ordinary verification, and the upstream JIT export preserves
an undefined relocation against `calc_load_update`. The same generic address
fixture and driver exercise both module and kernel symbols. The focused unit
and KVM checks pass. This address observation supplies no permission to read
or write the kernel static's contents. Full configured-source rung execution
remains the outstanding acceptance condition.

A shared header declaration can describe independently allocated statics in
different C files. The new full-LTO unit control retains distinct initial
values in those files and renames the BPF globals. It initially failed because
the old declaration key joined their native addresses as one ambiguous set.
The shared matcher now groups each declaration's locations and unresolved
instances by the original C file in native debug data. When that file is known,
its own allocation is selected; its missing or optimized-out instance cannot
select another file's copy. Duplicate input declarations still require
separate C files to denote separate instances. The existing uniquely described
case retains its matching behavior.

The KVM fixture now compiles its same primary C source in both frontends;
kernel-only driver declarations are guarded around the shared reader. This
exercises selection of the known native C file at runtime. The header-instance
unit comparisons, existing storage lit controls, native/runtime comparisons,
verified core-static address and moved-data AOT module checks pass. Header
instance operand comparisons are host unit evidence; the KVM fixture still
uses its stated module input, rather than claiming execution of the separate
full-LTO unit fixture. Raw results are in `header-unit-{before,after}.log`,
`header-storage-lit.log` and `kvm-header-units/`. The full configured-source
rung boot remains open.

The current shared storage pass is also prepared with optimization at
`/workspaces/STORAGE-inputs/build/kernel-globals.so`. Its build reuses the
existing test-tool recipe for the same C++ module with `-O2`, retaining the
raw command and compiler output in `prepared-storage-plugin-build.log.gz`.
The fixture can now consume a prepared storage pass, alongside its existing
prepared backend and kernel inputs. The optimized pass emits the same IR as
the previously tested fixture input, and a real KVM run using this exact
module passes native/runtime, verified address and moved-data AOT comparisons.
This is an input for the next shared image integration step; the active IMAGE
run's frozen producers were left unchanged. It supplies no full-rung boot
result. Remaining superseded STORAGE kernel objects were removed; the sole
build directory retains current fixture inputs, prepared images and tools,
while all raw results remain intact.

The maintainer's storage design check traced the encoder's listed omissions
through production preparation and import. The pahole extension skips an
allocated VAR description for computed/split values, TLS, unsuitable sections,
aliases and incompatible extents; that skip does not reject a function.
A separate retained refresh did stop the image: `append_static_vars.cpp`
returned an error for ambiguous sections or allocation coordinates that could
not be refreshed. Those stops are now deleted. The refresh omits unsafe
allocation cells while preserving nominal IDs, and the normal source importer
continues with ordinary symbol relocations. The retained unit controls now
check successful output, unchanged source bodies and no typed binding for the
stale anchor. The KVM fixture runs this production refresh on its actual
source type graph before importing storage, then passes runtime/AOT native
comparisons and verified address controls. Its raw refresh log records the
omitted descriptions. This deletion is committed separately from further
name-recovery changes. The full configured-source rung boot is still open.

The same trace found fresh-preparation stops in `prepare_global_vars.cpp`.
An ELF object symbol extending beyond its section aborted metadata preparation;
removing an unsupported VAR could also leave its variable annotation dangling
and abort type remapping. Focused controls reproduce the original failures.
The preparer now skips that unusable allocation description and removes only
annotations attached to an omitted VAR. Other type and function contracts stay
intact. Source bodies compile unchanged with ordinary `word` relocations.
Invalid extent controls are host diagnostics and are not executed. The real
KVM fixture now also runs this fresh preparer before retained refresh on its
valid input, and its native/runtime, address and moved-data AOT checks pass.
This additional refusal deletion is separate from the native-name recovery
mechanism. The full configured-source rung boot remains open.

The final design-check publication reruns the original-symbol unit controls
and central fresh/retained/source-static lit cases. The valid alias-bearing
fixture again passes native/runtime and moved-data AOT comparisons in real
KVM, using the prepared shared pass and both production metadata preparers.
Raw output is in `exceptional-storage-publication-unit.log`,
`exceptional-storage-publication-lit.log` and `kvm-exceptional-publication/`.
Modified debug/section/extent host controls remain diagnostics only. TLS still
fails in the actual backend, and the full configured-source rung boot remains
outstanding; no storage function is deliberately kept native by these optional
allocation-description limits.

The integration control also passes with IMAGE's current prepared backend,
`/workspaces/IMAGE-inputs/compiler/bpf-codegen.complete`, replacing the older
retained backend in the same fixture. It uses the same startup-AOT guest,
original alias-bearing native object, fresh and retained type preparation,
and shared optimized storage pass. Runtime reads agree with native; ordinary
verified addresses retain their original names, and the exported reader links
back into its original object and agrees with native after data placement
changes. Commands and raw output are in `kvm-image-current-backend/` and
`kvm-image-current-backend.log`. This closes the focused backend integration
check; it does not change the separate TLS failure or establish the full
configured-source rung boot. The active all-source compilation and its frozen
producer files were left unchanged.

The later IMAGE backend built from `b1fd5b9590` changes native address handling
across aligned frames. The existing storage fixture passes with this committed
backend at `/workspaces/IMAGE-inputs/compiler/bpf-codegen.committed`, and the
focused original-name unit cases pass again. The guest remains the recorded
startup-AOT image; this does not claim a storage run on the separate export
guest or a full configured-source boot. Raw commands and output are in
`kvm-committed-address-backend/`, `kvm-committed-address-backend.log` and
`committed-address-backend-storage-unit.log`. The older `.complete` backend
was removed during IMAGE's disk cleanup after its recorded successful run;
its raw evidence remains. The sole full-source pipeline has now advanced to
its normal all-terminal code-generation retry with the committed backend.
Full-image export, link and native/AOT boot comparison remain outstanding.

STORAGE is complete and handed to IMAGE (IMAGE dir RUNG1). The tested prepared
pass is `/workspaces/STORAGE-inputs/build/kernel-globals.so`, built from the
existing `tools/componentizer/native_set/kernel_global_storage_pass.cpp` and
shared headers, including the original-linkage rule in `755b21ac71`. IMAGE
needs this file as `kernel-globals.so` in its chosen compiler directory for
the existing `kernel-globals` LLVM stage. At its next safe compiler-input
boundary, IMAGE can select the prepared file with:

```sh
ln -sfn /workspaces/STORAGE-inputs/build/kernel-globals.so /workspaces/IMAGE-inputs/compiler-final/kernel-globals.so
```

That selection is for normal LLVM lowering through the existing pipeline;
`--reemit-codegen` alone only repeats the backend and does not rerun storage
binding. IMAGE owns the integration boundary and any required lowering replay.
Active frozen compiler inputs have not been changed by STORAGE. The existing
stage runs `ebpfos-native-kernel-globals,verify` with `EBPFOS_NATIVE_IMAGE`
pointing to its matching native ELF, currently
`/workspaces/IMAGE-inputs/01-minimal/native.vmlinux`. No additional tool or
pipeline is needed.

The separate refusal-deletion commits, ordinary original-symbol bindings,
actual runtime and moved-data AOT KVM comparisons, and remaining typed-view
and TLS backend limits are recorded above. Focused unit/lit evidence and the
committed-address-backend KVM evidence are pushed. IMAGE owns full-image
export, link and boot/native comparison. STORAGE stops after publishing this
handoff; no full-image success is claimed here.
