# Cut-mode pointer rejection audit (2026-10-04)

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

I tested a generic feedback-driven split rule: when a native import was
denied by the stock verifier, keep its linked-IR body in the caller's BPF
unit. The 221 names are extracted from guest errors, never hand selected.
This leaves the source body and stock verifier intact. The first 322-root
trial compiled 178 objects and admitted 36 in four-CPU KVM, versus 322
objects and zero admissions for those roots in the original cut. The broad
fallback made 110 roots stop at an unmapped x86 operation in a retained
callee. Its raw run is archived at
`results/v-cut-denied-fallback-20261004/pilot322.tar.gz`.

A second generic preflight filter retained only the 163 denied callees whose
source closures clear the pinned P x86 preflight. Its 322-root four-CPU KVM
trial compiled **280** and admitted **38**. It preserved all 36 broad-trial
admissions and newly admitted `anon_vma_clone` and `free_bprm`. The measured
subset movement from the original cut is **-42 compiled, +38 admitted**;
the full 1,031-function rerun is still required before a whole-cohort claim.
Its raw objects, coverage, and guest logs are in
`results/v-cut-denied-fallback-20261004/safe322/`. The temporary splitter
and generated deny/preflight tables are under
`results/v-cut-pointer-audit-20261004/`.

These are synthetic-entry verifier admissions. Neither trial ran the new
functions as composed BusyBox providers, so the measured composed-function
movement is **not yet known**. Arena compat isolation is not type
verification. No verifier code, verifier budget, or kernel source changed in
these trials.
