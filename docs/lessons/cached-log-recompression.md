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

The [132432 ready-object checkpoint and CSV](../history/wk-runs/wk-20261010T132432Z-ready-stock-checkpoint.md)
found a reader distinction after 9,670 exact verdict reuses: Python tar mode
`r|gz` stopped with `unexpected end of data` at the concatenated gzip archive.
The failed audit source/console remain under
`results/wk-20261010T132432Z/ready-stock-checkpoint/`. Passing
`gzip.GzipFile` to tar mode `r|` instead supports concatenated members and
keeps decoded triplets bounded. The corrected independent audit reads all
29,295 members/9,765 triplets, with original cache-payload equality and named
checks intact. The writer and ordinary production `r:gz` reader are unchanged;
this is an offline audit-reader repair, not a compiler/verifier change or
admission gain. The checkpoint's 162.755s partial control remains distinct
from its 94.369s successful audit and the still-pending whole-image rerun.
The retained three-member reader diagnostic reproduces the `r|gz` failure
(114.741s) and confirms identical first-triplet bytes/hashes with ordinary
`r:gz` and `gzip.GzipFile+r|` (0.007372s / 0.000936s). Those are bounded
readback clocks, not full-audit speedups; the successful whole checkpoint
audit remains the evidence for every actual record.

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
