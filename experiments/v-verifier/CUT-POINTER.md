# Cut-mode pointer rejection audit (2026-10-04)

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The pinned matching-image BusyBox cut run has 1,031 selected functions, 855
BPF objects, and 140 stock-verifier admissions. Its image is Linux
`f696333e3` (`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`);
the linked Clang/LLVM 18.1.3 IR is
`c9fc6ff4c7f16747e6702f3868b0323abf4232cf92c024538b35214229936fda`.
The raw four-CPU KVM baseline is
`results/u-closure-20261004/canonical-cut/`; the extracted per-root
diagnostics are `results/v-cut-pointer-audit-20261004/pointer-failures.tsv`.

| First verifier diagnostic and source pattern | Roots |
| --- | ---: |
| Native import is not an allowed kfunc; 221 distinct callees with bodies in the linked IR | 322 |
| Native read-only pointer write | 15 |
| Pointer range or arithmetic | 11 |
| Per-CPU pointer provenance | 7 |
| Unbounded loop | 6 |
| Pointer bitwise operation | 4 |
| Typed effect or memory argument | 4 |
| **Total pointer-type first failures** | **369** |

The denied-import cluster spans source files rather than one subsystem:
`fs/namei.c` has 17 roots, `mm/vma.c` 16, and `fs/file.c` and
`fs/namespace.c` 13 each. Its most frequent denied callees are `_raw_spin_lock` (29),
`_raw_spin_lock_irqsave` (13), and `kmem_cache_alloc_noprof` (8). The stock
verifier's denial is valid: FUNC BTF visibility does not grant kfunc call
permission. A source body exists in the exact linked IR for every one of the
221 named callees.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/u-closure-20261004/canonical-cut/`, `results/v-cut-pointer-audit-20261004/pointer-failures.tsv`, `results/v-cut-denied-fallback-20261004/pilot322.tar.gz`, `results/v-cut-denied-fallback-20261004/safe322/`.

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#cut-pointer).
