# Two original pipe-limit source closures

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The smallest structurally closed pipe entry graphs in [MILESTONE.md](MILESTONE.md)
are `too_many_pipe_buffers_soft` and `too_many_pipe_buffers_hard`. Each is a
singleton original-source closure. Both now compile and pass the stock verifier
in a private fixture, with their original scalar globals linked into the same
object. Neither is in the pinned BusyBox execution trace. This completes two
scoped source-body proofs, not the pipe subsystem.

Input is the original Linux `2d3e88d9f` LLVM18.1.3 linked IR and saved raw BTF
from [canonical.json](canonical.json). The retained C++ extractor records both
source graphs and keeps both roots as subprograms. Explicit LLVM extraction
retains `pipe_user_pages_soft` and `pipe_user_pages_hard`; their source
definitions are not replaced by fixture definitions or native imports.
The MC pass lifts zero instructions. No compiler lowering, kernel or verifier
change was needed. The fixture is [pipe_limits_driver.c](pipe_limits_driver.c).

Separate **four-vCPU native and eBPF KVM guests match 2,048 returns and 2,048
forty-word post-states, with zero differences**: 1,024 cases per source helper.
The matrix uses every power-of-two shift, complementary limits, disabled zero,
the maximum unsigned value, 32-bit boundaries, equality and immediately adjacent
usage values. The other source global is set to the complementary value, so
silently reading the wrong limit cannot match. The native oracle independently
checks `limit != 0 && usage > limit` and that both globals are unchanged.
The output retains all forty words, including unused zero words.

The exact same object passes a fresh **canonical four-vCPU stock load**:
**340 analyzed instructions**, unchanged **1,000,000** limit, maximum states
per instruction 1 / total states 17 / peak states 17. The loaded program's
actual BTF bodies are `pipe_limits_driver`, `too_many_pipe_buffers_soft` and
`too_many_pipe_buffers_hard`. The source graph, bitcode and declarations
reproduce byte-for-byte from the matching saved IR/raw BTF. The overwritten
canonical ELF is not used or re-pinned.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/m2-pipe-limit-closures-20261007.tar.gz (record)](../../archive/history/data/m2-pipe-limit-closures-20261007.tar.gz.md), [results/m2-pipe-limit-canonical-load-20261007.tar.gz (record)](../../archive/history/data/m2-pipe-limit-canonical-load-20261007.tar.gz.md), [results/m2-pipe-limit-source-replay-20261007.tar.gz (record)](../../archive/history/data/m2-pipe-limit-source-replay-20261007.tar.gz.md), [results/m2-pipe-limit-round-20261007.tar.gz (record)](../../archive/history/data/m2-pipe-limit-round-20261007.tar.gz.md).

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#pipe-limits).
