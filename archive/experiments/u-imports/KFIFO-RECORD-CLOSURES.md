# Original FIFO record closure — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**7 compiled / 7 stock admitted / 7 running; six new distinct bodies.**
U's distinct pilot total moves **65/65/65 → 71/71/71**; private write and
consumer bodies move **60 → 66**. This is newly measured closure coverage
using existing generic C++ rules, not a before/after compiler rejection fix.
General locking, allocation/ownership and lifetime references remain zero.
The transitional removal remains delivered by `a2df0567`; no removed mechanism
is restored or used.

Extract the original configured-image bodies recursively from the saved
`2d3e88d9f` linked IR:

| Body | Source role | Stock representation |
| --- | --- | --- |
| `__kfifo_init` | Construct descriptor over supplied backing | Complete source constructor in its actual allocating caller frame |
| `__kfifo_in_r` | Write header and payload; advance producer | Private BPF subprogram, original borrowed-pointer writes |
| `__kfifo_out_r` | Copy up to requested bytes; consume whole record | Private BPF subprogram, real stack length-output cell |
| `__kfifo_out_peek_r` | Copy without consuming | Private BPF subprogram, shared compiled copy callee |
| `__kfifo_len_r` | Read source record header | Private BPF subprogram with original pointer loads |
| `__kfifo_skip_r` | Consume header and payload without copying | Private BPF subprogram, original cursor update |
| `kfifo_out_copy_r` | Decode header and perform split copy | Private BPF subprogram, original payload loops and barrier |

All seven have addresses in the saved image map. None is in the pinned
1,012-function BusyBox trace. The helper stays compiled into both consumer
closures. No unresolved source callee or external native implementation
remains. Loaded FUNC BTF includes all six remaining source subprograms;
source instruction scopes identify the inlined constructor. Eight JIT functions
and 3,130 bytes include the driver and observer.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/u-kfifo-record-20261007/repeat`, `results/u-kfifo-record-20261007/repeat/native-kvm.log`, `results/u-kfifo-record-20261007/repeat/bpf-kvm.log`, [results/u-kfifo-record-20261007.tar.gz (record)](../../history/data/u-kfifo-record-20261007.tar.gz.md).

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#kfifo-record-closures).
