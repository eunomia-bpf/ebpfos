# Cached verdict logs were decompressed and recompressed for every audit archive

## What happened

The WK cache attributed actual saved stock triplets, then kept their complete
decompressed bytes until writing `kvm/cached.tar.gz`. The [192-record control
and CSV](../history/wk-runs/wk-20261010T110731Z-packed-verdict-archive.md)
retain 164,089,550 queued payload bytes versus 4,354,051 compressed record
bytes. Six alternating host arms write the exact same complete tar and all
576 original members, with zero compiler or new KVM calls. Archive writing
takes 0.481–0.486 seconds versus 0.0335–0.0340 seconds; these are selected
host clocks, not a whole-rerun speedup or new verdicts.

## Root cause

Inference: materializing the archive repeated compression already performed
by the cache. ZIP deflate and gzip can retain the same compressed deflate
bytes; the decoded member and its CRC/size remain unchanged. The new reader
still validates every ZIP member before attributing any cached verdict.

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
