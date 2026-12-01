# Reproduce LK probes

Rules: [CONTRIBUTING.md](../../../../CONTRIBUTING.md). Results and limitations:
[STATUS.md](STATUS.md).

Current product integration is the [C++ linker](../../tools/componentizer/component_link/README.md).
The recipes below describe the historical generated-route/ftrace diagnostics;
their Python code producers are superseded by the compiler split in
`bf36c005` / `c2f61029` and removed dependencies are not restored for these
recipes. `package-plan.py` remains solely an orchestration adapter: C++
`link --packages FILE [--image-btf VMLINUX] --plan-out JSON` now performs its
selection, binding, load ordering and binary ELF/image checks. Build the linker
first; `LK_LINKER` can select the executable. No direct-entry execution is
established by package planning.

The early-native-binding regression uses real Clang asm and the C++ linker:

```sh
python3 tools/componentizer/component_link/test-preempt-binding.py \
  --linker LINKER --scope-inventory SCOPE-INVENTORY \
  --globals-plugin NATIVE-GLOBALS.so --machine-plugin MACHINE.so \
  --before-machine RECORDED-BEFORE-MACHINE.so \
  --work .build/lk-component-linker/preempt-binding \
  --out results/lk-preempt-binding-control
LK_TEST_RETURNS=results/lk-preempt-binding-control/test-returns.tsv \
  sh archive/experiments/lk-component-linker/run-components-kvm.sh \
  EXISTING-CONFIG_NET-Y-IMAGE results/lk-preempt-binding-kvm \
  results/lk-preempt-binding-control/early.o \
  results/lk-preempt-binding-control/inventory.tsv
```

The old machine plugin is a recorded C++ snapshot, not a deleted generator.
Host controls compare executable sections and preserved scope facts; KVM
executes the joined pair. Neither establishes native publication or BusyBox
execution. See STATUS for the separate real component's export-type refusal.

To run an already C++-linked P source-caller object against its retained native
oracle, without rebuilding the image:

```sh
sh archive/experiments/lk-component-linker/run-source-caller-kvm.sh \
  MATCHING-P-CALLER-IMAGE LINKED.o LK-SOURCE-CALLER-RUNNER ROLE results/lk-caller
```

Build `native-context-run.c` with `-DLK_SOURCE_CALLER_ENTRY` and the existing
libbpf/UAPI includes. Obtain `ROLE` from the matching C++ binding report. The
runner uses P's native oracle and adds actual loaded BTF/verifier timing.
The retained image supports the original typed-helper name only; per-unit
namespaced helpers fail publication there, as recorded in STATUS.md. This
diagnostic measures no BusyBox count or per-call cost.

Kernel `26081f95a` supports the linker's BTF-marked namespaced typed exports.
For publication refusal controls, compile `typed-export-refusal.bpf.c` with
Clang `-target bpf -mcpu=v3 -O2 -g` once for each of `LK_BAD_AMBIGUOUS`,
`LK_BAD_WIDTH`, `LK_BAD_PARAMETER`, `LK_BAD_STATIC`, `LK_BAD_ROOT`, naming
the objects `ambiguous.o`, `width.o`, `parameter.o`, `static.o`, `root.o`.
Build `native-context-run.c` with `-DLK_TYPED_EXPORT_REFUSALS` as `refusal-run`
in that same directory. Set `LK_TYPED_EXPORT_CONTROLS` to the directory when
running the recipe above; it stock-loads all five and requires EPROTOTYPE
publication refusals before executing the real P provider. Source-provider
and refusal-control counts remain distinct. The #17 diagnostic image and
objects are recorded in `results/lk-typed-export-20261005.tar.gz`.

`build-component.py` also runs the linker's C++ subprogram finalizer after
lowering. Build with `tools/componentizer/component_link/build.sh LINKER`; its
sibling `subprograms.so` is the default, or use `--subprograms-plugin PLUGIN`.
The compiler rule retains private helper symbols and named BTF parameters;
Python does not repair ELF objects. Fixture execution can be reproduced with:

```sh
sh archive/experiments/lk-component-linker/run-private-subprograms-kvm.sh \
  EXISTING-CONFIG_NET-Y-IMAGE MC-DIVISION-FIXTURE.o results/lk-private-execution
```

This compares 2,000 fixture results against native arithmetic in four-vCPU
KVM, checks that kernel BTF survived admission, and measures no BusyBox count
or call cost. Minimal `CONFIG_NET=n` images lack ordinary syscall test-run.
See the current admission control and recorded failures in STATUS.md.

For compiled objects, let C++ check the collection and determine admission
order instead of supplying ordered object pairs manually:

```sh
python3 archive/experiments/lk-component-linker/run-planned-components-kvm.py \
  --manifest manifest.json --components components.tsv \
  --image-btf matching-vmlinux --image matching-image.bzImage \
  --linker .build/lk-component-linker/link --out results/lk-planned-load
```

`components.tsv` has `component`, `object`, `entry_pairs` and `inventory`
columns; paths are relative to the table. `load-plan.json` contains C++'s actual
export checks and selected dependency/SCC schedule. The runner forwards that
order to `run-components-kvm.sh`, retaining raw output in `kvm/`. It performs
admission only: cyclic stub binding, publication, epochs and source execution
are not implemented by this orchestration. `LK_USE_L1=1` selects the existing
component-admission flag when supported by the supplied image.

Pass `--provider-components available.txt` to the build and collection runner
with the same available component IDs. An empty file leaves outside calls on
U's counted native path. This avoids treating every prospective M3 export as
an installed component; it grants no native authority. C++ still refuses bad
available contracts and missing actual component dependencies. The full-manifest
diagnostic remains the default when the option is omitted.

Current linked-form build (Python orchestration only; C++ owns membership,
imports, linkage and load-order planning):

For unassigned functions, `cohort.py --derive-cut-components --cut-selection
compiled --coverage R-END-TO-END.tsv --units UNITS --image-btf MATCHING-BTF ...`
also groups compiler-emitted functions that lack per-function admission.
Default selection remains `admitted`; the explicit R `compiler_emitted` column
excludes failed builds. These are call-graph diagnostics with unproved
ownership. Link and stock-load the produced manifest to establish any linked
admission; census counts in the plan remain per-function measurements.

The linker uses the configuration's matching image BTF directly for native
function availability; it needs no separately generated native function list.
The native cut may still use its C++-emitted inventory. The fresh 6506 admission
subset is retained in `.build/lk-component-linker/current/components.tsv` and
`results/lk-cpp-current-20261005/`; its five admissions establish no source
execution or full-cohort result.

```sh
python3 archive/experiments/lk-component-linker/build-component.py \
  --config results/i-loader-20261005/compiler-config.json \
  --native-abi .build/r-f696-route/unified/native-abi.bc \
  --manifest .build/m3-cpp-port/manifest.json \
  --units .build/r-f696-route/unified/units/functions.tsv \
  --linker .build/lk-component-linker/link \
  --state-plugin .build/i-indirect/loader-frozen/route_globals.so \
  --component struct:cpu_vfs_cap_data \
  --work .build/lk-component-linker/cohort/struct:cpu_vfs_cap_data \
  --out results/lk-linked-build
sh archive/experiments/lk-component-linker/run-components-kvm.sh \
  /workspaces/canonical/20261004-f696333e3/image.bzImage \
  results/lk-linked-load \
  .build/lk-component-linker/cohort/struct:cpu_vfs_cap_data/linked.o \
  results/lk-linked-build/inventory.tsv
```

The driver supplies the loading-image BTF to C++ import resolution, then checks
the emitted ELF's typed exports against manifest/image contracts using
`link --linked-object ... --entry-pairs ...`. Failures stop at `export_contract`
and the failed object is removed. `object-plan.json` records the actual C++
check; `checked_typed_exports` in the build summary remains a host count, not
admission. A matching nominal prototype alone cannot hide a changed or
incompletely emitted pointee layout. Source members' private ABI lowering is
separate from this typed boundary.

Pointer-context entries retain I's private pointer-returning helper/source
linkage. Their C++ pair row has `entry_mode=typed-pointer-context`; the root
remains global and the helper's native prototype/layout is still checked.
Legacy three-column rows mean ordinary global typed exports. BTF map definitions
retain global linkage through normal internalization. LK does not coalesce
duplicate mutable result maps or claim independent global verification for
the pointer source member.

The linked pointer fixture can execute against I/S's existing native oracle:

```sh
sh archive/experiments/lk-component-linker/run-pointer-entry-kvm.sh \
  I-S-pointer-oracle.bzImage linked-pointer.o pointer-run results/lk-pointer-run
```

Use the single-object, 3,000-comparison `pointer-run` oracle committed in
`428600c3`, built with matching L1 headers/libbpf, and its existing I/S diagnostic
image. This packages the supplied object without changing it or building a
kernel. It checks native pointer identity, NULL returns and exporter-handle
rebind; the fixture adds no BusyBox composed functions or per-call timing.

The loader accepts repeated object/inventory pairs and attempts each whole
object. It records raw refusal or loaded kernel function BTF, counts unique
source members separately from copies, retains all successful objects through
the collection summary, and closes them afterwards. `LK_COMPONENT_TOTAL`
reports simultaneous active programs and unique source members. Default load
flags are zero; `LK_USE_L1=1` selects the non-sleepable component flag and
records it in the guest output. Use an image providing that L1 ABI. This is
admission diagnostics only: no attachment/publication, source invocation or
BusyBox run. A failed object is not a successfully admitted component. Build
summaries keep admission, running and cost fields null until measured. Temporary
bitcode/failed objects and the guest rootfs are removed; `--keep-final-ir` retains
the last diagnostic bitcode when investigating a failure. Use matching images
and the existing C++ recipe. The old f696 image lacks the compiler's fault
service; the new de109 image provides it and requires the non-sleepable
component flag. Old-source artifacts loaded there are compatibility diagnostics,
not a new matching-image cohort round. General cross-component L1 import
emission remains open. C++ cut-group discovery is documented in the tool
README; it generates no ownership or authority claim.

`python3 archive/experiments/lk-component-linker/test-imports.py` now orchestrates the
C++ binary controls instead of importing retired Python producers. It accepts
`--linker` and `--btf-versions` for separately built tools.

For compiler-generated parameters, pass `--abi-debug-plugin
.build/i-indirect/abi-debug.so` to the historical `route.py` diagnostic. This runs I's
`ebpfos-abi-debug` after member linkage is selected and before LLVM codegen.
The current retry adapter takes lowered bitcode instead of rerunning this
historical ABI diagnostic. The pass describes
the actual generated parameters and reconciles BTF linkage with LLVM linkage;
it changes no executable instruction.

Public exports/imports retain their native BTF prototype and M3 type versions.
`interfaces.json` separately records a compiler-private member lowering when
the executable LLVM definition carries an extra status-result pointer. The
loader checks the original argument types plus the complete generated result
layout against actual ELF BTF. Currently this adapter supports void results
with one signed 32-bit status field; other changed member ABIs are refused.
Valid metadata does not establish global admission: retain the stock rejection
and use a localized static retry when caller-context verification is required.

To reproduce the finite cyclic-dependency diagnostic, use an existing
L1-enabled **CONFIG_NET=y** image and its matching BTF-bearing vmlinux:

```sh
sh archive/experiments/lk-component-linker/run-cycle-kvm.sh \
  .build/kernel-x86_64/arch/x86/boot/bzImage \
  results/lk-cycle-repro .build/kernel-x86_64/vmlinux
```

The reusable build directory is `.build/lk-component-linker/cycle`; its lock
covers image freezing, compilation and guest execution. The runner generates
a complete BTF header, matches actual scalar export/import signatures with
the package planner, loads both peers before binding stable L1 handles, then
tests unbound refusal, calls in both directions, replacement, stale refusal
and rollback. It reports actual loaded global/static BTF members. Rootfs and
initramfs are deleted after the guest. No kernel build is performed.

This synthetic fixture adds no Linux-source admissions. Calls follow finite
paths through a cyclic dependency graph; recursive re-entry and native IRQ
cycles are not established. The existing sleepable root kfunc takes its actual
reserved aux argument, which the stock verifier supplies. Minimal CONFIG_NET=n
images lack ordinary syscall test-run and return ENOTSUPP even after admission.
The diagnostic does not measure BusyBox composition or call cost.

The historical runtime path below uses L1 publication and generated ftrace
routes. To reproduce the measured
two-export BusyBox package, reuse the paired cut plugins under
`.build/lk-component-linker/cut` (the compressed U archive contains
`u-closure-20261004/canonical-cut/{p,sections,indirect,abi,u}.so`,
`machine-table.tsv`, `native-btf-functions.txt`, and `coverage.tsv`). R's
generated route tree supplies the typed accessors, contracts and image.

```sh
printf '%s\n' inode_just_drop tracefs_d_revalidate \
  > .build/lk-component-linker/superblock-members.txt
printf '%s\n' tracefs_d_revalidate > .build/lk-component-linker/superblock-static.txt
sh tools/componentizer/component_link/build.sh .build/lk-component-linker/link
python3 archive/experiments/lk-component-linker/route.py \
  --component struct:super_block \
  --members .build/lk-component-linker/superblock-members.txt \
  --static-members .build/lk-component-linker/superblock-static.txt \
  --out results/lk-package-build
LK_LEGACY_OBJECTS=.build/r-f696-route/shared-final25-objects \
  sh archive/experiments/lk-component-linker/run-bundle-kvm.sh \
  .build/r-f696-route/build/arch/x86/boot/bzImage \
  results/lk-package-build results/lk-package-run epochs
python3 archive/experiments/lk-component-linker/bundle-report.py \
  results/lk-package-run/console.log \
  --coverage .build/lk-component-linker/cut/coverage.tsv \
  --out results/lk-package-run/summary.json
```

The static selection comes from the preserved independent-global rejection,
not a rewritten source body. Without `LK_LEGACY_OBJECTS` the run substitutes
only the linked pair. `admit-only` verifies without publication. Build and KVM
directories are reused and locked. This is a partial M3 candidate, not the full
cohort or complete ownership package. Entries keep their real arguments;
`bundle-report.py` leaves unmeasured call costs null. Native import addresses
must come from the loading image for components with outside callees.

Entry selection is separate from membership. `route.py --exports FILE` consumes
an explicit entry list from the component plan. `--derive-exports` instead records
`entry-census.tsv` from the full native IR: nonlocal linkage, address-taking or
outside-component callers retain an entry. A selected root without selected
callers also retains an entry. A local member called only by selected members
has no entry of its own. Without either option the historical diagnostic mode
still generates one entry per member.

`members.tsv` records every source member and its global/static policy;
`entries.tsv` records only published entries. The loader checks each member's
actual kernel BTF and JIT copies even when it has no entry. Legacy providers
are excluded by all selected members, so an internal member does not accidentally
load again as a per-function provider. Source execution remains the union of
entry and member hits. Current retries use the C++ layout table and the
standalone compiler mode described below.

The corrected VMA copy example is:

```sh
python3 archive/experiments/lk-component-linker/route.py \
  --members .build/lk-component-linker/vma-members.txt \
  --static-members .build/lk-component-linker/vma-members.txt \
  --derive-exports --out results/lk-vma-two-entries
```

Use the observed static policy only after its recorded global failures. The
full native census identifies two outside-called callers and their internal
shared helper. An object still needs stock KVM admission; an entry-free
internal function is not independently published.

For an observed global-member rejection, the current retry adapter reads only
stock-verifier feedback and the C++ `layout.tsv` report:

```sh
python3 archive/experiments/lk-component-linker/retry-policy.py \
  --console results/lk-global-kvm/console.log \
  --layout results/lk-linked-build/layout.tsv \
  --input .build/lk-component-linker/current/lowered.bc \
  --work .build/lk-component-linker/current/retry \
  --out results/lk-retry
```

This invokes `link --caller-context-retry MEMBER --input INPUT --out RETRY`
and then normal LLVM BPF codegen. C++ changes one existing global `.text`
member's LLVM/BTF linkage to static, with executable bodies, native imports,
data and other members unchanged. Program roots, marked typed exports,
imports and already-static members refuse. There is no IR text parsing,
assembler rewriting, ELF normalization or generated-route dependency.
The original input stays intact; `retry.bc` and `component.o` live in `--work`.
An invalid rerun clears the previous object and success report. Keep the raw
rejection; a newly emitted object remains unadmitted until stock KVM reloads
it. Use the latest lowered module and compiler layout for later retries.
The adapter is diagnostic feedback orchestration, not a rule that the named
function will verify in caller context.

To load several objects in one guest, write one component result directory per
line in a package-list file and pass `LK_PACKAGE_LIST=FILE` to the same runner.
It copies all objects and entry tables, excludes all linked exports from the
legacy provider set, publishes independent L1 packages and replaces the first
package when `epochs` is selected. `LK_TRACE_MEMBERS=1` adds stock fentry
observers for selected source subprograms; their programs/maps are separate
diagnostics and are counted in the report. Source execution is the union of
entry hits and observed subprogram hits, so a shared member is counted once.
These observer-enabled runs do not measure call cost.

For a cross-component import, generate a typed bridge into an **owned** native
route snapshot (replace the generated TU after unlinking any hardlinked copy):

```sh
python3 archive/experiments/lk-component-linker/import-bridges.py \
  --vmlinux /workspaces/canonical/20261004-f696333e3/vmlinux \
  --bpftool .build/tools/s-bpftool/bpftool \
  --source .build/r-f696-route/source/kernel/ebpfos/function_stubs_generated.c \
  --output .build/lk-component-linker/kvm/function_stubs_generated.c \
  --bindings results/lk-bridges.json is_mergeable_anon_vma
cp --remove-destination .build/lk-component-linker/kvm/function_stubs_generated.c \
  .build/lk-component-linker/kvm/source/kernel/ebpfos/function_stubs_generated.c
make -C .build/lk-component-linker/kvm/source \
  O=/workspaces/repository/.build/lk-component-linker/kvm/build LLVM=1 -j2 bzImage
```

Compile the helper as a separate one-entry component, then compile the left
and right callers with `route.py --component-imports results/lk-bridges.json`,
excluding the helper from their members. The measured members need static
policy. Put exporter, callers and the earlier leaf package in the package list.
Run with `LK_IMPORT_BTF=.build/lk-component-linker/kvm/build/vmlinux` and
`LK_PACKAGE_LIST=FILE`, alongside the same R providers. The runner checks actual
ELF/image function types and M3 versions, then orders dependencies. Replacement
changes the first package's handle while importer programs remain loaded.
Source interface files are diagnostic contracts, not ownership proofs.
See `results/lk-l1-imports-20261004/{composed-copy,composed-final}/` for the
same-image three-copy versus one-copy evidence. Source-call timing follows below.

Earlier freplace/admission fixtures:

```sh
LK_ADMISSION_ONLY=1 sh archive/experiments/lk-component-linker/run-kvm.sh \
  /workspaces/canonical/20261004-f696333e3/image.bzImage \
  results/lk-recheck-pinned
sh archive/experiments/lk-component-linker/run-kvm.sh \
  .build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage results/lk-recheck-timing
.build/lk-component-linker/link \
  --manifest archive/experiments/m3-components/manifest.json.gz \
  --coverage results/u-closure-20261004/canonical-cut/coverage.tsv \
  --plan-out results/lk-recheck-plan.json
```

The KVM runner uses the existing U syscall-global-data libbpf archive. It
reuses `.build/lk-component-linker/`; do not launch two copies concurrently.
Raw logs stay under the requested untracked result directory. The pinned run
checks load/binding only; the timing run invokes synthetic functions, not
Linux source bodies on arbitrary synthetic arguments.

The runner compares two entries that copy a global member with two entries
bound to one export. It builds placeholders using `--stub-imports`, records
actual kernel function-info/JIT copies and keeps a verifier log per entry.
Generate the measured placement decision with:

```sh
python3 archive/experiments/lk-component-linker/report.py \
  results/lk-recheck-timing/console.log --out results/lk-recheck-timing/summary.json
```

For the explicit two-member cohort admission subset:

```sh
printf '%s\n' native_send_call_func_single_ipi native_smp_send_reschedule \
  > .build/lk-component-linker/task-members.txt
canon=/workspaces/canonical/20261004-f696333e3
python3 archive/experiments/lk-component-linker/census.py \
  --ir "$canon/linked-ir.bc" --cut results/u-closure-20261004/canonical-cut \
  --members .build/lk-component-linker/task-members.txt \
  --native-addresses "$canon/native-addresses.tsv" \
  --feature-bits "$canon/feature-bits.tsv" --kop-ids "$canon/koperation-ids.tsv" \
  --bound-pairs "$canon/bound-pairs.tsv" --out results/lk-cohort-build
LK_ADMISSION_ONLY=1 \
LK_EXTRA_OBJECT=.build/lk-component-linker/census/component.o \
  sh archive/experiments/lk-component-linker/run-kvm.sh "$canon/image.bzImage" \
    results/lk-cohort-load
```

The last command currently exits nonzero because the linked cohort component
fails admission; its raw verifier error is the result, not a harness pass.
The cohort compiler emits one scalar diagnostic entry per selected member;
`--selector` retains the earlier single-selector diagnostic. It records
compilation only. Admission comes from the
separate real KVM log; it does not execute Linux implementations from the
synthetic scalar carrier. It deletes IR/assembly intermediates and retains
one lowered module/object for the current variant.

For source-call timing, build the generic instrumenter:

```sh
clang++ $(llvm-config --cxxflags) -std=c++17 \
  archive/experiments/lk-component-linker/time-calls.cpp \
  $(llvm-config --ldflags --system-libs --libs core irreader support) \
  -o .build/lk-component-linker/time-calls
```

Add `--time-calls is_mergeable_anon_vma` when building the copy/caller component.
Use the same generated-bridge image with standard KVM paravirtual clock config
for both placements, omit cached providers built for another config, and set
`LK_TIMING_REPEATS=200 LK_TRACE_MEMBERS=0` on `run-bundle-kvm.sh`. This samples
existing calls made by R's exact command with real arguments, on guest CPU 1.
Keep `summary.json` from `bundle-report.py`, then run:

```sh
python3 archive/experiments/lk-component-linker/timing-report.py \
  results/lk-copy/console.log --out results/lk-copy/timing-summary.json
python3 archive/experiments/lk-component-linker/timing-report.py \
  results/lk-dynamic/console.log --out results/lk-dynamic/timing-summary.json
python3 archive/experiments/lk-component-linker/placement.py \
  --copy results/lk-copy --dynamic results/lk-dynamic \
  --member is_mergeable_anon_vma --out results/lk-placement.json
```

Placement requires a matching image, recorded stable clock and complete sample
ranges. No negative sample or outlier is discarded. Report these as instrumented
call-plus-body estimates; S's scalar reference is a separate measurement.

Component extraction can consume I's whole-kernel candidate metadata, which
must be computed before discarding outside function bodies:

```sh
opt -load-pass-plugin=.build/r-f696-route/callback-entry/indirect.so \
  -passes=ebpfos-indirect-candidates,verify \
  /workspaces/canonical/20261004-f696333e3/linked-ir.bc \
  -o .build/lk-component-linker/current-image/candidates.bc
```

Pass `--source-ir .build/lk-component-linker/current-image/candidates.bc` and
`--indirect-plugin .build/r-f696-route/callback-entry/indirect.so` to the historical `route.py` diagnostic. The extractor preserves the candidate metadata; dispatch uses
the existing compiler pass. No unlowered register call is encoded or hidden
from the verifier. An object lacking valid member BTF cannot be admitted as a
linked component even if libbpf's optional-BTF ordinary load succeeds.

`run-bundle-kvm.sh` freezes the image under its reusable-build lock before
hashing and booting it. Native addresses and KOperation IDs used for compilation
must still match that image. Snapshot those inputs before compiling a package
collection; another workstream can replace the shared route image. Archived older
result inputs can be recovered selectively rather than unpacking full trees.

`cohort.py` now only orchestrates the C++ planner. For an execution-set table
without a compiler/admission census:

```sh
python3 archive/experiments/lk-component-linker/cohort.py \
  --manifest archive/experiments/m3-components/manifest.json.gz \
  --cohort /workspaces/canonical/20261005-39fdd90f8/canonical-executed.tsv \
  --image-btf /workspaces/canonical/20261005-39fdd90f8/vmlinux \
  --out results/lk-cohort-plan
```

C++ resolves membership, symbol/BTF/type-version bindings and dependency/SCC
order. `--cohort` marks compilation and admission as unmeasured, even if the
trace has columns that resemble a census. Supply `--coverage` instead for a
measured per-function table. With actual cut units, `--derive-cut-components
--units functions.tsv --image-btf matching-vmlinux` forwards discovery to C++;
that mode requires measured coverage and only groups admitted unassigned roots.
It preserves existing M3 membership and follows compiler-retained local bodies.

Each invocation recomputes `plan.json`; an invalid rerun removes old success
artifacts. `summary.json` distinguishes the baseline planner census from linked
admission: programs loaded **0**, linked admitted functions **0**, call costs
**unmeasured**, composed count **0**, execution **not run**. The adapter performs
no compilation, member selection, contract resolution or runtime binding in
Python. Its former `--run`, signature/accessor and generated-route options are
retired. Use `build-component.py` and `run-planned-components-kvm.py` above for
actual C++ compilation and stock admission; unified execution belongs to R's
pipeline. `test-cohort.py --linker LINKER [--out RESULTS]` checks the real adapter,
measured versus trace accounting, SCCs and stale-output removal.

Boot alternatives are selected before machine imports and P instruction
lowering, following R's entry pipeline. For the R image, pass its measured CPU
features and the section/P plugins used for its section-enabled entries:

```sh
python3 archive/experiments/lk-component-linker/cohort.py \
  --inventory results/lk-cohort-20261004/native-inventory.tsv \
  --signatures .build/r-f696-route/normal-entry/signatures-144.json \
  --shared-args .build/r-f696-route/normal-entry/shared-144.json \
  --abi-plugin .build/r-f696-route/normal-entry/abi.so \
  --lower-wide-arithmetic \
  --section-plugin .build/r-f696-route/section-entry/sections.so \
  --section-features results/r-section-entry-20261004/features/feature-bits.tsv \
  --x86-plugin .build/r-f696-route/section-entry/p.so \
  --baseline .build/r-f696-route/section-entry/objects-144 \
  --other-baseline .build/r-f696-route/section-entry/objects-144 \
  --out results/lk-section-next \
  --run cut:fault_in_kernel_space --run cut:copy_from_kernel_nofault_allowed
```

`route.py` accepts these three plugin/feature options too. Defaults retain the
cut's plugins and canonical feature file; an alternative loading image needs
its own feature input. A section-selected entry's admission is measured again
in KVM; an earlier per-function success does not admit the linked object.

To inventory paired preemption scopes on the pinned native IR:

```sh
clang++ tools/componentizer/component_link/scope_inventory.cpp \
  -o .build/lk-component-linker/scope-inventory \
  $(llvm-config --cxxflags --ldflags --libs core irreader) \
  -Wall -Wextra -Werror -Wno-unused-parameter -Wl,-z,defs
.build/lk-component-linker/scope-inventory \
  --input /workspaces/canonical/20261004-f696333e3/linked-ir.bc \
  --members .build/lk-component-linker/full-members.txt \
  --native-preempt-candidates --effects results/lk-scopes/effects.tsv \
  --pairs results/lk-scopes/pairs.tsv
python3 archive/experiments/lk-component-linker/test-scopes.py
```

Create the result directory first. The native inventory is compiler placement
evidence, not a proof; cycles, unequal return effects and unmodelled imports
remain explicit. Without `--native-preempt-candidates` it analyses only stock
preemption/RCU kfuncs already emitted by the compiler. IRQ flag-slot identity
and conditional trylock effects are outside this inventory.

Add `--scope-pairs results/lk-scopes/pairs.tsv` to `route.py` with caller roots
in `--members`. Selected pair partners become internal members; explicit
entries are retained. `scope-placement.json` counts partners reachable in the
same entry program. `scope-joins.tsv` records fully resolved explicit-effect
pairs; its count can be smaller after lowering adds unresolved control flow.
Caller-held helpers become static and are still checked by the stock verifier.
No operations are added to balance a source function's scopes. These flags
do not imply admission, native-global correctness, ownership or execution.

For R's address-only argument transport, add
`--address-plugin .build/r-f696-route/address-entry/address.so` to `route.py`
or `cohort.py`. Use `.build/r-f696-route/address-entry/objects-144` for the
paired individual baseline. LLVM analyses the lowered component before entry
generation and saves `address-arguments.json`; selected exports use the same
frame-bit transport as R. Dereferences, escapes and pointer reconstitution
retain typed accessors, because this analysis grants no memory access. Source
signatures and instructions are unchanged. Global/static placement is still
chosen by subsequent stock-verifier admission, not by this classification.
