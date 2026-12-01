# Relocated build inputs

These related records were merged on 2026-10-27. Each section retains the original observations, dates, limits and evidence. Rules remain in [CONTRIBUTING.md](../../CONTRIBUTING.md). The [lesson index](../../docs/dev/lessons.md) links to individual records; the [merge record](../history/2026-10-27-lessons-by-topic.md) lists the source files.

<a id="dependency-files-old-workspace"></a>
<a id="dependency-files-old-workspace--generated-dependency-files-retained-the-old-workspace-path"></a>
# Generated dependency files retained the old workspace path

A relocatable source checkout can reuse nonrelocatable generated dependency files. The resulting build failure may precede the experiment being measured.

<a id="dependency-files-old-workspace--what-happened"></a>
## What happened

The 2026-08-18 [historical split-reader-repair-result](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/split-reader-repair-result.md) reports a rejected dirty-preflight output directory, then stale bpftool dependency files naming `/workspaces/ebpfos` after host migration. Cleaning only bpftool’s reproducible products allowed the clean `36ce510c` run. Neither rejected attempt ran a VM. Raw successful rerun: `/home/will/workspace/ebpfos/results/split-reader-repair-committed-20260818a`.

The [whole result report](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/split-reader-repair-result.md) separates three earlier attempts from the successful committed rerun. An earlier preflight was rejected for disposable in-tree generated headers; the later dirty preflight completed. The first committed invocation then reused the dirty-preflight kernel output directory and was refused before compilation. A fresh kernel output directory exposed stale **bpftool** dependencies, a separate generated-products cache outside that fresh kernel output. Neither committed failure ran QEMU. This ordering matters: choosing a fresh kernel output did not invalidate every build dependency.

The successful command selected `EBPFOS_ADMISSION_PROFILE=fault-test`, `KERNEL_OUT=.build/kernel-x86_64-fault-split-repair-committed-20260818a`, and the retained run ID above. Its clean revisions were [parent 36ce510c](https://github.com/eunomia-bpf/ebpfos/commit/36ce510cd0f27df666b1177b1182c8088bd897f2) and [kernel 99e60ab3](https://github.com/eunomia-bpf/ebpfos-linux/commit/99e60ab335382aa9f2b314222189cae6fcf57a3d), release `7.1.8-g99e60ab33538`. The report records exit zero and split-dispatch, split-repair and overall test markers. Those markers concern the historical native/eBPF provider runtime on modified Linux; they are not present-day closure-complete stock admission. At the time of inspection no hosted check runs or commit statuses supplied additional execution evidence. This paragraph attributes the retained report, rather than claiming a fresh run.

<a id="dependency-files-old-workspace--root-cause"></a>
## Root cause

The build cache contained absolute paths tied to another container root. The first refusal was a separate historical source/output guard, not the dependency-file failure.

<a id="dependency-files-old-workspace--options-and-trade-offs"></a>
## Options and trade-offs

Full clean rebuilds work but cost time and disk. Invalidating the affected generated dependencies preserves large canonical inputs with modest diagnostic effort. Rewriting arbitrary paths can retain incompatible products. This infrastructure repair does not change Linux behavior, verifier semantics or runtime performance; today’s shared disk rule makes narrow invalidation preferable.

<a id="dependency-files-old-workspace--decision-and-rule-location"></a>
## Decision and rule location

[CONTRIBUTING.md](../../CONTRIBUTING.md) owns shared checkout and execution evidence; the maintainer’s no-copy constraint is retained in [user instructions](../../docs/user-instruction.md). The old-path failure was repaired. The historical source/output refusal is described as an observed old workflow, not a requirement to restore that guard. Current [design](../../docs/design.md) requires compiling the runtime and preserving stock verifier behavior; neither cache cleanup nor a clean source label establishes those properties.

<a id="dependency-files-old-workspace--notice-it-early"></a>
## Notice it early

On workspace migration, inspect generated `.d` paths and the first failed command. Keep pre-QEMU failures out of workload verdicts. Diagnose the particular failed generated target before discarding an entire kernel output. The [recorded two-step failure](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/split-reader-repair-result.md) is a concrete reason to inspect bpftool dependencies separately after choosing a fresh kernel output; no additional cache-validity gate is proposed.


<a id="cached-build-log-origin-paths"></a>
<a id="cached-build-log-origin-paths--cached-build-logs-keep-the-producers-source-paths"></a>
# Cached build logs keep the producer's source paths

The [October16 scheduler binding replay and CSV](../history/wk-runs/wk-sched-compiler-refresh-20261016T055459Z/cached-origin.md)
reads a restored `types.so` command whose source operand names the concurrent
BusyBox snapshot. Both have the same523bda0f7 source content. Replacing only
the current scheduler path misses that operand, builds the old plugin, and
correctly gets an unknown-pass refusal when invoking the proposed new mode.
The initial compiler and refusal logs are retained; no KVM call occurs.

Select the actual source operand in a replayed command and replace it with
the intended frozen candidate source and headers. A cached result's original
argv is historical producer evidence, not proof that a command ran in the
current directory. Preserve that distinction rather than changing old log
headers or disabling valid content-addressed reuse. Compiler success alone
does not establish that the intended change was compiled.


<a id="target-named-build-log-selection"></a>
<a id="target-named-build-log-selection--target-named-preparation-logs-were-skipped-as-binary-artifacts"></a>
# Target-named preparation logs were skipped as binary artifacts

A gzip member named after a compiler target can contain a command log rather than the target binary. Selecting text by the apparent target suffix alone omitted real host build failures.

<a id="target-named-build-log-selection--evidence"></a>
## Evidence

The [October 8 preparation record](../history/data/p-asm-induction-preparation-build-20261008.tar.gz.md) originally said no result observations were recovered. Its retained members include `build/bindings.so.gz`, `build/driver.gz` and `build/units.gz`. Decoding them yields a JSON command/return-code first line and compiler output, not ELF objects. The adjacent CSV retains all saved commands and diagnostics with decoded line numbers.

The SC binding command records `rc=1`: `llvm::dwarf` lacks named `DW_TAG_*` constants, and `ebpfos::normalizePrivateParameters` is unavailable. Other saved commands record zero return codes. These are host preparation observations; they validate neither emitted artifacts nor stock admission or guest execution. The historical report labels the build concurrent, but these logs do not establish concurrency as the failure cause.

<a id="target-named-build-log-selection--interpretation"></a>
## Interpretation

The 2026-10-11 P focused check repeated the artifact-role trap: decompressing
WK `build/{assembly,kop-bindings}.so.gz` produced JSON build-command logs,
and opt stopped with `invalid ELF header`. Using WK's actual shared libraries
allowed the one-unit compiler diagnostic to proceed.
[Analysis/CSV](../../experiments/p-asm-files/BATCH.md), raw
`results/p-configured-refusal-20261011.tar.gz`, preserve the failed invocation,
decoded logs and corrected invocation. This preparation failure precedes
source lowering; no BPF load or KVM execution ran.

The record-only reread recovers omitted fields; it does not change the generic reader or fix the compiler. Check decoded content and command-record format before calling target-named compressed payloads binaries or interpreting an empty extract as an empty run. [Missed summaries](host-test-summary-extraction.md) concerns result selection; [nested compressed tables](nested-compressed-table-extraction.md) concerns table routing. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns publication and honest scope; no new gate or rule is added.

The [typed-target readback/CSV](../archive/experiments/sc-static-calls/TYPED-TARGET-DESCRIPTORS-20261013.md)
initially applies `json.load` to WK's `native-set.gz`, raising `Extra data`:
the JSON command/return-code header is followed by text diagnostics. Reading
that first line and preserving the remaining text recovers the actual importer
counts. The failed host read and corrected record are retained compressed;
neither launches a compiler or guest or changes a verdict.


The [scheduler transport replay/CSVs](../archive/experiments/sc-static-calls/SCHEDULER-PROMOTED-TRANSPORT-20261015.md)
repeats the same artifact-role trap: decoded WK `build/loop-counts.so.gz` is
a 1,149-byte command log, not ELF. The saved readback records its first JSON
line and hash; the exact plugin is recovered from the recipe's output CAS
hash instead. All16 recovered plugins have their recorded binary hashes.
The failed selection and final scoped replay remain in
`results/sc-promoted-joins-20261015/evidence.tar.gz`; no guest execution follows
from these preparation records.


<!-- End of merged records. -->
