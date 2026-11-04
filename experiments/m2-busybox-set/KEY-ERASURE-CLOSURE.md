# Original key-erasure closure and AVX source graph

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**84/21,462 configured functions confirmed closure-complete (0.3914%), up
from 83.** The added function is `crng_fast_key_erasure`; its original
`chacha_block_generic` → `chacha_permute` callees repeat prior admissions.
This is one complete caller closure in a checked private fixture context,
not an arbitrary kernel pointer, ownership or RNG subsystem proof.
There are now **45 selections / 74,816 native/BPF paired cases / zero
differences**. Complete subsystem, switching and concurrent-view tests stay 0.

Producer: U `7c942970`, [source design and pilot](../u-imports/KEY-ERASURE-CLOSURES.md).
Read-only C++ LLVM graphs confirm all three original source bodies in the
loaded program, together with its fixture driver. No external source
implementation remains. The original configured body has specialized the
key to `base_crng`; the compiled closure retains that source global's actual
initializer and 48-byte layout. Its private fixture instance grants no
authority to a shared live RNG object.

Replaying the original canonical extraction and C++ data linker reproduces
source/data IR byte-for-byte. Rebuilt committed C++ memory-loop, write
declaration and subprogram producers reproduce the prepared source, 71 write
records, BTF declaration, driver, final IR and exact BPF object. The prepared
native oracle and its ABI report reproduce as well. These checks catch
source or object substitution; they do not prove every compiler lowering.
No M2 compiler or kernel change is made.

The exact object passes a new **four-vCPU KVM stock load** on the saved
canonical image: **273,613 analyzed instructions**, unchanged 1,000,000 limit,
states **13 / 2,057 / 163** (maximum per instruction / total / peak).
Four named loaded bodies include the driver and the complete three-body
source closure. Object SHA256:
`f55dc30e22ebbbace330b12f5adbf79a835a26a7cc50b7c294cb5fd90c870889`.
The known persistent `vmlinux` discrepancy is not used for a fresh denominator.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [Saved key-erasure analysis and CSV](../../archive/history/data/m2-key-erasure-round-20261007.tar.gz.md).

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#key-erasure-closure).
