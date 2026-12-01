# A frozen compiler build omitted headers and flattened their paths

Task114 repeated the generated-header trap before its compile-queue KVM
control: the kernel's tracked `bpf_helpers.h` includes generated
`bpf_helper_defs.h`. The fixture now uses the shared libbpf build's generated
include directory as well as the frozen kernel headers. The original compiler
error remains in `results/repro-cleanup-781f1c2bfc/`; it is not a guest verdict.

The [November5 host-suite comparison](../../../results/test-main-20261105T0829Z/failures.md)
repeats this trap with a compiler-only capture used as a host-test SDK. Its
headers were present, but tests also read `verifier.c` and `function_entries.c`,
configure all four rungs through the Kconfig/Makefile tree and tinyconfig seeds,
and build objtool through its x86 decoder and generator inputs. Missing those
same-pin dependencies caused eight setup failures. Supplying them from kernel
`9fd47abf4d` made all eight pass without changing a test or production code;
the original logs and focused retries remain separate from real failures.
The compiler capture alone is not a complete host-suite input closure.

TEST's [October31 function checks](../../../experiments/testclean/analysis.md)
repeat the input-coherence problem in the ABI fixture. Run
`results/test-20261031T213017Z/` ends with guest status 7 at selected-program
lookup: its saved driver has empty-union root labels without their matching
target literals, while the BPF object contains the new functions. Shared
fixture edits overlapped compilation; all completed outputs pass, but the
remaining controls never run. This is not an established semantic ABI
regression. PCTX keeps later callx drafts separate and reruns committed
fixture `96f1abbe86` under the requested Make lock; every check passes in
49.52 seconds. TEST retains that actual execution at
`results/test-20261031T215004Z/` without running a duplicate guest. The failed
driver/objects remain preserved; no missing-program or case assertion is
removed. A complete input closure matters for fixture source and controller
as well as compiler headers.

The native ABI function check now captures its C/header/Makefile fixture at
collection, including the shared function-layout header, and uses that byte set
for source, direct callers, callx, driver and module compilation. The existing
function check passes with post-collection live-fixture byte reads forbidden
in the host diagnostic, including variadic MEMORY arguments and results.
This closes the late-read race; it is not a whole-checkout/SDK snapshot and
cannot repair an already collected older process. TEST's later
`results/test-20261031T224034Z/` faithfully captures a subsequent provider-body
draft, whose Native-symbol contract control rejects. Capture alone does not
select the published step. The exact requested committed-fixture rerun passes
in 50.25 seconds; TEST retains that real execution at
`results/test-20261031T224507Z/`, without a second guest. Failed captured inputs
remain saved; no committed semantic regression is established. The original
capture-repair KVM receipt and limits are in `results/verifier-variadic-record/` and the
[call-boundary analysis](../../../archive/experiments/verifier-call-boundary/analysis.md#variadic-records-and-one-collected-fixture-2026-10-31).

The [shared binding-header repair](../../../archive/experiments/formal/formal-f8-shared-header-dependency/analysis.md)
caught a dependency introduced by moving the BTF reader into a source-shape header.
The standalone operations-table build had never needed libbpf and could no longer
find `bpf/btf.h`. The shared header now keeps its source-only API independent and
requires an explicit opt-in for its BTF API. The existing standalone build and
BTF/source discovery in KVM pass before commit. Capturing the same header is not
enough if its newly required dependency is absent from a consumer's build.

W6's October30 focused kernel build crashed in Clang's source checksum reader
while using the changing shared checkout (`results/w6/entries/kernel-build.log`).
An immutable source copy avoids that input-lifetime risk. Kbuild owns
`O/source` as a symlink to the source tree: it is not a snapshot directory.
Use a distinct destination, establish that it is absent before copying, and
exclude Git metadata during the copy. Do not remove files through `O/source`.
The mistaken retry through that link was stopped and the submodule gitdir
pointer restored before work continued.

The [RT operations-table execution and CSVs](../../../archive/experiments/rt-linking/component-tables-execution-20261028/analysis.md) repeat stale SDK object reuse: copying libbpf source with preserved timestamps leaves a newer cached object unchanged, and the native descriptor load returns EINVAL. A fresh output directory passes the same 72 KVM checks; component-library builds now force the upstream libbpf rebuild. The private module SDK also must match the image release exactly: an unwanted LOCALVERSION plus suffix caused an initial vermagic refusal. Both failures remain raw.

IMAGE's [rung-1 startup integration](../../../experiments/aot/a3d/rung1/startup-source/analysis.md)
repeats the partial capture trap at the native backend recipe. Capturing C++
without its CLI, command manifest, shell recipe, CMake inputs and patches cannot
rebuild a coherent upstream target while the live compiler changes. The shared
source capture now retains those committed inputs and matching fixtures, with
relative aliases pointing to their captured owners. Expanded captures use a
new cache directory so earlier consumers keep their inputs. Retire CMake's old
configure metadata when switching its source directory; retain downloaded LLVM
sources. Focused host controls and the matching native/JIT KVM value comparisons
pass. The minimal guest still cannot unload modules; that cleanup limit remains
explicit in the report.
The same omission recurred in `rebuild_snapshot.source_tree`: its extension
filter dropped command registries, CMake files and upstream patches, and its
completion marker preserved the incomplete cache. Keep every tracked tool
asset and repair missing cached inputs without replacing retained source
patches. The [rung-1 compiler snapshot control](../../../experiments/aot/a3d/rung1/compiler-snapshot/analysis.md)
retains the actual frozen CLI failure, cache-repair units and source/JIT KVM
controls. This host preparation failure is not a backend refusal of a function.

The [P callx experiment and CSVs](../../../archive/experiments/compiler/p-callx-20261027/analysis.md) repeats the mixed-source trap in a kernel build: copying the current verifier into the older frozen image source introduces a helper absent from that image's headers. Restore the frozen file and apply only the measured callx patch; do not copy unrelated current source into the export. The same build and fixture modules require the image's pahole 1.31, not the host's 1.25. The mixed-header and pahole failures remain raw and precede the corrected KVM runs.

The [RT native component-object run and CSVs](../../../archive/experiments/rt-linking/component-native-20261027/analysis.md) use a native-only snapshot to exclude the separately pending operations-map changes. Copying the command and pipeline without the same-pin tools/kvm_guest package makes the CLI-list host control fail to import; the other twelve controls pass. Retaining the complete guest Python package restores all thirteen. Both runtime source modules are built against the matching old image's committed headers, vmlinux BTF, Module.symvers and recorded pahole rather than the concurrently rebuilt shared output. The setup failure stays raw and is separate from the source checker's actual entry-attribute refusal.

The [RT component-table preparation and CSVs](../../../archive/experiments/rt-linking/component-tables-20261027/analysis.md) repeat the tool-version split: module make invokes host pahole 1.25 against an image built with 1.31, then stops on the recorded btf_features option. Supply the image's existing PAHOLE path to the tiny module build. That host repair succeeds, but does not repair the prepared image's later DATASEC overlap/module-BTF refusal; both original failures stay separate from client execution.

The [RT component-object run](../../../archive/experiments/rt-linking/component-objects-20261027/analysis.md) and [cgroup continuation/CSVs](../../../archive/experiments/rt-linking/component-cgroup-20261027/analysis.md) repeat the generated-helper distinction with a committed libbpf SDK: bpf_helper_defs.h is generated, not a tracked source file. Generate it with the same revision's scripts/bpf_doc.py and tools/include/uapi/linux/bpf.h before compiling BPF objects. A partial source archive also retains links to unrelated omitted paths; preserve its symlinks rather than following them during a copy, and start a failed new SDK copy cleanly before retrying. Both copy failures precede every guest and remain raw. The final client sources and public headers compare byte for byte with the pushed kernel commit.

RT’s [normal differential linker/CSV](../../../archive/experiments/rt-linking/differential-admission-20261025/analysis.md) also repairs the source-retirement harness: the comparator now includes the source resolver and its sibling headers, so copying only three former headers no longer captures the include closure. Copy the same-pin componentizer subtree at its original layout; all18 host lease controls then pass.

RT scheduler/file composition (2026-10-25): the frozen image builder takes `--tool-source` as a file whose parent is `tools/componentizer`. Passing the frozen tree root instead made its parent copy include the active scratch directory and recurse into the destination. The owned builder was stopped, the recursive copy deleted, and the completed native objects reused with the actual componentizer file. Keep this setup failure separate from compiler/verifier outcomes; [raw evidence and CSV](../../../archive/experiments/rt-linking/scheduler-file-20261025/analysis.md) retain the corrected attempt.

The [October24 local-effects build](../../../archive/experiments/u-imports/local-effects-20261024/analysis.md) starts a reader build before editing its live source and Clang18 crashes while parsing the changed file. Rebuilding from separate frozen before/after source copies succeeds; the preprocessed crash input is retained separately from the passing controls. A process start does not mean its compiler has finished reading its inputs. The [record-choice follow-up](../../../archive/experiments/u-imports/choice-effects-20261024/analysis.md) catches a snapshot refresh that picked up another workstream’s unfinished native-alias include; U’s frozen source was isolated again and the foreign live edit preserved. The [pointer-cell follow-up](../../../archive/experiments/u-imports/memory-origins-20261024/analysis.md) repeats this race as null-character errors during a live source edit; its passing reader and host builds use complete frozen input trees.

L6 repeats the live-input issue in `results/latebind-l6/make-test-inheritance.log`: the running pytest process retained earlier source-extraction and pointer-load controls while their live files changed. The failure names differ from the settled current controls. Those controls pass in `shared-controls-current.log`; the complete `make-test-inheritance-retry.log` passes. Preserve the failed process output and distinguish it from the settled rerun instead of attributing an old imported control to current source.

The [October20 evaluator replay](../../../archive/experiments/eval/sha-no-unroll-20261020/analysis.md) loses source-control.so immediately after WK publishes and retires the completed compiler directory. Restore the measured plugins and unit extractor from compressed results into the active evaluator’s own work directory before any extraction or lowering. The repaired KVM probe emits the same candidate object and checks107 digests; direct and archived reader controls retain only tool binaries. No canonical IR, BTF or image is copied.

The [October19 group-search agent preparation](../../../archive/experiments/eval/group-search-agent-20261019/analysis.md) repeats the source-SDK/generated-header distinction: the original and proposed entry graphs compile, but the removable observer build cannot find bpf_helper_defs.h. The common observer builder accepts the actual retained generated-header directory; the controller and observer header copies compare byte-identical. Keep that host failure separate from KVM/verifier outcomes. Its missing whole-preparation timer is reported honestly: charge the54s rounded filesystem upper bound plus the separately measured repair, never relabel the bound as a measured round. [Header readback](../../../archive/experiments/eval/group-search-agent-20261019/generated-header-readback.csv), [setup charge](../../../archive/experiments/eval/group-search-agent-20261019/setup-refusals.csv).

The [October19 packaged-process deployment](../../../archive/experiments/eval/sqlite-process-agent-20261019/analysis.md) repeats an incomplete relative include graph:its copied task_views.h requires function_views.h. The preserved host build stops before any KVM. Restoring that actual committed header closes this setup dependency;the public manager shape check andall source/native contracts remain. The measured repair wall ischarged before the deployment decision,not counted as a source verifier refusal. [Setup outcomes](../../../archive/experiments/eval/sqlite-process-agent-20261019/setup-refusals.csv).

The [October19 native-effect comparison](../../../archive/experiments/u-imports/native-source-effects-20261018/analysis.md) repeats the capture-layout trap: the copied SDK lacked tools/arch headers reached by a relative include, and the scoped compiler policy required wk-busybox-open/scoped.py outside the first copied experiment directories. Complete those same-pin code dependencies before building or measuring. Preserve the failed preparation separately from source/verifier verdicts; copy code dependencies rather than gigabytes of archived report data.

The [October18 storage replay](../../../archive/experiments/u-imports/kernel-storage-20261018/analysis.md) first reuses a field analyzer predating the already-landed local-atomic writer repair. Two old field-authority refusals reappear despite unchanged objects. Building the current analyzer in both complete captured source trees restores the three missing coordinates and18 preceding admissions;the final24-load class replay gets no new credit for that existing repair. An archived absolute entry-tool symlink also points into a retired U build;its failed five-offer preparation is retained,then repeated after rebasing the link to the retained executable. These are replay-tool defects,not new source/verifier regressions. The [October21 RT process-state batch](../../../archive/experiments/rt-live/process-state-batches-20261021/analysis.md) repeats the same analyzer trap: its retained field tool predates `ed64f0248b` and loses writes through an exact checked-address dependency. The current source already preserves that identity; rebuilding the field tool and selecting it through the framework tool directory restores the source declarations. Keep the initial missing-authority verifier rejection separate from the later admission; this is tool refresh and RT publication coverage, not a new compiler rule.


The [October17 complete ownership replay](../../../archive/experiments/u-imports/ownership-class-20261017/analysis.md#regression-replay-before-the-complete-class) repeats mixed-pass drift:current types/driver/field tools with older lowering passes lose do_sched_yield's typed runqueue producer. Rebuild every consumed pass from one source/header pin and test prior admissions first;the final16 paired KVM loads retain8/8. The initial16-load diagnostic is7→7 but includes one real regression plus one stale baseline-authority recovery,so equal totals alone do not establish no losses. Its full initial inputs/commands and object/verifier logs remain in results/u-ownership-class-20261017/.

The [RT selected-export context repair](../../../experiments/rt-live/context8459-analysis.md) repeats both preparation traps: restoring a later input archive overwrote the patched entry source, then retaining an older generated initcall selector omitted runtime registration after its source line moved318→352. The first host assembly was interrupted before KVM; the missing-registration boot refused manager loads before any switch. Copy the changed source after all restores and regenerate Linux initcall order from the actual final object. Exact old sources/selectors, failed boots and corrected assembly inputs remain in results/rt-context8459-20261016-01/.

The October16 [RT resident rebind/CSVs](../../../experiments/rt-live/rebind-analysis.md)
repeats the native-image preparation trap. Source counter/line changes move
initcall section names; regenerate Linux's selector from the actual final C
object instead of retaining an older selector. Before the first successful
rebind boot, the reused base BTF also lacks older entry API signatures. The
first manager load fails before any source program loads. Append every missing
prototype from the actual C object (19 functions/42 types), retaining existing
IDs; do not invent signatures or relax lookup. Preserve the failed boot and
unexecuted assembly diagnostics separately. Exact source closures, objects,
selectors and repair commands remain in the cited run archives.

The October16 [RT packet cleanup/CSVs](../../../experiments/rt-live/packet-cleanup-analysis.md)
repeats this trap: copying only component_link and ownership omits sibling
`debug_linkage.h`, stopping clang before any control. The first pipeline replay
also lacks its original `EBPFOS_TYPE_BTF` environment and aborts in publication
analysis. Freeze the complete same-pin componentizer/ownership tree and restore
the producer's explicit image environment. The repaired baseline reproduces
the installed744-byte BPF text and source authority exactly before comparing
the optimized graph. Both host setup failures remain raw and separately
[extracted](../../../archive/experiments/rt-live/packet-cleanup-data/preparation-failures.csv);
neither is a verifier failure or KVM result.

The [scheduler object-order PoC/CSV](../../../experiments/v-verifier/SCHEDULER-OBJECT-ORDER-20261015.md)
also catches a patch that did not reach its nested source snapshot: invoking
Git from a directory inside the shared checkout did not produce the intended
independent patched tree. The first paired plugins therefore contained the
same implementation. Write the exact owned source into the snapshot and
compare it byte-for-byte before building. Those zero-change diagnostics and
the corrected isolated comparison remain in
`results/v-sched-object-order-20261015/checks.tar.gz`; none supplies a KVM gain.

The [native-data caller check/CSVs](../../../experiments/p-asm-files/native-data-20261015.md)
recurs because the old compiler keeps DebugTypes inline while current main has
extracted its header. Parameterize the new helper on the existing producer;
do not mix current producer headers into the frozen comparison. The missing
header attempt remains in `results/p-native-data-20261015/retained-types-build-image-missing-header.log.gz`.
All13 final caller native inputs replay byte-identically.

The [retained-provider unused-formal check/CSVs](../../../experiments/p-asm-files/native-live-retain-20261014.md)
imports the live pipeline after the scoped controller changes `sys.path`.
The frozen-path assertion stops before any comparison; reinserting the frozen
pipeline directory gives four valid caller pairs. Raw
`results/p-native-live-retain-20261014/frozen-import-refusal.json.gz`
retains the refusal; zero invalid rows receive comparison credit.

The [remaining-binding image resumption/CSVs](../../../experiments/p-asm-files/remaining-bindings-bulk-20261014.md)
recurs when a small resumer moves to `/tmp` and loses its sibling
`prepare_global_vars.cpp`. Resume from the retained tool directory with its
relative dependencies; preserve the existing initcall script and completed
objects rather than treating the partial output as a new build directory.
Setup attempts remain compressed in `results/p-remaining-bindings-bulk-20261014/`;
one final image boots with1,780 IDs/register0, without entry execution.

The October14 [step-local packet comparison/CSV](../../../archive/experiments/u-imports/step-local-packets-20261014/analysis.md) exposed another mixed-header comparison: replacing three old frozen headers with current files also imported previously committed read-address changes. All control objects changed, so that arm could not isolate the scratch-array rule. Rebuilding both arms from one committed source archive restores six changed objects and preserves every authority table. A new diagnostic field in a shared C++ plan was removed too; keep shared layouts stable when other frozen plugins consume them. The mixed comparisons remain compressed and receive no causal admission credit.

A compiler snapshot must preserve both its committed dependencies and their relative directory layout. Headers left by a previous build can hide an incomplete snapshot or override the intended revision.

The [APIC hardware binding check/CSV](../../../archive/experiments/sc-static-calls/NATIVE-APIC-20261013.md)
finds the same mismatch in incremental image linking: `resolve_btfids` embeds
the native list at build time. Rebuilding only `native_set.o` leaves five
assembly prototypes absent. The retained old resolver emits zero of them;
the resolver rebuilt against the same list emits all five from `struct apic`.
Raw `resolver-differential.json.gz` records both outputs. Its `--btf` option
selects the input; the transformed output is `<ELF>.BTF`. The first diagnostic
mistakenly reads the input and reports zero/zero; that failed readback remains
in `failed-resolver-input-read.json.gz`. No native body or verifier is changed.

The [IRQ native-boundary check/CSV](../../../experiments/p-asm-files/native-irq-flags-20261012.md)
reuses an older cached type plugin and fails parsing the current native list
at `NATIVE_INLINE_FUNCTION`. Rebuilding from SC's complete frozen include tree
supports that list and imports the original flags-read call. The parser failure
and corrected commands are retained under `results/p-native-irq-flags-20261012/`;
this is tool preparation, not a source-body or verifier failure.

The [original inline CR4 check/CSV](../../../archive/experiments/sc-static-calls/NATIVE-INLINE-CR4-20261012.md)
repeats two setup failures: an old binding plugin and newer assembly plugin
share an incompatible catalog ABI and fail with LLVM “out of memory”; then
the scoped recipe omits canonical feature/table/source-ELF inputs. A coherent
frozen pair and complete environment compile all five selected originals.
WK subsequently retires its tool directory before a final guard replay.
Archived stages support ten exact NativeSet comparisons and four identical
protocol objects; a final full pipeline replay is not claimed. Raw failures,
dependency audit, snapshots and objects remain in
`results/sc-native-inline-cr4-20261012/`.

The [October 12 key-mutation comparison/CSV](../../../archive/experiments/sc-static-calls/KEY-MUTATIONS-20261012.md)
uses one shared, preserved include tree for both plugins. An earlier guessed
commit differed in three headers; bytewise checks identify all 196 headers and
the baseline source at committed `e674401a8818` before the final comparison.
The candidate changes only the tested pass source. Compressed sources and
controls remain in `results/sc-key-mutations-20261012/`; no KVM is claimed.

An archive that resolves omitted relative includes through the live checkout
has the same incomplete-dependency problem: [mixed archived/live headers](#partial-source-snapshot-mixed-headers)
produced real redefinitions. Keep the selected include graph together and
report cold preparation separately from Linux compilation or stock admission.

The [void-boundary check/CSV](../../../archive/experiments/sc-static-calls/NATIVE-VOID-20261012.md)
also pairs the current orchestrator with older WK plugins and stops at an
unknown loop-progress pass. Replaying WK's recorded lowering stages restores
the coherent recipe. The failed setup and selected-source results remain
in `results/sc-native-void-20261012/`; no whole-image round is repeated.

U's [late-assembly regression control](../../../archive/experiments/u-imports/late-asm-witnesses-20261012.md)
initially compiled the live test file with a frozen include directory. Its
quoted include resolved beside the test first, selecting the live header and
making the supposed old native variant pass. Copying the identical test into
each isolated tree restores the actual old failure/new success comparison.
Keep source files and their quoted includes in the same frozen include graph;
an `-I` option cannot override that first search location. The raw directory
also retains a native build begun before its setup finished; complete snapshot
mutations before starting dependent compiler commands.

The [counted-reader control/CSV](../../../experiments/v-verifier/BUFFER-READER-REGRESSIONS-20261012.md) also requires rebuilding every plugin that consumes a changed shared header: reusing an older lifting plugin reinserted the removed size tags and produced a real nullable-buffer rejection. A coherent frozen lifting/memory/type trio preserves probe-only reader inputs; the retained unbounded attempt then reaches the unchanged jump limit, while the explicitly bounded generic control verifies and matches separate native execution.
The original records below retain missing-header, layout and mixed-tree
failures; an unexplained retry remains unexplained.
The [ignored scalar return check/CSVs](../../../experiments/p-asm-files/discarded-native-result-20261014.md)
exposes a transitive-include dependency: the type plugin compiles the shared
source-prototype header, but the standalone extractor lacks Dwarf enum names.
Include `llvm/BinaryFormat/Dwarf.h` in that header itself. Both frozen consumers
then build; raw `results/p-discarded-native-result-20261014/` retains the failed
extractor build and successful paired builds. No verifier rule changes.

The [constant-formal check/CSVs](../../../experiments/p-asm-files/native-constant-formals-20261014.md)
repeats the mixed-header trap: a directory symlink followed by `../component_link`
reaches the old `parameter_debug.h`, while another include sees the modified
copy. Distinct files defeat `#pragma once` and redefine the inline helpers. Keep
directories real and link unchanged files individually; both frozen consumers
then build. Failed and repaired build logs remain under
`results/p-native-constant-formals-20261014/`; no live foreign headers enter the pair.


## What happened

The October 12 [mount-lookup prototype](../../../archive/experiments/proto/archive/loops/mount-lookup-verified-steps/analysis.md)
copied its controller and fixture header into the frozen tree but omitted
the controller's new `cases.h` include. LLVM emitted all three selected
objects; the static controller build then stopped with `cases.h file not found`,
return 1. No guest ran. Adding that header to the same snapshot list repairs
the dependency without using the live checkout as an include fallback.
Raw `results/proto-mount-lookup-verified-steps-20261012-01/control-build.log.gz`
retains the failure and the second attempt freezes the complete local include
graph. This is a preparation error, separate from source emission and stock
admission.

The [October 11 V type-cluster check/CSV](../../../experiments/v-verifier/TYPE-CLUSTER-PREREQUISITES-20261011.md)
repeats this dependency trap with environment inputs: frozen plugins alone
left cache assembly unlowered without WK's feature and assembly tables.
Binding the complete four-variable WK environment restores the five scoped
compilations. Both attempts remain in
`results/v-type-cluster-prerequisites-20261011.tar.gz`; no candidate, KVM run
or admission gain follows from this replay repair.

SC's 2026-10-10 [34b00807 host control](https://github.com/eunomia-bpf/ebpfos/commit/34b00807de487d19cadf1e92c2e9ab71965c60bf)
also reported invalid UTF-8/null bytes in `tools/lib/bpf/libbpf.h`, then aborted
Clang. Afterward the physical header matched the pinned kernel commit; retry
passed without a header change. The cause remains unresolved: this diagnostic
establishes neither source corruption nor a verifier rejection. Failed and
retry logs plus the header digest are in
`results/sc-registration-pairs-20261010.tar.gz`;
[analysis/CSV](../../../archive/experiments/sc-static-calls/REGISTRATION-PAIRS-20261010.md).

The whole [2026-10-06 snapshot report at e4ce6417](https://github.com/eunomia-bpf/ebpfos/blob/e4ce6417/archive/experiments/p-planner/SNAPSHOT-HEADERS.md) records cold preparation missing `asm_string_store.h`; the inventory snapshot also missed `koperation_result.h`. Full preparation then failed because flattened `subprograms.h` could not resolve `../debug_linkage.h`. The repair copied committed headers with their directory layout, compiled C++ sources separately and supplied native metadata overrides their own frozen revision's headers. Cold and reused-directory controls included deliberately invalid flattened headers and an older revision removing an optional header. Eighteen plugins and two metadata tools then prepared successfully. Raw: `results/p-frontier-20261006.tar.gz`. Its 90,009 native comparisons were host diagnostics; no new KVM or admission gain was claimed.

Earlier on October 6, [6e04ccb0](https://github.com/eunomia-bpf/ebpfos/commit/6e04ccb0873a6d6cce7035f410865dd5d9a642b5) repaired the same dependency omission in M2's frozen `080f2d11` preparation. It had stopped before cohort compilation because `component_link/parameter_debug.h` and `btf_storage_types.h` were absent. The [contemporary round record](https://github.com/eunomia-bpf/ebpfos/blob/6e04ccb0873a6d6cce7035f410865dd5d9a642b5/docs/history/m2-busybox-unified-rounds.md) retains both initial compiler failures and exact commands under `results/m2-unified-a402-20261006/` (later retained as `.tar.gz`). Conditional copies from the selected Git revision supplied the paths consumed by the flattened translation units, including both relative locations for `parameter_debug.h`; full tool preparation then succeeded. Older recipes predating the headers remained supported. Source pin 1,017/a402 and native metadata `498d8caf` stayed frozen; successful preparation supplied no function-level emission, admission or execution gain.

On 2026-10-10 a standalone C++ MC requirement query exposed a separate include-order dependency: `asm_inline_requirements.h` used `liftLocalMemoryBitUpdate` but relied on `x86_ir_pass.cpp` having already included `mc_bit_update.h`. Its direct include now makes the diagnostic usable independently. [Analysis/CSV](../../../experiments/p-asm-files/BATCH.md) cite `results/p-memory-xor-20261010.tar.gz`, `build-diagnose-before.log`, the successful build and 36 prefix controls. This was a host declaration error, not an incomplete archived header tree or a verifier verdict.

The recovered October 6 archive preserves the precise first layout failure: `before-layout-subprograms-build.log` source line 2 names `cold-unified/subprograms.h:9:10` and missing `../debug_linkage.h`. Its separate `unified-native-differential.log` lines 5–6 report 90,009 host comparisons, nine exclusions, two stack-pointer exclusions, LLVM verification and seven BPF code-generation cases. Those cells distinguish the repaired compiler preparation/control from any Linux cohort admission or guest execution. The recovery analysis says tool/image identity is unknown unless recovered in its CSV; artifact/member counts add no execution evidence. [Whole recovery analysis](../../../archive/history/data/p-frontier-20261006.tar.gz.md), [small source-coordinate CSV](../../../archive/history/data/p-frontier-20261006.tar.gz.001.csv). This workstream read the committed extract and created no new run.

The [2026-10-10 packed-result check/CSVs](../../../experiments/v-verifier/PACKED-CELL-BOUNDS-20261010.md)
repeats the relative-path failure: placing `constant_record_tables.h` directly
under `compiler-source/` cannot resolve `../debug_linkage.h`. The failed
build produces no plugin. Preserving the `componentizer/idioms` relationship
repairs preparation before the scoped stock and differential checks. Raw
`results/v-packed-cell-bounds-20261010.tar.gz` retains the failed snapshot
diagnostic and corrected source tree; canonical artifacts stay in place.

## Root cause

The [October24 entry refresh](../../../archive/experiments/p-asm-files/entry-check-abi-20261024/analysis.md) catches two include-order namespace resolutions and a stale scalar-normalizer call in current entry tools. Shared code-address lowering also omitted the representation marker required by its native ABI consumer, rejecting seven otherwise compatible callbacks. Fresh tool builds and paired emitted-object checks separate these integration errors from verifier failures and missing trace sites.

The report identifies incomplete dependency capture and a changed include-path meaning. Inference: warm-build residue made snapshot validity depend on earlier work rather than the selected compiler revision.

The M2 repair confirms that pinning the translation units alone missed their compiler includes. Its conditional copies are revision-aware dependency handling; the observed failure precedes compilation of Linux functions. [Actual preparation patch](https://github.com/eunomia-bpf/ebpfos/commit/6e04ccb0873a6d6cce7035f410865dd5d9a642b5).

The 2026-10-11 FS-base descriptor build accidentally used default GCC/pahole instead of WK's LLVM 18/global-function pahole recipe. Its representative family executed, but the scoped original hub lost per-CPU type bindings, so that compiler result cannot stand in for WK. The LLVM rebuild of the shared kernel then consumed another workstream's unfinished Makefile entry and failed on `BPF_PROG_TYPE_EBPFOS_COMPONENT`. Building the pinned kernel plus the owned descriptor patch in a private source directory avoids mixing either toolchains or concurrent source edits. Raw commands, both failed preparations and frozen patch: `results/p-fsbase-20261011.tar.gz`; [analysis/CSV](../../../experiments/p-asm-files/BATCH.md). No foreign source was changed to make the build pass. The descriptor plugin also needs libbpf headers and the shared library: the canonical static archive has non-PIC TLS relocations and cannot link into this shared plugin. Both failed binding build logs remain in that archive. A subsequent `git apply` in the nested snapshot returned zero but skipped paths relative to the enclosing repository: the built image still lacked both descriptors. Copying the three files from committed kernel `600dcfda3` into the snapshot fixes this preparation error; `frozen-source-correction.json` and the failed family/scoped outputs retain it. The missing definitions were not evidence of LTO stripping.

## Options and trade-offs

Building from the live tree avoids snapshot maintenance but can mix concurrent revisions. Flat copying is cheap and breaks relative includes or precedence. Preserving small committed compiler inputs and their layout costs preparation effort while keeping real source semantics and stock-verifier inputs stable. Clean or poisoned-directory controls catch this observed bug; copying canonical IR, BTF or images is unnecessary and prohibited by disk policy. This is infrastructure repair with no product runtime or performance claim.

For the M2 recipe, requiring later headers unconditionally would break older frozen revisions. Copying a header when it exists in the selected revision costs a small Git lookup and retains the original include contract. Resolving it through the live checkout is simpler but mixes implementations. These are orchestration choices: the [repair](https://github.com/eunomia-bpf/ebpfos/commit/6e04ccb0873a6d6cce7035f410865dd5d9a642b5) copied committed files and did not parse or rewrite source or IR. Successful preparation still needs separate source emission, unchanged stock verification and execution measurements.

## Decision and rule location

The [implementation disk policy](../../implementation.md) forbids canonical copies. [Design Compilation](../../design.md) assigns product compilation to C++ LLVM/libbpf. Snapshot dependencies belong in the orchestration, not duplicated repository rules.

M2's [recorded decision](https://github.com/eunomia-bpf/ebpfos/blob/6e04ccb0873a6d6cce7035f410865dd5d9a642b5/docs/history/m2-busybox-unified-rounds.md) preserved the original recipe and recorded preparation separately from function outcomes. That distinction fits current [Design Measurement](../../design.md); the retired unified native route receives no end-state admission credit.

## Notice it early

Prepare once in an empty directory and once after switching frozen revisions. Check which physical headers are consumed, including relative includes and obsolete files in the build root, before running a cohort.

Retain the first missing-header diagnostic and the selected revision's include paths. Check a recipe predating optional headers as well as the current cold preparation, as required by the two revisions supported in the [M2 repair](https://github.com/eunomia-bpf/ebpfos/commit/6e04ccb0873a6d6cce7035f410865dd5d9a642b5).

## PX3 live kernel-header recurrence, 2026-10-10

A native bootstrap fixture initially linked its kernel source files to the
shared checkout. During a follow-up build, Clang 18 reported an invalid suffix
on the `BPF_OBJ_NAME_LEN` integer and aborted in `kernel/sysctl.o`; the source
shown for that macro expansion was `_u64 offset;` rather than its definition.
The checkout then had concurrent edits to the BPF UAPI and internal headers,
verifier and loader source. This is consistent with a compiler reading a file
that changed after its tokens/offsets were recorded; the final edited header
alone does not reproduce that transient input. Raw host diagnostics and the
compiler-generated reproducer are retained in
`results/px3-bootstrap-before-scheduler-20261010-05/`. No KVM ran in that attempt.
[Analysis](../../../experiments/proto/archive/native-abi/bootstrap-before-scheduler/analysis.md),
[host verdict and bootstrap records](../../../experiments/proto/archive/native-abi/bootstrap-before-scheduler/key-data.csv).

The repair reads those seven observed mutable source files from the selected
kernel commit into the fixture's own overlay, retaining their include layout
and archiving the small source set. Other native source remains linked in
place. It changes neither the shared kernel checkout nor verifier semantics,
and copies no canonical IR, BTF or images. This stabilizes the observed inputs;
it is not a general clean-tree gate, source-identity proof or bootstrap result.

The recurrence is published in [4f71f2ed](https://github.com/eunomia-bpf/ebpfos/commit/4f71f2edb5da292b4c6b06c95ae9898aca1f86d2). The transient-input explanation is an inference supported by the malformed source expansion and concurrent edits; a final header comparison alone does not establish the exact race. Preserving the seven small observed inputs costs preparation effort and avoids that live dependency without changing Linux behavior or stock analysis. Expanding this into a universal clean-checkout gate would not address the observed relative-path and mutable-input bugs more precisely. The [prototype analysis](../../../experiments/proto/archive/native-abi/bootstrap-before-scheduler/analysis.md) explicitly leaves other native source live and makes no claim that all inputs were frozen.

## Frozen reader interface recurrence, 2026-10-10

The retained WK `162136` unit reader rejects the newly introduced
`--linker-map` option before compilation. Passing current preparation options
to every frozen compiler would break later stock/image comparisons. WK now
records the map as an actual preparation input and sends the option only to
current readers or snapshots that recorded it. Older snapshots keep their
original interface; this is orchestration compatibility, not verifier
permission. Host controls reproduce the old refusal and check old, fresh and
new snapshot selection. [Analysis/CSV](../../../experiments/v-verifier/LINKER-DATA-ALIASES-20261010.md)
and `results/v-linker-data-aliases-20261010.tar.gz` retain that evidence.

## Related lessons

[Verifier bootstrap clock dependency](../../../archive/lessons/bootstrap-verifier-clock-dependency.md), [measurement identity drift](../../../archive/lessons/measurement-identity-drift.md), [offline evidence reuse](../../../archive/lessons/offline-cache-validity.md), [concurrent explicit-path work](../lessons.md#process).


## partial-source-snapshot-mixed-headers

### A partial compiler snapshot mixed two copies of its headers

A compiler snapshot that captures one directory while resolving its relative dependencies through the live checkout is not a self-contained baseline. It can mix two copies of the same headers, failing compilation before a comparison can test either LLVM or the proposed lowering.

#### What happened

On 2026-10-10 [23a0c901](https://github.com/eunomia-bpf/ebpfos/commit/23a0c901) recorded the port-I/O baseline failure.
A baseline build archived only `tools/componentizer/plan/`, then resolved
its relative `../idioms/` includes through the live checkout. Those headers
included the live `../plan/` again. `#pragma once` sees distinct files, so
LLVM compilation failed with 17 redefinitions in `koperation_binding.h` and
`koperation_emitter.h`. This was a source-snapshot error, not an LLVM ABI
change. Archiving the enclosing `tools/componentizer/` tree restored one
copy of each included header and built the baseline plugin.

LLVM 18.1.3 built the scoped plugins. The final [assembly analysis and 89-row CSV](../../../experiments/p-asm-files/BATCH.md) compare old/new MC rules with matching L1 BTF; this host build repair establishes neither a stock admission nor a guest execution by itself. The final family comparison has its separate measured scope.

#### Root cause

Relative includes crossed from archived `plan/` into live `idioms/`, then back into live `plan/`. Header inclusion guards apply to the distinct file identities, so the repeated definitions were real. The before/after build logs and larger-tree repair support this diagnosis; no LLVM ABI change was isolated.

#### Options and trade-offs

Archiving the enclosing compiler source tree keeps the actual relative dependency graph together at modest source-storage/build effort. Archiving only one directory is cheaper and produced the mixed-header failure. Reusing live dependencies avoids copying but cannot serve as that historical baseline when they differ. Flattening or rewriting includes adds maintenance and changes the build recipe unnecessarily. No canonical IR/BTF/image copy is needed. These choices affect experiment effort and trustworthy attribution, leaving Linux semantics, unchanged stock checks and runtime performance intact; they fit [Design P2/P9/Measurement](../../design.md). A host baseline build remains diagnostic evidence.

#### Decision and rule location

Evidence: `results/p-port-io-20261010.tar.gz` contains
`build-baseline.log`, `build-baseline-linked.log` and the scoped compiler
comparison; [analysis/CSV](../../../experiments/p-asm-files/BATCH.md). Relative
include dependencies belong to a compiler snapshot just as shared libraries
belong to a frozen executable. This adds no product check or runtime gate.

[Design Measurement](../../design.md) specifies matched source/compiler comparisons. The repaired snapshot contains compiler source, not duplicate canonical assets.

#### Notice it early

Follow every relative include before choosing the snapshot root. Inspect actual resolved header paths when a frozen baseline reports redefinitions, and distinguish archived from live file identities. Retain both failed and corrected build logs rather than attributing a pre-experiment failure to the measured compiler rule.

#### Related lessons

[Frozen header layout](frozen-compiler-header-layout.md), [current baseline](../../../archive/lessons/current-baseline-before-candidate.md), [compiler artifact races](../../../archive/lessons/shared-build-output-races.md), [failed producer retention](../../../archive/lessons/failed-producer-object-retention.md).

## Pinned UAPI include path, 2026-10-10

The libbpf C field-authority binder initially selected the host's linux/bpf.h
when the include list omitted kernel/tools/include/uapi. Clang then diagnosed
bpf_ebpfos_field_access as incomplete; kernel/tools/include alone does not
select the pinned UAPI. The corrected compile explicitly selects the submodule's
UAPI, passes -Wall -Wextra -Werror, and its eight host binding controls pass.
[Commands, scope and evidence](../../../archive/experiments/u-imports/typed-store-landing-20261010.md);
raw authority-header-mismatch.log. This is a host build fact, not admission.

Splitting the private program type out of the same control also initially
left two cases in btf.c (context validation and kfunc-hook selection). The
product object build reported undeclared BPF_PROG_TYPE_EBPFOS_COMPONENT before
any new guest. Both cases now belong to the execution-fixture patch; the
product object rebuild and git apply --check succeed. The retained
product-object-build.log distinguishes this fixture-split failure from a
verifier verdict; product-object-build-final.log records the correction.

## C loader source recurrence, 2026-10-11

WK's watcher hashed `.cpp` and `.h` but omitted the new libbpf C adapter.
A focused host comparison changes only that `.c` file: the old recipe's key
is unchanged, while the repaired recipe changes. C compilation also records
its transitive headers before caching. This prevents stale loading behavior
from surviving a source edit; it adds no verifier gate or execution claim.
[Control/CSV and compiler-to-loader replay](../../../archive/experiments/u-imports/load-authority-20261011.md).

## Retained WK binaries versus build logs, 2026-10-11

The focused cache-control check initially followed symlinks into a retired WK
build. Restoring `build/*.gz` then produced an invalid ELF header: those files
contain command logs, while `compiler/*.gz` contains the recorded binaries.
Restoring the latter admitted both selected original global functions.
[Analysis/CSV](../../../experiments/p-asm-files/BATCH.md) cite
`results/p-cache-control-20261011.tar.gz`: `missing-frozen-plugins-*`,
`invalid-restored-plugins-*`, final `compile/` and `kvm/`. Both failed attempts
ended before source lowering; neither is a compiler or verifier rejection.
The unit-reader build also needed the libbpf include paths already used by WK;
the omitted-header failure and corrected command remain in the same archive.

The [unsigned-MUL check/CSV](../../../experiments/p-asm-files/unsigned-multiply-20261011.md)
repeats the build-log mistake on WK `175901`: `build/sections.so.gz` is a
command receipt, not ELF. The reproduced host failure is retained in
`results/p-unsigned-multiply-20261011/scoped/mistaken-build-receipt.log.gz`;
the corrected replay restores the actual compiler hashes from WK's blob
store. It reproduces the original MUL refusal and then compiles the repaired
body. This materialization failure supplies no compiler or KVM verdict.

## Deleted run-tool links, 2026-10-11

U's focused CPU check linked tools from WK's completed `002309Z` build; WK
retention then removed that directory. `focused-final.log` records the dangling
link failure in `results/u-percpu-symbols-20261011/`. U retained small derived
tools from the new frozen build, recording every replacement hash in
`focused-dependency-recovery.json`. [Analysis](../../../archive/experiments/u-imports/percpu-symbols-20261011.md).
Canonical inputs stayed in place; this mixed tool cohort supports focused
control outcomes, not an unchanged-cohort causal admission delta.

## Failed build left an old plugin, 2026-10-11

[U's atomic rule control](../../../archive/experiments/u-imports/atomic-retry-20261011.md)
initially placed its explicit DWARF include after the definitions using it.
Five declaration errors prevented compilation; the older plugin remained and
the later scalar-domain refusal failed on that stale binary. These host attempts
ran no guest. Corrected includes and checked builds into the new replay directory
precede all 25 recorded passing controls and KVM loads. Commands, plugin hashes
and `attempt-notes.json.gz` remain in `results/u-atomic-retry-20261011/`.
A failed build must prevent dependent execution; an existing output file is
not evidence that the intended source compiled.

## Narrow-exchange binding include recurrence, 2026-10-11

P's narrow-exchange binding plugin initially omitted the pinned libbpf include
paths and failed on `bpf/btf.h`. The checked build stopped before generation
or KVM; adding the same `kernel/tools/lib` and `kernel/tools/include` paths
used by WK built the frozen plugin. [Analysis/CSV](../../../experiments/p-asm-files/narrow-exchange-contract-20261011.md)
cites `results/p-narrow-exchange-contract-20261011/`: the initial and corrected
`compiler-build-1*.log` and exact command files. This repeats the existing
include-path trap and is a host build repair, separately from guest results.

During the same check, WK retired its completed per-unit `rows/` before P's
final reload. The initial failed lookup ran no lowering or guest. P reused
the two already retained input bitcodes and their SHA256/name records, checked
against the earlier capture; frozen stages and compiler binaries were unchanged.
Raw `scoped-final.log` and `scoped-final-recovered.log` retain the failure and
completed two-body check. This repeats the deleted-run-dependency problem;
the full WK inventory and compact compile flags remain separate graph inputs.

## GS arithmetic build/helper recurrence, 2026-10-11

The [GS arithmetic control/CSVs](../../../archive/experiments/u-imports/percpu-arithmetic-20261011.md)
first used default GCC/pahole 1.25 in an LLVM build directory. Its image lost
per-CPU VAR bindings; the compiler reported zero matching source layouts.
Restoring the recorded config (`758a32380d2a`) and LLVM 18/pahole 1.31 recipe
restored bindings before KVM. Raw failed recipe/config and compiler logs are
in `results/u-percpu-arithmetic-20261011/`; none of those host refusals is a
verifier result. The successful candidate identity is separately extracted.

The [merged container image/CSV](../../../experiments/v-verifier/CONTAINER-IMAGE-20261012.md) repeats the pahole-version mismatch: the reused LLVM build initially has `CONFIG_PAHOLE_VERSION=125`, so it cannot satisfy WK's canonical configuration check. Rebuilding with the existing pahole 1.31 binary gives zero configuration differences. The settled committed source includes the offset rule and twenty native FUNC prototypes; 2,048 fresh separate-native pairs match and invalid offset/type callers reject. Earlier build diagnostics are retained separately; this supplies no original callback admission or native-import execution coverage.

A reused map-loader binary also carried a C authority helper built before
the existing final-name decoder: its object lacks `__wk_btf_`, whereas the
source and current helper contain it. It dropped both accounting globals'
authority rows, and the verifier correctly rejected their first CPU stores.
Rebuilding the loader with the current helper restores the user-accounting
admission; guest accounting still rejects until its distinct joined-source
write destinations are retained. All six loads and helper identities are in
the adjacent CSVs. Reusing a directory or a recent source file does not
identify the compiled helper actually linked into a measurement binary.

## Source-control snapshot recurrence, 2026-10-11

SC's [stored-value analysis/CSV](../../../archive/experiments/sc-static-calls/STORED-CODE-20261011.md)
retains `results/sc-stored-code-20261011/indirect-controls.log`: the frozen
suite stopped because its existing `masked_store.ll` input was omitted.
Adding the repository's LLVM IR/JSON controls completes the source snapshot;
`indirect-controls-retry.log` records the passing retry. No canonical input
was copied, and the failed attempt is not a completed compiler-suite result.

## Paired source normalization and clone control, 2026-10-11

SC's [scalar callback analysis/CSV](../../../archive/experiments/sc-static-calls/SCALAR-CALLBACKS-20261011.md)
found concurrent varargs/unit-reader edits between snapshots. Preserve their
first versions, normalize both to the same unrelated source, then rebuild the
baseline before comparing; the final pair differs only in four SC paths.
The publication control also first called LLVM 18's filtered `CloneModule`
without its required `ValueToValueMapTy` argument. The failed build stopped
before execution; the corrected three-argument overload passes. Snapshot data,
`control-final-build.log` and passing retries remain in the cited raw archive.

## Snapshot normalization during controls, 2026-10-11

SC's first per-CPU effect pair included unfinished foreign footprint-reader
extensions. Although shared by both arms, those extensions changed which
source operations the rule could consume: 43 scoped writes versus 42 with
committed headers. Preserve the first pair, normalize unrelated dependencies
to a named committed tree, then build/run the final pair. Replacing the
snapshot directory while its indirect suite was compiling also caused the
observed missing `asm_vector_state.h` failure. Finish normalization before
starting dependent controls and keep the active snapshot intact. The fresh
suite passes 51 groups; the interrupted suite is not counted as successful.
[Analysis/CSV](../../../archive/experiments/sc-static-calls/CPU-WRITE-EFFECTS-20261011.md)
cites initial/final snapshots and logs in
`results/sc-cpu-write-effects-20261011.tar.gz`. Neither failure ran a guest.

## Shared inline helpers across LLVM plugins, 2026-10-11

V's [stored-address analysis/CSV](../../../experiments/v-verifier/STORED-ADDRESS-ABI-20261011.md)
retains a plugin-order control. The old type plugin and new argument plugin
both exported weak `pointerRepresentationStorage` symbols. Loading the old
type plugin first produced zero address rewrites; reversing their order
rewrote the same saved input. A single-plugin host pass therefore did not
validate the mixed pipeline. Rebuilding both consumers from the same frozen
headers restored the intended focused comparison; WK's next full build must
consume the committed headers. No verifier rule or budget changed.

## Pinned libbpf header recurrence, 2026-10-11

The [SC native-contract pair/CSV](../../../archive/experiments/sc-static-calls/NATIVE-CALL-CONTRACTS-20261011.md)
first captured the directly included public libbpf headers but omitted their
`libbpf_version.h` dependency. Both query builds and the plugin stopped before
producing binaries. Copying the pinned kernel's complete public header set
preserves their relative includes; the final frozen builds and existing
compiler controls pass. The initial standalone graph build also needed
`llvm::StringRef` after moving the comparison out of `ImageTypes`' namespace
imports. Failed preparation records remain under
`results/sc-native-call-contracts-20261011.tar.gz`; no canonical input was
copied and no KVM claim is made.

## Retired target and sibling ownership headers, 2026-10-11

The [U core readback/CSV](../../../archive/experiments/u-imports/percpu-core-readback-20261011.md) first encountered a dangling old private `units` symlink (exit 127). Rebuilding a consistent `tools/componentizer` snapshot then failed the linker on `../../ownership/btf_model.h`. Capturing the existing sibling ownership directory, and compiling its implementation from that snapshot, repairs the one failed tool without rerunning successful builds. The five selected originals compile and reach actual KVM open/load verdicts, with zero admissions. Compressed failed build, symlink record, fixed recipe and snapshot are retained in `results/u-percpu-core-readback-20261011/`. Preserve sibling include layout and durable tool binaries; retained source alone does not keep a symlink target alive.

On 2026-10-12 WK retired its completed temporary build while V was checking
two selected functions. V retained those small derived units and restored
the same frozen plugins from WK's compressed compiler artifacts, rather than
copying canonical IR, BTF or images. The missing-unit/plugin attempts and
restored checks are retained in `results/v-definition-parameters-20261012/raw.tar.gz`;
[analysis/CSV](../../../experiments/v-verifier/DEFINITION-PARAMETERS-20261012.md).
Shared temporary paths are disposable; completed raw compiler snapshots
supply the scoped diagnostic's dependencies.

RT reproduced this on 2026-10-12 when WK archived its completed directory
between two loading attempts. `rt-loaded-exports-20261012-02` stops on the
missing identity file, before any guest. The runners now restore only the
selected compiler tools from either the directory or a single streaming read
of its retained archive. The final loading pair uses the same WK recipe and
matches 16,384 source calls, with canonical inputs read in place.
[Analysis/CSV](../../../archive/experiments/rt-component-runtime/loaded-analysis.md)
distinguishes this preparation failure from the preceding host observer build
failure and completed KVM measurements.

## Moved image without its library companion, 2026-10-12

The [WK descriptor refresh/CSV](../../../archive/history/wk-runs/wk-20261012T030425Z-guest-refresh.md) first stops before a new run because the published image has no sibling `source/tools/lib/bpf/libbpf.a`. The existing refresh helper validates configuration and selects the image, but the source-key reader still needs that L1 field-access library. The known L1 archive’s seven checked source/header files match the new pin, which changes no libbpf files. Linking this actual archive at the companion path repairs both full and scoped readers without copying canonical inputs; the actual archive remains in the loader’s hashed recipe. Initial failure, stopped old preparation and fresh descriptor identity are retained. A moved image alone does not carry all compiler/loader dependencies.

## Frozen result decoder during recovery, 2026-10-12

The [WK controller recovery/CSV](../../../archive/history/wk-runs/wk-20261012T032234Z-controller-recovery.md) found a missing companion tool at replay rather than build time. Normal KVM loading passes its frozen `result-codec` to the result decoder, but serial recovery omitted it. Completed zstd streams therefore raised a ValueError and were skipped, reporting zero recovered serial records. Supplying the same checkpoint decoder reproduces the saved decompressed batch bytes and all 128 complete triplets; old gzip remains compatible and nine corrupt streams reject. The running continuation independently restored 11,532 exact cached triplets, so those loads are not repeated. A compiler snapshot includes the result transport decoder needed to read its own output; a completed handshake alone cannot decode an unsupported stream. This is host recovery plumbing, with unchanged guest configuration and verifier limits, not a new admission or an established cause for the controller's disappearance.

The same recovery then encountered `81.log-33554432.json`, retained by the loader’s earlier log-capacity attempt. Serial replay must select final numeric load IDs rather than converting every JSON basename to an integer. The full-resume host regression preserves a final named admission despite an auxiliary earlier failure, with zero re-verification calls. Its initial assertion asked a mocked publisher for an unwritten file; the corrected assertion checks the actual published row argument. Both diagnostic attempts remain in the linked raw evidence. These are transport records, not additional verifier budgets or final verdicts.

The [recovered-record overlap inventory/CSV](../../../archive/history/wk-runs/wk-20261012T032234Z-recovered-record-overlap.md) finds that replay deduplicated its in-memory verdicts but wrote whole decoded batches, retaining 465 overlapping captures in eight rebuilt archives. Of 102 byte-different duplicates, none adds a named global admission beyond the selected first capture. Preserve original serials/archives and project only newly selected complete triplets, so the final raw audit sees each load ID once without losing a measured admission. The two-batch host regression covers overlap and log-attempt names together; its first expanded fixture kept a one-function prefix and was corrected to select both units. This concerns snapshot/replay transport, not compiler or verifier semantics.

The [October 12 sized-buffer scoped check](../../../experiments/v-verifier/BUFFER-CONTRACT-20261012.md) fails at import before compilation: its committed snapshot omitted the runner’s `tools/kvm_guest.py` dependency. Capture that small committed module in its original relative layout; do not import a live foreign copy. Seven host snapshot/cache tests pass after the repair; the failed WK analysis/CSV records no KVM verdict.

The [WK snapshot retry control/CSV](../../../archive/history/wk-runs/wk-20261012T032234Z-hub-snapshot-retry.md) finds the same missing dependency in three watcher scopes. The capture repair was pushed, but the watcher skipped `hub_sources.py` changes, leaving those failed measurements queued. Include source-capture and guest-lifecycle dependencies in pushed-event selection; preserve the queue when restarting the idle watcher. Eighteen host tests pass, including the actual old filter's empty selection and repaired selection of both dependencies. No compiler or KVM verdict comes from this host control.

The [pinned-image companion-tool control/CSV](../../../archive/history/wk-runs/wk-typed-store-image-e538a77cc-link-threads.md) omits the real build's PAHOLE override during a Kbuild linker diagnostic. Kconfig discovery switches CONFIG_PAHOLE_VERSION from 131 to system version 125; the configuration assertion stops. Retain the failed control and both configurations, restore the complete tool recipe and compare configuration bytes again. The corrected control restores canonical bytes exactly and accepts the intended linker option. The unused refresh request is withdrawn for a same-pin rebuild; no candidate KVM or verifier result follows from these host controls.

The same sized-buffer retry repeats the missing companion `source/tools/lib/bpf/libbpf.a` path before compilation. Its existing private source tree is linked into that layout and its matching libbpf is built; the next scoped recipe hashes the actual archive. [Failed attempt/CSV](../../../archive/history/wk-runs/wk-hubs-20261012T080200452958Z.md); [preparation log and key CSV](../../../experiments/v-verifier/BUFFER-CONTRACT-20261012.md).

The sized-buffer driver’s next [retry/CSV](../../../experiments/v-verifier/BUFFER-CONTRACT-20261012.md) receives no actual-image BTF environment, so it emits unchanged callers and correctly reuses five old verdicts. Forward the consumed environment at invocation and retain its BTF input in direct-unit preparation dependencies; twenty host tests cover forwarding and changed-capability cache misses. This repairs measurement plumbing, not a callee verdict.

The October 12 [buffer suffix control/CSV](../../../experiments/v-verifier/BUFFER-SUFFIX-20261012.md) overlays a live Kbuild file onto an archived kernel base and requests a newer per-CPU object absent from that archive. Reconstructing the archived Kbuild file plus the single new object repairs the dependency; the pinned pahole invocation restores the canonical configuration. Failed and corrected build logs remain in `results/v-buffer-stos-20261012/`; no canonical IR/BTF/image is copied. The first differential also references WK’s retired temporary plugin before KVM; a small retained plugin with its actual hash repairs that dependency.

The same [suffix scope/CSV](../../../experiments/v-verifier/BUFFER-SUFFIX-20261012.md) completes five KVM loads and publishes the audited analysis/CSV, then imports a newer cleanup helper from an older frozen retention module. The ImportError occurs after publication, not verification. Preserve the compressed raw payload and consume the published triplets; repeating KVM would not repair the Python API mismatch. The retained controller log records the exact frozen path and failure.

The [CR0/CR4 check/CSV](../../../experiments/p-asm-files/control-writes-20261012.md) first overlaid the live opcode-data header into the retained compiler tree, importing V's `buffer_stos_data.h` include without its dependency. The generator and inline compiler stopped before execution. Restoring that tree's exact base header plus the two new opcode rows, finishing all header mutations, and rebuilding the plugins repaired preparation. The trap-helper diagnostic also selected an older standalone file lifter; rebuilding it from the final snapshot restored all six controls. The cold live-source build additionally needs the kernel libbpf include directory and linked libbpf library; omitting them stopped at `bpf/btf.h` before plugin creation. With those dependencies, all nine controls pass and family executable/event sections match the loaded frozen object exactly. Failed and corrected logs remain in `results/p-control-writes-20261012/`; neither preparation failure is a verifier rejection.

The [IDTR check/CSV](../../../experiments/p-asm-files/idtr-20261012.md) repeats the
mixed-header trap with V's `buffer_mov_data.h`: retain the frozen cohort by
excluding its include and emitter together, then compare published-source
family bytes independently. `generator-registration.log` retains both failed
host attempts. The private native oracle also needed `linux/sched.h` for
`migrate_disable`/`migrate_enable`; `linux/preempt.h` alone produced undeclared
function errors in `image-build.log`, repaired in `image-build-retry.log`.

The [copy register control/CSV](../../../experiments/v-verifier/REGISTER-COPY-20261012.md)
repeats snapshot mixing through ELF symbol interposition. Loading an older
assembly plugin beside the new memory plugin selects the older exported inline
`lowerBufferMovWindows`; `LD_DEBUG=bindings` records the new plugin binding to
the old object. No new windows are selected in that mixed diagnostic. The new
memory plugin alone selects eight, as do both plugins rebuilt from the same
headers; 8,192 separate-native KVM pairs match. Retain the binding trace in
`results/v-copy-roles-20261012/integer-cursors.tar.gz`; plugin load success does
not establish that its newly built helper executed.

LIVE's November3 Native-fact reuse control repeats this mixed-DSO failure:
a current `types.so` beside frozen Source7 `subprograms.so` crashes through
`btf__type_by_id` and forwarded-argument description. Rebuilding the existing
five-plugin types bundle against matching headers removes the crash without
replacing frozen Source7 tools. Raw setup and coherent baseline/candidate
receipts are in `results/live-scope/scoped-rung1/native-facts-reuse/`; actual
body import and JIT export succeed, while standalone userspace-JIT execution
still fails identically in both arms. That later execution-context failure
is separate from plugin coherence. The subsequent existing Native49 syscall
control supplies real kernel context addresses and passes in both arms; see
the mechanism analysis for the execution receipts. No original read guard
was relaxed.

The [October 12 scoped header readback/CSV](../../../archive/history/wk-runs/wk-20261012T115821Z-hub-build-header-readback.md) repeats the dependency trap at a published commit boundary: `5edbfcd28` consumes `asm_runtime_sites.h` before that header is committed. The exact committed snapshot correctly fails Clang dependency scanning; later `57a8cdd98` supplies the header. Preserve the incomplete measurement and test the later revision separately, rather than borrowing an uncommitted or later file into an earlier identity. The raw host scan retains the missing-file diagnostic; no code generation or KVM verdict follows.

The [hub retry controls/CSV](../../../archive/history/wk-runs/wk-20261012T115821Z-hub-retry-controls.md) record 8 incomplete publications for the same immutable missing-header revision after newer scopes complete. A completed current scope supersedes older retry work without converting those historical failures to completed verdicts. `CalledProcessError` text omits captured tool output; retain stdout/stderr in the published failure and raw trace so the missing-header cause is visible. Thirty-one host controls preserve failed history, new failures and real guest refreshes.

The [copy-nullability scoped retry/CSV](../../../experiments/v-verifier/COPY-NULLABILITY-20261012.md) repeats the absent companion libbpf path on U’s retained image. Its build-tool archive already contains the L1 field-access API; seven source/header files match the committed image source. Pass that archive through the existing `EBPFOS_LIBBPF_ARCHIVE` override instead of rebuilding the SDK or copying canonical inputs. The missing-path attempt has no completed measurement; the actual archive remains in WK’s hashed loader recipe.

The [copy-nullability recipe readback/CSV](../../../experiments/v-verifier/COPY-NULLABILITY-20261012.md) finds a live scoped controller requesting `ebpfos-image-nonnull-source` from an older committed plugin. The exact historical scope fails before measurement with `unknown pass name`; current code cannot define an archived tool’s pass recipe. Consume the frozen runner’s recipe hook, or its exact literal command for older revisions. Eleven host tests and real old/transition commit readbacks retain the correct two pass lists; the initial ambiguity control also remains compressed. No historical plugin is replaced or borrowed from a newer revision.

[RT's reactivation handover](../../../archive/experiments/rt-component-runtime/reactivation-analysis.md)
first stops before building when its retained RT input directory is compacted.
The outer archive contains `compiler-record.json.gz` and a nested `work.tar.gz`,
while the old fallback recognizes only WK's `identity.json.gz` and individual
compressed plugins. The restore helper now reads the retained RT metadata,
streams that nested work archive and extracts only the required compiler tools;
it reads the selected source as a small retained member. The retry completes
separate native/eBPF KVM with the same recorded compiler and pinned image.
The failed host attempt remains distinct from execution. No canonical input
or whole work tree is restored.

RT's [kfunc publication comparison/CSVs](../../../archive/experiments/rt-component-runtime/kfunc-analysis.md)
initially used host UAPI headers for its controller and failed to compile the
L1 component flag (`rt-kfunc-link-20261012-01`, no guest). The corrected include
path uses the project UAPI. The later ABI override is rebuilt from committed
`f24fac1f7` with its relative include tree, preserving real kfunc pointer
returns; the remaining compiler tools are streamed from the retained archive.

The [BusyBox accounting comparison/CSVs](../../../archive/experiments/rt-component-runtime/vm-analysis.md)
repeats dependency and environment failures. `unit_types.h` depended on its
caller including Dwarf constants; it now includes that header itself. The
fixture's config header was included after compiler types, suppressing pointer
tags, and default signed `char` differed from Linux's unsigned convention.
Strict source comparison refuses these actual descriptions. Config first and
`-funsigned-char` preserve the source contract; complete preprocessed kernel
declarations stay compressed with the experiment. No source annotation is
omitted to force compatibility.

The October 12 [native-window differential/CSVs](../../../archive/experiments/sc-static-calls/NATIVE-USER-WINDOW-20261012.md)
builds its external oracle module against isolated original source and
generated headers. The first host attempt still lacks
`tools/objtool/objtool` and exits 2 before any guest. Referencing the existing
matching build tool repairs the module build without changing either image
or configuration. Failed and successful build logs remain compressed under
`results/sc-native-user-window-20261012/`; a generated-header snapshot alone
is not a complete external-module build environment.

## Container-contract recurrence, 2026-10-12

[Container argument controls/CSV](../../../experiments/v-verifier/CONTAINER-ARGUMENTS-20261012.md) initially froze a live implementation with a not-yet-published `inlineSources` header and failed compilation. The successful snapshot archives the complete committed componentizer at `b6e3c547e`, then overlays only the owned changes. The six upstream BPF selftest cases also needed the SDK's `BPF_NO_KFUNC_PROTOTYPES` switch to avoid stale generated kfunc declarations; their successful frontend compile is not a selftest execution. Failed and corrected logs remain in `results/v-container-20261012/host-and-source.tar.gz`.

The [original container scoped check/CSV](../../../experiments/v-verifier/CONTAINER-SCOPED-20261012.md) repeats that recipe mismatch: the live runner asks older WK plugins for `ebpfos-source-loop-progress`, which they lack. Replaying the actual `wk-20261012T212637Z` lowering stages emits all five selected original callbacks. This host correction supplies no original KVM admission or whole-image gain; failed and corrected commands remain compressed in `results/v-container-scope-20261012/`.

RT's [independently loaded layouts/CSVs](../../../archive/experiments/rt-component-runtime/loaded-layout-analysis.md)
repeat the archive trap for selected source providers. Host run 02 tried a
completed run's direct `work.tar.gz` after it had been packed inside its outer
results archive. The shared orchestration reader now streams either form and
restores only the named allocator providers/native references; no complete work
tree or canonical input is unpacked. Runs 03/04 and the effect-only regression
complete separate KVM comparisons with the retained compiler and source bodies.
Run 01 separately records the authored runtime file's missing errno include,
fixed by including its actual dependency; neither setup failure ran a guest.

The [independently loaded accounting comparison/CSVs](../../../archive/experiments/rt-component-runtime/vm-loaded-analysis.md)
find another header-order recurrence: the generic loader's tools UAPI include
path precedes actual kernel declarations in its new entry's preprocessing.
`BITS_PER_LONG` and page-flag definitions fail in host run
`rt-vm-loaded-20261012-01`, before any guest. Kernel preprocessing now uses the
configured kernel include order; runtime/controller compilation keeps the
project UAPI. Complete preprocessed entry declarations are retained, and
`rt-vm-loaded-20261013-02` plus the allocator layout regression pass separate
KVM. No type annotation or verifier behavior changes to cover the mismatch.


## Parallel baseline and control snapshots, 2026-10-13

[The immutable-callback check/CSVs](../../../archive/experiments/sc-static-calls/IMMUTABLE-CALLBACKS-20261013.md)
initially reused a source tree while replacing its modified header with the
baseline. The concurrent control build saw a missing `immutableLoad` method
alongside three C++ type errors. A later attempt emitted null-character
warnings and crashed, although the retained final source contains no NUL;
that crash's precise mechanism is unestablished. Separate baseline/modified
trees and an untouched final snapshot pass the complete host suite and paired
KVM checks. Keep each source snapshot immutable for the entire build and
check, rather than restoring one header around a concurrent compiler. Raw
attempts and stable source trees are retained in
`results/sc-immutable-callbacks-20261013/host-checks.tar.gz`.

## Replay only the saved command in a Kbuild command file, 2026-10-13

The [APIC source-emission check/CSVs](../../../experiments/p-asm-files/native-busybox-ipi-20261013.md)
initially parsed the complete `.cmd` file as shell arguments, passing dependency
records and literal newlines to Clang. Emission returned 1 before any body was
produced. Use the first `savedcmd_... :=` assignment, preserving its shell
quoting and Make pound expansion, as the existing image-relink helper does.
The corrected emission returns 0. Exact failed/corrected arguments and stderr:
`results/p-native-busybox-ipi-20261013/initial-source-emission-command.json.gz`
and adjacent compressed logs. This is a diagnostic replay repair, not a new
compiler or admission gate.


## Separate generated BTF outputs for paired controls, 2026-10-13

The [constant-record check/CSV](../../../archive/experiments/sc-static-calls/CONSTANT-RECORD-EFFECTS-20261013.md) initially omits `binding.h` from its selected-file snapshot and returns 1 at compilation. Two later control executables share one fixture path and its generated BTF files; one reports `cannot parse source BTF: -5`, so that paired launch supplies no control verdict. A complete committed include tree and separate output directories repair the setup; the isolated old control fails the intended positive and the final compiler suite passes. Raw attempts remain in `results/sc-constant-record-effects-20261013/`.

## Retired binaries during a scoped check, 2026-10-13

The [BusyBox status conversion/CSV](../../../experiments/p-asm-files/native-status-shifts-20261013.md)
starts after WK's recorded `140427Z` directory retires. Rather than mixing live
compiler headers with an old recipe, it recovers 24 exact recorded binary hashes
from retained runs and rebuilds the missing assembly plugin from recorded
`cc99036a`, with the full relative include tree. Source/canonical paired checks
then finish; no identical rebuilt-binary or whole-image result is claimed.
The initial missing-tool paths and cross-filesystem hard-link attempt stop
before compilation. Owned links stay on the repository filesystem, and the
controller's actual tool directory is checked before retry. Evidence and
source snapshots remain compressed under
`results/p-native-segment-callers-20261013/`.

The [static candidate-reference check/CSV](../../../archive/experiments/sc-static-calls/STATIC-TARGET-REFERENCES-20261013.md)
first moves a baseline control outside its include tree; its relative native
header then fails to resolve (build return 1). Explicit paths within the frozen
tree repair the diagnostic. The completed old compiler control returns 1
because its static target dictionary is absent; candidate controls pass. These
are separate build and behavioral failures, retained in
`results/sc-static-target-references-20261013/`, with no KVM result.

The [optional instruction-buffer repair/CSV](../../../experiments/v-verifier/OPTIONAL-INSTRUCTION-BUFFERS-20261013.md)
loses WK's temporary `184705Z` compiler directory between its initial scoped
check and candidate construction. The missing loop-counts plugin stops before
compilation/KVM. Restore the exact other plugins from the already-retained
`results/v-read-before-loop-20261013/compiler-artifacts.tar.gz`, retaining the
owned candidate driver/type plugin and existing canonical inputs in place.
The completed baseline/candidate receipts and actual restored artifacts are
compressed in `results/v-console-regression-20261013/`; final measured ELFs
match rebuilt outputs. This repairs a tool lifetime failure, not a verifier
rejection, and does not require another whole-image build.

The [private integer-state repair/CSV](../../../experiments/v-verifier/PRIVATE-INTEGER-STATE-20261013.md)
initially overlays a shared header containing another workstream's uncommitted include
onto an archived tree; the missing relative header stops compilation. The final
frozen candidate removes only those foreign additions in its private snapshot
and tests the owned patch. Live shared additions remain intact. After U commits them, the merged build
retains all four loaded ELFs and the executed reader ELF exactly.
The failed build and complete selected source/tool snapshots stay compressed
in `results/v-private-integer-state-20261013/`.

The [complete BusyBox loop group](../../../archive/experiments/u-imports/busybox-loop-group-20261014/analysis.md) repeats the fixture-path trap: the frozen compiler test script resolves its root inside the snapshot, but that tree omitted bounded_loop_source.c and nested_loop_source.c. The failed host setup remains recorded; the corrected test uses the unchanged repository fixtures. Retain those fixture inputs with the compiler snapshot as well as its relative headers. All33 source controls and the existing callback suite then pass; the setup failure is not a kernel rejection.

The October 14 [native-boundary audit/CSV](../../../experiments/v-verifier/NATIVE-POINTER-BOUNDARY-20261014.md) also catches a moving-checkout snapshot: parser captured before WK's repair plus tests captured afterwards gives one failure in each of two 75-test host runs. Read both from one immutable commit; all 75 then pass. The failed/coherent logs remain compressed in `results/v-native-pointer-boundary-20261014/`. Capture tests with their implementation, as well as headers with their compiler.

## Python pipeline shadowed frozen native ABI check, 2026-10-14

The [native ABI caller check/CSVs](../../../experiments/p-asm-files/native-physical-abi-20261014.md)
imports a definition-subsetting helper from the live checkout; that import
prepends the live whole-kernel Python directory. The next lowering therefore
uses a new `ebpfos-source-loop-iterators` pass with WK's older frozen plugin,
producing an unknown-pass stop. Those are tooling failures, not source or
verifier verdicts. Restore the frozen Python directory before importing the
pipeline and repeat the complete 22-caller scope. The frozen recipe yields
12 compilations; raw keeps the mixed attempt separately. Relative C++ headers
alone do not freeze dynamically imported Python helpers.

## Frozen cache audit API recurrence, 2026-10-14

The [WK prepared batch/CSVs](../../../archive/history/wk-runs/wk-busybox-prepared-20261014T082624Z/analysis.md)
completes 128 real KVM loads, then its host audit calls `Cache.get`, which the
frozen `e88632190` cache module does not provide. Using that module's
`read_packed_record` replays the saved triplets: 128 exact receipts and 26 named
own-body admissions, with zero additional guest loads or compiler calls.
`initial-driver-error.log.gz` and `audit-recovery.log.gz` in
`results/wk-busybox-prepared-20261014T082624Z/` retain both attempts. Recovery
must use the snapshot's reader API; a post-load host exception does not erase
measured verdicts or justify repeating KVM. Guest configuration, verifier
limits and parent run inputs remain unchanged.

## Selected prepared input retirement, 2026-10-14

The [native forwarding check/CSV](../../../experiments/v-verifier/NATIVE-FORWARDING-REGRESSIONS-20261014.md) loses the older WK prepared file between its four-function readback and complete selected extraction. The failed extraction stays in the compressed checks archive; the next extraction uses WK's current prepared input in place, with both arms sharing that exact input. A separate caller-authority readback uses the wrong owned directory after compilation; repairing the path loads the fourteen saved objects without another compile. Neither setup failure is a verifier verdict. Freeze and record the selected input actually consumed, and recover completed work before repeating it. Raw: `results/v-native-forwarding-regressions-20261014/`.


## Root members in retained work archives, October 14

[RT's VMA protection layout analysis/CSVs](../../../archive/experiments/rt-component-runtime/protection-layout-analysis.md)
finds a basename collision while comparing earlier generated migrations.
`work/prior-vma/generated.c` silently replaces `work/generated.c` in the
signal archive; a separately ordered root schema survives, so the report
compares different components. Select exact `work/<requested-name>` members
for direct and nested work archives; diagnostic/guest copies cannot satisfy
missing roots. The corrected signal member equals its top-level compressed
output and the regenerated output. Direct/nested duplicate-name and missing-
root host controls pass. Initial and corrected reports remain retained;
this is an artifact-selection correction, with no new execution or compiler
identity claim for earlier runs.

## Retained compiler bundles need their full archive prefix, October 14

The [real BusyBox entry switch/CSVs](../../../archive/experiments/rt-component-runtime/rseq-entry/switch-analysis.md)
recovers the preceding source and runtime compilers after shared cleanup
retires their original build directories. Both bundles contain identically
named plugins with different contents. Flattening by basename, or accepting
a diagnostic nested member, can silently select the wrong compiler. The
retained reader now matches the exact work/compiler or work/runtime-compiler
prefix, preserving separate recorded lowering recipes. Host controls exercise
both namespaces, nested archives and missing-root refusals; a fresh KVM
loading regression passes with the original component executable unchanged.
The image build also retains its executed thin-link recipe and uses an
explicit available pahole1.31 after a retired encoder path stops preparation.
These are recovery and reporting fixes, not new execution identities or gates.

## Final-liveness replay repeats the mixed-header trap, October 14

The [SC 24-body replay/CSV](../../../archive/experiments/sc-static-calls/FINAL-INITIALIZER-LIVENESS-20261014.md) initially puts the current `btf_type_pass.cpp` into a preceding compiler snapshot; its newer `btf_debug_types.h` include is absent and compilation fails before checking a body. The corrected pair changes only the liveness rule in the complete frozen snapshot. A separate complete current `git archive` with the three owned overlays also builds. Failed command, both coherent sources, build results and scoped commands are retained under `results/sc-global-read-regressions-20261014b/`. The failed build supplies no compilation, KVM or admission evidence.

The October15 [early native-contract diagnostic/CSV](../../../experiments/v-verifier/NATIVE-CONTRACTS-BEFORE-READS-20261015.md) initially copies shared uncommitted object-publication code into a host screen; a later diagnostic call exposes its changed helper arity. Replacing tracked source from a fixed git archive reproduces all67 screen outcomes. Only that pinned source plus the saved added-pass patch enters the KVM comparison; the mixed snapshot and failed host builds remain as diagnostics.

## Native image recovery preserves header and export versions, October 15

[RT's original signal-entry switch/CSVs](../../../archive/experiments/rt-component-runtime/native-entry/pending-link-analysis.md) recovers39 missing members from a1046-member native thin archive. Compact relocated member ordinals differ from original exporter ordinals: the first recovery supplies timekeeping for an event object and the linker refuses duplicate symbols. Replaying the recorded relocation map and prior export composition recovers the actual providers. Recompiling those older objects with current BPF headers then produces conflicting x86_pmu BTF graphs; the unchanged prototype resolver refuses EEXIST. Their recorded e6c841aa0 header version restores strict linking while the four newer L1 replacement objects remain. No BTF ambiguity check is weakened.

The same relink changes numeric BTF IDs and exposes older reports' fixed authority comparisons and attachment numbers. Reports now accept the fresh same-image source comparison and use libbpf descriptions of the executed image for target IDs, retaining exact comparisons and the older measured defaults. The metadata command runs after the guests without changing any BPF execution;103 new signal checks and the existing109-check historical report both pass. Compressed source commands, failures, ready image and39 recovered objects remain under results/rt-pending-entry-image-20261015-01/; the pushed step build is retired. This is a recurrence of the existing snapshot problem, not another rule or a new verifier permission.

The [native nullable-result comparison/CSVs](../../../experiments/p-asm-files/native-nullable-results-20261015.md)
recurs when the live shared pass includes another workstream's unfinished method while
its snapshot header is committed. The initial build fails at
`hasFunctionArgumentContracts`; the final pair starts from one complete committed
archive and applies only its own include and import hunk. Both builds and relative
source trees remain in `results/p-native-nullable-results-20261015/compiler-and-checks.tar.gz`.

V's [context-contract scope/CSV](../../../experiments/v-verifier/CONTEXT-ARGUMENT-CONTRACTS-20261015.md) repeats two snapshot boundaries: omitting WK's captured native-inline module aborts preparation, and applying a live shared-file diff to a committed snapshot can import a foreign include whose header is uncommitted. The completed138-load scope uses the hash-matched native-inline input and a clean25490598d plus owned patch. Its separate current-source build restores the committed C++ file before applying only the owned argument-check hunk;25 object/65 forwarding controls pass. Exact cached program prefixes survive retirement of WK's scratch tree. Failed diagnostics stay compressed beside the completed evidence.

The October15 [scheduler native-forwarding class/CSVs](../../../experiments/p-asm-files/native-source-forwarding-20261015.md) repeats the live-orchestrator/frozen-plugin mismatch: the current optimizer recipe requested kernel-globals.so, absent from WK’s frozen 43aef4705 tools. The rejected host attempt remains under results/p-scheduler-native-forwarding-20261015/incompatible-pipeline-*. Replaying the exact 43aef4705 pipeline gives the final 24 new compilations. WK retired its scheduler tools during the scoped check; the same-pin VFS binaries were retained before its retirement, while selected source cuts were already saved. Canonical full IR/BTF/images stayed borrowed in place.

The [native checked-provider class/CSVs](../../../experiments/p-asm-files/native-checked-class-20261015.md) exposes an archive boundary: Linux initcall ordering keys counters inside each original member. Aggregating1,010 IR units first silently retains198 of281 initcalls, dropping rootfs and producing a boot failure. The relinker now accepts a separate original-member initcall archive; a two-unit equal-counter control reproduces the loss and the corrected image boots in KVM. The same replay initially copied a script without its relative prepare_global_vars.cpp and mixed a new checked guard with an older header set; complete pinned relative inputs restore preparation. A source-class replay against the older snapshot crashes at a null debug location already handled in SC8b70e36a6; its failed trace remains diagnostic. Probe controls must also run after guard initialization: level7s gives7/7, while an earlier level7 valid target was correctly refused before initialization. No verifier semantics changed.


## Native metadata headers differed from the execution image, 2026-10-15

The [typed scalar call prototype](../../../archive/experiments/proto/archive/native-abi/link-call-directions/analysis.md) initially loads its verified functions but refuses publication: current headers read three functions and zero function-info records from the historical image. Its BTF places the count at byte1152. The C++ libbpf layout tool reads that existing image in place and emits five metadata offsets used only at publication; it copies neither canonical BTF nor code. Both failed guests and the diagnostic are retained, and no failed target executes. Matching the compiler snapshot does not by itself match native metadata layouts in a different execution image.

The [scheduler matching-image check/CSVs](../../../archive/experiments/sc-static-calls/SCHEDULER-MATCHING-IMAGE-20261015.md)
recurs in P's frozen checked-call pass: its copy still dereferences an empty
`dbg.value`, before the committed fix in8b70e36a6. The current complete source
snapshot lowers all152 calls and52 addresses across the159-function scope
against the real provider image without an LLVM failure. Fourteen address
uses retain separate type refusals; rebuilding the compiler does not repair
them. The failed provider trace and current commands remain compressed in
`results/sc-matching-scheduler-20261015/`; no new KVM verdict is claimed.

The [indexed native provider replay/CSVs](../../../experiments/p-asm-files/native-indexed-class-20261015.md) repeats the relative-tool dependency trap: copying prepare_global_vars.cpp alone omits its newly included global_storage_views.h, so preparation fails. A complete committed tools snapshot supplies the dependency. Replaying the representative with an added llc -O0 also reaches a missing-unique-FUNC refusal; the recorded default llc command restores its prototype in the final link. Both refused attempts remain in results/p-native-indexed-class-20261015/. The final image preserves all272 complete registered prototype graphs and executes the existing class PoC. No resolver check is relaxed; the original archive member is replaced when rebuilding the guard, so both its code and initcall appear once.

The [header-only assembly-prototype class/CSVs](../../../experiments/p-asm-files/native-context-assembly-20261015.md) separates incremental type retention from existing inline bodies in a retained machine image. A complete tools snapshot plus owned overlays restores the original configured include paths: a live foreign source-path rewrite had pointed the resolver at a deliberately partial source view lacking tools/include/linux/btf_ids.h. The first inline capture also omitted the retained recipe’s linux/mm.h, asm/tlb.h and original fpu/legacy.h includes. Replaying those inputs and retaining only new header declarations in a separate type-only object builds the final image; all5,807 previous prototype graphs match. The selected caller check initially omitted EBPFOS_NATIVE_INLINE_IR and refused before importing; supplying the same retained inline input on both arms yields the10-to11 checked-call comparison. Failed attempts remain compressed beside the final KVM registry and CSVs.

## Runtime L1 image recurrence, October 15

The [expanded entry run](../../../experiments/rt-live/matching-analysis.md) could
emit against WK's native image but could not load its entry programs: that
image lacked the current replacement/update substrate. Replaying saved native
commands against a frozen source first kept absolute include paths into the
older source tree (`BPF_TRACE_REPLACE` was undeclared). Remap that source root
in all saved arguments, retaining generated headers in the original build.
Preserve a bare `-I` as a separate flag; treating it as an attached relative
include produced an unused input path instead of an include directory.

Rebuilding only four BPF objects then booted but faulted in
`bpf_compute_scc` on the first manager load. Its graph-analysis object still
used the old `bpf_verifier_env` layout. Pinning headers alone is insufficient:
rebuild the native objects whose saved dependencies name changed headers.
This image has 321 such owners; 320 explicit replacements plus the two
registration objects regenerated by the linker form the final build. The
latter must use the selected declaration list, rather than being overwritten
by an object compiled against the source default. Additional relative source
headers are frozen from the same revision until the dependency set stops
growing. There is no verifier check or budget change.

Use the complete original archive-member path when selecting replacements:
`/kernel/ptrace.o` also matches `arch/x86/kernel/ptrace.o`. The saved native
commands, failed guest, full dependency list and repaired KVM measurements
remain under `results/rt-live-matching-image-20261015-01/` and the cited entry
runs. A faulted guest supplies no admission or execution credit; retain it and
repair the image before rerunning. This native L1 rebuild is separate from
WK's sole whole-image eBPF batch.


The October15 [typed-memory replay](../../../experiments/v-verifier/TYPED-MEMORY-REGRESSIONS-20261015.md) hit the same snapshot mismatch at pass registration: a newer lowering recipe requested ebpfos-checked-loop-backedges from an older frozen loop plugin, which refused the unknown pass. The failed host attempt is retained; the corrected comparison freezes one supporting plugin for both arms and records every actual binary. This failure is neither a compiler-body rejection nor KVM evidence.

The [owning-unit ABI replay/CSVs](../../../experiments/p-asm-files/native-owner-generation-20261015.md)
freezes componentizer sources but initially omits the runner’s tools/kvm_guest.py
sibling, causing ModuleNotFoundError before KVM. A reused fixture path also
contains the last negative input, not the earlier positive driver’s source.
Freeze the selected existing positive family and the complete runner dependency
before launch. The corrected unique guest completes4096 result/store pairs
with no differences; the two stopped host preparations remain in
results/p-native-owner-generation-20261015/. Neither receives guest credit.

## Matching the execution helper archive, October15

The [native-object-demand evidence/CSVs](../../../experiments/v-verifier/NATIVE-OBJECT-DEMAND-20261015.md) retains a failed differential linked against the older October1 libbpf: the loader rejects before instruction analysis (`fd4 is not pointing to valid bpf_map`). Relinking the same helper against the measured image’s October12 archive clears that setup stop; failed attempts earn no control credit. The initial C++ build also records LLVM18’s `Argument::removeAttr` accepting AttrKind, not a string; use `Function::removeParamAttr(index, name)` for the string attribute.

The 2026-10-15 [scheduler arithmetic fixture](../../../archive/experiments/proto/archive/performance/sched-cputime-body-cost/analysis.md) first omits normal component/sleepable flags, then prepares two source-write rows while linking the generic canonical libbpf archive. Native-boundary denial, early EINVAL and missing field authority are separate failures. The same image/objects/table load with the image's matching libbpf archive and COMPONENT|SLEEPABLE preparation; no verifier or authority row changes. A successful prepare callback is not evidence that load metadata reached the kernel correctly. A verbose log buffer then returns ENOSPC before exposing the inlined optimization's real1,000,001-instruction refusal; statistics-only logging reveals that unchanged-limit result. Keep loader ABI failures distinct from source-body proof failures. Raw `results/proto-sched-cputime-body-cost-20261015-01/`, final16-native/17-compiled.


The October15 [trace scalar class/CSVs](../../../experiments/v-verifier/ESCAPING-RECORD-SCALARS-20261015.md) initially mistook WK's compressed build-command records for ELF tools and its native-set record for a definition. Those paths retain diagnostics, not the products. Final preparation freezes actual ELF tools from WK134004's completed build, records each SHA, and borrows the real checked native definition and image. Invalid-ELF/definition attempts remain compressed with the successful source/receipt reproduction in results/v-trace-record-views-20261015/; none supplies KVM credit.

The [structure-storage alias comparison/CSVs](../../../archive/experiments/u-imports/storage-aliases-20261015/analysis.md) again finds a sparse retained source tree unsuitable as a replacement for every configured header owner. The first relink lacks linux/btf_ids.h; the next old resolver lacks --preserve-ids; boot-header preparation then lacks the original complete include tree. Keep those attempts and use the current tracked ID resolver with complete retained header owners and the unchanged native machine object. Exact BTF, native function graphs, allocated bytes/addresses and fresh KVM controls establish the corrected comparison; preparation failures supply no load verdict.

The [common native boundary publication/CSVs](../../../experiments/p-asm-files/native-common-catalog-20261015.md)
records a shared-checkout recurrence: SC committed a fixed packet ABI while a
publication check copied only the caller/header files into the older image
snapshot. The host compiler refused the absent fixed-layout member before any
image or execution used that mixture. Restoring the frozen dependency set passes
231 controls; a separate complete c95a0869 snapshot passes253 controls. The
executed image and later host layout keep separate identities.
Raw: results/p-native-common-catalog-20261015/controls-publish.log.gz and
host-snapshot-scope.json.gz.


The SC scheduler reference diagnostic's initial instrumentation preparation
assumed exact method-closing whitespace and asserted before writing source.
A following newline-separated build still ran the previous diagnostic. Preserve
that failed preparation and build as diagnostic, then locate the method boundary
and run preparation/build sequentially. The final instrumented reader reproduces
all32 original match verdicts. Evidence: `results/sc-reference-graphs-20261015/`
and [class report](../../../archive/experiments/sc-static-calls/SCHEDULER-REFERENCE-GRAPHS-20261015.md).


The [shared compiled-import proof/CSVs](../../../archive/experiments/sc-static-calls/COMPILED-CODE-ABI-20261015.md) initially failed its standalone build because the moved helper dereferenced Module with only its forward declaration available. Include llvm/IR/Module.h in the shared header itself. The linker also needs the repository's existing kernel/tools/lib and kernel/tools/include roots for libbpf declarations. Frozen final builds and both initial failures remain in `results/sc-compiled-abi-20261015/`.

The October15 [composed native storage refresh/CSV](../../../archive/experiments/u-imports/composed-storage-20261015/analysis.md) reapplies the existing C++ VAR-alias rule to a later common image whose encoder output was stale. All156 eligible VAR targets normalize without renumbering types or changing prototypes/code/data;26 KVM loads recover the two remaining rwlock admissions, retain eleven positives and lose zero. Retained-BTF relinking now consumes that actual input directly, instead of first depending on a pruned DWARF encoder whose output would be unused. Seven host controls preserve fresh encoding/error behavior and retained idempotence. A final clean-source rebuild reproduces both complete image files; unrelated shared helper symlink work stays excluded. One existing registry group replaces the older fourteen-group accounting assumption. No runtime execution or cost is inferred.


The [SC full indirect-class check/CSVs](../../../archive/experiments/sc-static-calls/IMAGE-CHECKED-CLASS-20261015.md)
initially freezes componentizer sources and the L1 type header but omits
kernel/tools/lib/bpf, so its class-control build stops at bpf/btf.h. Add the
matching committed kernel tools/lib/bpf and tools/include trees to the frozen
relative layout. Failed preparation stays beside the completed355-control and
1,542-pair host comparison in results/sc-image-call-class-20261015/; it supplies
no LLVM transformation, KVM or admission credit.


SC storage-callback preparation, 2026-10-15: the tracked native type comparator
is kernel/ebpfos/checked_dispatch_types.h inside the kernel checkout, not
include/linux/ebpfos_checked_dispatch_types.h. The rejected archive and corrected
frozen header readback are retained in `results/sc-signature-groups-20261015/`;
[analysis/CSVs](../../../archive/experiments/sc-static-calls/IMAGE-STORAGE-CALL-TYPES-20261015.md).

The [October15 bulk register ABI and merged-image check/CSVs](../../../experiments/p-asm-files/native-register-class-20261015.md) repeats the snapshot trap: a fresh allocation tool read from moving HEAD was paired with an older frozen header, and a relocated linker first lacked its sibling prototype-capture C file. Capture the whole helper closure from one explicit commit; the consistent `fd1f78c98` tool/header pair resumes from the completed machine object. The older resumer also requires retained BTF, whereas the committed resumer supports fresh BTF on that object. Stopped commands remain in `results/p-native-register-class-20261015/`; final7,218-entry registration and all7,165 prior graphs/tags pass. A metadata reader initially ran while the same definition was being rewritten; its Clang crash is retained without causal attribution, and the final comparison uses a private immutable definition and temporary directory.

The [October16 typed-writer compiler check](../../../archive/experiments/u-imports/typed-memory-writers-20261016/analysis.md) repeats the relative-dependency trap for the product linker: archiving componentizer alone omits tools/ownership/btf_model.h, and linking only link.cpp omits the existing BtfModel/readJson implementation. Capture the ownership headers and btf_model.cpp from the same source base and use the normal linker build recipe before comparing behavior. Both final product-linker arms then compile and reproduce all five actual source bodies; the failed setup is not a compiler admission result.


The [October16 scheduler transport check](../../../archive/experiments/sc-static-calls/SCHEDULER-POINTER-TRANSPORT-20261016.md)
first copied a shared live BTF pass containing another workstream's record-alias
method into older frozen headers; Clang correctly reports the missing method.
Reconstruct only the owned hunks on the frozen source. Test a separately
labelled complete alias overlay identically in both composition arms. The
first standalone audit also required llvm/IR/Module.h, beyond the IR reader's
forward declaration. Failed builds stay in `results/sc-callcast-20261016/`.

The [October 16 per-CPU image build](../../../archive/experiments/p-asm-files/cpu-instances-20261016/analysis.md) finds two retired predecessor paths: the register image no longer has its temporary initcall-order script, and U's published raw image has been removed. The resumption uses the retained packet image's script (validated against current initcall symbols) and the published register image's storage BTF instead. All 7,218 prior prototypes/tags and 234 per-CPU symbol locations remain equal. The failed paths and corrected link receipts are in `results/p-cpu-instances-20261016/image-build-{01,03,04}/`; absent predecessor files are setup failures, not KVM or verifier verdicts.

The [October16 scheduler BTF repair/CSVs](../../../archive/experiments/u-imports/scheduler-btf-finalization-20261016/analysis.md) catches two more mixed snapshots. Copying a live shared type pass imports an unfinished transport-header hook, so the frozen candidate cannot build; overlay only the owned duplicate-identity hunk on the old archive. Later, a current relocation test is compiled with an older relocation header and five unrelated controls fail. Rebuild that tool and its full relative header set from one committed archive, then apply only the owned changes. The final54 controls pass. The unsuccessful compiler-only candidate remains a separate withdrawn diagnostic; only the final producer/image-link comparison supplies the reported admissions.


The [October16 consuming-cell check/CSVs](../../../archive/experiments/sc-static-calls/IMAGE-STORED-CALLBACK-TYPES-20261016.md)
first imports a setup script merely to reuse its command runner, which also
re-extracts HEAD over the candidate header. The apparent candidate and failed
positive controls were therefore baseline diagnostics. Separate one-time
snapshot preparation from the runner, compare the exact before/after header
hashes, then rebuild both arms. No gain is attributed to those initial runs.
The standalone context reader also needs llvm/IR/ModuleSlotTracker.h rather
than its forward declaration; both failures and corrected recipes are retained.

The October 16 native-call-witness replay borrowed a completed WK build that was retired during the check. The first later rebuild consequently lost its `bpf/btf.h` include root. Rebuilding the same archived compiler sources with the repository kernel tools headers completed the three-root replay; exact failed/corrected commands are retained under `results/p-native-call-witness-20261016/`. [Replay evidence](../../../archive/experiments/p-asm-files/native-call-witness-20261016/analysis.md).

The call-transport follow-up also confirms that the archived build recipe must retain the standalone linker's `-fexceptions` override after `llvm-config-18 --cxxflags`, which supplies `-fno-exceptions`. Omitting that existing product flag rejects its `throw`/`try` code before the control runs; the corrected build and72 host controls pass. Failed/corrected commands: `results/p-native-call-transport-20261016/`. [Evidence](../../../archive/experiments/p-asm-files/native-call-transport-20261016/analysis.md). The [SC80-function missing-binding check/CSVs](../../../archive/experiments/sc-static-calls/NATIVE-BINDING-GROUP-20261016.md) repeats this omission;the corrected frozen build and9 transport/diagnostic controls pass. Its retained SCH core archive uses `units/ID.bc.gz`,while fair/rt/deadline use `inputs/ID.bc`:choose the actual archive member and validate the manifest SHA before consuming a unit. Both failed preparations are recorded under `results/sc-native-records-20261016/`;all80 final image-link refusals remain unchanged.


The [Oct16 SC record-ABI check](../../../archive/experiments/sc-static-calls/SOURCE-RECORD-EXPANSION-20261016.md)
first failed while copying a frozen tree: `tools/include/linux/pci_ids.h` was a
symlink whose `include/linux/pci_ids.h` target had not been archived. Include
that target from the same frozen kernel commit and preserve header symlinks
when copying source-only compiler snapshots. This preparation failure is
retained; no canonical IR, BTF or image is copied.

The [October16 native union-storage inspection/CSVs](../../../archive/experiments/u-imports/native-union-storage-20261016/analysis.md) first includes libdw (and its system elf.h macros) before LLVM's ELFObjectFile.h, so macros such as ET_LOOS expand inside LLVM's enum declarations and Clang rejects the diagnostic helper. The product tools' frozen dependency order was unaffected. Removing the helper's unused native-allocation include completes the same inspection. Retain the failed build separately from the successful source/native type comparison; this header-order failure says nothing about a storage binding or verifier result.

The [October16 literal-format image/CSVs](../../../archive/experiments/p-asm-files/native-literal-words-20261016/analysis.md)
repeats the resumer trap with omitted `global_storage_views.h`, `finalize_btf.h`
and the parent `btf_image.h`. Freezing the committed local headers and parent
include layout fixes tool preparation; the final native image registers7,355
IDs in KVM. All three incomplete snapshots remain compressed in the cited raw;
none is counted as a compiler/verifier refusal or execution result.


The [Oct16 frontend-input default check/CSVs](../../../archive/experiments/sc-static-calls/SOURCE-TYPES-DEFAULT-20261016.md) finds a non-code dependency omitted by the source-suffix snapshot: optional frontend JSON was wired into the runner but absent from fresh captures, so the old runner selected0 proof records. Capture the consumed small input alongside its Python module, resolve it from that module rather than a controller's reassigned repository ROOT, and include its bytes in the watcher. The matching source-BTF candidate selects all8 existing records;27 host controls retain historical replay absence and exclude stale bundled BTF facts. This is input delivery evidence, not new original-function compilation or KVM admission.


The October16 [bulk scalar-load replay](../../../archive/experiments/p-asm-files/native-field-bulk-20261016/analysis.md) repeats initcall counter drift when rebuilding only native metadata: seven new registrations move `ebpfos_native_init` from counter7767 to7774. Reusing the preceding selector script lets Linux and a userspace ABI family run while native registration never runs. Regenerating all281 selectors from the new thin archive with `retained_order` restores the native initializer; the first guest remains a diagnostic, not registration evidence. Its raw dmesg, selector diff and corrected guest are retained under `results/p-native-field-bulk-20261016/`.

The October16 [WK bitfield-image preparation/CSV](../../../archive/history/wk-runs/wk-btf-finalized-bitfield-image-20261016T1015Z.md) repeats the incomplete subtree snapshot: archiving only `native_set` omits sibling `btf_image.h`. The failed host relink remains compressed; restoring the complete same-pin componentizer tree lets the unchanged native machine object relink. A four-CPU/4-GiB KVM boot registers all7,370 IDs and matches guest/ELF BTF. The host comparison preserves24,616 existing FUNC graphs/tags; the remaining registration initializer changes its generated counter name, retaining signed-int32(void), not the reader's first guessed void(void). Three logging functions lose only ordinary dev/fmt parameter labels; their types, declaration tags and verifier-recognized argument suffixes stay unchanged. Both incorrect host-reader assumptions are retained as diagnostics, not verifier failures. The initial tool-returned assertion summaries are recorded explicitly rather than presented as independently saved stderr. This adds no per-function admission or runtime replacement credit.


The October16 [erased callback check](../../../archive/experiments/p-asm-files/native-erased-callbacks-20261016/analysis.md) also needs the runtime helper's top-level `tools/kvm_guest.py`, beyond the complete componentizer subtree. Its absence causes an import failure before any guest. Capturing that companion repairs the launch; final KVM output remains distinct from this setup failure.

The [word-capture comparison/CSVs](../../../archive/experiments/u-imports/runtime-word-storage-20261016/analysis.md) repeats mixed snapshot content: copying the live header after archiving dependencies captured an unrelated concurrent block with an intermediate C++ type error. Reconstruct the owned edit on the archived header itself and compare its exact hunk before building. The failed compiler stderr is retained separately; the corrected before/after sources differ only in the capture guard. All35 real-source LLVM modules remain byte-identical; no failed build supplies measurement credit.

EV's [native-policy oracle/CSV](../../../experiments/eval/usefulness/native-oracle-analysis.md)
copies only native_set and btf-prefixed files from the frozen image package.
Native aggregation and objtool finish, but append_static_vars.cpp cannot
include its sibling ../scalar_storage_expression.h. The helper compilation
stops before image completion; it is not a verifier failure. Restore the
complete frozen package at its original relative paths and reuse the completed
native aggregate through the existing machine-object mode. Both final native
images then boot and pass the bounded record/COW differential; no partial
image is counted and no new source snapshot is mixed in. Initial commands,
compiler output and the retained-aggregate resumption remain under
results/ev-eval-20261016-17/initial-build/ and the parent run directory.

The [October16 scheduler provider/entry audit](../../../archive/experiments/sch-file-link/body-providers-20261016/analysis.md) repeats the incomplete LLVM reader include: IRReader supplies only a forward declaration of Module. Include llvm/IR/Module.h in the diagnostic itself before using getFunction or destroying its unique_ptr; the corrected build reads all42 emitted entry contracts. This host setup failure supplies no verifier or linking credit.

The [October16 linked-argument check/CSVs](../../../archive/experiments/u-imports/linked-object-arguments-20261016/analysis.md) repeats the orchestration omission: archiving the componentizer and WK source without tools/kvm_guest.py stops the first scoped preparation at import. Restore that helper from the same pin and include it in the archive recipe; preserve the failed host log separately. The corrected three27-load KVM arms keep one coherent compiler/image/environment per comparison, and only final product-pass objects receive rule credit. The common rule advances2 roots without admission or loss; all27 Linux text sections stay identical, while one synthetic load-entry section changes.


The [October16 destructive-dispatch host check](../../../experiments/p-asm-files/native-destructive-dispatch-20261016/analysis.md) initially omitted checked_dispatch_types.h from the archived source subset. The shell continued after that failure and prematurely pushed the first kernel optimization. Restore the exact pinned sibling header and rerun all392 plain guard pairs, seven destructive controls and the OOM refusal before parent publication; retain the initial failure separately. An earlier successful build cannot validate a changed header/source unit.


The [SC final-link producer repair/CSVs](../../../archive/experiments/sc-static-calls/FINAL-LINK-STORAGE-20261016.md) catches a shared-file snapshot race:copying the live relinker captured an in-flight wrapper calling --relocate-storage while its archived C++ completer lacked that mode. The native link completed,but packaging stopped with2. Freeze shared files from one committed parent plus the owned hunk,as for publication,rather than copying neighboring live changes. The corrected rebuild and exact booted-BTF reproduction pass;the mixed wrapper and failed commands remain under results/sc-datasec-final-20261016/. Diagnostic readers also take explicit output paths:an after-reader initially reused the before CSV filename;both unchanged inputs were re-extracted before publication.

## Rebuilt C owners also need current initcall selectors, 2026-10-16

The [PP file-constructor refresh](../../../archive/experiments/pp-process-versions/factory-analysis.md)
repeats the initcall trap after deleting one unnecessary C statement. The owner
compiles and the native image links, but its selector still names line486 while
the object emits line485. The four-byte pp_init record lands outside the actual
level-seven initcall range. Native KVM then stops at the diagnostic device open,
before any PP workload; the compiled arm is unexecuted. Raw image and guest:
`results/pp-factory-image-20261016-03/`, `results/pp-factory-20261016-02/`.

Regenerate the small archive and Linux initcall-order script from the rebuilt
objects before machine linking, even when no registration source was edited.
The corrected script selects the actual line485 record. The report extracts
both ELF symbol positions and their initialization ranges; this diagnoses the
missing initialization without adding a runtime identity or publication gate.
Frozen headers, service objects and old raw output remain unchanged.

The [source-discovery preparation](../../../archive/experiments/pp-process-versions/owner-analysis.md)
also repeats the local-header omission: its first copied include set lacks
`field_policy.h`, so the retained C invocation stops before producing LLVM.
Restore that unchanged header from the same prior image, retain the failed
invocation, and compile the complete unit with its frozen configured headers.
The integrated image path already copies this dependency and now archives the
factory bitcode, dependency file and relative C++ projection-reader header.


## Explicit new tools in an older snapshot, October17

The [SCH compiler-handoff check](../../../archive/experiments/sch-file-link/compiler-tools-20261017/analysis.md) finds that iterating only old artifact names silently drops an explicitly requested later `bpf-codegen`; the real selector falls back to `llc-18`. Restore the union of saved and explicitly requested artifacts, keeping the frozen pass recipe unchanged and recording a missing old tool hash as null. Two restoration controls and25 preparation-cache/nine pipeline controls pass. The paired host emission reproduces the existing488-byte sched_balance_rq object exactly, not a new current-WK admission or link. Current stack-record lowering and the backend still need coherent adoption together; do not credit35 new callers from the retained blocker count. Raw commands and corrected diagnostic attempts remain cited by the analysis.

The [entry-slot publication/CSVs](../../../archive/experiments/sc-static-calls/NATIVE-ENTRY-SLOTS-20261017.md) repeats incomplete source capture: the first relinker snapshot omits prepare_global_vars.cpp and fails before any guest. The complete committed componentizer tree repairs it; the libbpf snapshot also needs tools/scripts for its Makefile support. New diagnostic/init entry selectors are resolved from the current objects. Setup failures remain in `results/sc-slot-consumer-20261017/`; the final-source BPF rebuild retains byte-identical .text, syscall, .BTF and .BTF.ext sections before its completed KVM run.


The [NULL-composition scoped run](../../../archive/experiments/p-asm-files/native-null-composition-20261017/analysis.md) repeats an incomplete frozen-tool snapshot:copying tools/componentizer alone leaves user_window_run.py without tools/kvm_guest.py. The first launch stops on ModuleNotFoundError before QEMU starts;it receives no execution credit. Freeze the sibling dependency too and retain both launcher output and the actual corrected guest command.

The same run confirms the retained-image builder requires a fresh output directory. Its FileExistsError prevents overwriting the first measured view;keep that view separately and retry only the final image link in a fresh directory. No failed link or launch is an admission verdict.


The October17 [RT entry-slot integration/CSVs](../../../experiments/rt-live/entry-slots-analysis.md) finds the borrowed WK bootstrap-source tree retired after the native aggregate was built. Resume only boot/resolver scaffolding from the pinned kernel source,retain the native IR/38 machine inputs andexact prior contract headers,andregenerate the L1 initializer selector from its actual object. The scoped source intake also requires WK221501's exact77147199 binding ELF;the older archive's2c41 producer is a real mismatch. Private runtime VAR IDs move when new L1 constants precede them:compare exact nominal records andfreshly relocate all343 graphs/authorities rather than assuming ordinal identity. The corrected KVM links/restores352;failed source/metadata diagnostics remain retained.

The [scheduler native-entry intake/CSVs](../../../archive/experiments/p-asm-files/scheduler-native-entry-20261017/analysis.md) finds that WK's `build/kernel-globals.so.gz` is a JSON build receipt, not the plugin ELF. Its recorded output had retired; rebuild from a complete frozen source closure. Retaining only native_set headers also misses `../btf_image.h`; the complete compiler snapshot resolves it. Both host failures remain diagnostic records, without admission credit.


RT native-arrival integration (2026-10-17) also requires matching machine and
registration objects: a newer native IR and 8,517-entry declaration paired
with the old compiled `native_set.o` boots successfully but KVM reports only
8,459 live registrations. Both new scheduler roots then stop at the first
missing typed `seq_vprintf` call. Rebuilding with the matching registration,
inline and machine object set restores both admissions without relaxing
checks; all 352 previous entries remain in the resulting 354-entry cohort.
[Actual mismatch and corrected KVM evidence](../../../experiments/rt-live/native-arrivals-analysis.md).


The [October17 cpu_util replay/CSVs](../../../archive/experiments/p-asm-files/cpu-util-physical-abi-20261017/analysis.md) loses a borrowed WK tool tree during a scoped extraction. Preserve the exact small compiler binaries under the owned replay view before continuing; do not copy canonical IR/BTF/images. The retained Linux SDK predates `BPF_TRACE_REPLACE`: current registration source needs the matching UAPI after the ordinary Kconfig includes. Pre-including that UAPI before Kconfig instead breaks atomic64 type selection. Rebuild only registration metadata with the matching header order and preserve the failed commands. Retained initcall order must include the already-published RT entry object's initcall before refreshing actual archive symbols; an older initcall script alone correctly refuses that added ordinary initcall.

The [2026-10-17 code-address replay/CSVs](../../../experiments/p-asm-files/code-address-abi-20261017/analysis.md) moved the unchanged early source classifier into a thin shared header. The first frozen build omitted that new header and failed its include; rebuilding with the full include graph fixed the host build. Both early scalar packing and late load preparation were then exercised. The failed build log is retained with the input archive; final paired scheduler objects kept their recorded identities.

The [October17 entry-SDK coalescing/CSVs](../../../archive/experiments/p-asm-files/native-entry-coalesce-20261017/analysis.md) repeats the exception-flag trap in the committed product recipe: `llvm-config-18 --cxxflags` supplies `-fno-exceptions`, so the entry planner's `throw`/`try` does not compile. Keeping `-fexceptions` after those flags repairs the recipe; all4 entry tools build. Failed/corrected commands are compressed in `results/p-native-entry-coalesce-20261017/`; this SDK build is a host diagnostic, separate from the recorded8-entry KVM switch. The live planner source changed after compilation; rebuilding a24-file committed relative source closure reproduces all3 ABI and3 site reports exactly, with measured BPF objects unchanged. [Frozen inputs](../../../archive/experiments/p-asm-files/native-entry-coalesce-20261017/source-closure.csv).


The [October17 native-contract image integration/CSVs](../../../archive/experiments/p-asm-files/native-user-contract-pipeline-20261017/analysis.md) freezes the compiler tree but initially omits its kernel/tools/lib provider headers; compilation stops at missing `bpf/btf.h` before image linking or KVM. Retaining the earlier measured small provider-header closure repairs the snapshot. Source/encoder controls and the actual image rebuild then regenerate29 contracts;9 scheduler bodies link together and4096 native copy pairs match. The compressed initial failure and exact dependency closure remain in `results/p-image-contracts-20261017/`; include provider headers when freezing local relative dependencies.


The [October17 formatter composition/CSVs](../../../archive/experiments/p-asm-files/native-formatted-composition-20261017/analysis.md) repeats the relative-layout trap when the common runtime source is flattened:the controller cannot resolve ../../tools/componentizer/idioms/field_authority.h. Preserve archive/experiments/rt-live under the frozen repository hierarchy. Reusing the earlier nine-entry controller also correctly refuses the11-entry metadata;the existing generic entry_build.py rebuilds both endpoints from the selected set. Both failures and the final11-entry KVM switch remain in results/p-formatted-composition-20261017/.

The [October17 WK call-span observer](../../../archive/experiments/eval/agent-evolution/call-spans/analysis.md) initially places tools UAPI ahead of native kernel UAPI. Its linux/types.h path reaches libc stdint.h and unavailable gnu/stubs-32.h under the BPF target. Selecting kernel/include/uapi first builds the observer without changing its source;the failed command and corrected include order remain in the raw run. A dependent guest-staging command was mistakenly started after the failed build and stopped on the absent observe.o before KVM launched. Check the build return before starting its dependent launch. Raw:`results/wk-call-spans-20261017T082506Z/`;the linked attempts and analysis distinguish staging from actual execution.


The [October17 native-entry context rebuild/CSVs](../../../archive/experiments/p-asm-files/native-entry-context-20261017/analysis.md) catches an added verifier bit moving arg_cnt before any guest uses it. Put the new bit after existing fields;all old offsets and the1376/120/264008-byte auxiliary/subprogram/environment layouts retain. The first canonical source view is older than the native aggregate;its strict refresh refuses. Recover the matching source checksum and rebuild complete owning units without relaxing that checker. Preserve the original module assembly after checking its unique retained fragment and BTF counter/line-only label differences. A changed KBUILD module plus shifted source line then leaves entry registration outside the retained initcall selection;restore original flags and refresh all283 selectors. Fresh encoding also degrades220 packet interfaces from complete fown_struct to FWD. Retain the complete boundary ABI and rebind storage,keeping new verifier-private bookkeeping unexported. Final8518 graphs/tags/flags retain. Freeze857 actual native source/header dependencies as regular files,plus the exact image-building sources;the initial failures remain diagnostics.


The [October17 native reference host controls/diagnostics](../../../archive/experiments/p-asm-files/native-reference-contracts-20261017/analysis.md) show that tool version alone is insufficient for BTF contracts:a custom pahole feature list omitting decl_tag drops the source parameter annotation,so the intended negative control has no contract to compare. Explicitly include decl_tag;the mismatched-contract case then refuses. The product retained-BTF image keeps all8518 prototype/argument graphs unchanged.


The [identical-input task-entry cost study](../../../archive/experiments/eval/agent-evolution/task-entry-identical/analysis.md) repeats the missing transitive dependency trap: its original task-agent archive predates the current controller's `agent_payback.h` include. The first host build stops at that include before any KVM guest. Restore the current controller and its relative header together after extracting old replay inputs; retain the failed command as preparation evidence, not a verifier rejection. The corrected single controller runs all four native/compiled/sham schedules. Exact failure and final source are compressed under `results/wk-task-entry-identical-20261017T112311Z/`;[attempts](../../../archive/experiments/eval/agent-evolution/task-entry-identical/attempts.csv) keep the scopes separate.

RT's [abrupt-death shared-mm run](../../../experiments/rt-live/shared-mm/death-analysis.md) repeats the frozen-relative-header failure: copying runtime and component_link omitted sibling idioms/field_authority.h,so clang stopped before KVM. Copy the same source snapshot's sibling tree with its relative layout;retain the failed build separately. The corrected controller completes six abrupt-death and three exec-regression boots;this setup correction grants no compiler admission gain.


The [WK image-registration replay](../../../archive/experiments/wk-whole-kernel/image-registration/analysis.md) repeats the relative-header trap: restoring only archived `component_link/` sources omitted `../debug_linkage.h`, and rebuilding compiled_imports failed before any guest launch. Restore the full archived compiler include tree with its relative directories, rather than combining retained source with live headers. Both retained perf source bodies then prepare against the passed image. Evidence:`results/wk-image-registration-20261017T170822Z/compiled-imports-build-initial-error.json.gz`, `compiled-imports-build.json.gz`, and the adjacent preparation/identity CSVs. These are host results, not new verifier admissions.


The same WK replay then found the preceding callee-closure archive lacked `tools/kvm_guest.py`:its member-byte readback had verified only the files selected for that archive. The first launcher failed with ModuleNotFoundError before QEMU. Restore the exact transport helper from the preceding ordinary-imports archive and include it in the new complete source closure. Evidence:`results/wk-image-registration-20261017T170822Z/runtime-initial-transport-error.json.gz` and the [image-registration replay readback](../../../archive/experiments/wk-whole-kernel/image-registration/replay-readback.csv);the corrected three KVM arms retain the unchanged operation refusal and checked control binding. An archive member readback alone does not establish launch-dependency completeness.


The [October17 source-context replay/attempts](../../../archive/experiments/p-asm-files/rcu-preservation-20261017/analysis.md) repeats encoder drift:system /usr/bin/pahole returns64 for the existing --btf_features option. The recorded canonical native-encoder/pahole is1.31;using that borrowed binary completes all39 source controls. Retain the refused argv/output and avoid treating this host preparation failure as a verifier verdict.


The [WK second cached-entry cut](../../../archive/experiments/wk-whole-kernel/ready-entry-round2/analysis.md) repeats the transitive Python dependency trap:current committed rt-live/component.py imports codegen_flags from sibling wk-whole-kernel/pipeline.py. Copying the runtime directory alone made all28 initial emit drivers stop with ModuleNotFoundError before actual emission or KVM. Restore that sibling module from the same committed parent,and preserve the raw prepare-initial-host-import/ logs separately. These are host driver failures,not native-entry contract or verifier refusals;the outer emit:1 label is insufficient attribution. Raw:`results/wk-ready-entry-round2-20261017T180225Z/prepare-initial-host-import/`;the adjacent host-setup-failures CSV keeps all28 false refusal candidates explicit.


RT's [Batch29 load-context diagnostic](../../../experiments/rt-live/image-intake-analysis.md#batch29-explicit-cold-load-context-with-four-memory-arrivals-linked) repeats the transitive-header trap: freezing task_views_client.h and task_views.h without sibling function_views.h makes the first host build stop before KVM. Copy that exact snapshot's relative header closure, then rebuild; retain the initial failed argv/output separately as preparation evidence. Raw:results/rt-image-intake-20261017-01/application-29/context/initial-build-missing-header.json.gz;the successful build, frozen source and four-case KVM matrix are in Batch29's inputs.zip. This setup failure is neither a verifier rejection nor execution evidence.


The [October17 bulk ABI replay/attempts](../../../archive/experiments/p-asm-files/binding-frontier-20261017/analysis.md) finds a relative Python dependency outside WK’s copied compiler folder:NativeUnits hashes the sibling wk-busybox-open/scoped.py policy. Importing the saved runner alone raises FileNotFoundError before compilation. Restore that small sibling from the same git pin alongside the saved Python modules;do not substitute a live policy. The failed traceback and final scoped receipts remain compressed.

The [WK complete scheduler bulk-binding rerun](../../../experiments/wk-whole-kernel/scheduler-bulk-bindings/analysis.md) repeats the slim-image input loss: the final P image omits kernel/ebpfos/native_inline.o, so global native preparation aborts with `native inline frames require EBPFOS_NATIVE_INLINE_IR` before any function compiles or KVM loads. Preserve that0-verdict host attempt and supply the existing232828-byte derived P inline input through the runner's retained input path; source-target and ABI checks still apply. Reuse the already built tools and P9 stage cache,with canonical IR/BTF/images read in place. Raw:`results/wk-scheduler-bulk-bindings-20261017T184208Z/host-attempt-0/`;the adjacent host-setup-failure CSV records the actual input and no guest credit.


RT's [sleepable task-view integration](../../../experiments/rt-live/task-syscall-context-analysis.md) repeats source-local header omissions: copying public/x86 headers misses fork.c's ../mm/internal.h. Complete the same snapshot's owning-unit dependency closure recorded in .o.cmd,then rebuild;the initial host refusal precedes KVM. A standalone LLVM debug-record diagnostic also needs BinaryFormat/Dwarf.h. Both are setup evidence,not verifier results. The final178 task/97 auxiliary field rows use named C debug records;an initially unequal recursive LLVM aggregate shape is retained as a diagnostic rather than promoted to an ABI match.


The [October18 RCU metadata build/CSVs](../../../archive/experiments/p-asm-files/entry-rcu-composition-20261018/analysis.md) repeats a frozen-consumer trap:the old retained C file embeds its cold walker,so copying the current header leaves both new positive controls rejected. Replace the embedded definition with that exact header and rebuild the actual owning TU;the final controls pass. Full-TU LLVM override also repeats module assembly and reports duplicate rcu_protected_types. Generated BTF-ID private labels include source-line suffixes;the diagnostic rebuild reuses the original assembly only after complete symbol-graph text matches under a bijection of those suffixes,and verifies no IR/inline assembly references the renamed labels. Regenerate initcall selection with the original module identity and carry the retained195 context/reference requirements. Failed builds,refused metadata restoration,unsupported tracing test-run and stale-consumer guest remain uncredited in results/p-entry-rcu-composition-20261018/. Existing record layouts retain after adding two spare bookkeeping bits.


The [October18 bulk native-selection controls/diagnostics](../../../archive/experiments/p-asm-files/live-prototype-bulk-20261018/analysis.md) repeats system pahole1.25 refusing `--btf_features` with rc64. These FUNC-only host controls need no VAR/global_var feature,so plain `-J` encodes the same required original prototypes. No kernel image was re-encoded with this tool;the native-image builder retains linked image BTF. Keep the initial host refusal distinct from the22 corrected metadata controls and actual KVM evidence.


The [RT code-owner client check](../../../experiments/rt-live/file-owner-fork-analysis.md)
first omits RT_INDEPENDENT_OBJECTS and the retained SQLite header,then refuses
in host syntax before KVM. Restoring that configured mode and archived header
passes full-client syntax;public C/C++ header clients pass too. Keep the refused
argv/output as host preparation evidence,not a verifier or runtime refusal.


The [October18 context-only image replay/CSVs](../../../experiments/p-asm-files/binding-class-20261018/analysis.md) repeats two setup traps. The image packager runs tools from its output directory, so resolve the precomputed contract path before invoking the flag encoder. A failed C++ rebuild (std::string passed where const char* was required) left an old executable behind; the next host controls correctly refused the new source-catalog option. Build with checked return codes into a temporary executable and rename only on success; the final50 controls and actual stronger-image KVM are the credited results. Replay the owning .pid.o.cmd from kernel/, rather than assuming every scheduler-related TU lives in kernel/sched/. Failed argv/output remain raw diagnostics, not execution or verifier evidence.


## A runtime-only snapshot did not contain the compiler's imports, October 18

The [P binding-class continuation/controls](../../../archive/experiments/p-asm-files/binding-next-20261018/toolchain-controls.csv) initially sends38 complete admissions through a retained runtime-only source bundle. component.py imports sibling wk-whole-kernel/pipeline.py; the missing file yields38 identical ModuleNotFoundError diagnostics, not38 source refusals. Restore that exact dependency from the recorded source commit. Common ondemand_prepare now invokes component.py --help once and retains its real import failure before per-function jobs; real-entry and missing-import host controls pass. Producer retirement also removes the borrowed toolkit path between phases; already retained owned hardlinks remain valid and are reused. The retry emits33 entries,then the published RT16671d407 shared named pipeline links7 with checked rollback. [Inputs](../../../archive/experiments/p-asm-files/binding-next-20261018/entry-toolchain.csv), [actual result](../../../archive/experiments/p-asm-files/binding-next-20261018/analysis.md). No canonical IR/BTF/image copy or weakened call/verifier contract follows from this infrastructure repair.


The [October18 C-source intake/CSVs](../../../archive/experiments/p-asm-files/source-prototypes-20261018/analysis.md) finds the live `.build/kernel-x86_64` saved commands use GCC;the retained configured Clang image has the identical `.config`. Replay its actual Clang command rather than feeding LLVM plugin flags to GCC;the shared source compiler now rejects a GCC recipe before launch. The first frozen Python reader also lacks sibling `wk-busybox-open/scoped.py`. Restoring the complete Python dependencies from the same e98bb0237 pin fixes setup before any compiler or verifier result;the failure remains compressed. Two old source units differ from current L1 plumbing and remain identified in the frontend CSV;all five linked scheduler sources match current bytes.

The October 28 cleanup repeats this compiler-selection trap in the default
kernel build: GCC does not retain the required BTF declaration tags. The
shared image scripts now default to the available Clang toolchain. Clang
also rejects contract attributes redeclared after guard constructors are
defined; place them on always-inline definitions so the tags survive without
adding a call or check. Retired native registrations with absent or ambiguous
symbols and borrowed static-call prototypes independently stopped the full
image link. Remove those registrations, retaining the checks for real native
code and prototypes. These are host build diagnostics, not KVM evidence.


The [RT user-address entry replay](../../../experiments/rt-live/file-entry-20261018-02-analysis.md)
first captures only runtime/ and archive/experiments/rt-live/ C++ sources. The cold
controller includes tools/componentizer/idioms/field_authority.h through a
relative path and fails before KVM. Capture that complete committed relative
header tree as well;do not silently borrow another workstream's pending task-service
changes. Both final paired controllers then build against that same snapshot.
The failed build remains a host diagnostic,not an admission or execution.


The [October18 enum-entry rebuild/CSVs](../../../archive/experiments/p-asm-files/enum-entry-20261018/analysis.md) catches btf_storage_types.h first included inside x86_effects through a transitive header:its include guard then hides the intended global matcher. Include it explicitly before those consumers in live_entry.cpp;the rebuilt116 controls pass. Retired native aggregates cannot be relinked from a final executable. A fresh configured LLVM18 native build borrows source/config,finishes in388seconds and peaks at1.54GB for the one P tree,allowing the actual17-function shared switch without restoring canonical copies or speculative capabilities.


The [October18 late native-binding phase differential/CSVs](../../../archive/experiments/p-asm-files/inline-input-20261018/analysis.md) finds source debug inline frames surviving BPF lowering. Repeating source-x86 reconstruction first reports a missing template;providing the correct x86 template then reports a target mismatch on all57 actual retained units. Select the existing strict native reconciliation for BPF targets and explicitly at compiled entry preparation;keep source-x86 template/graph/effect/ABI obligations before lowering. All57 candidate bitcodes exactly equal existing reconciliation;17 affected host controls pass. Entry-only recipe changes preserve52 ELF/authority pairs. Fresh53 source admissions do not establish live eligibility:the shared switch links0 because actual TRACING/context checks refuse;both default rollbacks report no_transaction.


The [October18 final binding-census optional-input readback/CSVs](../../../archive/experiments/p-asm-files/binding-census-20261018/analysis.md) catches pathlib.rglob not traversing a toolkit directory symlink. A clone that checks is_dir before is_symlink creates an empty inputs directory. Keep the paired118-caller run identified with that actual absence:26 frontend TUs contain none of the8 sidefile witness files,236 native-boundary receipts have123 restore0 summaries and no missing-template stop. The18 unresolved indirect calls remain failures,not inferred recoveries. Preserve directory symlinks before recursing in future tool snapshots;do not retroactively claim those optional inputs were consumed.

RT recurrence,2026-10-18: the retained native archive predates task views and
later support units. The shared image builder now adds missing landed units
using the configured C recipe with each unit's own Kbuild identity,retains
assembly inputs,and freezes the complete relative linker-helper tree including
dynamically selected sibling programs. Rebuilding the950-object changed-header
closure plus four support units produces one image on which all23 selected
syscall wrappers completely admit;22 switch at their real task entries.
[Bounded KVM evidence](../../../experiments/rt-live/task-catalog-20261018-01-analysis.md).
No header/layout check is weakened and no whole-image eBPF batch is involved.

The October18 [P entry-pointee comparison/CSVs](../../../archive/experiments/p-asm-files/entry-pointee-20261018/analysis.md) loses borrowed RT scratch metadata between phases. Shared source prepare/run now consume retained verified triples without configuring unused compiler catalogs. After RT promotes its image to /workspaces/canonical/rt-runtime-refusal-20261018-01/,P rebuilds the full219 scoped inputs against that target and compares both entry tools there. Old214/current18 source admissions remain separately identified;retired-image setup failures are not rule losses or new KVM results.

RT's [state/fault component replay](../../../experiments/rt-live/instruction-context-20261018-01-analysis.md) repeats the generated-header part of this trap: a complete tracked kernel-source archive still lacks libbpf's generated `bpf_helper_defs.h`. The first controller build stops before KVM. Running that frozen kernel's `scripts/bpf_doc.py --header --filename include/uapi/linux/bpf.h` produces the matching SDK header;the shared source command then resumes its retained verified triples and completes the native/replacement pair. Source archives and generated SDK headers are distinct build inputs;this host repair adds no admission or execution credit.

RT’s [fresh-C source replay](../../../experiments/rt-live/source-refresh-20261018-01-analysis.md) exposes the same header identity trap outside the native archive: Linux links init/version-timestamp.o separately, and its retained old task_struct makes stock name resolution ambiguous after the other objects refresh. Include that real link input in dependency-based rebuilding, using its saved configured recipe. The host replay passes; the rebuilt image has one current task_struct and the scoped KVM pair revalidates44 links/220 entry-byte checks,with no new linked name. No layout/name-matching guard is relaxed.

The October18 [record-register scoped pipeline/CSVs](../../../archive/experiments/p-asm-files/record-registers-20261018/analysis.md) initially omits sibling `tools/eval/busybox_scope.py`. `NativeUnits` hashes that writer through a relative path,so configuration stops before compiling or loading any source. Freeze the sibling from the same retained parent revision and preserve its directory. The failed intake log and exact repair stay in `results/p-record-registers-20261018/`;no source refusal or admission is inferred from that prerequisite failure.
The same replay then finds an older borrowed `types.so` predating pushed `c9254d650`:retained BPF frames are incorrectly reconstructed against source-x86 templates. The recorded before/after plugin hashes identify the existing phase-aware importer;both ABI arms use it and all four tnum roots compile/load. The unrelated clock source still refuses its obsolete dispatch binding. A separate configured-C diagnostic also records a missing new declaration plugin before its paired frontend tools are rebuilt from one committed tree.

The October18 [poison-control source replay/CSVs](../../../archive/experiments/p-asm-files/source-poison-20261018/analysis.md) repeats the relative-include trap: freezing include,arch/x86/include and selected source directories misses kernel/sched/core.c's ../../io_uring/io-wq.h. Restore that same kernel172a3c69b header,retaining the initial source-intake failure;the configured core root then advances to its actual missing native binding. Raw:`results/p-source-poison-20261018/initial-after/frontend/15/` (actual recipe indexed in setup);no header failure is counted as a verifier stop.


The [October18 semantic-entry replay/CSVs](../../../archive/experiments/p-asm-files/semantic-entry-20261018/analysis.md) retains two setup recurrences. A scheduler-only snapshot misses `kernel/sched/../workqueue_internal.h`;include the same-revision kernel source dependencies. Starting a replay before its setup completes lets a directory rename invalidate Clang-extracted absolute unit paths,ending in FileNotFoundError. Preserve both failed attempts and rerun from an immutable setup;the final source comparison has33 complete intake records per arm. The live-orchestrator diagnostic is separate from the final frozen shared pipeline. The [context-transfer follow-up/CSVs](../../../experiments/p-asm-files/context-transfer-20261018/analysis.md) also omits top-level kvm_guest from an initially frozen controller and references a retired runtime-inputs manifest;both fail before a guest. Freeze tracked tool scripts and stable runtime inputs. A git source SDK omits generated bpf_helper_defs.h even after native compilation succeeds. The common runtime builder now runs that SDK’s bpf_doc.py on its own UAPI into the build directory;three executable artifacts match the manual repair,and the final33-entry shared KVM regression passes without mutating the SDK. The [scalar-record entry replay/CSVs](../../../experiments/p-asm-files/record-results-20261018/analysis.md) next finds source-control.so absent from the borrowed WK toolkit:12 host tool failures,not poisoned-source rejections. Use the complete retained compiler set and record its binary identities. A frozen image builder also needs its explicit tool-source option when git archive would resolve a build-relative path. The removable observer bypasses manager SDK generation;both now use sdk_includes. Three complete executables match with the same cwd;the first uncontrolled-cwd comparison is not credited. SDK files stay untouched.

The [RT argument-contract class replay](../../../experiments/rt-live/erased-entry-20261018-01-analysis.md) repeats flattened relative headers in a cold entry-tool snapshot,then inherits LLVM flags disabling exceptions used by the existing parser. Preserve the complete source/kernel relative tree and the parser's required exception flag in both arms;both corrected tools build. Failed commands remain in results/rt-erased-entry-20261018-01/entry-points-before-build*.json.gz and receive no KVM or verifier credit.


The [October19 RT anonymous-address replay](../../../experiments/rt-live/signature-20261019-01-analysis.md)
first invokes the shared image command from a frozen compiler tree whose kernel
SDK is not a Git repository. Kernel-pin lookup resolves the enclosing parent
repository andfails before compilation. Run the image entry from the actual
repository while passing its complete frozen linker tree explicitly;do not mix
live headers into the measured compiler. The corrected image freezes bb9c7a44d,
which is newer than the old baseline,so both before/after compiler arms receive
fresh preparations andseparate native/replacement KVM boots on that same image.
Preserve the failed command andunattributed interrupted link separately from
the successful shared --resume receipt. The later object comparison also
separates original .text from the verification-driver section:one changed
driver address construction leaves the original body andauthority bytes intact.


The same [October19 RT result](../../../experiments/rt-live/signature-20261019-01-analysis.md)
exposes a resident-consumer variant:WK's already-running collector caches the
older shared named-cohort module andstill crashes at Python's128KiB field limit
after the current module has gained its complete-field reader. Include that
shared reader in the watcher's existing reload dependencies. A fresh collection
andresident refresh then agree at3,547 linked;the5 existing receipt controls
pass. The stale traceback is not evidence that the newly installed reader fails.

The [scalar-alias header control](../../../archive/experiments/u-imports/scalar-linker-aliases-20261019/analysis.md) reproduces a mixed retained/rebuilt plugin problem with a real symbol table:adding an unnecessary private Entry field makes the rebuilt consumer refuse a valid alias produced by the retained header. Keeping the existing layout restores the same alias lookup. The initial complete compiler pair was internally coherent and loaded no runtime entries;the corrected pair repeats admission before shared entry preparation. Rebuild dependencies coherently,and preserve a shared layout when the new fact can be represented without adding a field.


The October19 [P entry-audit retirement and CSVs](../../../archive/experiments/p-asm-files/pointer-transport-entry-20261019/retirement-attempts.csv) finds the same dependency-lifetime problem in Python: a loaded frozen named_cohort module lazily imported runtime.link.transactions after its snapshot directory had been retired. That diagnostic raises ModuleNotFoundError; it does not invalidate the already-pushed KVM receipts. Replaying through the intact shared reader only after comparing both modules byte-for-byte with their archived producer restores all live tables and six retained payload pairs. Keep the complete package alive through readback, including lazy imports, or use the matching intact shared package. No new guest, admission or link is inferred from this cleanup check.

The [October 19 alias-contract comparison](../../../archive/experiments/u-imports/checked-alias-contracts-20261019/analysis.md) initially includes a renamed baseline header while other compiler headers still include the original path. `#pragma once` cannot merge two distinct files, and duplicate definitions stop the baseline build. A source tree retaining the original directory and header names, with only the baseline header replaced, builds the matched comparison. `build-matched-before.log.gz` and the successful recipe are retained in `results/u-const-forwarding-20261019/`; this setup refusal is not a verifier outcome.


The [RT SQLite named-interface port](../../../experiments/rt-live/sqlite-named-20261019-01-analysis.md) first rebuilds fork callers but omits four landed support units absent from its old base archive, so final linking refuses ebpfos_task_view_fork/free. Reuse the prior explicit checked_dispatch/function_entries/function_views/task_views list. The next resume needs a fresh image-output destination; the old directory is intentionally refused. The system pahole then lacks the required BTF option, while the previously published 1.31 encoder succeeds. The source launcher subsequently assumes a flat bzImage path and refuses before boot; the builder actually emits arch/x86/boot/bzImage. Preserve these distinct host failures instead of counting them as verifier or execution results. The corrected frozen image admits both source versions and runs the shared SQLite workload; no kernel source, verifier or budget change is required.

The [RQ2 syscall-source retry](../../../archive/experiments/eval/overhead/scale-syscall-more/analysis.md)
repeats the sibling-layout failure: copying source-boundaries.so alone loses
source-declarations.so, which configured C intake locates beside it. The coherent
frontend set repairs this shared setup failure; the five source/storage refusals
then remain real. A separate old-catalog run selected an inline module without
get_current's retained definition. Supplying the matching inline module admits
all five on their original image, with identical object/field pairs under the
frozen and current type passes. No new compiler rule caused that recovery.
Four identity-query ELF symbols still have no native BTF FUNC, so their actual
entry refusals cannot be called another header failure or assigned a call price.

The October19 [P configured-entry reservation/CSVs](../../../archive/experiments/p-asm-files/entry-reservations-20261019/analysis.md) repeats the snapshot and initcall boundaries. Python copytree followed the frozen framework’s kernel-source symlink,copying68,979 partial source paths (762,122,240 allocated path bytes) before the owned attempt was stopped and removed;the retry preserves symlinks and no guest used that copy. Two real LLVM units with equal local initcall counters then yield two selectors from the unmerged order archive but only one from the merged native archive. Linux’s selector also prefixes objtree onto an absolute archive argument;use its relative archive path under the matching cwd. All four corrected host controls pass. The shared builder reserves31 of59 configured entries across33 units;9 original functions link/restore together under matching BusyBox/API KVM windows. Source intake,protected entries,context and an8-byte output-span verifier refusal remain explicit.

The [October19 shared source-intake replay/CSVs](../../../archive/experiments/v-verifier/ENTRY-SPAN-READBACK-20261019/analysis.md) finds that resolving a plugin symlink before locating its siblings moves the frontend lookup out of the selected toolkit. All32 requests stop before compilation. Keep the toolkit path until resolving each actual plugin;the old runner reproduces the missing-sibling failure and26 controls pass after repair. Rebuild both the pre-IPO producer and its native-boundary consumer:an older importer cannot consume the landed opaque-call declarations. Preserve these packaging failures separately from compiler/verifier verdicts.

The [RT writable two-export memory step](../../../experiments/rt-live/memory-helper-20261019-01-analysis.md) repeats configured-native drift:the newer image was rebuilt from the older FILE_LOCKING=n base,so the first writable SQLite native read fails despite the preceding read-only component passing. Rebuild the private native base with the retained one-setting configuration repair,then regenerate the image and all source-derived candidates against that image. Keep both failed boots;the repaired configuration is a new boot baseline,not a live layout migration. The same step first borrows an extractor lacking --direct-call-closure;its host intake failure stays separate from the subsequent three source-admission boots.

The [October19 field-layout build/CSVs](../../../archive/experiments/v-verifier/ENTRY-FIELD-LAYOUT-20261019/analysis.md) initially includes the shared audit under `ebpfos::component_link` in the type pass. That nested namespace shadows existing global `::component_link` helpers in later headers,six build diagnostics rather than a verifier rejection. Put the shared proof in the existing `ebpfos` idiom namespace and its native-call comparison in `native_set`;both producer and entry consumers then rebuild from one captured header closure. The forwarding regression test also initially selects a baseline already containing that rule;its unexpected accepted positive is a control-identity error,not a new compiler gain. Retain failed commands and exact before/after binary hashes. Raw:`results/v-entry-layout-proof-20261019/`;key data in `retained-stops.csv` and the dependency tables.


RT's [complete memory-policy replay](../../../experiments/rt-live/memory-source-20261019-01-analysis.md)
finds a second header source in the runtime intake:the saved native `.cmd`
source tree can predate the running image's task-view substrate. Its task record
has 176 members versus 178 in image BTF,although both occupy 2368 bytes because two
new fields use tail padding. Rebuilding the compiler does not repair this.
Replay unchanged C with the retained image's source headers andgenerated
configuration;the ordinary full-layout check andchecked read producer then
work without granting storage rights. The matched two-helper cut compiles 1→2
but admits 0:missing checked native imports remain. Keep that boundary result
separate from the six-boot, two-export application-benefit measurement.
The subsequent [restored-build repair](../../../experiments/rt-live/memory-writer-20261019-01-analysis.md)
reproduces that same176/178 mismatch even with --source-tree:the archived build
lost its source symlink,so the old rebaser could not locate the saved includes.
Recover the old root from Kbuild's actual absolute C input/relative object pair;
retain generated build includes. A matched five-root cut compiles4→5 with unchanged
4 admissions;the real next failure is untrusted current->mm at a native trace call.
Its first load attempts also linked an old libbpf whose load-options object is
shorter than the authority callback requires. Keep those EOPNOTSUPP attempts;
reverify the identical objects with the matching library rather than weakening
or omitting authority. Two current native/compiled runtime boots then pass the
shared two-export workload;neither repair is new writer ownership or a headline gain.
The [name-only follow-up](../../../experiments/rt-live/named-source-20261019-01-analysis.md)
finds the same missing-anchor dependency in archive discovery, before compilation.
The earlier hand-written manifest bypassed it. Share the saved Kbuild root resolver
between discovery and replay rather than adding per-function source paths. The
public five-name command goes from five intake refusals to five compilations/four
admissions;four KVM boots retain the actual ownership/entry refusals and the
native/compiled two-export workload. No new admission versus the explicit-manifest
run or linked-name gain is inferred.


October19 [resumed native image/CSVs](../../../archive/experiments/p-asm-files/split-records-20261019/analysis.md): --resume reuses compiled objects,butthe ordinary relinker still needs a fresh --image-output. LLVM ar also retains omitted members when updating an existing archive: expanding an entry-reservation TU set left old separate objects beside their new aggregate,causing duplicate native definitions. Recreate both derived native/initcall archives before populating them. A real expanded-set relink control passes;the prior image andcanonical inputs remain untouched.


The [October19 entry-argument replay/CSVs](../../../archive/experiments/p-asm-files/entry-argument-layout-20261019/analysis.md) finds that the retained entry_abi.cpp already calls the transport audit,but its older native_pointer_transport.h lacks checked native forwarding. Three mnt_idmap formals still refuse in that snapshot;the complete current header graph accepts them without a new forwarding rule. Preserve the existing build-entry.sh targets andKERNEL_SRC,andexpose entry-points-emitted/register-entry-tested as aliases to its same-build outputs. All3 consumed binaries from the final compatible builder match the successful KVM-tested binaries exactly. This recovers lookup_one_common in the local cohort,butV already counted it;only the independent unused nested-pointer rule adds a new whole-image name,shmem_writeout.

2026-10-19 reader-closure recurrence: the first standalone replay of the new32-scan SQLite cohort freezes the common reader and pipeline,but omits pipeline.check_plan's dynamic runtime.link.transactions import. It stops with ModuleNotFoundError before producing tables. [Actual compressed refusal and repaired eleven-table replay](../../../archive/experiments/eval/sqlite-scan-heavy-agent-20261019/analysis.md) retain the failure;adding the exact existing transaction reader to the frozen bundle reproduces all11 pilot table parts byte-for-byte. No checker isreplaced orrelaxed,and no guest/compile isrerun. A reader snapshot must include dynamic readback dependencies aswell as top-level imports.


October19 [scalar-store composition/CSVs](../../../archive/experiments/p-asm-files/entry-record-callers-20261019/analysis.md): copying a graph concurrently with compilation yields a missing btf_image_types.h;mixing a current width header with frozen dependencies leaves completeZeroPointerWords undefined. Finish the graph before starting consumers. Final matched compiler graphs differ only in the owned width header;both use the same rebuilt field tool. Earlier failed builds andstale-tool replays receive no rule/admission credit.


October19 [scheduler entry intake/setup.csv](../../../archive/experiments/p-asm-files/sched-entry-intake-20261019/setup.csv):entry_points.cpp reaches kernel/kernel/ebpfos/entry_slot_instruction.h through a relative include;borrow the actual pinned kernel at framework/kernel. The host context-parity test needs userspace tools/include/uapi andtools/lib headers,not SDK kernel/include,which shadows BTF headers andfails on asm/bug.h. Both host failures precede the corrected270 parity controls andsupply no verifier outcome.


The [October19 zero-extent entry build/CSVs](../../../archive/experiments/v-verifier/ENTRY-PROBE-WORDS-20261019/analysis.md) repeats namespace shadowing:including address_value_arguments.h after native-entry headers resolves component_link inside ebpfos;qualify the existing global retainArgumentTransport helper explicitly. A concurrently created candidate kit also resolves entry-abi before the owned baseline executable replaces its provider alias. Rebase that role to the completed baseline before any candidate preparation;allother consumer hashes match. Retain the failed build andinitial kit identities separately;the final header closure differs from HEAD only in the3 owned product paths.

The [copied-transfer run](../../../experiments/rt-live/transfer-alias-20261019-01-analysis.md)
retains a host application build stop before KVM:tools/include/uapi's asm facade
references tools/arch headers absent from that retained SDK subset. Use the
complete retained runtime include/uapi tree for both compared applications;
keep the failed command and distinguish those build headers from the running
image. The subsequent four KVM boots test lease ownership,not an ABI/layout or
source-admission gain from changing that include path.

The [October20 hook-free export measurement](../../../archive/experiments/eval/hook-free-sha-20261020/analysis.md) finds two preparation failures before KVM: RT’s compact source archive omits its still-retained helper executables, and a C++ controller needs an explicit struct tag because the Linux-style global has the same name. The measured build snapshots the retained small tools and matching header directory, borrowing canonical images in place; all four later native/compiled guests pass. Both failed preparations remain compressed and enter the charged prefix as explicit filesystem lower bounds.

The [October20 shared-write views and PID-provider attempt](../../../archive/experiments/rt-live/shared-write-views-20261020/analysis.md) reuses an older `compiled-imports` binary that interprets the current `--source-closure` option as an input filename. Rebuilding that tool from one committed C++/header snapshot repairs both original-source joins; both callers then stop at the provider’s real assembly register-ABI requirement. The old-tool failure and corrected joins remain in `results/rt-pid-provider-batches-20261020-01/`. Correcting a tool interface does not establish source compilation, admission or new binding coverage.

The October20 whole-image watcher also retained a captured callsite-type path after retiring its build directory. Refresh the live compiler input before watching again; restoring the exact compressed facts wakes the old process. Thirteen host controls cover the repaired lifecycle; the next whole-image compilation starts without changing earlier KVM verdicts. Evidence: `results/wk-native-baselines-20261020-01/watcher-{before,tests}.log.gz`.

October24 WK livepatch recurrence: compiling the selected upstream TTY C unit outside its original directory first fails on its private tty.h include. The [global livepatch baseline/CSV](../../../experiments/eval/livepatch-tty-20261024/analysis.md) retains that failed module build and adds the frozen source drivers/tty directory to the normal Kbuild include path; no function algorithm or verifier rule changes. Both modules then compile and execute in three KVM guests. The first guest also catches a reader assumption: after a successful disable, this kernel removes the patch sysfs object. Preserve the observed ENOENT reads as retirement, then verify native behavior after restoration; do not fabricate enabled/transition zeros or force transition completion.

October24 [native journal generations/CSV](../../../archive/experiments/v-linking/native-generations-20261024/analysis.md): external Kbuild retains an old modpost `.mod.o` after enabling BPF tracing. Both kernel and module report a 1,216-byte `struct module`, but its exit field moves from 1,160 to 1,176; the old relocation hits an initialized list pointer and Linux refuses `ENOEXEC`. Clean and rebuild the owned external modules after configuration changes. The actual stale module and raw loader refusal remain in `results/v-generations-20261024/`; matching total size does not establish field layout.

October24 WK `/dev/zero` trial recurrence: the source-effect preflight borrowed the earlier TTY image's `.mem.o.cmd`, making an otherwise fresh rerun depend on an unrelated temporary build. Read the recipe from the trial's own newly built image instead. The corrected full rebuild and six-guest rerun are retained in `results/wk-native-zero-suite-20261024-02/`; compare CPU intervals by guest and image, rather than attributing a changed kernel snapshot to the binding. [Trial/CSV](../../../archive/experiments/eval/native-zero-process-20261024/analysis.md).

The IMAGE rung tool build repeats the exception-flag failure in the shared
BTF enum reader. LLVM SDK flags disable C++ exceptions before the host
linker consumes `btf_model.cpp`. The common host flag helper now restores
`-fexceptions` after SDK flags for every LLVM-backed tool. The real reader
unit reproduces the failed compilation before the fix, then validates a
Clang BTF enum and catches its invalid-index diagnostic. The same reader and
its shared libraries run in KVM successfully. Raw commands and the native
cohort setup are retained in the [startup PoC](../../../experiments/aot/a3d/rung1/startup-source/analysis.md).

October24 WK whole-image link restart: the small entry-tool kit must retain the common tools/rt.py and tools/kvm_guest.py paths as well as runtime headers. LLVM's -fno-exceptions also overrides entry-point parsing that uses existing C++ exceptions; the batch build explicitly restores -fexceptions. The ordinary KOperation-binding pass must run after image relocation before entry guards require their descriptors. Retain the initial build/old-unit refusals, then use the shared C++ passes and named KVM service; no idiom or verifier rule is changed. [Restart and harness/CSV](../../../archive/experiments/wk-whole-kernel/link-census/20261024T054906Z/analysis.md).

The [mixed-width result replay/CSV](../../../archive/experiments/p-asm-files/mixed-results-20261024/analysis.md) repeats frozen-image drift: the live native registry references an undeclared assembly prototype, while live task-view code requires task_struct fields missing from the retained headers. Use the image's own registry, matching task-view source and configured pahole; the system encoder cannot accept its saved BTF features. All three host setup failures remain raw and receive no verifier-refusal credit.

The 2026-10-24 WK effects replay initially captured `replay.py` and `contract.py`, but the Python entry point builds `contract.cpp` with `contract.h`; the first comparison stopped before changing the benchmark. Freeze that C++ closure and use the workstream’s node cache. Restoring P’s guest outside its SDK also breaks implicit native-inline discovery: pass the existing SDK `native_inline.o` explicitly, borrowing it in place. The [shared study/CSV](../../../experiments/wk-change-study/analysis.md) retains both repairs and the exact 103-pair replay.

The October24 [inline-owner accounting replay/CSV](../../../archive/experiments/v-linking/inline-owner-accounting-20261024/analysis.md) repeats the relative-header trap: archiving parent compiler/runtime sources omits the kernel submodule header included by native_entry_slots.h, so the isolated reader build stops before testing. Include entry_slot_instruction.h and Linux helper scripts used by the controls from the recorded parent gitlink at their original relative paths, retain that failed build, then rebuild and rerun the focused controls. This is snapshot repair; no kernel source or entry encoding changes.

October24 [native pointer import replay/CSV](../../../archive/experiments/v-linking/native-pointer-data-20261024/analysis.md): retaining runtime and compiler trees plus selected RT image scripts still omitted experiments/rt-live/workload_processes.h, included relatively by the common native controller. The original baseline and module builds passed, but the changed controller stopped before its guest. Restore that committed shared header at its original path and resume the native-link stage; retain both the refused controller build and successful KVM resume. A script's directory is not its complete header closure.

On 2026-10-24, P edited source intake during WK’s long compiler build. The shared runner now freezes that Python producer with its helper packages, preserves the real repository root separately, and records the producer bytes. A relocated-producer readback and detached failure/log control exercise the boundary. A concurrent newer P table remains intact: completed source/effects data can join its explicitly retained binding cut. The [study/CSV](../../../experiments/wk-change-study/analysis.md) distinguishes that join from an independent rebuild.

The [October25 stack-flag replay/CSV](../../../archive/experiments/p-asm-files/change-stack-flags-20261025/analysis.md) finds that a retained plugin binary can predate the headers archived beside it. Rebuilding only the candidate changed two futex permission tables even though its address-ABI counter stayed zero there. Rebuild the baseline from the same complete source snapshot with only the candidate patch removed, then compare source hashes, permission tables and admissions before attributing a gain. Retain the mixed-artifact replay as diagnostic evidence rather than counting those unrelated changes.

The [October25 V frozen-name audit](../../../archive/experiments/v-linking/frozen-units-20261025/analysis.md) repeats the incomplete compiler snapshot: the first reader build omits `kernel/kernel/ebpfos/entry_slot_instruction.h`, and the native extractor omits `tools/componentizer/native_constant_formals.h`. Both stop before execution. Archiving the committed tools/runtime trees with their original directory layout and the required kernel instruction header restores both builds; all34 focused controls pass. Exact failed builds, frozen producers and the two census-name cohorts remain under `results/v-frozen-link-units-20261025/`; no new KVM is claimed.

The [October25 early-inlining check](../../../archive/experiments/v-linking/early-inlining-20261025/analysis.md) restores a retained native image source tree that lacks architecture makefiles and the frozen RT `entry_build.py` helper. Module preparation and the first changed-source guest setup stop before publication; same-pin Kbuild metadata, architecture/objtool sources and the committed RT helper tree restore the SDK. Frozen tools now take an explicit repository path for read-only Git source retrieval. The source-unit driver also edits the retained `.native-original.c` body when the image C file is an export wrapper. Raw setup failures, resumed source journal and exact frozen inputs remain under `results/v-early-inlining-20261025/`.


The [October25 P rebuilt-image replay/CSV](../../../archive/experiments/p-asm-files/rebuilt-image-binding-20261025/analysis.md) also requires the entry builder’s primitive aliases: `bounds.so` must name `global-bounds.so`, not the optimizer’s `bounds.so`. A restored source extractor must support the consumer’s `--native-symbols` option. Removing check passes alone does not disable checks nested in other passes or entry preparation: use the existing direct mode’s empty scope. Final scope and insertion-counter audits cover all 190 emitted units; setup failures remain separate from KVM binding outcomes.


The October25 [views consolidation](../../../archive/experiments/org-20261025/kernel-views/analysis.md) first tries a partial relink of an older retained archive. Current view headers require `ebpfos_prog_native_result2`, absent from that archive's old BPF core. Keep the failed link and use complete matching source/configuration builds on both sides; repairing one missing symbol would not establish a consistent header closure. A fresh external hold module is built against the matching release and split BTF before the successful task-transition KVM replay.

## Archived Python layout after organization, 2026-10-26

The [WK recovery/CSV](../../../archive/experiments/wk/wk-resume-20261026/analysis.md) finds an archived census runner missing its moved work-pool import, then resolving the cache import against the live repository instead of the archive. Copy the actual orchestration dependency and put the archived repository root on its Python search path; the frozen compiler stays unchanged. After source verification finishes, entry-tool capture also asks the old archive for the new tools/eval/whole_image directory. Select the census directory and guest module from the captured layout instead of assuming the live layout. Sixteen focused host controls include a real archived-package import; pending entry checks remain pending, not compiler or verifier rejections.

The [October26 V frozen-source intake/CSV](../../../archive/experiments/v-linking/f1-frozen-intake-20261026/analysis.md) finds seven available functions falsely refused because intake checked the live kernel checkout after their two C files were consolidated. The builder now checks the selected revision’s Git file list before lazy extraction, and compiles from that frozen tree. The retained preparation comparison has seven gains and zero losses. An image-link attempt naming the host pahole was stopped before testing and repeated with the preceding run’s retained binary; it receives no execution credit.

The [October26 V closed-ABI host controls/CSV](../../../experiments/v-linking/f1-closed-abi-20261026/analysis.md) initially copy frozen tests without their original relative tree, so their archive test cannot find the reservation compiler and then Linux’s initcall-order helper. Preserving `runtime/tests`, the consuming `tools/componentizer/native_set` tree and the same-pin kernel helper restores all 109 controls; both setup failures remain retained. The new Boolean test also distinguishes preserved computations from the calling convention that is intentionally restored.

The [October27 V private-record epoch/CSVs](../../../experiments/v-linking/private-record-epoch-20261027/analysis.md) finds that two retained source trees differ by one `task_struct` pointer even though their driver C source matches. Initial objects built against the other headers receive no KVM credit. Rebuild the frontend inputs, source ABI declarations and cold module against the journal image's frozen header tree; preserve its debug-prefix map and source initcall archive. The separately linked `init/version-timestamp.o` also contains `init_uts_ns`, so it is not merely a banner string and must keep the matching declaration context. An unchanged aggregate may replace only the existing separately linked objects, never aggregate members.

The [October27 V concurrent F1 replay/CSVs](../../../experiments/v-linking/concurrent-execution-20261027/analysis.md) finds a path dependency hidden by the command dispatcher: direct library use imports old entry_build without the dispatcher's sys.path setup and fails before a guest. Import the existing runtime.link.sdk helper directly; a fresh full 44,088-entry KVM publication succeeds under integrity traffic. The replay report also needs its retained machine-object receipt path relocated with the other frozen inputs. Preserve both setup failures; the corrected background report validates readiness and drain, while its unchanged default output is byte-identical to the previous CSV.

The [October27 V repeated host controls/CSVs](../../../experiments/v-linking/repeated-execution-20261027/analysis.md) first add -Werror to a frozen-SDK host build and stop on its existing UAPI userspace warning and signed state comparison. Retain the failed build and use the same -Wall -Wextra flags as the already-shared epoch/task commands; both updated controllers then build, and real KVM checks pass eight migration cycles and sixteen changing tasks. No header layout, verifier option or kernel flag is changed to quiet the warnings. The unchanged kernel modules, their frozen SDK reference, exact host commands, compiled controllers and source snapshots remain recorded.

ORGC's [compiler command move](../../../archive/experiments/organization/orgc-compiler-driver-20261027/effects/analysis.md)
finds the same source-closure issue in host dispatch: existing source-bundle
filters keep Python and shell files but omit the new command manifests and
top-level compiler command. Updated bundles retain both. An older saved
compiler still uses its original frontend; a separately captured host adapter
catalog must not advertise new command interfaces for its old modules. Six
host driver/snapshot tests cover current bundles and old or partly converted
sources. Compiler C++ inputs and all recorded ELF bytes stay unchanged.

The [V operations-map execution and CSVs](../../../experiments/v-linking/operations-entry-20261027/analysis.md) show that changing Makefile.btf encoder flags alone does not invalidate a cached final BTF target in the reused build directory. Touching the frozen link script, with no content change, forces the stock BTF regeneration; both the cached and regenerated images are retained. A networking-disabled guest also refuses SOCKET_FILTER programs before verifier output: use a supported SYSCALL sleepable positive ARRAY helper control before attributing a private-map refusal to helper restrictions. Rebuild external modules after native BTF changes and resolve compiler-generated module type IDs in the live numbering.

The [V component epoch API and CSVs](../../../experiments/v-linking/component-epoch-20261028/analysis.md) repeat the partial-SDK trap: copying tools/lib/bpf, tools/include and tools/build omitted root scripts/bpf_doc.py and include/uapi/linux/bpf.h, which libbpf uses to generate bpf_helper_defs.h. The first library build stops at that missing script; the first test preparation starts no guest because descriptor objects are absent. Restoring both dependencies and including Linux types before bpf_helpers.h builds the frozen SDK and descriptors. All seven subsequent KVM guests pass; original preparation failures and the failed descriptor source remain raw. Reusable SDK, libraries and objects are retained under /workspaces/v-inputs/component-epoch-20261028/.

The entry-object client SDK also needs `scripts/bpf_doc.py` and `tools/arch` when libbpf rebuilds helper definitions and architecture wrappers. The [RT workstream CSV](../../../archive/experiments/rt-linking/results.csv) retains both omitted-dependency failures and the successful frozen-SDK KVM replay. The [November4 TEST host-input recovery](../../../experiments/testclean/analysis.md#cross-module-host-regression-and-recovered-epoch-inputs-november-4) repeats the missing root-script dependency while reconstructing the real pre-epoch library from its recorded SDK. Restoring that SDK's original generator completes preparation and the existing host ELF/library compatibility cases pass; this recovery runs no KVM migration. The documented durable bundle had been empty, and its remover is unknown.

The WK [trusted-source integration CSV](../../../experiments/wk-whole-kernel/w2/runs.csv)
records a kernel snapshot assembled over the wrong base: using W1's final
patch pin instead of its archived source-base pin omitted the matching BTF
header and failed on `btf_type_is_scalar_region`. Overlaying every committed
change from the actual recorded base repairs the build without changing the
shared checkout or another workstream's changes. An output's final patch pin does
not identify the base of a reusable source tree.

The independent entry-link field update encounters an incomplete committed
C4 source set in `results/v-l5-links/kernel-build.log`: `bpf_verifier.h`
includes `linux/bpf_native_abi.h`, but that header is absent from the commit.
The V execution input uses the coherent a2e8ab443 source plus its committed
map support and the current link changes; it does not copy P's unfinished
header into a claimed committed build. `kernel-build03.json` and the guest
config retain that scope. This permits testing the independent link code and
does not establish integration with the unfinished C4 source set.

The October 29 [A1 pilot](../../../experiments/aot/a1/analysis.md) repeats this
problem across configurations: W2 BPF source uses a task callback offset of
0x7f0, while an unrelated defconfig native image uses 0xb38. The first linked
image crashes in task release. Rebuilding native/AOT from the source input's
configuration restores matching output in KVM. The export driver now compares
source/image configuration settings before export (excluding only pahole's
metadata version). The failed boot remains in
`results/aot-a1/linked-pilot-first/`; it receives no successful image credit.

The [P native-source producer](../../../archive/experiments/p-compiler/c5-native-source/config.json)
also retains the configured native full-LTO input before machine emission.
Field relocations and a newer backend cannot refold an old `sizeof` or
pointer stride. Recompile from that native source input; do not rewrite
equal-valued integer literals. The focused KVM control passes, while the
original A3b failing boot remains open for fresh-source integration.

The A2 full prepared-image export then finds a metadata part of the same
recipe mismatch: pahole 1.25 omits ordinary global-variable BTF, blocking
428 entries at native data import. Passing the source recipe's pahole 1.31
restores the existing global-variable feature and removes all missing-variable
failures. Together with the generic ref-section split, the final KVM image
gains 417 replacement bodies; other loader/emitter refusals remain native.
Raw before/after exports and the gain are retained in
`results/aotlink-a2/all-export/`, `final-export/` and the
[A2 analysis/CSV](../../../experiments/aot/a2/analysis.md).

The [L8 module fixture](../../../experiments/v-linking/l8/analysis.md) repeats
missing variable metadata with a newer encoder: selecting pahole 1.31 alone
still leaves its table's BTF VAR absent under the default module flags.
Passing L6's retained full `--btf_features` recipe, including `var` and
`global_var`, restores the real table record. The earlier missing-record
failure stays under `results/ptview-l8/kvm-3/`; it is not an admission failure.

The V L5 module-argument build repeats a moving-base mismatch: its first source
export stayed at one kernel commit, while an incremental retry read newer HEAD
versions for only the overridden files. The verifier then named a kernel rule
enum absent from that export. Keep the source base fixed across retries and
apply the owned changes to that same base. The setup failure is retained in
`results/v-l5-module-args/mixed-base-kernel-build.log`; it supplies no verifier
or execution result. `modules_prepare` also did not generate `Module.symvers`:
the fixture build reported missing kernel exports until the normal `modules`
target produced them. The complete source, commands, generated SDK and tested
images remain under `/workspaces/v-inputs/l5-module-args/`.

The October29 MMIO verification source archive [record](../../../experiments/p-compiler/c5-word-memory/analysis.md) follows live-checkout failures that included a Clang lexer error and segfault while a source file was rewritten. A fixed main-plus-owned-code source archive retains its pinned kernel and prepared include context, including the standard header-export helper and saved refcount command. Compiler tools from different input roots also need separate build caches: EBPFOS_TEST_TOOLS selects that cache, and lit forwards it to its child processes. EBPFOS_TEST_HISTORY supplies the read-only history fixture for the existing historical-commit assertions without attaching the input archive to a Git worktree. The ordinary default is unchanged. Preserve constant pools in export preparation and their data sidecars in the final link; missing these produced retained ENOENT and undefined-pool setup failures. Exclude bulky retired history payloads from the test input and remove a superseded input copy immediately. The raw setup failures remain under results/compile2-word-memory/.

SECTION’s configured AOT boot reached exec but retained futex code used an old task field offset while the current native definition used the new offset. The C source checksum was unchanged. A source-file checksum alone cannot select the refresh class after header or configuration changes. The existing source-ownership reader now exposes physical compiled record layouts; compare those retained layouts with the current native IR and rebuild the affected translation units together. Focused unit and KVM evidence is under `results/section/source-layout-reader-*`. No runtime check or per-function fallback is added; full-image startup remains a separate required check.

Rung 1's complete export repeated the stale-executable case: an exporter built
before the production loader's source-context repair still supplied a tracing
target during its trusted retry. Updating source alone had not changed that
prepared executable. Every ladder recipe now declares the existing exporter
build before verification. Source-context and stage-order units pass, and the
actual rejected retained input JITs and exports in KVM with the rebuilt driver.
The original guest and compiled source inputs are unchanged; no verifier rule
or native exception was added. The [exporter integration PoC](../../../experiments/aot/a3d/rung1/current-exporter/analysis.md)
keeps the earlier driver and its raw failure. Full-rung boot remains pending.

Rung 1's dynamic native-callee storage integration repeats the image-cohort problem
with generated private names. A separate tool guest has the same configuration
but names the old target's read-only string differently, so complete export
stops at an unresolved strong symbol. Rebuild the native image and capture its
object, optimized IR and non-LTO modules together through the existing builder;
use that image as verifier/JIT guest and native oracle. Fresh actual failure
inputs then JIT/export in KVM, and native BusyBox/virtio output matches the prior
reference. This is a matching-input control, not a full AOT boot result. The
[matching-capture PoC](../../../experiments/aot/a3d/rung1/dynamic-callees/analysis.md)
retains both failed exports and their original source archive.

The [Linux dispatch Source control](../../../experiments/v-linking/l9/linux-dispatch/analysis.md)
repeats the prepared-input mismatch in a kernel header. Its retained tree
lacked the already committed native-sequence context reader: real Source
programs loaded and JITed as trusted, but socket table population still
refused them. Refreshing that shared header makes the same emitted methods
publish and execute in KVM. Keep the stale image and table-specific failure
separate from the final execution result; a source commit label does not make
a prepared kernel tree a clean checkout of that commit.

The [October31 IMAGE volatile-pass integration](../../../experiments/aot/a3d/rung1/compiler-snapshot/analysis.md)
finds a newly shared compiler decoder under kernel/include, outside the
tools SDK retained by older snapshots. Its missing header stops the compiler
build before any function decision. The existing snapshot helper now retains
the committed kernel include tree and repairs missing files in both source
trees. A fresh/completed-cache C-reader unit preserves retained header patches;
the repaired frozen pass then builds and passes real KVM memory comparisons.
The later alias-extractor integration finds the same trap in a subsystem's
internal function-layout header: an include-directory prefix is still too
narrow. Retain tracked kernel headers wherever they live, together with the
SDK trees. Fresh/cached subsystem and architecture controls, the actual frozen
build and real KVM split-product comparison pass; cached patches survive.

The October31 staged network handoff also retains a positional-only census
binary after the current packager starts passing `--native-entry`. Refresh
terminal tools without relabelling or repeating completed source compilation.
The [compiler integration report](../../../experiments/aot/a3d/rung1/compiler-snapshot/analysis.md)
keeps the old usage failure, the passing actual-input package/emission and
the later trusted-load `EINVAL` in the original older network guest separate.
The matching minimal guest passes the real helper/JIT/link execution control;
that cannot establish compatibility with the older guest.

The following SECTION derived-helper repair also changes the frozen census
interface: the current collector needs `.BPF.derived_sections` to distinguish
inherited helper placement from an original LLVM section. The previous frozen
helper omits that record even while packaging succeeds. Rebuild the shared
helper from the published fix, preserving other producer identities and old
receipts. The [same integration report](../../../experiments/aot/a3d/rung1/compiler-snapshot/analysis.md)
keeps the missing-record unit failure, corrected repackaging and real KVM
caller-join execution separate from complete configured-image proof.

The [November4 shared packager input refresh](../../../experiments/testclean/analysis.md#shared-packager-input-refresh-november-4) repeats the companion-tool mismatch: the current census passes `--source-objects`, while frozen rung1/rung2 executables exit2 with legacy usage. RUNG2 refreshes the existing shared packager and qualifies its actual output on the matched engine. TEST runs that same deployed executable in the existing Native49/Native42 source-constant-pool KVM checks and aligns the canonical preparation paths while retaining Source/backend profiles. The fixture uses the existing `SECTION_CENSUS_COMPILER` selector so another freshly built helper cannot silently replace the deployed input under test. These are finite execution qualifications, not new complete rung A/B results.

The [November4 finite runtime check](../../../experiments/aot/runtime-rungs/retained-components/analysis.md#optional-feature-input-on-the-finite-runtime-path-2026-11-04) repeats the optional-input trap: fresh preparation exported a nonexistent native-adjacent feature capture, causing the assembly pass to abort even on bodies needing no alternatives. Clear inherited feature input and export only an existing matching capture; let the assembler require real feature data when an alternative uses it. Existing host present/absent controls, real Source emission and Native1 KVM trusted loading qualify this input repair. Separate finite publication still fails at an unreserved native entry; a current rule header also cannot be substituted for Native1's older scoped-function wire form. Neither failure justifies fake feature data or a passing publication claim.

The [November4 prepared-runtime intake repair](../../../experiments/aot/runtime-rungs/retained-components/analysis.md#prepared-runtime-input-reuse-after-producer-retirement-2026-11-04) finds a surviving staged object while `entries.json` still names a retired producer. Prefer the staged snapshot when preparing the guest manifest, and read gzip ELF metadata through the existing common reader. The old frozen loader also lacks the newer transport/member-row support; rebuilding current code still needs the captured kernel's matching rule header. Earlier headers require their scoped-function-record bit, while current headers reserve that field as zero. Host snapshot tests, both header-profile builds and real mixed-tier Native1 load/publication/parity/detach qualify this repair; the current-header build is not a new-kernel execution claim. A subsequent retry with replacement retained inputs also finds stale staging symlinks: the same preparation directory must replace its old object links, including dangling links, while preserving a selected local snapshot. The existing host case and a restaged matching Native1 transaction qualify that retry behavior. The next retained-plan check finds the optional legacy-frame sentinel `-` incorrectly listed as a guest file; preserve the sentinel in the load plan and omit it from transported files. Its real linked-input staging failure, host regression and corrected matching Native1 KVM transaction are retained in the same PoC. TEST's [retained scoped-image rerun](../../../experiments/testclean/analysis.md#matched-source-record-readers-on-the-retained-scoped-image-november-4) reproduces both sides: the current target-prefix writer with an older reader yields invalid receipt JSON; a new reader with current UAPI yields EFAULT on the older captured kernel. The existing per-scope KVM check passes after selecting the new reader rebuilt with the original public header and the conditional scoped-record initializer, now published unchanged by LINKbd70a71289. Keep both failed input pairings, not a compiler/verifier regression label.

The [retained replay handoff](../../../experiments/aot/runtime-rungs/retained-components/analysis.md#replay-bundles-use-the-shared-transaction-preparer-2026-11-04) repeats the same selected-input lifetime problem in a second staging loop. It omits operations and authority metadata and keeps baseline object links after replacement. Delegate final bundles to the existing runtime image preparer, carrying native exception records to its member writer; retire a stale plan when no compiled entries remain. The shared writer also replaces legacy metadata symlinks before writing, preserving the earlier producer directory. Host sidecar/replacement controls and a real finite matching Native1 replay qualify that integration. Nonempty operations/authority sidecars and no-entry retirement are host controls, not guest method-publication or all-native execution claims.

TEST's [November4 direct-source record check](../../../experiments/testclean/analysis.md#callback-data-and-current-direct-source-record-tests-november-4) first selects a minimal BTF lacking the fixture's required native prototype, then exposes an obsolete synthetic-caller assumption on the matched image. VERIFIER4127ab9a92 already emits the actual C entry; the test adapter now changes only its fixture section and preserves bodies, prototypes and metadata. The existing instruction comparisons, verified read execution and unsafe trust-forwarding refusal pass in KVM. Both earlier failures remain setup/test-interface records, not new compiler/verifier regressions.

LAYOUT's November4 archive move (`af92f76473`) repeats the flattened-path trap
in live build inputs: it rewrote the whole-image source key, the compiler
capture prefix, the watch fingerprint and the archived framework's borrowed
input link to `archive/experiments/p-asm-files`, while `prepare-batch.py`,
`rebind-objects.cpp` and `image_input.py` were never moved and are still
invoked from `experiments/p-asm-files` in the same function. The source key
then raised "required preparation inputs absent" before any compilation, a
fresh `image_input` import failed, and the capture/fingerprint prefixes kept
only archived subfolder sources. TEST's host extract records that missing-input
failure identically before and after DEDUP; TEST restores the live paths and
archives nothing. A move that rewrites consumer paths must prove each referenced
file actually moved.

The November23 subsystem-discovery repair updates only the independently
requested host catalog reader, while keeping the isolation image and its other
tools fixed. A full-input scan repeatedly called `Function::hasAddressTaken`
for every instruction operand; long intrinsic use lists made that repeated
read take11.5 hours. Fully parsed inputs already expose every use, so read-only
workers compute address-taking once per definition before temporary
simplification clones exist. Lazy report inputs retain their body-by-body
handling. Inventory roots now select component groups before their closures
are materialized, with all source/owner graph facts still available. The real
virtio-net control compares every field of53 function and6 operations
components to the retained full-catalog selection,59 identical/0 different.
A root-scoped raw catalog covers those requested roots; an ext4 catalog is
not an input universe for scheduling/timer discovery. The finite comparison,
raw timing and remaining execution limits live in
[the discovery experiment](../../../experiments/usecases/component-composition/parallel-discovery-20261123/config.json).
