# Inline assembly batch

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Preserve existing DF facts across LLVM prefetch, vararg intrinsics and alias annotations | No new admission claim. Three CALL sites lower; matched configured-WK replay compiles `__dentry_path` and `prepend_path` (0→2). Canonical BTF leaves other assembly in both. All 120 file rows: 22 lifted / 47 aliases / 51 unavailable; WK 19 compiled / seven admitted, unchanged. Whole-image delta pending | Extended CALL family: 1,024 separate native/eBPF KVM pairs, zero differences; matching L1 stock load. 26 constraint controls and five batch controls pass |
| Resolve exact external JMP relocations against declared scalar C ABIs; retain caller-derived ABI propagation only for defined assembly entries | All 120 attempted: 22 lifted / 47 aliases / 51 unavailable; emitted IR unchanged. WK: 19 compiled / seven named admissions, zero gain; whole-image delta pending. Core task switch now reaches its incoming RSP/context requirement | Extended CALL family: 1,024 separate native/eBPF KVM pairs, zero differences; matching L1 stock admission. 13 file controls, 25 constraint controls and 200,000 host tail cases |
| Decode YMM shuffles, lane arithmetic and flag-preserving RORX; prove counted frame fills across exact loop exits, including nested loops | All 120 attempted: 22 lifted, 47 aliases, 51 unavailable. `sha256_transform_rorx` gains IR and next hits the BPF stack limit. WK replay: 19 compiled / seven named admissions, zero gain; whole-image delta pending | One AVX2 family: 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission. Lane boundaries, mask zeroing, saturated shifts, unaligned sources, flags and counted fills; 35 host controls plus 25 constraint controls |

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/p-inline-batch-20261008.tar.gz (record)](../../archive/history/data/p-inline-batch-20261008.tar.gz.md), [results/p-inline-family-final-20261008.tar.gz (record)](../../archive/history/data/p-inline-family-final-20261008.tar.gz.md), [results/p-inline-metadata-20261008.tar.gz (record)](../../archive/history/data/p-inline-metadata-20261008.tar.gz.md), [results/p-inline-atomic-kvm-20261008.tar.gz (record)](../../archive/history/data/p-inline-atomic-kvm-20261008.tar.gz.md).

[Full technical record and rounds](../../archive/history/2026-10-10-p-inline-asm-rounds.md#status).
