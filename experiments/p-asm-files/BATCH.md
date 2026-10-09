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
Current canonical WK preparation (`wk-20261009T061904Z`): all 120 attempted,
29 lifted / 47 aliases / 44 unavailable; admission pending.
Current matched reader replay: all 120 attempted, 29 lifted / 47 aliases /
44 unavailable; next WK admission measurement pending.

Corrected configured-image WK run `p-mc-configured-20261009T055520Z`
(source `3c1f95782b7e`): all 120 rows attempted and LLVM-verified,
29 lifted / 47 aliases / 44 unavailable. Compilation completed:
14,220/20,965 original bodies and 257/360 auxiliary bodies emit eBPF.
Stock admission pending; raw outputs stay in that run until completion, then
`results/p-mc-configured-20261009T055520Z.tar.gz`. Publisher regression control:
`results/p-configured-report-20261009.tar.gz`.
Partial compilation resumed with 5,234 saved rows; 41 host recovery controls
pass. Admission and closure-complete counts remain pending.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Decode CMOV16/32/64 register and memory operands; select from the existing flags, preserve aliases and read memory unconditionally | WK pending; matched whole-image replay removes 211 CMOV64 sites in 171 functions, including core `strncpy_from_user`; zero functions leave or re-enter assembly | 46 host controls; 1,024 separate native/eBPF KVM pairs, zero differences; all 16 conditions and register widths, canonical stock admission. Raw: `results/p-cmov-20261009.tar.gz`, `results/p-cmov-kvm-20261009.tar.gz` |
| Join source alignment only after every entry path establishes it; retain proved offset residues through indexed GEPs and pointer selects | WK pending; matched whole-image replay lowers two CMPXCHG64 and one INC32 site. Zero functions leave or re-enter assembly; no admission gain claimed | 45 host controls: unchecked loop entry, omitted predecessor access, differing bases/residues, selected SSA identity. XCHG32/64 family: old compiler fails codegen; 1,024 separate native/eBPF KVM pairs, zero differences; L1 execution and canonical stock admission. Raw: `results/p-merged-align-20261009.tar.gz`, `results/p-merged-align-kvm-20261009.tar.gz` |
| Reuse alignment from a guaranteed later source access in the same basic block; stop at possible exits and volatile stores | WK pending; matched whole-image replay lowers 24 sites. Eight functions leave assembly, three core (`__mutex_remove_waiter`, `ring_buffer_empty_cpu`, `trace_pid_list_clear`); none re-enter. No admission gain claimed | 43 host controls, including non-returning/unwinding calls, conditional accesses and volatile stops. XCHG32/64 family: previous compiler fails codegen; 1,024 separate native/eBPF KVM pairs, zero differences; L1 execution and canonical stock admission. Raw: `results/p-following-align-20261009.tar.gz`, `results/p-following-align-kvm-20261009.tar.gz` |
| Require proven natural alignment for implicit/explicit LOCK XCHG32/64, preserve source clobbers and volatility, retry after optimization | WK pending; safety repair retains 96 more XCHG sites in a matched whole-image replay. One function leaves assembly; 18 re-enter, two core (`kswapd_clear_hopeless`, `ptep_clear_flush`). No admission gain claimed | 42 host controls; old compiler assigns alignment to an unproved pointer. 1,024 separate native/eBPF KVM pairs, zero differences; old/intermediate/final words and neighbors checked. L1 execution image; canonical stock admission (canonical execution returned EOPNOTSUPP). Raw: `results/p-xchg-proof-20261009.tar.gz`, `results/p-xchg-proof-kvm-20261009.tar.gz` |
| Retry MC memory rules after normal optimization exposes register-derived addresses | WK pending; matched whole-image MC replay lowers 23 sites. Four functions leave assembly, including core `finish_fault`; none re-enter. No admission gain claimed | 41 MC and 38 WK host controls. Arithmetic, compare-exchange, byte-logical and private-bit families: 1,024 separate native/eBPF KVM pairs each, zero differences; canonical stock admission. Raw: `results/p-late-mc-20261009.tar.gz`, `results/p-late-memory-kvm-20261009.tar.gz` |
| Bind CF/NC for private BTS/BTR/BTC; prove the effective word remains inside the same allocation, including loops | WK pending. Matched whole-image replay: BTR64mr retains four fewer sites, BTS64mi8 ten fewer, BTS64mr 21 more. One function leaves assembly; nine re-enter, two core (`folio_add_lru_vma`, `reusable_anon_vma`). No admission gain claimed | 40 host controls; previous compiler splits an unbounded private-base index. 1,024 separate native/eBPF KVM pairs, zero differences; CF/NC, neighboring words and loop iterations checked; canonical stock admission. Raw: `results/p-private-bit-flags-20261009.tar.gz`, `results/p-private-bit-flags-kvm-20261009.tar.gz` |
| Return SF/ZF from the updated byte in LOCK OR/AND/XOR | WK pending; matched whole-image replay lowers 38 sites. Ten functions leave nonempty assembly, including core `find_lock_entries` and `folio_referenced`; no admission gain claimed | 39 host controls; previous compiler retains these flag sites. 1,024 separate native/eBPF KVM pairs, zero differences; byte flags, full words and neighbors checked; canonical stock admission. Raw: `results/p-byte-flags-20261009.tar.gz`, `results/p-byte-flags-kvm-20261009.tar.gz` |
| Atomic scalar-region extension for LOCK byte masks (trial removed) | No additional MC lowerings; zero functions leave assembly. No admission measurement for this removed trial | Differential test not run; 39 host controls pass. Raw: `results/p-atomic-regions-20261009.tar.gz` |
| Reuse alignment from dominating LLVM atomics and nonempty copies/fills | WK pending; matched whole-image replay lowers 21 sites, including core `put_ucounts` CMPXCHG. Zero functions leave nonempty assembly; no admission gain claimed. All 120 file rows attempted: 29 lifted / 47 aliases / 44 unavailable | 38 host controls; old compiler fails the atomic alignment control. 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission. Raw: `results/p-atomic-access-align-20261009.tar.gz`, `results/p-atomic-access-align-kvm-20261009.tar.gz` |
| Reuse a dominating scalar region for LOCK byte OR/AND/XOR | WK pending; matched whole-image replay lowers 62 sites. Eight functions leave nonempty assembly, three core (`__cpa_process_fault`, `alloc_pmd_page`, `alloc_pte_page`); no admission gain claimed. All 120 file rows still attempted: 29 lifted / 47 aliases / 44 unavailable | 37 host controls; old compiler fails the new region control. 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission. Raw: `results/p-byte-regions-20261009.tar.gz`, `results/p-byte-regions-kvm-20261009.tar.gz` |
| Preserve bounded source GEP indices for GS MOV32/64 | WK pending; matched full-image replay: +0 sites, zero functions leave assembly. CPU-storage identity remains unresolved for `cyc2ns`; all 120 file rows still attempted: 29 lifted / 47 aliases / 44 unavailable | 36 host controls, 84 C++ storage checks; 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission. Raw: `results/p-indexed-gs-20261009.tar.gz`, `results/p-indexed-gs-kvm-20261009.tar.gz` |
| Assemble original module bodies in memory when census-time objects are missing | WK pending; all 120 rows replayed together: 29 lifted / 47 C aliases / 44 unavailable, two additional bodies (`int3_selftest_callee`, `nop_func`). `int3_selftest_asm` now reaches its explicit INT3 requirement; no admission gain claimed | Nine host controls; module MOV32/64 family: 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission. Raw: `results/p-module-source-20261009.tar.gz`, `results/p-module-writes-kvm-20261009.tar.gz` |
| Reuse dominating-access alignment for LOCK BTS/BTR/BTC | WK pending; matched full-image replay lowers 113 sites. 23 callers leave nonempty assembly, five core (`__wakeup_flusher_threads_bdi`, `filemap_check_errors`, `folio_clear_dirty_for_io`, `isolate_lru_folios`, `print_trace_fmt`); no admission gain claimed | 35 host controls; previous compiler fails the new alignment control. 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission. Raw: `results/p-locked-bits-align-20261009.tar.gz`, `results/p-locked-bits-global-kvm-20261009.tar.gz`; rejected variable-stack fixture retained in `results/p-locked-bits-align-kvm-20261009.tar.gz` |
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
