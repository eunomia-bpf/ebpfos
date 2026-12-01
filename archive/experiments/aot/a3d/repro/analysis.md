# Rebuild the configured rung through A and B

## Question and current status

Can the existing rung and measurement commands rebuild the configured Linux
source, compiler tools, complete export and linked image, then reproduce A
(complete compiled-body load/export) and B (native/AOT workload comparison),
without another workstream's retained build inputs?

Audit observation: 2026-11-03 08:05 UTC. The published rung-1 Native49/AOT51
and rung-2 Native42/AOT45 comparisons passed. Neither passing cohort was a
clean-commit source build: both retained shared drafts and composite compiler
profiles. The fresh rung-1 proof is in progress in `/workspaces/repro-inputs`, with
raw commands/output under `results/repro-rung1/`. Its native build was active at the initial audit;
fresh A and B were pending. Later attempt/resource observations are below. Rung 2 has no fresh rebuild proof here, and higher
rungs remain unproven. Host tests below do not supply either guest verdict.

## Published cohorts and exact evidence

Rung 1 captured native image, relocatable object, ELF/BTF, optimized full-LTO IR,
resolved config and non-LTO startup C modules together at kernel
`2145f9d7f175faab45921609747a2d2a9bf5f246`, with recorded shared drafts. The
capture is `/workspaces/VERIFIER-inputs/rung1-current`. Its source list is
`source-modules.json`: linked IR plus startup `gdt_idt.pi.bc` and
`map_kernel.pi.bc`. The complete final export is
`aot-inputs/full-export-line-info/manifest.json`; the production link produced
AOT51. BusyBox, virtio block and host-captured console bytes matched Native49.
The final binding took 550.197 s, export 900.930 s, link 167.069 s and existing
B function including link 181.224 s. These are historical measurements, not
predictions for the fresh run.

The owning record is `../rung1/analysis.md` and its `config.json`. Original raw
paths were compressed: `results/rung1-minimal.tar.gz` contains
`rung1-minimal/native49-frame-memory/{function-check.json,bind-command.json,export-command.json}`
and the completed function-check receipts. `results/verifier-rung1-current.tar.gz`
contains `verifier-rung1-current/{native-command.json,all-source-command.json,kernel-shared-drafts.patch}`.
`/workspaces/.agent-state/full-test/functions.md` independently records the
completed A/B pair and distinguishes subsequent runtime/live failures.

Rung 2 captured the same product classes together under
`/workspaces/IMAGE-inputs/02-network-current-v6`, at kernel
`34d129c5dd1d9c740591bdea02a535227ba6aa82` plus its recorded drafts. Its final
Native42/AOT45 pair passed BusyBox, virtio block/console, actual virtio-net
packet exchange, loopback TCP and Unix-socket delivery. The final production
link took 204.524408 s, B 220.019208 s and receipt-reusing A 5.933695 s. Final
export collection took 325.249356 s after completed guests and retry collection;
that number is not fresh guest runtime. Source recovery had separately
completed in 3073.164321 s.

The owning record is `../rung2/analysis.md` and its `config.json`. Exact final
recipe: `results/rung2-network/current-v6/rung2-function-check.json`. Actual A/B
commands and statuses: `function-check-function-address/{A,B}-{command,status}.json`
below that raw root. Earlier AOT43 callback failure and AOT44 pre-guest setup
failure remain separate from the passing AOT45 result.

## Hand steps and retained dependencies

The compact inventory is [dependencies.csv](dependencies.csv). The actual
historical sequence was:

1. Configure tinyconfig with BusyBox/AOT fragments and cumulative features.
   The supplied network config initially omitted Unix sockets; the corrected
   network fragment explicitly requests NET, INET, UNIX and virtio-net.
2. Select the patched native BTF encoder explicitly, then run
   `tools.aot.build --native-only --native-ir` to capture the complete matching
   native/source cohort. A separately rebuilt export guest had incompatible
   generated private symbol names; matching config alone did not fix it.
3. Assemble a retained composite compiler profile, pinning updated extractor,
   packager and backend independently of older frontend plugins. Native49's
   profile linked to `/workspaces/rung1-inputs/compiler-20261031` and the UNITS
   extractor. The final v6 backend was supplied separately during binding.
4. Compile every captured source module with the existing `compile-source`
   command and shared `/var/tmp/ebpfos-source-cache`. Prepare the complete
   corpus with `tools.aot.census`; extract KOperation bindings from the actual
   native ELF and apply them with `tools.aot.prepare_image_inputs`.
5. Discover retained private-callee providers manually for rung 2, then
   regenerate standalone providers and the complete closure after packager
   repairs. `private-imports/providers.json` maps exactly all 25,877 compiled
   root names to their prepared `load.bc`; its native-symbol file contains
   26,457 native function names. These are historical cohort sizes, not fixed
   limits or configuration values.
6. Rebuild the production exporter after loader changes. Run complete KVM
   `census_export` with matching native image/object/config and consume its
   exact final manifest in the production Kbuild/objtool AOT link.
7. Drive the existing A/B test functions through hand-written `python -c`
   controllers. Supply the external 1 MiB block oracle and run the declared
   BusyBox/device/network workloads, comparing both output streams and console
   bytes. The block begins with `EBPFOS rung 1 virtio block` plus a newline,
   followed by zeros; its guest workload checks the first sector and size.
8. Preserve and explicitly retry failed transactions; restore archived source
   and prepared scratch after cleanup; retry unfinished transport guests after
   the maintainer pause. Remove only ended workstream-owned boots scratch after
   AOT44's link succeeded but guest setup failed. No incomplete guest receipt
   supplied a compiler/verifier verdict.

A concrete rung-1 mismatch prevents replaying the archived recipe literally:
its A command exports `aot-inputs/full-export`, but B links
`aot-inputs/full-export-line-info/manifest.json`. The passing run manually
rebound `/var/tmp/IMAGE/native49-frame-prepared` using
`frame-memory-bpf-codegen-14cafa4f78b1f069`, then separately exported
`full-export-line-info`. Both actual commands are retained in the archive
above. A source rebuild must make A produce the same manifest that B consumes.

Disk recoveries included archiving/relocating old lowered/prepared/unbound
objects, preserving original paths by symlink, restoring source for full
recomposition, and retiring superseded copies after use. An attempted later
unbound-object restoration was unnecessary: binding reemits retained
`load.bc`, rather than consuming those old `compiled.o` bytes. These historical
restoration instructions are not an additional source-build prerequisite.

Checked live during this audit: Native49 image/object/ELF/IR and final export
manifest remain; its `/var/tmp/VERIFIER-rung1-current/compiled` and
`/var/tmp/IMAGE/native49-frame-prepared` do not. Native42 IR remains, but its
`/workspaces/rung2-inputs/source-complete.tar.gz` was intentionally retired.
The rung-1 measurement config explicitly reconstructs a census while reusing
old images/export. That is not an independent source-to-A/B rebuild.

## Repaired toolchain that the passing runs integrated

The existing native encoder builder is `scripts/build-pahole-globals.sh`:
upstream dwarves v1.31 plus maintained static-storage, native-ABI and
linkage-name patches. The ordinary `scripts/pahole-globals.sh` supplies the
existing global-variable feature. System pahole or a matching version string
alone does not reproduce those metadata semantics.

Rung 1 integrated generic native assembly import binding (`9a9ae598322b`),
dynamic native-callee storage (kernel `cd88892a5be7`), singleton function-address
and direct-self-call JIT fixups (matching kernel `2145f9d7f175`), constant-user
packaging (`1f475108cf`), native transfer-frame/address/liveness (`ea9c570143`),
and BTF zero-size instruction line-record repair (`5adb71385c`). Native32 had
exported and linked incorrect self-call relocations; Native49's first AOT50
then reset because a carried startup GDT instruction used the wrong frame.
The final v6 cohort fixed those independent defects.

Earlier necessary integrations are documented in
`../rung1/compiler-snapshot/analysis.md`: complete frozen command/build/header
assets; optional imports and IRQ preservation (`3026ec9cc9`, `832db53688`);
KOperation binding (`71a2b57d61`); pool BTF (`c3866fa6f0`); physical BTF
(`f2841798fc`); volatile memory (`359006ef58`); derived sections
(`7dd6d9f244`); callable-alias extraction (`b0eea25978`); original-entry address
packaging (`43df0040b1`); executable permission preservation and atomic
publication (`d37641b87a`). The existing loader/source-context repair
(`cac1aee117a`), libbpf extern metadata, anonymous retired jump-table handling,
large-input read-only disk/ramfs transport and real console-byte comparison
also had to reach their executable producers. No source stage-removal profile
was found: actual `compile_source.py` resets frozen stages and derives the
ordinary shared stage sequence.

Rung 2 additionally integrated retained transaction recovery (`59a53f4d82`),
global-type extractor adoption (`36c9644b32`), exporter allocation repair
(`73541e8b34`) and native BTF initialization (`1a3903e979`), private callee
composition (`b080b29af7`), stale binding input removal (`eadd55bc29`), native
storage preservation (`4006b1a6ca`), transitive storage rebinding
(`df825b46a2`) and injective callback identities (`247d244a39`). The old
callback composites had already lost target distinctions and required full
standalone-provider regeneration. Real export OOM at 4 GiB required an 8 GiB
rung-specific export setting. The canonical B guests still used 2 GiB.
Expected shell wait diagnostics from deliberately stopped network servers were
suppressed at their source; other workload output remained compared.

## Historical shared drafts and fresh source identity

Native49's archived `kernel-shared-drafts.patch` records exactly two changes:
`include/asm-generic/vmlinux.lds.h` collects `.ref.rodata.*` along with
`.ref.rodata`; `kernel/ebpfos/views.c` sizes task entry bytes with
`sizeof(entry_native_nop)` instead of `MCOUNT_INSN_SIZE`.

Native42's `results/rung2-network/current-v6/kernel.patch` records the same
linker wildcard plus indexed native kallsyms extern resolution in
`tools/lib/bpf/libbpf.c`. These captures were tested shared trees, not clean
kernel revisions. Current source/tool revisions and build counters can differ;
matching A/B verdicts would establish a new functional cohort, not identical
historical bytes, timings or complete Linux-path equivalence.

The active fresh run preserves repository/kernel commits and dirty state,
tracked draft patches and untracked inputs under the timestamped
`results/repro-rung1/source-*/` directories. Its eventual acceptance report
must identify the snapshot actually used and the build-read dependencies;
a later tree-cleanup commit does not retroactively make earlier inputs clean.

## Landed provider discovery and focused validation

Commit `f3035784cb568d6cf1e0e592683942546c628c50` (`REPRO: discover and compose
source providers during census`) extends `tools/aot/census.py` itself. Without
an external provider map, it first packages every selected provider to restore
its ABI, derives the provider map and native names from the actual corpus/ELF,
then uses existing `source_imports.h` fixed-point composition before emission.
That shared composer already applies native storage relocation after closure
and uses the repaired callback identities. Explicit supplied-provider replay
continues using the same implementation. No new tool, wrapper, per-function
exception or ordinary call-path operation was added.

The appended transitive private-ABI `root -> middle -> leaf` regression fails
against the prior census implementation and passes with the change. Four
focused closure/reuse/in-place refresh checks pass (24.84 s); the full existing
`tools/aot/test_census.py` module passes 20/20 (20.21 s). These are host
compiler/package checks, not a whole-rung execution result. Only this workstream's
production edit and appended regression were committed; foreign test drafts
were preserved. The remaining acceptance work is completion of the fresh
rung-1 source build, complete A export, production link and real B comparison,
followed by recording differences from the historical pair.

## Implementation attempts and remaining acceptance

Observation: 2026-11-03T09:44:58.317765+00:00.

The source entrypoint is
`python3 -m tools.eval measure --rung 01-minimal --work /workspaces/repro-inputs --out experiments/measure/repro --raw results/repro-rung1`.
It builds the maintained encoder, native source/IR and current compiler tools,
packages all providers, binds and exports through A, then passes that exact
aggregate manifest to the existing AOT builder and B measurement. The block
input is rebuilt inside the same input directory. Later-rung filesystem and
BPF probe inputs are also produced there; no fresh higher-rung pass is claimed.
Source/build work uses the existing content cache, rather than reusing
successful command receipts merely because their paths match.

The first native capture passed, then the pinned LLVM download failed with
curl 28. `attempt-001.log` and
`compiler-previous-000/build/bpf-codegen.gz` retain that failure. Commit
`7c5a7ab9df` puts CMake's normal transient-download retry policy in the existing
fetch loop. Five focused controls pass, and its real fetch of the failing file
succeeds. The third attempt subsequently builds the full backend from source.

The second native capture passed, then the new cache caller failed because it
omitted the required LLVM identity. `attempt-002.log` and
`compiler-previous-001/build/source-control.so.pipeline-bug.json` retain this
orchestration error. Commit `3b353bdb46` initializes that identity and adds one
focused orchestration regression.

The third native capture and compiler toolkit pass. Packaging-tool compilation
then exposes missing native-SDK headers. `attempt-003.log` retains the exact
`bpf/btf.h` error. Existing `compile_pass` now accepts the necessary flags and
the packaging tool links matching native Kbuild libbpf. All three AOT tools
compile in `aot-tool-build.log`. Eight host rung checks pass in `unit-host.log`.
These checks used `--noconftest`: concurrent global test setup failed on another
draft's `llvm::json::Array::erase` in `minimal_components.h`; that failure
remains in `unit-tool-build-internal-error.log`.

After packaging and binding, the new path retires only rebuildable
`compiled/*/{source.bc,program.o}` copies through the existing retention
function. Main source modules, lowered units, final BPF products, compiler
receipts and actual guest outputs remain. This avoids a duplicate corpus.

Attempt 004 passed native capture and the compiler/tool inventory, then
failed before function compilation: module entry `-m tools.compiler` could not
import `componentizer`. Its 0.048673 s exit is retained in
`compile-previous-000/compile-status.json`. Commit `9089f11912` uses the existing
script entry `tools/compiler.py` and string arguments. The focused orchestration
regression and the real script's help invocation pass; their evidence remains in
`unit-script-entry.log` and `compiler-entry-help.log`.

Attempt 005 used the same complete public command without `--resume`. Native
capture passed in 816.094067 s, current compiler tools built, and the three
source inventories contain 21,274 definitions. It was stopped after 568
completed Source records when a retained-input defect was established: the
actual x86 pass unconditionally reads `EBPFOS_ASM_FILES_FEATURES`, while the
shared environment still pointed at the old canonical cohort. This is an invalid
independence cohort, not a whole-source, A or B result. Its actual Source exit
is -15 after 3533.105157 s; `attempt-005-interruption.json` and
`attempt-005-source-partial.jsonl` preserve the reason and completed work.
Only this workstream's Source subtree was terminated. No complete A or B has run in
this cohort yet.

Memory waits are retained in `launch-memory.log`, `memory-wait.json`,
`memory-wait-004.json` and `memory-wait-005.json`. When memory was low during
untimed subprocess waits, only the outer controller was paused; active native
or Source children kept running. Attempt 005's controller resumed after its
actual command observed 19 GiB available. Resource waits establish no
compiler/verifier verdict.

## Differences already established

Current minimal fragments request ORC and reliable stack traces. Native49 used
the guessed unwinder. The resolved config difference is
`CONFIG_HAVE_RELIABLE_STACKTRACE=y`, `CONFIG_UNWINDER_ORC=y` and
`CONFIG_UNWINDER_GUESS` disabled. The authority is the current
`configs/aot-minimal.config`, rather than a copied historical resolved config.
Kernel/compiler/BTF changes are concurrent too, so an eventual numeric
difference cannot be attributed to this unwinder choice alone.

Third-attempt start:
`results/repro-rung1/source-start-1793695425751319001/source-state.json`,
repository `3b353bdb465777ff01af1494f5b7c420ea2853d6`,
kernel `48d5ee7c7070f5f77ed7f67f4f5d75e1815d54ef`.
The JIT alignment draft is recorded before/after its reused object's build.
`views.o` explicitly depends on `function_binding.h`; its debug metadata
contains the draft's `syscall_slot` at offset 320. Its source command and object
timestamp establish use of `views.c`. These are compiled dependencies, not
guest execution witnesses. Plugin path/symbols support inclusion of the dirty
`function_sections.cpp` implementation, not exact pass execution.

The run spans concurrent changes and reused Kbuild objects. Stage-boundary
source-state, patch and untracked-source archives do not freeze one immutable
commit-plus-patch snapshot. Historical Native49 linker/task-entry drafts and
Native42 indexed libbpf lookup are committed in the new kernel baseline.
Clean-commit acceptance remains for the freeze.

Commit `55bf013458` accidentally captured another workstream's optional
`work/fragments` API and test. Forward correction `59c731ccd6` removes only
those foreign hunks from the committed snapshot while preserving their exact
working-tree bytes for their owner. SDK and retirement fixes remain committed.

Fifth-attempt stage provenance is retained separately from the earlier draft
audit: `source-start-1793702704006466605`,
`source-native-built-1793703577102548426` and
`source-tools-built-1793703792348744745` under `results/repro-rung1`.
Their repository commits are respectively `bcb00cf49060c52a0fd11ed611f3655eb01b125c`,
`e8a95a9e9f4204eb720dc83e2611290af86bcddd` and
`560ae9bb588ccb7aeeb87ca9e91847e96483a918`; kernel commit remains
`4ec1d9d8fb618a6249daa8e417b355b8e5fe0be3`. The captured kernel drafts are
`arch/x86/net/bpf_jit_comp.c`, `kernel/ebpfos/function_native.h` and
`kernel/ebpfos/operations.c`. Capturing a draft establishes observation; the
dependency/consumption audit must distinguish it from actual use.

## Matching native feature metadata repair

The fifth Source environment's hidden retained inputs were
`CANONICAL/vmlinux.btf`, `CANONICAL/feature-bits.tsv` and
`CANONICAL/p-source-table.tsv`. The current x86 pass reads the feature table
unconditionally. No current production consumer of the other two legacy
variables was found; merely naming them is not evidence of a read. Commit
`0e737755f8` changes the fresh-image environment to discover its actual
native image's sibling `feature-bits.tsv`, uses matching BTF, and removes
inherited legacy static-call/table variables. The historical no-image path
retains its replay contract. Two focused environment checks pass.

The rung now invokes the existing `sections capture-features` command after
native capture. That command builds bpftool and libbpf from source in its own
inputs, instead of borrowing prebuilt kernel-tree tools. The existing BPF
capture attaches to `sched_switch` and sleeps to trigger scheduling;
`TRACEPOINTS=y` is available in minimal while `FTRACE_SYSCALLS` is not.
This diagnostic guest does not modify the linked workload image.

The actual fifth native guest capture passed: QEMU exit 0,
`FEATURE_CAPTURE_RC 0`, all 24 words and 768 feature/bug bits. Evidence is
`results/repro-rung1/matching-native-feature-capture/`, with host tool output
in `features-tool-check.log`. The captured table differs from canonical at
exactly bit 122 (`X86_FEATURE_EXTD_APICID`): canonical 0, matching native 1.
No workload effect is inferred from that single difference. The source command
wiring regression passes in `unit-feature-wiring.log`.

## Fifth-attempt consumed source drafts

All three stable kernel drafts are reflected in actual products. Reused
`bpf_jit_comp.o` contains minimum alignment 8, escalation to 16 and the
`native_frame && alignment > 8` realignment test in its IR; final
`native.vmlinux::__do_jit` contains the minimum-8 sequence. The native log
records rebuilding `views.o`, `function_entries.o` and `operations.o`.
Their Kbuild dependency files include `function_native.h`, and actual
`operations.o` IR contains the new module-symbol helper inlined into
`operations_storage_symbol`. These are compiled dependencies, not guest
execution witnesses.

All 39 compiler-manifest-selected cache records exist and match actual output
identities. The audit enumerates 403 normalized source inputs: 399 match all
three parent snapshots; `native_set/global_storage_views.h` and
`typed_kernel_globals.h` were committed during native compilation and match
the later two snapshots. Exactly two consumed source inputs differ from all
three captured commits: `whole_kernel/llvm_bpf/stack-args.patch` and
`whole_kernel/native_scalar_results.h`. These are genuinely consumed compiler
drafts. The current `batch_units.cpp` draft was not consumed. Later changes to
ten compiler files do not retroactively change the consumed versions.
The source input paths above are relative to `tools/componentizer/`.

`init-sections.so` contains the stable `function_sections.cpp` draft's
`NativeCaptures` and initializer lowering. Build paths also support use of the
stable `tools/aot/ld.py` and `native_set/namespace_private_bodies.cpp` drafts;
these lack the compiler cache's exact source-input receipts. The later
`source_declarations.cpp` draft is not attributed to native compilation.
The complete fifth compiler manifest and selected record metadata are retained
as `attempt-005-compiler-manifest.json.gz` and
`attempt-005-compiler-records.json.gz` under the raw root before the next build
replaces the current cache manifest.

## Sixth complete invocation (in progress)

The ordinary source command was launched again after `free -g` observed
15 GiB available. Native capture passes in 856.032943 s, followed by the owned
guest feature capture in 8.744030 s. Compiler/exporter/inventory complete and
the full Source command is running. At 2026-11-03T12:46:38.145456Z its partial
log contains 63 records, all at `compiled`. These are partial records only;
there is no fresh complete Source, A or B verdict yet.

Sixth snapshots are `source-start-1793708157419256253` (parent `6cef8b8fce`,
kernel `d10a192db409545cc726e7ea699cfe5cc8f68d6d`),
`source-native-built-1793709047563830998` (parent `614f184f7421`,
kernel `771829d85356573050785c889c30af5af76d7dc0`), and
`source-tools-built-1793709469317864451` (parent `30bb1b1dc0bf`, same kernel).
The initial kernel drafts `include/uapi/linux/bpf_kernel_rule.h` and
`kernel/ebpfos/views.c` became committed during native building. The JIT
alignment draft remains at native-built/tools-built. No single clean source
snapshot is claimed for this concurrent build.

The compiler manifest has 38 selected records; all exist and their outputs
match the actual tools, covering 368 source paths. Nine confirmed draft inputs
(relative to `tools/componentizer/`) are `btf_image_types.h`;
`native_set/{bound_object_consumers,cpu_storage_calls,global_object_uses,kernel_linker_arrays,static_data_identity,typed_kernel_globals}.h`;
and `whole_kernel/{llvm_bpf/stack-args.patch,native_scalar_results.h}`.
The owned identity-reuse change is under paired real-corpus validation;
its ordinary tool build uses changed-header dependency keys.

The actual `types.so` has no selected cache source receipt. Its full exact
source-input receipt remains unknown. Physical identity is stronger than an
assumption about tool paths: `types.so` and `subprograms.so` are each
byte-identical to the consistent candidate pair used in the paired replay.
This rules out that replay's old/new `ImageTypes` layout mix for these two
actual plugins; it does not invent a missing source receipt. Metadata is kept
in `attempt-006-compiler-{manifest,records}.json.gz` under the raw root.
Actual Source processes have owned BTF/features, absent legacy static-call/table
variables, and no canonical path in the inspected compiler control variables.

Ended fifth extraction scratch was removed after checking no open users,
retiring 6,844,376,313 bytes. Its three function manifests and the cleanup record
remain under `attempt-005-extraction/` and `attempt-005-scratch-retired.json`.
The diagnostic optimizer comparison uses independently pinned inputs.

## Completed native-inventory reuse validation

Commit `3e6e5e046d9c608a7564d2dc40f1b560097a17c6` lands the existing-analysis
inventory reuse consumed by the sixth run. The production net change is two
lines and the existing test net change is three. All 552 coherent before/after
type-stage pairs exit 0 and match each other and the retained original lowered
LLVM; 62 identity controls pass. Total child CPU changes by -0.89%, paired
process wall by -2.15%, and both medians are slightly higher. This does not
establish a substantial type-stage or end-to-end speedup. It removes proven
duplicate parsing without changing the outputs in the complete diagnostic
cohort. The dedicated [analysis](identity-reuse/analysis.md) and
[CSV](identity-reuse/results.csv) retain scope, negative timing result and the
separate mixed-plugin failure.

No production header bytes changed after the sixth build began, and its active
compiler files were not overwritten by the comparison. Twenty-eight ended
regenerable benchmark/debug paths were removed after checking active users;
original inputs, coherent tools, fault stacks and measurement records remain.
The complete source-to-A/B proof continues independently: at
2026-11-03T15:25:52.438140Z it has 1,800 completed Source records, all at
`compiled`, with no full Source/A/B verdict yet.

## One-time ended-cache cleanup during Source

At 2026-11-03T17:07:45.294520Z, REPRO used the existing cache collector on
`/workspaces/repro-inputs/cache`, with active journals and linked-input
discovery, under the maintainer's instruction to delete rebuildable outputs.
It retired 6,189 unprotected cache blobs (1,576,804,352 allocated bytes) and
retained all cache records/raw logs and 27,189 protected blobs. The zero target
belongs only to this single collection call; no ongoing cache setting was
changed. Regeneration is an ordinary content-cache miss through the existing
source command, rather than restoration of a hand-kept input. Exact metadata
is in `results/repro-rung1/ended-cache-cleanup.json`.

Source continued: 2,957 records at 17:07:49Z and 2,966 at 17:08:43Z, all
`compiled`. These remain partial Source observations, not A/B acceptance.

## Sixth invocation failed on queued scratch lifetime

The sixth Source process exits 1 after 18,274.145290 s. Its final journal has
3,350 completed records, all `compiled`, while `compilation-metrics.json`
states `complete=false`, 18,267.711173 s compiler wall and 2,980,462,592 bytes
peak whole-job RSS at two workers. No complete source manifest, A or B was
produced. `attempt-006-failure.json`, `attempt-006-compilation.partial.jsonl`,
`attempt-006-compilation-metrics.json` and the extraction/parent logs preserve
the actual failure.

The worker tried to copy
`/var/tmp/compiler-source-ekxys_6y/0/3350.bc` after that scratch input was
gone. Extraction had reached at least ID 21271, far beyond that worker.
The directory is now absent. Existing code yielded scratch paths into the
executor queue and copied each file to durable `compiled/<id>/source.bc` only
when a worker began. Ready inputs could therefore wait hours on an ephemeral
path. The identity of the remover is unknown; no cleanup owner is inferred.

Commit `e17bf8ad34` improves keyed journal continuation but does not fix
producer-before-queue durability. Traceback line text came from the later
working tree, while this process had loaded earlier Python code; that text
must not be mistaken for the actual executed producer implementation.
The repair is to retain each ready unit before it is submitted, within the
existing source command, with no new wrapper or function selection.

The outer Windows transport separately reported WebSocket EOF at 08:15:57
local time. Subsequent direct observations showed the remote parent continuing;
its actual terminal failure is the missing queued input above. Transport EOF
alone was not treated as an actual source verdict.

For the next fresh public invocation, `--jobs 8` is a test-local resource
choice, not a changed default or a new quota. Eight observed 720 MiB workers
plus the entire previous 2.776 GiB tree peak give an intentionally conservative
8.40 GiB estimate that double-counts the old workers. It is not a bound for
the remaining corpus. The maintainer's 12 GiB available-memory preflight remains
the launch condition for a potentially larger-than-8-GB job; measured whole-job
RSS and real outcomes, rather than a new memory policy, will remain evidence.
