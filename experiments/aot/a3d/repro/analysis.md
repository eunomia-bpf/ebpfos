# Rebuild the configured rung through A and B

## Question and current status

Can the existing rung and measurement commands rebuild the configured Linux
source, compiler tools, complete export and linked image, then reproduce A
(complete compiled-body load/export) and B (native/AOT workload comparison),
without another lane's retained build inputs?

Audit observation: 2026-11-03 08:05 UTC. The published rung-1 Native49/AOT51
and rung-2 Native42/AOT45 comparisons passed. Neither passing cohort was a
clean-commit source build: both retained shared drafts and composite compiler
profiles. The fresh rung-1 proof is running in `/workspaces/repro-inputs`, with
raw commands/output under `results/repro-rung1/`. Its native build is active;
fresh A and B are pending. Rung 2 has no fresh rebuild proof here, and higher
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
   the coordinator pause. Remove only ended lane-owned boots scratch after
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
compiler/package checks, not a whole-rung execution result. Only this lane's
production edit and appended regression were committed; foreign test drafts
were preserved. The remaining acceptance work is completion of the fresh
rung-1 source build, complete A export, production link and real B comparison,
followed by recording differences from the historical pair.
