# Cached verdict logs were decompressed and recompressed for every audit archive

Saving a stock-verifier verdict does not require recompressing its unchanged
raw triplet every time an audit archive is assembled. Repeating that host
work retained a large decoded queue and obscured archive-writing costs.
[Measured control](../history/wk-runs/wk-20261010T110731Z-packed-verdict-archive.md).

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

## Root cause

The later [complete saved-evidence audit and CSV](../history/wk-runs/wk-20261010T132432Z-stream-audit-control.md)
compares all 42,069 raw members/14,023 stock loads from completed `110731`.
The production audit previously decompressed each archive for its footer,
then again for its records and retained the complete decoded archive's logs.
Streaming complete triplets through `gzip.GzipFile+r|` and draining the footer
once preserves all member bytes, full audit dictionaries and named deltas.
Peak process RSS is 6,879,800 versus 4,655,080 KiB; full instrumented clocks
are 82.483 versus 83.064 seconds, so this establishes a memory reduction,
not a speedup or changed-rule latency. Interleaved/incomplete records and
truncated/corrupt trailing footers remain covered in the 53 batch tests.
Raw: `results/wk-20261010T132432Z/stream-audit-control/`.
The first comparison recorder relied on `TarFile.name`, which is empty when
a file object is supplied. Its streaming audit/deltas matched, but it captured
zero member hashes and failed the member comparison. The failed source/result
is retained; the corrected recorder tracks the actual open input and reruns
the streaming arm. Its first clock is diagnostic only. This toolchain fact
concerns host instrumentation; it grants no compiler or KVM credit.

Inference: materializing the archive repeated compression already performed
by the cache. ZIP deflate and gzip can retain the same compressed deflate
bytes; the decoded member and its CRC/size remain unchanged. The new reader
still validates every ZIP member before attributing any cached verdict.

The later [concatenated-gzip reader failure](concatenated-gzip-tar-stream-reader.md) is a separate adapter trap. It retains the failed audit and full corrected readback without attributing admission or a full-image speedup to archive packaging.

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

[Cache archive writing](../../experiments/wk-whole-kernel/cache.py) owns this
host packaging. [Design P9](../design.md) owns unchanged-result reuse;
[AGENTS.md](../../AGENTS.md) owns honest evidence. No compiler/verdict key,
body/prototype, verifier rule/limit or acceptance interpretation changes.
The live snapshot stays frozen; full changed-rule timing remains pending.

## Notice it early

Measure archive writing, queued bytes and the actual downstream readers
separately. Verify complete decoded tar bytes and named subprogram results;
smaller compressed output does not guarantee every reader is faster.

## Related lessons

[Offline cache validity](offline-cache-validity.md), [completed-record
transport](result-transport-compression.md), [capacity-limited stock records](new-stock-loads-versus-changed-objects.md).
