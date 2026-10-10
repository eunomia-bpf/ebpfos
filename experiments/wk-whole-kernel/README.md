# Whole-image compiler batch

This is a retained report snapshot. Current whole-image admission is tracked by [WK](STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

Run from the repository:

The default uses every CPU: `--jobs N` sets the number of C++ readers,
compiler workers and concurrent KVM guests. Readers extract referenced IR in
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
and CSV](../../docs/history/wk-runs/wk-20261010T110731Z-result-compression.md)
record six byte-identical transfers and one actual named-body integration;
scoped transport improvement is separate from whole-rerun latency.

Selected-unit extraction uses the lazy bitcode reader, materializing selected
roots and referenced callee source contracts before cloning. Preparation and
inventory stay eager, as do function-alias inputs before alias replacement.
`--lazy-input=false` on the C++ `units` tool retains the eager comparison;
text IR remains supported. The [two-shard host comparison and CSV](../../docs/history/wk-runs/wk-20261010T110731Z-lazy-unit-extraction.md)
retain exact unit/manifest equality and extraction clocks. The active frozen
batch is unchanged; whole-image latency after adoption remains unmeasured.

Extracted units serialize in a fresh LLVM context populated from their complete
assembly, preserving metadata and use-list order. This excludes unrelated
metadata-kind registrations from the hashed compiler input; used contracts
still change the unit. `--unit-context=false` retains the earlier comparison.
The [actual-input control and CSV](../../docs/history/wk-runs/wk-20261010T110731Z-unit-context.md)
retain 64 complete-IR comparisons and a real `to_ratio` terminal-cache reuse.
Old serialized inputs incur a one-time cache migration; no key is relabeled
without changing the actual compiler input.

Terminal restores retain the generated blob's gzip bytes after complete
checksum/content validation, avoiding recompression of unchanged bodies and
typed IR. [Alternating host control and CSV](../../docs/history/wk-runs/wk-20261010T110731Z-packed-cache-restore.md)
retain exact parent-body/log equality and the larger compressed-storage
trade-off; this scope supplies no whole-rerun speedup or admission delta.

Verdict restores validate and attribute the original raw ZIP members, then
queue compressed records for the audit archive. Their deflate streams become
gzip members inside the same ordinary tar, preserving complete tar/member
bytes without another compression pass. Stored ZIP members use gzip fallback.
[Host archive control and CSV](../../docs/history/wk-runs/wk-20261010T110731Z-packed-verdict-archive.md)
record smaller queued bytes, exact stock evidence and reader trade-offs;
full changed-rule latency remains separately measured.

Terminal per-function compilation records reuse the actual object, typed unit,
instruction count and original stage logs without restoring each intermediate
stage or repeating symbol inspection. Keys include the input IR and reached
pass/binary/settings prefix; an early failure can survive an unrelated later
pass change. Missing/damaged outputs and transient failures fall back to the
ordinary stage caches. This is offline experiment reuse, not a runtime cache.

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
exact-object stock verdict. [Host comparison](../../docs/history/wk-runs/wk-20261010T073245Z-terminal-preparation.md)
records the measured unchanged scope.
The image linker also reads only selected bitcode bodies, with eager metadata
for source prototypes. [Reader comparison](../../docs/history/wk-runs/wk-20261010T073245Z-lazy-link-input.md)
records exact eager/lazy output equality and scoped host preparation timings;
changed-rule full rerun latency remains separately measured.

The single-pass replay records total elapsed time including reporting
and audit in `results/wk-cache/single-pass-timing.json.gz`. Its phase times
separate per-function compilation, load preparation, stock verdict reuse/KVM,
and the independent evidence audit; remaining time includes canonical
preparation, reporting and cleanup. The replay keeps the original compiler
snapshot and changes only the requested plugin.

## Open problems and evidence

After U lands the approved generic typed-pointer-store rule and publishes its
decisive control, select its completed L1 build with the same configuration and
unchanged verifier limits. Keep one audited canonical stock arm and run:

```sh
python3 experiments/wk-whole-kernel/run.py --kernel-build L1_BUILD \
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
The corrected generic rule is pushed as kernel `094d11884`. WK's
[clean committed-image build and CSV](../../docs/history/wk-runs/wk-typed-store-image-094d11884.md)
retain the unchanged canonical configuration and limits, excluding U's private
execution fixture. Its request switches the sole controller at the current
stock arm's completed audit boundary. The paired result remains pending;
host build/report controls supply no L1 admission claim. Reports retain their
actual image in the rerun command, so later L1 compiler-change rounds keep
that verifier rather than silently selecting canonical stock.

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/wk-`, `results/wk-subprogram-controls-20261008/`, `results/wk-section-controls-20261008/`, `results/wk-compact-dce-controls-20261007/`.

[Full technical record and rounds](../../docs/history/2026-10-10-wk-whole-kernel-rounds.md#readme).
