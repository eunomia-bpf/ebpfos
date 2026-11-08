# Original FIFO linear-output closure — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**9 compiled / 9 stock admitted / 9 running; two new distinct bodies.**
U's scoped total moves **71/71/71 → 73/73/73**, with private write/consumer
bodies **66 → 68**. This extends the existing original-source closure using
its generic C++ compiler rules; it is not a before/after compiler failure fix.
General locking, allocation/ownership and lifetime-reference proofs remain
zero. The transitional removal is complete; no native bindings, registrations,
caller helpers, routes or fallback are used.

The complete record closure from [the preceding proof](KFIFO-RECORD-CLOSURES.md)
remains compiled: `__kfifo_init`, `__kfifo_in_r`, `__kfifo_out_r`,
`__kfifo_out_peek_r`, `__kfifo_len_r`, `__kfifo_skip_r`, `kfifo_out_copy_r`.
Recursive extraction from the saved configured `2d3e88d9f` IR adds:

| Original export | Result and source tail write |
| --- | --- |
| `__kfifo_out_linear` | Clip requested length by available bytes and distance to the physical boundary; optional tail receives `out & mask`, including on empty queues |
| `__kfifo_out_linear_r` | Clip requested length by the source record header; empty queues return before touching the tail; otherwise optional tail receives unmasked `out + recsize` |

Both have native instances in the frozen image map but are absent from the
BusyBox-executed trace. The map identifies source bodies; it supplies no native
import. Eight original FUNC bodies remain in the admitted object's loaded BTF;
the complete constructor is ordinarily inlined in its allocating caller and
retains original instruction scopes. Ten JIT functions / 4,245 bytes include
the driver and observer. No external source implementation or unresolved
indirect call remains.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/u-kfifo-linear-20261007/repeat`, `results/u-kfifo-linear-20261007/repeat/native-kvm.log`, `results/u-kfifo-linear-20261007/repeat/bpf-kvm.log`, [results/u-kfifo-linear-20261007.tar.gz (record)](../../history/data/u-kfifo-linear-20261007.tar.gz.md).

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#kfifo-linear-closures).
