# A packet pipe read can remove more bytes than it returns

A packet boundary does not give a rollback read producer ownership, and a short read's returned count does not measure its entire queue effect. Restoring local fields and matching a remaining length can therefore leave unrelated output lost and abandoned output present. [Executed packet rollback analysis](../../experiments/proto/archive/runtime/rollback-packet-pipe-drain/analysis.md).

## What happened

On 2026-10-10 the [native packet rollback prototype](../../experiments/proto/archive/runtime/rollback-packet-pipe-drain/README.md)
ran 192 KVM cases. Its [analysis](../../experiments/proto/archive/runtime/rollback-packet-pipe-drain/analysis.md)
and adjacent [CSV](../../experiments/proto/archive/runtime/rollback-packet-pipe-drain/measurements.csv)
cite retained compressed raw under
`results/px1-rollback-packet-pipe-drain-20261010a/`.

Two processes wrote distinct small payloads in both orders. Packet mode kept
them in separate buffers in all 64 actual two-write packet cases. A rollback
read limited to the failed producer's byte count still selected the other
producer's first packet in all 16 reversed-order cases. Four one-byte reads
removed five-byte packets, losing 16 bytes beyond their returns. Eight
larger requests returned only the first packet and left the whole abandoned
packet queued. Four equal one-byte pairs returned the expected count while
leaving the wrong producer's bytes. All local fields were restored correctly.

## Root cause

The [native implementation](../../kernel/fs/pipe.c) copies only the requested
prefix of a packet, then clears the packet buffer's remaining length and
releases it. It stops at that packet boundary even if the read request is
larger. The returned count measures copied bytes, not every byte removed
from the queue. Packet framing also does not select a producer for rollback.

Case 116 copied `k` with a one-byte read, removed the whole `klmno` packet,
and left the failed producer's `A`. Before/after native buffer snapshots
measured five bytes removed, while the syscall returned one. No short
successful write or compiler/verifier change caused this source behavior.

## Options and trade-offs

Packet boundaries prevent the measured small-write merging, but do not
make a FIFO read a selective inverse. Recording only returned read bytes
misses the discarded remainder; actual state/effect accounting must retain
that source behavior. Reading a whole first packet avoids its truncation
but still removes the wrong producer when it is first. Failing before any
write gives clean controls; delaying ordinary effects can change Linux
semantics and is not a general migration fix. No selective-removal method
is proposed here.

The paired ordinary/packet experiment distinguishes copied drain bytes (672) from queue bytes removed (688), with receivers obtaining 400 bytes from 1,088 produced. The reversed-order packet count-limited arm copies 32 bytes but removes 48; before/after occupancy supplies the separate queue observation. Across both modes 272 other-producer bytes were lost and 96 abandoned bytes leaked. Retaining both quantities costs diagnostic work without changing stock acceptance, while treating the syscall return as the effect loses actual Linux behavior. Buffer/source accounting fits [Design P4/P5](../../docs/design.md), but inventing tags or deferred output would change the interface and needs its own semantics argument. [Measured totals and field meanings](../../experiments/proto/archive/runtime/rollback-packet-pipe-drain/analysis.md).

## Decision and rule location

[Design P4/P5 and Safety](../../docs/design.md) own preservation of Linux behavior
and failed-switch recovery. Read-result counts cannot alone describe a
packet read's queue effect. Packet boundaries and producer ownership are
separate obligations. This experiment adds no product policy, verifier
gate or kernel modification.

Native packet rollback measured 0.50–2.94 us with drains, excluding snapshots
and process handoffs. These small fixture timings establish no replacement
bound. The guest watchdog timeout and three exact serial reassemblies remain
in raw/CSV. Code and storage stayed resident; actual switching, BTF migration,
mode changes and compiled eBPF remain untested.

## Notice it early

Compare copied byte counts with actual before/after queue state. Test reads
smaller than, equal to and larger than the first packet. Add a second producer
and reverse write order. Check complete received contents against an executed
pre-effect control; correct local fields, packet boundaries and return counts
do not establish that unrelated output survived rollback.

## Related lessons

[Shared ordinary-pipe rollback drains](px1-rollback-shared-pipe-drain.md),
[already consumed output survives restoration](px1-rollback-consumed-pipe.md),
[cancellation preserves earlier output](px1-work-cancel-pipe-history.md),
[dependent inverses](px1-notifier-dependent-inverses.md),
[serial evidence interleaving](interleaved-serial-records.md).
