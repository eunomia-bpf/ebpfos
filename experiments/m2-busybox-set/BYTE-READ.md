# Private byte-reader closure join — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**73/21,462 configured-image functions confirmed closure-complete (0.3401%).**
U `abc86973` adds `memory_read_from_buffer` in a private caller with repeated
compiled `chacha_block_generic` and `chacha_permute`. Both ChaCha members were
already admitted. The joined ledger has **38 successful selections,
67,648 paired cases and zero differences**; arbitrary entry contexts,
complete subsystem admission and all-eBPF boot remain unmeasured.

The original-source graph has three definitions and one direct ChaCha edge.
The final graph retains all three with a caller that invokes the source
producer and two reads. No source implementation is undefined. All four
source/caller FUNC bodies remain in the exact object and the fresh
canonical stock admission. Source extraction, oracle ABI projection,
generic memory-intrinsic loop expansion, write declarations, fixture header
and source/final graphs independently reproduce byte-for-byte. The compiler
sources used for the replay match the producer's recorded hashes.

M2 repeats exact-object admission on the saved canonical image in real KVM
with four vCPUs. The unchanged stock verifier processes **8,304 instructions**
at the **1,000,000** limit: max states per instruction **4**, total states
**126**, peak **86**. The producer's separately identified execution bed
reports four JIT subprograms / 2,793 bytes; its native and BPF guests both
report four CPUs and complete successfully.

The [numeric state review](byte_reader_state_review.py) checks all 1,024
paired rows: both returns/cursors, complete intermediate and final 64-byte
outputs, the source export's post-state and every guard. Final state and
guards span **264 bytes**; each printed row has 50 numeric words. It checks
the byte consumer against the bytes produced through the original compiled
ChaCha export, not an independent proof of ChaCha. Every paired output is
identical. Inputs cover available windows 0/32/64, zero/partial/full/clamped
copies and offsets 0/1/31/63/64/65/−1/S64_MAX. The second read targets the
output suffix. This is bounded private-fixture evidence.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/u-byte-read-closures-20261007.tar.gz (record)](../../archive/history/data/u-byte-read-closures-20261007.tar.gz.md), [results/m2-byte-read-round-20261007.tar.gz](../../results/m2-byte-read-round-20261007.tar.gz).

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#byte-read).
