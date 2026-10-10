# Restoring terminal cache results recompressed unchanged outputs

An offline cache avoided compiler stages but still decompressed and recompressed
every completed object and typed unit. Those unchanged outputs already existed
as gzip blobs. Retaining their compressed bytes after the existing content
validation removes that host work at the cost of larger restored files.

## What happened

On 2026-10-10, [e7494f6c](https://github.com/eunomia-bpf/ebpfos/commit/e7494f6c1e2a3315421ed624457419bcb26ff4af)
changed terminal compilation and preparation restores. The [analysis](../history/wk-runs/wk-20261010T110731Z-packed-cache-restore.md)
and [adjacent CSV](../history/wk-runs/wk-20261010T110731Z-packed-cache-restore.csv)
retain four alternating six-worker host arms: old combined restore times
2.909568/2.743064 seconds, packed reuse 2.281962/2.538737 seconds. Selection
and key checks take 3.501794 seconds separately; independent readbacks take
0.958924–1.014722 seconds per arm. Fixed ordering and shared-host activity
limit causal attribution; these are selected unchanged restores, not full
changed-plugin timings.

Each arm restores 320 compilation outcomes (256 compiled, 64 nonemitting)
and 384 prepared objects (128 image links, 256 direct units). The cohorts
overlap; they are operation counts. All 4,264 files per arm match the parent's
decoded bodies/typed units and original compressed stage logs. Decoded output
payloads total 159,266,988 bytes. Level-1 packed outputs occupy 74,124,356 bytes
versus 69,541,400 after level-6 recompression: 4,582,956 extra bytes per arm.
All 107 host controls pass. Zero compiler or KVM calls run in this comparison.
The first audit's filesystem lookup fails after logs move into `compile.zip`;
member-relative reads then validate all 17,056 files across the four arms.

Raw: `results/wk-20261010T110731Z/packed-cache-restore/`, including compressed
control, selection, per-function/result tables, old/new sources, first/final
audits and the ZIP of 13,472 original gzip stage logs. The cited publication
requires analysis/extracts pushed before diagnostic output retirement. Later
cleanup is not part of this review's fixed source `8d054f2c`.

## Root cause

The [cache](../../experiments/wk-whole-kernel/cache.py) stored level-1 gzip
blobs, but the previous terminal restore requested decoded bytes and called
the runner's level-6 packing path. The change returns the original compressed
bytes only after the same decompression and content-hash check, then writes
them directly. It still decompresses to validate content; no decompression
cost is claimed removed. Different gzip encodings can contain equal compiler
outputs, so equality here distinguishes decoded bodies from exact stage-log bytes.

## Options and trade-offs

Recompression produces smaller restored files but spends repeated host CPU
work. Validated packed reuse is a small orchestration change and faster in
both recorded comparisons, with the measured storage increase. Copying blobs
without validation would lose the existing damaged-output detection; it is
not the implemented option. A different compression level or codec could
trade more storage against host work but needs its own comparison and reader
support. None changes Linux semantics, generated instructions, stock acceptance
or runtime performance. Keeping actual completed outputs fits [Design P9 and
Measurement](../design.md); the prohibited private runtime code cache is unrelated
to this offline experiment operation.

## Decision and rule location

`read_packed_blob` in the linked cache and terminal restore callers
[compile_results.py](../../experiments/wk-whole-kernel/compile_results.py) and
[preparation_results.py](../../experiments/wk-whole-kernel/preparation_results.py)
own the change. Missing/damaged output falls back to the ordinary producer.
The active watcher remains frozen; the next snapshot adopts it. The measured
35.10-minute changed-plugin replay is separate and unchanged by this control.
[AGENTS.md](../../AGENTS.md) owns truthful clocks and publication before deletion.

## Notice it early

Measure restoration separately from selection and audit. Inspect whether a
completed output is being repacked, compare both stored size and decoded
bytes, and keep nonemitting outcomes and overlapping cohorts explicit.
The existing successful-restore tests now fail if the packing function is
called; content corruption/missing-output controls still test invalidation.

## Related lessons

[Offline evidence-cache validity](offline-cache-validity.md),
[archive member roots](archive-member-root-versus-filesystem-path.md),
[result transport compression](result-transport-compression.md),
[damaged generated outputs](damaged-generated-cache-output.md),
[new stock loads versus changed objects](new-stock-loads-versus-changed-objects.md).
