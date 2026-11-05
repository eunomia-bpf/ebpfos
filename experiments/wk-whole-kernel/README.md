# Whole-image compiler batch

Current whole-image admission and the sole controller's active snapshot are tracked by [WK](STATUS.md). The runbook below describes the measurement loop; historical pilot, fixture and native-route results retain their recorded scopes.

## Recorded result

Run from the repository:

```sh
python3 tools/eval/whole_image/run.py --jobs 16 --load-jobs 8 --guest-jobs 4 --batch-size 32 --watch
```

This is the compiled-callee path on the canonical image. It uses no
native import set. Each original body has a compressed per-function result;
global callees retain their bodies and BTF prototypes, and static helpers
retain caller-context verification. Open dependencies remain failures.
The one-page STATUS ranks the largest 20 measured causes and gives three
examples per cause; the raw rows carry M2 idiom crossings and named closure
flags. A partial diagnostic cannot replace the completed headline.
The canonical kernel is the custom `2d3e88d9f` build: its pinned source has
`BPF_MAX_SUBPROGS=2048`, versus upstream v7.1.8's 256. The batch changes no
limit; its verdicts do not establish upstream-stock admission. A matching
image with upstream limits is still needed for that requested arm.

The default uses every CPU: `--jobs N` sets the number of C++ readers and
compiler workers. `--guest-jobs N` controls concurrent KVM guests, defaulting
to one four-vCPU guest per four host CPUs, capped by `--jobs`.
Readers extract referenced IR in
bounded ranges, releasing LLVM contexts between ranges. Each guest has four
virtual CPUs and 4 GiB RAM. `--limit N` is a diagnostic prefix that never
publishes a whole-image headline. `--batch-size N` changes only guest packing.
Load preparation also defaults to `--jobs`; `--load-jobs N` sets its worker
count separately. Resuming with an
unchanged measurement driver reuses completed compressed load objects and
recorded preparation failures. A changed driver rebuilds those objects.
Killed or timed-out preparation processes retry once after the parallel workers
join, with the same compiler and timeout. Original gzip logs remain under
`preparation-retries/`; compiler diagnostic failures are not retried.
Resumes keep the original lowering pass list, recovered from saved compiler
commands for older runs. Preparations made with later pass wiring are archived
and retried with the original binaries and recipe; new rules enter the next
full compilation.

Inputs stay at `/workspaces/canonical/20261006-2d3e88d9f/`; the runner does not
use the changed persistent `vmlinux`. It records the actual LLVM version,
compiler binaries and saved IR/BTF/image. Canonical inputs are never copied.
Derived IR is temporary under `.build/wk-whole-kernel/`; source units,
objects, compiler output, load diagnostics and guest output are compressed
under `results/wk-<UTC>/`. Successful runs remove their temporary build.
The file-assembly pass streams P's archived original ELF into memory; the
canonical IR/BTF/images are never copied. Its compact catalog and report are
compressed with the run. The changed persistent ELF is not consumed.

P9 stores compressed generated blobs in `results/wk-cache/blobs`; this directory
may link to `/var/tmp/ebpfos-wk-cache/blobs` on the larger host filesystem.
Measurement tables and raw compiler/KVM records remain under `results/` on
the workspace volume. Host scratch is rebuildable: if its backing disappears,
compile/extraction records with missing outputs become cache misses. Complete
raw stock verdict records retain their exact loaded-object keys and evidence.

Saturated 8-MiB `ENOSPC` logs can be reused as explicitly limited observations
when the object and loader are unchanged. Named global successes remain
recorded; unavailable body verdicts remain unmeasured. Allocation and incomplete
transport outcomes are retried. The cache does not turn log saturation into a
body rejection or a successful whole-program load.

Completed records use a checksummed zstd level-1 stream over the existing
serial console when the frozen build includes `result-codec`. It runs after
all loader children join; host transcoding retains gzip-tar raw archives and
identical loader members. Older snapshots retain gzip. The [real KVM control
and CSV](../../archive/history/wk-runs/wk-20261010T110731Z-result-compression.md)
record six byte-identical transfers and one actual named-body integration;
scoped transport improvement is separate from whole-rerun latency.

Selected-unit extraction uses the lazy bitcode reader, materializing selected
roots and referenced callee source contracts before cloning. Preparation and
inventory stay eager, as do function-alias inputs before alias replacement.
`--lazy-input=false` on the C++ `units` tool retains the eager comparison;
text IR remains supported. The [two-shard host comparison and CSV](../../archive/history/wk-runs/wk-20261010T110731Z-lazy-unit-extraction.md)
retain exact unit/manifest equality and extraction clocks. The active frozen
batch is unchanged; whole-image latency after adoption remains unmeasured.

Extracted units serialize in a fresh LLVM context populated from their complete
assembly, preserving metadata and use-list order. This excludes unrelated
metadata-kind registrations from the hashed compiler input; used contracts
still change the unit. `--unit-context=false` retains the earlier comparison.
The [actual-input control and CSV](../../archive/history/wk-runs/wk-20261010T110731Z-unit-context.md)
retain 64 complete-IR comparisons and a real `to_ratio` terminal-cache reuse.
Old serialized inputs incur a one-time cache migration; no key is relabeled
without changing the actual compiler input.

Terminal restores retain the generated blob's gzip bytes after complete
checksum/content validation, avoiding recompression of unchanged bodies and
typed IR. [Alternating host control and CSV](../../archive/history/wk-runs/wk-20261010T110731Z-packed-cache-restore.md)
retain exact parent-body/log equality and the larger compressed-storage
trade-off; this scope supplies no whole-rerun speedup or admission delta.

Verdict restores validate and attribute the original raw ZIP members, then
queue compressed records for the audit archive. Their deflate streams become
gzip members inside the same ordinary tar, preserving complete tar/member
bytes without another compression pass. Stored ZIP members use gzip fallback.
[Host archive control and CSV](../../archive/history/wk-runs/wk-20261010T110731Z-packed-verdict-archive.md)
record smaller queued bytes, exact stock evidence and reader trade-offs;
full changed-rule latency remains separately measured.

Terminal per-function compilation records reuse the actual object, typed unit,
instruction count and original stage logs without restoring each intermediate
stage or repeating symbol inspection. Keys include the input IR and reached
pass/binary/settings prefix; an early failure can survive an unrelated later
pass change. Missing/damaged outputs and transient failures fall back to the
ordinary stage caches. This is offline experiment reuse, not a runtime cache.

Successful memory-lowering prefixes retain their actual IR and original stage
logs. If only a later pass changes, compilation resumes from that validated
prefix; earlier-pass, input or context changes miss. Damaged prefix outputs
fall back to real-unit compilation. The [prefix control and CSV](../../archive/history/wk-runs/wk-lowering-prefix-20261011T0601.md)
measure selected host restoration costs, separately from the changed pass.
Generated compiler output also reuses validated gzip payloads ([control/CSV](../../archive/history/wk-runs/wk-compiler-output-pack-20261011.md)).
Warm leaf preparation reuses the actual ELF undefined-symbol query, keyed by
complete object, tool and compiler context ([control/CSV](../../archive/history/wk-runs/wk-leaf-symbol-cache-20261011.md));
source-call closure alone does not establish that data bindings are available.

The [081925 descriptor baseline startup and CSV](../../archive/history/wk-runs/wk-20261011T081925Z-start.md)
confirm adoption of these three changes. Its queued single-plugin replay
measures the complete incremental rerun after prefix population, including
reporting/audit/publication. The latest completed replay is **34.37 minutes**
([analysis/CSV](../../archive/history/wk-runs/wk-20261011T045218Z.md)); the minutes target remains unmet.

Load preparation shares immutable source closures among mutually recursive
functions. It retains every source member, unavailable callee and indirect
edge, while avoiding repeated walks through the same recursive group. It
does not change the independently compiled bodies or stock-load keys.
Finished load preparations can restore the complete ELF and original stage
logs directly, skipping intermediate bitcode restoration. Direct-unit keys
include the actual typed IR, driver, BTF and backend; image-link keys also
include the selected members, source image, linker and reached lowering
pipeline. Missing/damaged outputs fall back to stage caches. Source dependency
reporting is recomputed before reuse; admission still requires the separate
exact-object stock verdict. [Host comparison](../../archive/history/wk-runs/wk-20261010T073245Z-terminal-preparation.md)
records the measured unchanged scope.
Deterministic preparation stops also reuse the terminal failure and original
logs under reached-tool prefix keys, without generating an object or a body
verdict. Missing logs and killed/timed-out attempts keep the stage retry path.
[Saved-failure control/CSV](../../archive/history/wk-runs/wk-preparation-failure-cache-20261011.md)
checks 32 real stops and all 296 original logs; its host restore clock does
not measure whole-image latency. The next phase refreshes the stateless
helpers so the sole watcher adopts the new API without interrupting its
active batch.
The image linker also reads only selected bitcode bodies, with eager metadata
for source prototypes. [Reader comparison](../../archive/history/wk-runs/wk-20261010T073245Z-lazy-link-input.md)
records exact eager/lazy output equality and scoped host preparation timings;
changed-rule full rerun latency remains separately measured.

The single-pass replay records total elapsed time including reporting
and audit in `results/wk-cache/single-pass-timing.json.gz`. Its phase times
separate per-function compilation, load preparation, stock verdict reuse/KVM,
and the independent evidence audit; remaining time includes canonical
preparation, reporting and cleanup. The replay keeps the original compiler
snapshot and changes only the requested plugin.

After all independent compiler workers join, the controller publishes
`compilation-only.jsonl.gz` and a compilation-checkpoint analysis/CSV before
source-authority generation and load preparation. Named compile gains/losses
require a completed production baseline with matching IR/image/BTF; a new
descriptor context has no inferred delta. Source dependency reach remains
separate from verdicts. This early feedback leaves the completed admission
and closure headline pending the full KVM audit ([controls/CSV](../../archive/history/wk-runs/wk-compiler-checkpoint-20261011.md)).

## Open problems and evidence

The [first paired stock/L1 result and CSV](../../archive/history/wk-runs/wk-l1-delta-20261011T003008Z.md)
are published: compiled **+263**, own-body admitted **+25**, closure-complete
**+17**, with every named gain/loss retained. Both arms use the same
configuration and verifier limits. This is a combined image/BTF delta,
including other L1 additions; all-eBPF boot/BusyBox remains untested.
The paired invocation, with an already audited stock arm, is:

```sh
python3 tools/eval/whole_image/run.py --kernel-build L1_BUILD \
  --compare-stock results/wk-STOCK_UTC --jobs 16 --load-jobs 6 --watch
```

The first L1 arm freezes the stock arm's generated compiler artifacts and pass
list. It recompiles against L1 descriptor BTF and loads against that matching
image; canonical objects with image-local numeric KOperation IDs are never
replayed. The completed report shows stock/L1 counts and named gains/losses,
with both original verdicts in `kernel-comparison-functions.jsonl.gz` and
both-arm analysis/CSV beside the L1 run's history record. Subsequent watch
rounds use current compiler changes on L1. This measures the image/BTF delta,
including other L1 additions, rather than isolating the typed-store rule.
The sole controller subsequently adopted the verified [a79e8e343 descriptor
image and CSV](../../archive/history/wk-runs/wk-typed-store-image-a79e8e343.md),
with 46 generic operations and unchanged configuration/limits. Descriptor
refreshes require fresh matching BTF compilation and verdicts; old numeric
KOperation bindings are not relabeled. Reports retain the actual image in
their rerun command. The initial paired result remains distinct from later
compiler/descriptor deltas.

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/wk-`, `results/wk-subprogram-controls-20261008/`, `results/wk-section-controls-20261008/`, `results/wk-compact-dce-controls-20261007/`.

[Full technical record and rounds](../../archive/history/2026-10-10-wk-whole-kernel-rounds.md#readme).

For a measured open BusyBox boundary, give the watcher `--native-preparation-set`
the baseline definition used by the successful scope, `--native-boundary-data`
its candidate-definition JSON, and `--native-support` its audited raw directory.
Keep `--native-set` the complete provided definition. Global preparation uses
only the baseline; each original unit retains its root and admitted eBPF support
while the existing NativeSet compiler pass marks native edges. ABI refusals are
per-unit failures. The original/native source graphs are recorded separately
from verifier verdicts; prefix and terminal cache replay preserve native edges.
See [the real marking controls and CSV](../../archive/history/wk-runs/wk-whole-native-boundary-20261014/analysis.md).
