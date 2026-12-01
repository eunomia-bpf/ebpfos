# Cached verdict logs were decompressed and recompressed for every audit archive

Saving a stock-verifier verdict does not require recompressing its unchanged
raw triplet every time an audit archive is assembled. Repeating that host
work retained a large decoded queue and obscured archive-writing costs.
[Measured control](../history/wk-runs/wk-20261010T110731Z-packed-verdict-archive.md).

The same repeated host work occurred when [restoring terminal outputs](#terminal-cache-recompressed-unchanged-outputs).
Reuse already compressed bytes only after the existing content validation;
measure packing, restoration, storage and downstream reading separately.
Both controls below retain their failures, full comparisons and distinct
costs. Neither supplies a new stock verdict or whole-run speedup.

## What happened

On 2026-10-10, [dcdd2ad3](https://github.com/eunomia-bpf/ebpfos/commit/dcdd2ad3d1abd1f347a4a2340908b37252963298)
changed the audit archive writer after the control below.

The WK cache attributed actual saved stock triplets, then kept their complete
decompressed bytes until writing `kvm/cached.tar.gz`. The [192-record control
and CSV](../history/wk-runs/wk-20261010T110731Z-packed-verdict-archive.md)
retain 164,089,550 queued payload bytes versus 4,354,051 compressed record
bytes. Six alternating host arms write the exact same complete tar and all
576 original members, with zero compiler or new KVM calls. Archive writing
takes 0.481–0.486 seconds versus 0.0335–0.0340 seconds; these are selected
host clocks, not a whole-rerun speedup or new verdicts.

The [October 10 deferred-member control/CSV](../history/wk-runs/wk-20261010T181917Z-deferred-members.md) retains a failed host comparator that hashed newly compressed load-object containers. Its two completed stage-cache arms have identical BPF ELF and all twelve stage logs, but all three object gzip headers record different timestamps. Independent readback confines each difference to bytes 4–7 and verifies full decoded equality; no compiler or KVM was repeated. Warm terminal restores also retain identical gzip bytes. Compare the representation actually claimed: regenerated containers can differ while their complete compiled payload stays unchanged. Raw: `results/wk-20261010T181917Z/deferred-members/fallback-*`, including the original assertion and its corrected saved-output audit.

## Root cause

Inference: materializing the archive repeated compression already performed
by the cache. ZIP deflate and gzip can retain the same compressed deflate
bytes; the decoded member and its CRC/size remain unchanged. The new reader
still validates every ZIP member before attributing any cached verdict.

The later [concatenated-gzip reader failure](concatenated-gzip-tar-stream-reader.md) is a separate adapter trap. It retains the failed audit and full corrected readback without attributing admission or a full-image speedup to archive packaging.

The later [complete audit's retained-memory cost](archive-audit-retained-whole-decoded-inputs.md) and [file-object recorder name failure](tar-file-object-lost-input-name.md) are separate reader/instrumentation lessons. Their full saved-record comparison establishes a memory reduction without claiming faster archive writing, new KVM evidence or changed-rule latency.

## Options and trade-offs

Retaining original compressed records avoids that compression and reduces
queued bytes. Framing their validated streams as concatenated gzip preserves
the ordinary complete tar. A diagnostic using whole-input `gzip.decompress`
slows from 0.684–0.743 to 1.449–1.500 seconds; this cost is retained. Actual
streaming audit readers take 0.599–0.621 versus 0.608–0.634 seconds, with
exact tar/member equality. Stored or other supported ZIP methods fall back
to decoding and gzip. The 108 host tests and thirteen-record ordinary-cache
integration preserve raw triplets and named attribution without new loads.

## Decision and rule location

[Cache archive writing](../../tools/eval/whole_image/cache.py) owns this
host packaging. [Design P9](../../docs/design.md) owns unchanged-result reuse;
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest evidence. No compiler/verdict key,
body/prototype, verifier rule/limit or acceptance interpretation changes.
The live snapshot stays frozen; full changed-rule timing remains pending.

## Notice it early

Measure archive writing, queued bytes and the actual downstream readers
separately. Verify complete decoded tar bytes and named subprogram results;
smaller compressed output does not guarantee every reader is faster.

## Related lessons

[Offline cache validity](offline-cache-validity.md), [completed-record
transport](result-transport-compression.md), [capacity-limited stock records](new-stock-loads-versus-changed-objects.md).


## terminal-cache-recompressed-unchanged-outputs

### Restoring terminal cache results recompressed unchanged outputs

An offline cache avoided compiler stages but still decompressed and recompressed
every completed object and typed unit. Those unchanged outputs already existed
as gzip blobs. Retaining their compressed bytes after the existing content
validation removes that host work at the cost of larger restored files.

#### What happened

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

#### Fresh compiler-output publication recurrence, October 11

The [320-output control and CSV](../history/wk-runs/wk-compiler-output-pack-20261011.md)
find the same redundant compression after fresh compilation: actual producer
bytes are already saved in the stage cache before raw publication. Four
alternating six-worker host arms take 0.938313/0.928712 seconds with repeated
compression and 0.247156/0.239097 seconds with validated packed reuse. All
105,827,916 decoded bytes per arm match complete saved objects/typed IR;
compressed storage grows by 3,497,306 bytes per arm. The 167 host tests retain
corrupted-cache evidence and repair from actual producer bytes. Zero compiler,
reader or KVM calls occur; the active watcher adopts the change at its next
completed boundary, so no whole-rerun speedup or admission is claimed. Raw:
`results/wk-compiler-output-pack-20261011/`.

#### Root cause

The [cache](../../tools/eval/whole_image/cache.py) stored level-1 gzip
blobs, but the previous terminal restore requested decoded bytes and called
the runner's level-6 packing path. The change returns the original compressed
bytes only after the same decompression and content-hash check, then writes
them directly. It still decompresses to validate content; no decompression
cost is claimed removed. Different gzip encodings can contain equal compiler
outputs, so equality here distinguishes decoded bodies from exact stage-log bytes.

#### Options and trade-offs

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

#### Decision and rule location

`read_packed_blob` in the linked cache and terminal restore callers
[compile_results.py](../../tools/eval/whole_image/compile_results.py) and
[preparation_results.py](../../tools/eval/whole_image/preparation_results.py)
own the change. Missing/damaged output falls back to the ordinary producer.
The active watcher remains frozen; the next snapshot adopts it. The measured
35.10-minute changed-plugin replay is separate and unchanged by this control.
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns truthful clocks and publication before deletion.

#### Notice it early

Measure restoration separately from selection and audit. Inspect whether a
completed output is being repacked, compare both stored size and decoded
bytes, and keep nonemitting outcomes and overlapping cohorts explicit.
The existing successful-restore tests now fail if the packing function is
called; content corruption/missing-output controls still test invalidation.

#### Related lessons

[Offline evidence-cache validity](offline-cache-validity.md),
[archive member roots](retained-archive-layout.md#archive-member-root-versus-filesystem-path),
[result transport compression](result-transport-compression.md),
[damaged generated outputs](damaged-generated-cache-output.md),
[new stock loads versus changed objects](new-stock-loads-versus-changed-objects.md).

The [six-hub board baseline/CSV](../history/wk-runs/wk-20261011T210138Z-hub-board-baseline.md) repeats the loose-file readback trap during an active run: `_copy_from_user`'s terminal log already lives in `compile.zip`. The first observer fails before publishing; the existing `RawDirectory` adapter recovers the exact original gzip member. Failed source, reproduced file refusal and corrected output remain under `results/wk-20261011T210138Z/hub-board-baseline/`. A reproduction also initially refuses its pre-existing raw directory because a relative path does not match the absolute path; that adapter failure is retained. Packaging changes neither compiler outcomes nor admission, and no compiler/KVM is rerun by this board readback.
