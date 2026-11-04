# Private bitmap writer closure: independent measurement

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

M2 joins U `b842380f` after fresh exact-object canonical four-vCPU KVM
admission. The compiled driver contains all three original leaf source
bodies: `__bitmap_and`, `__bitmap_or`, `__bitmap_xor`, with no external native
implementation. This adds **three** scoped configured-image functions,
moving the headline **60→63/21,462 (0.2935%)**. There are 32 distinct admitted
selections and 59,456 recorded paired cases, zero differences. This selection
contributes 1,024 paired inputs, not 3,072: each input exercises all three
exports. None adds historical BusyBox-trace credit.

M2 repeated the recorded recursive LLVM extraction against the pinned
original linked IR. Selected source bitcode matches U's retained source bytes.
The existing read-only C++ LLVM graph tool reproduced the original three
definitions and the final driver-to-source graph byte for byte. All three
named source functions occur in the freshly admitted program. The unchanged
closure evidence join succeeds with two fixture call-order groups and all
three tested exports.

U's source-write annotation records four symbolic integer-buffer stores
without inventing an extent. The original address expressions, eight-byte
stores, loops, masks, loads and AND return values remain. An annotation grants
no allocation, bounds, lifetime or field authority. Admission establishes
actual memory accesses and bounded loops only in this compiled driver, which
owns three unpublished four-word buffers and constructs bounded scalar inputs.
No artificial loop cap, native callee, replacement bitmap algorithm, L1
helper or verifier change is used.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/m2-bitmap-write-round-20261007.tar.gz](../../results/m2-bitmap-write-round-20261007.tar.gz), [results/u-bitmap-write-closures-20261007.tar.gz (record)](../../archive/history/data/u-bitmap-write-closures-20261007.tar.gz.md).

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#bitmap-writes).
