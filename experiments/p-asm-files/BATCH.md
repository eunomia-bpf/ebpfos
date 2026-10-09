# Assembly batch

Frozen-compiler diagnostic baseline: **14,464/20,965
compiled / 2,491 own-body admitted /
2,335 closure-complete**. Auxiliary bodies:
245/327 compile,
11 admit. LLVM 18.1.3; matching U L1 image
SHA256 `eeb5abc77c15`, stock KVM verifier, limits unchanged. This frozen compiler
includes the removed template fallback and unproved CMPXCHG alignment; its
totals cannot establish corrected MC compilation. No canonical admission
delta or rule acceptance is claimed.
[Canonical WK results](../wk-whole-kernel/STATUS.md).

All **120 real assembly rows** were attempted together:
**29 lifted / 47 weak C-body
alias obligations / 44 unavailable**. SC owns trampolines.
Current canonical WK preparation (`wk-20261009T035116Z`): all 120 attempted,
27 lifted / 47 aliases / 46 unavailable; admission pending.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Decode aligned LOCK AND/XOR memory forms; bind literal `i`/`e` operands | WK pending; matched full-image replay lowers seven sites in five callers, four core (`__schedule`, both rwsem slow paths, `up_read`). All retain other assembly; no admission gain claimed | 35 host controls; 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission. Raw: `results/p-locked-logical-20261009.tar.gz`, `results/p-locked-logical-kvm-20261009.tar.gz` |
| Derive locked-memory alignment from dominating LLVM accesses; require it for CMPXCHG | WK admission pending. Matched full-image MC replay: 372 additional sites lower, 614 unproved CMPXCHG sites retained; 107 functions leave nonempty inline assembly, 18 re-enter | 34 host controls; old compiler fails CMPXCHG regression. 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission. Raw: `results/p-source-local-align-20261009.tar.gz`, `results/p-source-local-align-atomic-kvm-20261009.tar.gz` |
| Normalize a standalone MC LOCK prefix for arithmetic, XADD and CMPXCHG | +0 full-image MC replacements; corrected WK admission pending, no acceptance claimed | 32 host controls; 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission. Raw: `results/p-lock-prefix-kvm-20261009.tar.gz` |
| Remove template fallback after MC rejection | Corrected-compiler WK admission pending; 1,929 sites in 1,029 functions retained explicitly in full-image replay | No new opcode semantics; 31 host controls pass; old compiler fails alignment/shared-bit regression |
| Frozen inline/file compiler with matching U L1 BTF/image, including removed fallback | First diagnostic baseline: 2,491 original bodies admit; 27/29 lifted file bodies compile, 8/29 admit | Existing local arithmetic/exchange families: 1,024 separate native/eBPF KVM pairs each, zero differences |
| Previously committed YMM shuffle scratch and SHA register aliases | Earlier matched replay: +0 source admissions, 27/29 compile, eight admit | One representative per family: 1,024 native/eBPF KVM pairs each, zero differences |

Open core requirements: exception recovery (nofault copies, machine-check
copies); CPU storage identity (`_prb_read_valid`, `native_sched_clock`);
alignment proof or an unaligned LOCK KOperation (`_raw_spin_lock`, `_raw_write_lock`);
P7/P8 task-stack context (`__switch_to_asm`). SHA-RORX and BLAKE AVX-512
exceed the unchanged BPF stack limit. All-eBPF boot/BusyBox is untested.

Raw compiler failures, named stock verdicts, sources and image identities:
`results/p-mc-configured-20261008T233556Z.tar.gz`. MC-only audit: `results/p-fallback-audit-20261009.tar.gz`.
Family tests: `results/p-local-arithmetic-kvm-20261008.tar.gz`,
`results/p-local-exchanges-kvm-20261008.tar.gz`,
`results/p-shuffle-final-kvm-20261008.tar.gz`,
`results/p-sha-alias-kvm-20261008.tar.gz`. Canonical IR/BTF/images are referenced.
