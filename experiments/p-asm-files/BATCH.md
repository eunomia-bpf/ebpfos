# Assembly batch

All **120 real assembly catalog rows** (66 attributed, 54 decoded extents)
are attempted together: **29 lifted / 47 weak C-body alias obligations /
44 unavailable**. Static-call trampolines belong to SC.

The matched WK assembly replay compiles **27/29 source bodies** and admits
**eight named own bodies** with both baseline and pointer-only candidate.
This is **zero admission gain**; the earlier seven-body measurement used
an older tool set. Completed whole-image WK `191144`: **13,758 compiled /
2,347 own-body admitted / 2,194 closure-complete of 20,965**; no per-rule
attribution. The next full run is `215402`.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Extend the existing AVX2 family with an overlapping 32-byte store at byte displacement 4, retaining full output and guard comparisons | **+0**; verified test coverage, compiler unchanged | **1,024 native/eBPF KVM pairs, zero differences**, canonical stock admission; unaligned inputs, word arithmetic, shuffles, flags, overlapping output and guards |
| Try stable vector words, a compiled two-table permutation helper, disabled loop unrolling, and pointer-preserving SIMD addresses | **Unshipped**: all retain 27/29 source compilations. Pointer-only replay retains eight admissions. BLAKE and SHA-RORX still exceed the BPF spill stack | Host compiler comparisons across all emitted bodies. Pointer-only AVX2 KVM: 1,024 pairs, zero differences. EVEX permutation execution **not run**: the KVM host lacks AVX-512 |
| Try paired 64-bit SIMD reads with dword arithmetic | **Unshipped**: matched next-WK recipe regresses **27→26** compiled; SHA-NI exceeds the spill stack. All 120 rows still attempted | AVX2 KVM: 1,024 pairs, zero differences; 13 file, 29 private-frame, eight AVX2 and two SHA host controls pass. Execution equality does not establish code generation for the kernel transforms |

Highest-ranked open bodies need machine-check/exception recovery
(`copy_mc_enhanced_fast_string`, nofault copies), typed per-CPU pointer state
(`_prb_read_valid`) or P7/P8 task-stack context (`__switch_to_asm`). These
requirements remain open; no replacement bodies or verifier-limit changes.

Raw evidence: `results/p-vector-loads-20261008.tar.gz`,
`results/p-permute-20261008.tar.gz`,
`results/p-vector-final-kvm-20261008.tar.gz`,
`results/p-vector-pointers-before-kvm-20261008.tar.gz`,
`results/p-vector-pointers-kvm-20261008.tar.gz`,
`results/p-vector-pairs-final-kvm-20261008.tar.gz`.
Earlier rules remain in git history and the existing
[batch history](../../docs/history/2026-10-08-assembly-batch-before-short-report.md).
Canonical IR/BTF/images are referenced; raw directories are compressed.

Rerun: `python3 experiments/p-asm-files/run-batch.py --out results/p-asm-batch-RUN --check-pass`.
WK runs `ebpfos-asm-file-batch` before extracting the image's functions.
