# Reopening after the last empty check

**Native diagnostic; zero eBPF admission credit.** Four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3.0, QEMU 8.2.2. A disabled work
item serves a locked FIFO; an ordered-queue blocker delays execution.
Completions place 64 distinct IDs/payloads before or after reopening an idle
callback onto a new native body. Both bodies share the consumer.

| Sequence and arrival | Producer enqueues accepted | Runtime enqueues | Delivered | Stranded |
|---|---:|---:|---:|---:|
| Check then enable, in the gap | 0 | 0 | 0 | 64 |
| Enable then check, after check | 1 | 0 | 64 each | 0 |
| Shared producer lock, before reopening | 0 | 1 | 64 each | 0 |
| Shared producer lock, after reopening | 1 | 0 | 64 each | 0 |

All 13 cases match expectations: one negative and four repetitions of each
positive sequence. After producer join, blocker release and flush, the
negative has an enabled idle item with 64 requests and no producer left to
schedule them. All 768 positive requests arrive exactly once with correct
payloads; each case runs one new callback and no old callback. No completion
wait occurs under the shared spinlock. Module unload reports no warnings.

Successful release/drain takes 58.05–100.20 µs including scheduling; the
shared-lock critical section takes 0.17–1.71 µs. Other raw `reopen_ns` fragments
measure different decisions and are incomparable. Clock overhead is included;
these observations establish no latency bound.

A request must be visible to the reopening decision or arrive after producers
can schedule the new callback. Enable-first avoids the forced stale-check gap;
the shared lock orders arrivals against reopening.

**Open:** controlled interleavings with a known FIFO and producers finished
before blocker release do not prove arbitrary producer/IRQ behavior, running
callback safety, layout migration or teardown. Both bodies remain mapped.
Cleanup discards stranded requests, clears containers/entry and destroys the queue.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Native reopening-order control | 0 | Expected delivery/payloads checked; eBPF comparison unrun |

[Raw console/build logs, identities, commands and analysis](../../../../../results/px1-work-reopen-20261010a).
Image read in place; temporary module/initramfs removed.
[Full record, command and follow-up question](../../../../../archive/history/2026-10-10-proto-work-reopen-race-rounds.md).
[Stale-check lesson](../../../../../archive/lessons/px1-work-reopen-empty-check.md).
[Preservation audit](../../../../../results/docs-cleanup-work-reopen-race-20261010.tar.gz).
