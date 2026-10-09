# Assembly batch

Previous configured-image whole batch: **14,220/20,965
compiled / 2,609 own-body admitted /
2,428 closure-complete**. Auxiliary bodies:
257/360 compile,
11 admit. LLVM 18.1.3; matching U L1 image
SHA256 `eeb5abc77c15`, stock KVM verifier, limits unchanged. Frozen compiler source
SHA256 `3c1f95782b7e`; raw compiler sources and identities are
in the archive. This is a separate image baseline; no canonical admission
delta or per-rule attribution is claimed.
[Canonical WK results](../wk-whole-kernel/STATUS.md).
[Current core hub requirements](HUBS.md).

All **120 real assembly rows** were attempted together:
**30 lifted / 47 weak C-body
alias obligations / 43 unavailable** in the latest lift-only run.
`copy_to_nontemporal` is newly lifted; none were lost. Overlay and all rows:
`results/p-stream-20261009.tar.gz` (`assembly.bc`, `assembly-report.json`).
SC owns trampolines; WK owns whole-image compilation and admission.

P’s duplicate `p-mc-configured-20261009T170515Z` was stopped before IR
compilation/admission; its build was deleted. WK owns the only full-image run.
Three-hub quick check: `sized_strscpy` compiles, then stock verification
rejects nullable-pointer arithmetic (V); the other two remain unavailable.
Raw: `results/p-core-20261009.tar.gz`. No admission gain is claimed.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| MC MOVNTI32/64: exact-width streaming-store descriptors and Linux type 1/3 recovery; SFENCE: one source fence descriptor | 0 measured; WK pending. `copy_to_nontemporal` now lifts and compiles; its stock load stops before the body at incomplete pointer BTF (V) | 72 structural controls, 13 file and 65 inline host tests; 1,024 separate native/eBPF KVM pairs, zero differences, including unaligned stores and CF. Undersized 32/64-bit and null destinations reject. Actual faults/concurrent ordering untested. Raw: `results/p-stream-20261009.tar.gz` |
| MC MOV8/16/32/64rm inside multi-instruction objects, Linux type 3: write register aliases only on success; retain incoming register/flags on recovery | WK pending; no admission gain claimed. Two affected file bodies advance to PREFETCHT0 (`csum_partial_copy_generic`) and MOVNTI (`copy_to_nontemporal`) recovery. `copy_from_kernel_nofault` still needs incoming fault-output bindings and GS | 48 structural controls, 13 existing file and 65 inline tests; 1,024 separate native/eBPF KVM pairs, zero differences, including partial-register writes and CF. Eight undersized/null source/destination controls reject. Actual faults untested. Raw: `results/p-mov-cfg-20261009.tar.gz`; existing matching L1 image in [HUBS.md](HUBS.md) |
| MC MOV8/16/32/64mr, Linux exception types 1/3: exact destination footprint, preserved registers/flags and original recovery successor | WK pending. Scoped normal-pipeline check removes four store sites from `copy_to_kernel_nofault`; its remaining GS load needs U. No admission gain claimed | 32 structural controls and 13 existing file tests; 1,024 separate native/eBPF KVM pairs, zero differences; three undersized destinations and null rejected. Valid destinations only; fault recovery untested. Raw: `results/p-stores-20261009.tar.gz`. Matching L1/image selection: [HUBS.md](HUBS.md) |
| MC REP MOVSB, Linux exception types 3/14: retain remaining count, advance source/destination and branch to the original recovery successor; bind both typed memory footprints | WK pending. Real file body lifts through full-register caller constraints; its canonical i32 C declaration still leaves RDX's high half unbound. WK's latest first-failure cluster has 129 inline MOVSB/type-3 functions; this is a candidate count, not a gain | 13 file and 65 inline host controls, two REP structural tests; 1,024 separate native/eBPF KVM pairs, zero differences; undersized source and destination rejected. Valid typed ranges only; partial-fault/MCE recovery untested. Raw: `results/p-rep-20261009.tar.gz` |
| MC-decoded MOV8/16/32/64 loads bind Linux exception types 3/20, typed source footprints and recovery successors | Full WK admission pending; matched compiler replay now compiles `sized_strscpy`. `copy_from_kernel_nofault` retains unbound fault outputs and GS; `_prb_read_valid` retains GS | 65 host controls; 1,024 separate native/eBPF KVM pairs, zero differences. Stock KVM admits exact 1/2/4/8-byte sources; rejects three undersized sources and null (eight load-only controls). Valid typed sources only; recovery untested. Raw: `results/p-fault-loads-20261009.tar.gz`, `results/p-fault-bounds-20261009.tar.gz` |
| Valued `asm goto` returns source registers and successor separately; register `SETcc` preserves other bytes and flags | 0 in matched image replay; core fault-recovery loads remain unavailable; WK admission pending | 64 host controls; previous compiler fails codegen; 1,024 separate native/eBPF KVM pairs with explicit SETC, zero differences; canonical stock admission. Raw: `results/p-valued-goto-20261009.tar.gz`, `results/p-valued-goto-kvm-setcc-20261009.tar.gz` |
| LOCK byte masks reuse a complete scalar read guaranteed on every continuation before any ordinary-memory write | WK pending; replay removes six sites, zero functions leave or enter assembly | 61 host controls; previous compiler fails codegen; 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission. Raw: `results/p-byte-following-20261009.tar.gz`, `results/p-byte-following-kvm-20261009.tar.gz` |
| Unlocked void BTS/BTR64 on shared words: bind existing local bit64 recipes; retain signed offsets and immediate wrapping | WK pending. Replay: 360 fewer sites; 71 functions leave assembly, 14 core (including `___d_drop`, `filemap_add_folio`, `xas_store`); none re-enter | 60 host controls; previous compiler fails codegen; 1,024 native/eBPF KVM pairs including unaligned words, zero differences; canonical admission and out-of-bounds rejection. Raw: `results/p-local-bits-kop-20261009.tar.gz`, `results/p-local-bits-kop-kvm-20261009.tar.gz` |
| LOCK BTS/BTR64: bind existing bit64 recipes and image ABI when source alignment is unknown; preserve signed bit offsets, immediate wrapping and CF | WK pending. Matched replay: 169 fewer BTS/BTR sites; 50 functions leave assembly, five core (`__do_fault`, `cpupri_set`, `dequeue_pushable_dl_task`, `enqueue_pushable_dl_task`, `trace_pid_list_set`); none re-enter | 59 host and 19 BTF ABI controls; previous compiler fails codegen; 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission; misaligned word rejected. Raw: `results/p-locked-bits-kop-20261009.tar.gz`, `results/p-locked-bits-kop-kvm-20261009.tar.gz` |
| LOCK ADD/SUB32/64: bind existing fetch-add recipe when source alignment is unknown; reconstruct SF/ZF from the old word and preserve operands/clobbers | WK pending. Matched replay: 75 fewer ADD/SUB sites; 25 functions leave assembly, six core (`file_free`, `folio_remove_rmap_ptes`, `folios_put_refs`, `gup_put_folio`, `pmd_install`, `queued_read_lock_slowpath`); none re-enter | 58 host controls; previous compiler fails codegen; 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission; both misaligned widths rejected. Raw: `results/p-addsub-kop-20261009.tar.gz`, `results/p-addsub-kop-kvm-20261009.tar.gz` |
| LOCK INC/DEC32/64: bind existing recipes when source alignment is unknown; preserve SF/ZF and clobbers | WK pending. Matched replay: 474 fewer INC/DEC sites; 198 functions leave assembly, 17 core; none re-enter | 57 host controls; previous compiler fails codegen; 1,024 native/eBPF KVM pairs, zero differences; canonical stock admission; both misaligned widths rejected. Raw: `results/p-incdec-kop-20261009.tar.gz`, `results/p-incdec-kop-kvm-20261009.tar.gz` |
| Bind unproved-alignment scalar XCHG32/64 to existing exchange recipes; retain implicit LOCK, old words, source clobbers and typed pointer exchanges | WK admission pending. Matched replay removes 63 XCHG sites (50 word, 13 qword): seven functions leave assembly, three core (`kswapd_clear_hopeless`, `ptep_clear_flush`, `shrink_slab`); none re-enter | 56 host controls; previous compiler fails family codegen; 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission; deliberately misaligned 32/64-bit words rejected. Raw: `results/p-xchg-kop-20261009.tar.gz`, `results/p-xchg-kop-kvm-20261009.tar.gz` |
| Bind unproved-alignment scalar LOCK CMPXCHG32/64 to existing opcode recipes; derive ZF from the observed old word and keep pointer exchanges typed | WK admission pending. Matched replay removes 615 CMPXCHG sites (72 word, 543 qword): 21 functions leave assembly, six core (including `_raw_spin_lock`, `__file_ref_put`, `nbcon_emit_next_record`); none re-enter | 55 host controls; previous compiler fails family codegen; 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission; deliberately misaligned 32/64-bit words rejected. Raw: `results/p-cmp-kop-20261009.tar.gz`, `results/p-cmp-kop-kvm-20261009.tar.gz` |
| Bind unproved-alignment LOCK XADD32 to the existing atomic32 fetch-add recipe; preserve source operands, old word and requested clobbers | WK admission pending. Matched replay removes 352 XADD32 sites: 172 functions leave assembly, 11 core (including `_raw_read_lock`, `rwsem_mark_wake`, `wake_up_q`); none re-enter | 54 host controls; previous compiler fails family codegen; 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission; deliberately misaligned 32/64-bit words rejected. Raw: `results/p-xadd32-kop-20261009.tar.gz`, `results/p-xadd32-kop-kvm-20261009.tar.gz` |
| Bind XADD32/64 register-width modifiers; use the existing LOCK XADD64 descriptor when IR alignment is unproved | WK admission pending. Matched replay removes all 139 XADD64 sites: 46 functions leave assembly, eight core (including `fput`, `up_read`, `up_write`); none re-enter. 55 sites use ordinary BPF atomics, 84 use the opcode descriptor | 53 host controls; previous compiler fails family codegen; 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission; deliberately misaligned word rejected. Raw: `results/p-xadd-kop-20261009.tar.gz`, `results/p-xadd-kop-kvm-20261009.tar.gz` |
| Decode all selected assembly rows together; bind caller registers and configured sections | 27/29 lifted file bodies compile; 8 admit on this configured image. Totals, not a newly-admitted delta | Memory/register and SHA families: `results/p-module-writes-kvm-20261009.tar.gz`, `results/p-sha-alias-kvm-20261008.tar.gz`; full rows in `results/p-mc-configured-20261009T055520Z.tar.gz` |

Core requirements: exception recovery, GS CPU-storage identity and P7/P8
task-stack context. Pointer-valued exchanges retain their types and source
alignment. SC owns trampolines and indirect calls. SHA-RORX/BLAKE AVX-512
exceed the unchanged BPF stack limit. All-eBPF boot/BusyBox remains untested.

Raw compiler failures, named stock verdicts, sources and image identities:
`results/p-mc-configured-20261009T055520Z.tar.gz`. MC-only audit: `results/p-fallback-audit-20261009.tar.gz`.
Family tests: `results/p-local-arithmetic-kvm-20261008.tar.gz`,
`results/p-local-exchanges-kvm-20261008.tar.gz`,
`results/p-shuffle-final-kvm-20261008.tar.gz`,
`results/p-sha-alias-kvm-20261008.tar.gz`. Canonical IR/BTF/images are referenced.
