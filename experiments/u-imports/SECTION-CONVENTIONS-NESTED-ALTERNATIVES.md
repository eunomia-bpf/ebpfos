# Nested x86 alternatives (2026-10-03)

The U section pass now interprets two `alt_instr` entries for one instruction
site, as emitted by pinned `arch/x86/include/asm/alternative.h`'s
`ALTERNATIVE_2`. It chooses the last eligible replacement, matching
`analyze_patch_site()` in `arch/x86/kernel/alternative.c`. A known eligible
second entry decides the result even when the first feature is absent from
the recorded feature vector. The selected instruction body goes to P; U does
not lower its opcode. Native differential checks exercise old, first, and
second variants and the unknown-first/known-second case.

The canonical inventory contains 43 concrete, two-entry, non-auxiliary forms
in three template families (`rdtsc`/`rdtscp`, clear-page string stores, and
cache-line flushes). All 43 have a decisive result for the recorded four-CPU
feature vector. The pass selected `rdtscp`, `shrq; rep stosq`, and `clwb` in
representative extracted functions from the pinned IR. Together with the
previous 815 single-entry selections, this covers 858 of 1,693 alternative
sites. The remaining 570 nested auxiliary/symbolic forms, 251 forms sharing
an exception table, and 14 unknown-feature forms remain unchanged.

The full paired 999-function run used the same matching image, optimized IR,
feature vector, bound pairs, KOperation table, and pinned P plugin as
`SECTION-CONVENTIONS-EXCEPTION.md`. It used Clang/LLVM 18.1.3 and three real
four-vCPU KVM guest batches with begin/end markers:

| Run | BPF objects | Stock verifier admissions |
| --- | ---: | ---: |
| Prior section pass | 260 / 999 | 94 / 999 |
| Nested alternative pass | 257 / 999 | 94 / 999 |

The three BPF losses were `___task_rq_lock` (`backend_select`),
`down_read_trylock` (`llvm_error`), and `_raw_read_lock`
(`unmapped_inline_asm`). Their form inventories contain zero nested
alternatives, and the support plugins are byte-identical across runs. No
affected nested-alternative root gained compilation or verifier admission;
the measured aggregate changed **−3 compiled / 0 admitted**. Raw coverage,
per-row compiler and guest logs: `results/u-sections-20261003/canonical-nested/`.
Synthetic-entry admission is not live compiled execution; arena isolation is
not verification.
