# Assembly batch

Canonical WK `wk-20261009T091650Z`: **13,572 compiled / 2,676 own-body
admitted / 2,492 closure-complete out of 20,965**. Stock Linux `2d3e88d9f`,
LLVM 18.1.3, limits unchanged. [WK results](../wk-whole-kernel/STATUS.md).
This run predates the descriptor rules below; no per-rule admission attribution.
Successor `wk-20261009T121314Z` is running; its built assembly plugin passes
the four preceding descriptor-family controls. ADD/SUB and BTS/BTR await the next build. All-eBPF boot/BusyBox is untested.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| LOCK BTS/BTR64: bind existing bit64 recipes and image ABI when source alignment is unknown; preserve signed bit offsets, immediate wrapping and CF | WK pending. Matched replay: 169 fewer BTS/BTR sites; 50 functions leave assembly, five core (`__do_fault`, `cpupri_set`, `dequeue_pushable_dl_task`, `enqueue_pushable_dl_task`, `trace_pid_list_set`); none re-enter | 59 host and 19 BTF ABI controls; previous compiler fails codegen; 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission; misaligned word rejected. Raw: `results/p-locked-bits-kop-20261009.tar.gz`, `results/p-locked-bits-kop-kvm-20261009.tar.gz` |
| LOCK ADD/SUB32/64: bind existing fetch-add recipe when source alignment is unknown; reconstruct SF/ZF from the old word and preserve operands/clobbers | WK pending. Matched replay: 75 fewer ADD/SUB sites; 25 functions leave assembly, six core (`file_free`, `folio_remove_rmap_ptes`, `folios_put_refs`, `gup_put_folio`, `pmd_install`, `queued_read_lock_slowpath`); none re-enter | 58 host controls; previous compiler fails codegen; 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission; both misaligned widths rejected. Raw: `results/p-addsub-kop-20261009.tar.gz`, `results/p-addsub-kop-kvm-20261009.tar.gz` |
| LOCK INC/DEC32/64: bind existing recipes when source alignment is unknown; preserve SF/ZF and clobbers | WK pending. Matched replay: 474 fewer INC/DEC sites; 198 functions leave assembly, 17 core; none re-enter | 57 host controls; previous compiler fails codegen; 1,024 native/eBPF KVM pairs, zero differences; canonical stock admission; both misaligned widths rejected. Raw: `results/p-incdec-kop-20261009.tar.gz`, `results/p-incdec-kop-kvm-20261009.tar.gz` |
| Bind unproved-alignment scalar XCHG32/64 to existing exchange recipes; retain implicit LOCK, old words, source clobbers and typed pointer exchanges | WK admission pending. Matched replay removes 63 XCHG sites (50 word, 13 qword): seven functions leave assembly, three core (`kswapd_clear_hopeless`, `ptep_clear_flush`, `shrink_slab`); none re-enter | 56 host controls; previous compiler fails family codegen; 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission; deliberately misaligned 32/64-bit words rejected. Raw: `results/p-xchg-kop-20261009.tar.gz`, `results/p-xchg-kop-kvm-20261009.tar.gz` |
| Bind unproved-alignment scalar LOCK CMPXCHG32/64 to existing opcode recipes; derive ZF from the observed old word and keep pointer exchanges typed | WK admission pending. Matched replay removes 615 CMPXCHG sites (72 word, 543 qword): 21 functions leave assembly, six core (including `_raw_spin_lock`, `__file_ref_put`, `nbcon_emit_next_record`); none re-enter | 55 host controls; previous compiler fails family codegen; 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission; deliberately misaligned 32/64-bit words rejected. Raw: `results/p-cmp-kop-20261009.tar.gz`, `results/p-cmp-kop-kvm-20261009.tar.gz` |
| Bind unproved-alignment LOCK XADD32 to the existing atomic32 fetch-add recipe; preserve source operands, old word and requested clobbers | WK admission pending. Matched replay removes 352 XADD32 sites: 172 functions leave assembly, 11 core (including `_raw_read_lock`, `rwsem_mark_wake`, `wake_up_q`); none re-enter | 54 host controls; previous compiler fails family codegen; 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission; deliberately misaligned 32/64-bit words rejected. Raw: `results/p-xadd32-kop-20261009.tar.gz`, `results/p-xadd32-kop-kvm-20261009.tar.gz` |
| Bind XADD32/64 register-width modifiers; use the existing LOCK XADD64 descriptor when IR alignment is unproved | WK admission pending. Matched replay removes all 139 XADD64 sites: 46 functions leave assembly, eight core (including `fput`, `up_read`, `up_write`); none re-enter. 55 sites use ordinary BPF atomics, 84 use the opcode descriptor | 53 host controls; previous compiler fails family codegen; 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission; deliberately misaligned word rejected. Raw: `results/p-xadd-kop-20261009.tar.gz`, `results/p-xadd-kop-kvm-20261009.tar.gz` |
| Decode all 120 selected assembly rows together; bind caller registers and configured sections | Canonical WK: 29 lifted, 47 weak C-body alias obligations, 44 unavailable; 27/29 compile and eight admit. Totals, not a newly-admitted delta | Memory/register, checksum and SHA families: `results/p-module-writes-kvm-20261009.tar.gz`, `results/p-sha-alias-kvm-20261008.tar.gz`. Full batch: `results/wk-20261009T091650Z/assembly-report.json.gz`, `per-function.jsonl.gz`, `auxiliary-functions.jsonl.gz` |

Core requirements: exception recovery for nofault/machine-check copies,
GS CPU-storage identity, and P7/P8 task-stack context. Pointer-valued exchanges
retain their types and source-alignment requirement. SC owns trampolines and
indirect calls. SHA-RORX/BLAKE AVX-512 exceed the unchanged BPF stack limit.

Separate configured-image batch `p-mc-configured-20261009T055520Z` is running
stock loads: all 120 attempted; 14,220 original and 257 auxiliary bodies compile.
Admission pending; separate image baseline. On completion:
`results/p-mc-configured-20261009T055520Z.tar.gz`.
Canonical IR/BTF/images are referenced; completed raw outputs are compressed.
