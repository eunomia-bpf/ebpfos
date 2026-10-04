# MC form classification (2026-10-03)

The pinned MC form probe constructs each scalar inline-asm call from the inventory signature, binds constraints through the same code as P, parses the expansion with LLVM's X86 assembler, and asks the IR lifter whether the complete `MCInst` stream is supported. The generator marks only accepted forms `ir_mc_lift` before preflight. The canonical runner builds the probe from the same committed P revision. Section directives remain with U.

Against the 958-form matching-image table, four forms are accepted: one `BSR32rr`, two `BSR64rr`, and one `BSF32rr`. These are the former exact-text scan forms. The old and new tables differ only at those four IDs (278, 279, 690, 861); all were already ready. The 32 native differential fixtures passed on 100,000 seeded inputs each, including the scan forms. The latest paired 999-function KVM set remains **250 compiled / 80 stock admitted** on both arms; this table step releases no additional preflight function (+0/+0 expected). Raw paired evidence: `results/p-asm-lifter-20261003/full/`; MC probe and table checks: `.build/p-asm-lifter-20261003/`.

The unlifted opcode inventory below uses the resulting lowering table and the 999 selected roots' direct-call closures. It excludes section templates and already lowered forms. Operand substitution for non-scalar forms is heuristic, so `<unparsed>` and MC names are diagnostic; counts are reachable sites, **not** mutually exclusive first failures. Full raw table: `results/p-asm-lifter-20261003/residue/unlifted-opcodes.tsv`.

| Opcode | Sites | Affected BusyBox functions |
| --- | ---: | ---: |
| CALL64pcrel32 | 12 | 641 |
| MOV32rs | 9 | 642 |
| LEA64r | 8 | 66 |
| MOV64rd | 6 | 641 |
| INC64m | 6 | 646 |
| CMPXCHG64rm | 6 | 646 |
| OR16mr | 5 | 642 |
| MOV32mr | 5 | 642 |

Next: bind memory and segment-relative operands with typed provenance, then lower their MC opcodes with canonical BPF atomics and L1 per-CPU services. The probe deliberately rejects unsupported forms; a table label alone never makes an opcode executable.

## Defined bit counts

The MC lifter also lowers `TZCNT32rr`, `TZCNT64rr`, `LZCNT32rr`, and `LZCNT64rr` to fixed-width IR. Zero yields the operand width, matching native x86. The 64-bit TZCNT inventory form (ID 298) now receives `ir_mc_lift` instead of the old exact-text KOperation label; the preflight clear set remains unchanged. All 44 differential fixtures passed 100,000 random inputs each (plus defined-zero checks for the four bit-count forms), and direct BPF codegen passed.

The committed `d169bddb` full canonical run emitted **261/999** BPF objects and admitted **100/999** with the stock verifier (ordinary 261/94; BTF retry +0/+6). All four guest batches reached `F_GUEST_END` and exited 0. Raw: `results/p-asm-lifter-20261003/canonical-current/`.

Only thirteen preflight-clear selected roots reach the TZCNT form. A paired real-KVM trial with the same driver, image, U/ABI/root passes, and bound imports changed only the P plugin and TZCNT table row. Old KOperation and first IR version each compiled 12/13 and admitted 2/13. The first IR version made `pcpu_alloc_area` hit the per-case verifier timeout. A fixed-width, branchless arithmetic count restores its prompt `verifier_pointer_type` verdict; the SWAR variant also compiled 12/13 and admitted 2/13, with `F_GUEST_END` and QEMU exit 0. Raw: `results/p-asm-lifter-20261003/{tzcnt-control,tzcnt-swar}/`. This bounded paired comparison moves compiled and admitted counts **+0/+0**. LLVM O2 recognizes the arithmetic as `cttz`, which BPF LLVM 18 cannot select; the existing driver successfully retries the pre-O2 IR for these units.

The current generated table has zero `kop_bit_scan*`, `ir_bsr*`, or `kop_tzcnt64` rows. Their old P fallback branches have been removed after the matching regression fixtures passed. The branchless full-set run emitted **257/999** BPF objects and admitted **100/999** after its BTF retry; all four KVM batches reached `F_GUEST_END` and exited 0. Four compile differences from the preceding full run are outside the changed bit-count closure; old and new P plugins produce byte-identical IR on each frozen input. Raw: `results/p-asm-lifter-20261003/canonical-final/`.

## Immediate move and unary NOT

The MC lifter now handles `MOV32ri`, `MOV64ri`, `NOT32r` and `NOT64r` as integer IR, including the existing two-instruction `mov $~constant; not` template. Form 772 changes from `unmapped` to `ir_mc_lift`; no other table row changes. Its nine sites occur in seven whole-tree functions. The original template, a 64-bit immediate move, and their lifted functions matched natively; both NOT widths matched on 100,000 seeded inputs each, and the lifted fixtures emitted BPF ELF. Raw table: `results/p-asm-lifter-20261003/not-mov-full/lifter-table/`; fixture: `tools/componentizer/plan/test_asm_lifter.py`.

Preflight direct unmapped entries fell **889→883** and closure entries **12,324→12,320**. Four cleared entries are closure functions, not selected BusyBox roots; all **676** selected roots that were preflight blocked remain blocked. One selected root moves to its next blocker. The complete matching-image KVM set changed **257→258 compiled** and **100→100 stock admitted**. Its sole extra object is `___task_rq_lock`, whose six-function direct-call closure does not reach any form-772 function; the attributable metric movement for this rule is **+0 compiled / +0 admitted**. The 80-function dead-entry BTF retry admitted six. All four guest batches reached `F_GUEST_END` and exited 0. Raw: `results/p-asm-lifter-20261003/not-mov-full/`.

The remaining high-frequency residue is still memory or privileged state: `CALL64pcrel32` (12 sites, 641 affected selected roots), `MOV32rs` (9, 642), `LEA64r` (8, 66), `MOV64rd` (6, 641), `INC64m` (6, 646), `CMPXCHG64rm` (6, 646), `OR16mr` (5, 642), and `MOV32mr` (5, 642). These are reachable-site counts, not mutually exclusive first failures. Memory operands, `%gs`/per-CPU accesses, flag outputs, and atomic MC opcodes remain the next instruction classes; section metadata remains with U.

## Memory CMPXCHG

The binder now handles one memory output, its matching memory input, an accumulator input/output, a desired register value, and optional zero-flag output. The parsed `CMPXCHG32rm`/`CMPXCHG64rm` instruction becomes an LLVM sequentially consistent atomic compare-exchange; the flag and old value come from that one operation. Distinct memory pointers, an unhandled clobber, a LOCK prefix, and metadata sections fail closed. The native original and lifted IR matched on 100,000 seeded matching/nonmatching inputs for each width and return shape (four fixtures); BPF codegen passed. Raw differential log: `results/p-asm-lifter-20261003/cmpxchg-full/native-differential.log`.

The MC probe moves forms 705 and 885 (`CMPXCHG64rm`, 39 inventory sites total) from `unmapped` to `ir_mc_lift`; no other table row changes. Direct unmapped preflight entries fall **883→877**, closure entries **12,320→12,316**, and four nonselected perf helper entries clear. All **676** selected BusyBox roots with a preflight stop remain blocked, including the `perf_output_begin` path, which also needs ordinary memory RMW instructions.

The matching-image 999-function KVM run changes **258→259 compiled** and **100→100 stock admitted** after its BTF retry (ordinary 259/94, retry 80/81 objects and six admissions). The only extra object is `uprobe_munmap`; its ten-function direct-call closure contains neither lifted form, so the attributable set movement is **+0 compiled / +0 admitted**. All four guest batches reached `F_GUEST_END` with QEMU exit 0. A shared libbpf build collision interrupted the first guest attempt; the saved objects were resumed with identical inputs. Raw result and table: `results/p-asm-lifter-20261003/cmpxchg-full/`. The non-CMPXCHG opcode residue above remains; LOCK-prefixed CMPXCHG still awaits U's section normalization and atomic lifting.

## Ordinary memory RMW

The same MC path now binds matching indirect memory output/input constraints and a register or encodable immediate source. Parsed `ADD64mr`, `SUB64mr`, `INC64m`, and `DEC64m` become volatile load/update/store IR at alignment 1, preserving unaligned x86 accesses. LOCK, `%gs`, distinct memory pointers, and a memory clobber fail closed. Ten native fixtures across 32/64-bit register and immediate variants matched on 100,000 seeded inputs each, all emitted BPF ELF, and four negative fixtures stayed inline asm. Raw: `results/p-asm-lifter-20261003/rmw-full/native-differential.log`.

Forms 5, 8, 9, and 706 (22 inventory sites) change from `unmapped` to `ir_mc_lift`; all other table rows stay unchanged. Direct unmapped preflight entries fall **877→848** and closure entries **12,316→12,259**. Five selected BusyBox roots clear preflight (**676→671** blocked): `perf_event_task_tick`, `perf_adjust_freq_unthr_context`, `perf_event_task`, `perf_event_comm`, and `__set_task_comm`. All five then fail LLVM 18 BPF codegen in `__irq_work_queue_local` with `Not supported instr: <MCInst 26>`; this is a compiler diagnostic, not verifier evidence.

The complete same-image KVM set changes **259→260 compiled** and **100→100 stock admitted** after BTF retry (ordinary 260/94; retry 82/82 objects and six admissions). The only extra object is `_raw_read_lock`, whose seven-function direct-call closure contains none of these RMW forms; the attributable compiled/admitted movement is **+0/+0**. No verified function is gained or lost. All four guest batches reached `F_GUEST_END` with QEMU exit 0. Raw result and final table: `results/p-asm-lifter-20261003/rmw-full/`. The top unaffected unlifted opcode rows from the prior whole-tree diagnostic remain `CALL64pcrel32` (12 sites, 641 affected selected roots), `MOV32rs` (9, 642), `LEA64r` (8, 66), `MOV64rd` (6, 641), `OR16mr` (5, 642), and `MOV32mr` (5, 642); these are reachable-site counts, not mutually exclusive first failures. LOCK-prefixed and `%gs` memory effects remain unlifted.

## Ordinary memory MOV

The MC lifter now binds an indirect memory operand and a register or immediate
source for parsed `MOV32mr`, `MOV64mr`, `MOV32mi`, and `MOV64mi32`. It emits a
volatile, alignment-one LLVM store. A source `~{memory}` clobber becomes empty
compiler barriers before and after the store; these preserve compiler ordering
and emit no machine instruction. A segment override, LOCK prefix, metadata
section, or unsupported operand shape still fails closed. Five native fixtures
across both widths, register and immediate sources, and an output memory
constraint match their original x86 templates on 100,000 seeded inputs each.
The lifted fixtures also pass LLVM 18 BPF codegen; three negative fixtures
remain inline asm. Fixture: `tools/componentizer/plan/test_asm_memory_move.py`.

The frozen matching-image lowering table changes only forms 828, 909, 924,
and 926 from `unmapped` to `ir_mc_lift` (68 inventory sites). Direct unmapped
preflight entries fall **848→827** and closure entries **12,259→12,234**;
all **671** selected roots previously blocked at preflight remain blocked.
The whole-tree opcode residue after this step is diagnostic because operand
substitution is heuristic; sites and affected selected roots are reachable
counts, not mutually exclusive first failures:

| Unlifted MC opcode | Sites | Affected BusyBox roots |
| --- | ---: | ---: |
| `ADD32mr` (`%gs`) | 17 | 645 |
| `CALL64pcrel32` | 12 | 641 |
| `MOV32rs` | 9 | 642 |
| `LEA64r` | 8 | 66 |
| `MOV64rd` | 6 | 641 |
| `MOV64rc` | 5 | 641 |
| `WRPKRUr` | 5 | 16 |
| `MOV64cr` | 5 | 641 |
| `OR16mr` (`%gs`) | 5 | 642 |
| `MOV32mr` (`%gs`) | 5 | 642 |

Full raw residue: `results/p-asm-lifter-20261003/memory-mov-full/unlifted-opcodes.tsv`.

The complete frozen 999-function matching-image run remains **260 BPF
objects / 100 stock-verifier admissions** after the dead-entry BTF retry,
versus **260/100** before this rule: **+0 compiled / +0 admitted**. Its
ordinary pass is 260/94 and the retry selects six further admissions. All
three ordinary guest batches and the retry batch reached `F_GUEST_END`.
`uprobe_munmap` compiled in the ordinary pass but its retry object failed
LLVM 18 BPF assembly here (81/82 retry objects versus 82/82 previously);
the ten-function closure contains none of the four newly lifted forms, and
the final compiled/admitted set has no gain or loss. This is a bounded
compiler comparison, not evidence of live replacement execution. Raw:
`results/p-asm-lifter-20261003/memory-mov-full/`.

## Memory arithmetic sign output

The MC memory RMW lifter now binds `={@ccs}` in addition to its matched
indirect memory operands. Parsed 32/64-bit ADD or SUB updates become volatile
load/arithmetic/store IR; the returned i8 sign flag is the high bit of the
result. An empty compiler barrier on each side preserves a source `~{memory}`
clobber. Unsupported flags, distinct memory pointers, and LOCK prefixes
remain inline asm. Four original x86 templates and their lifted IR matched
on 100,000 seeded inputs each, including both widths, register/immediate
sources, and ADD/SUB; BPF codegen passed. Three negative fixtures stayed
unlifted. Raw differential output:
`results/p-asm-lifter-20261003/memory-flag-full/native-differential.log`.

The MC probe changes only form 888 (`ADD64mr`, one source site) from
`unmapped` to `ir_mc_lift`. Direct unmapped preflight entries fall **827→826**;
closure entries remain **12,234**, and all **671** selected roots previously
blocked at preflight remain blocked. `finish_task_switch` and `schedule_tail`
advance from `perf_swevent_event` to their next blocker,
`__perf_event_overflow`. The updated unlifted-opcode table is raw at
`results/p-asm-lifter-20261003/memory-flag-full/unlifted-opcodes.tsv`.

The complete frozen matching-image KVM run is **260/999 compiled and
100/999 stock-verifier admitted** after the dead-entry BTF retry, equal to
the prior **260/100**: **+0 compiled / +0 admitted**. Its ordinary pass is
260/94, and the retry adds six admissions. All four guest batches reached
`F_GUEST_END`. Two unrelated ordinary object outcomes swapped:
`___task_rq_lock` lost an object and `get_fs_type` gained one; neither
direct-call closure contains form 888, and neither was admitted in either
run. The merged admitted set is unchanged. Raw coverage:
`results/p-asm-lifter-20261003/memory-flag-full/btf-merged/coverage.tsv`.

## XADD old-value output

The MC lifter now binds one tied register output/input and one matched
indirect memory output/input for parsed `XADD32rm` and `XADD64rm`. It validates
the MC memory addressing operands and permits only no prefix or LLVM 18's
LOCK prefix. The result is an LLVM sequentially consistent atomic fetch-add,
whose old value replaces the asm result. `%gs` operands, metadata sections,
and different memory pointers fail closed. Native original and lifted x86
functions matched old values and final memory on 100,000 seeded inputs each
for 32/64-bit locked and unlocked forms; all four lifted fixtures emitted BPF
ELF. Three negative fixtures remained inline asm. Raw:
`results/p-asm-lifter-20261003/xadd-full/native-differential.log`.

The MC probe changes only form 10 (`XADD64rm`) from `unmapped` to
`ir_mc_lift`. Direct unmapped preflight entries fall **826→815** and closure
entries **12,234→12,214**. All **671** selected roots blocked at preflight
remain blocked; `alloc_pid` and `pidfs_add_pid` advance to their next
`extract_entropy` stop. The current unlifted-opcode table is raw at
`results/p-asm-lifter-20261003/xadd-full/unlifted-opcodes.tsv`.

| Unlifted MC opcode | Sites | Affected BusyBox roots |
| --- | ---: | ---: |
| `ADD32mr` (`%gs`) | 17 | 645 |
| `CALL64pcrel32` | 12 | 641 |
| `MOV32rs` | 9 | 642 |
| `LEA64r` | 8 | 66 |
| `MOV64rd` | 6 | 641 |
| `MOV64rc` | 5 | 641 |
| `WRPKRUr` | 5 | 16 |
| `MOV64cr` | 5 | 641 |
| `OR16mr` (`%gs`) | 5 | 642 |
| `MOV32mr` (`%gs`) | 5 | 642 |
| `XADD32rm` (`%gs`) | 3 | 641 |

These are reachable-site counts, not mutually exclusive first failures.
The raw inventory also contains 26 empty and 16 unparsed templates, which
are excluded from this opcode table. The complete frozen matching-image KVM
run emits **258/999** BPF objects and admits **100/999** with the stock
verifier after the dead-entry BTF retry, versus **260/100** before XADD:
**-2 compiled / +0 admitted**. The ordinary run is 258/94; the retry adds
six admissions. All four guest batches reached `F_GUEST_END`. Four ordinary
object outcomes changed: `___task_rq_lock` gained one; `_raw_read_lock`,
`down_read_trylock`, and `get_fs_type` lost one each. None has the lifted
form in its direct-call closure, so the attributable movement for XADD is
**+0 compiled / +0 admitted**. The admitted set is unchanged. Raw coverage:
`results/p-asm-lifter-20261003/xadd-full/btf-merged/coverage.tsv`.

## Unsigned 64-bit wide multiply

The MC lifter now binds the implicit AX/DX pair and the tied AX input for
parsed `MUL64r`. Four 32-bit partial products produce the low and high 64-bit
halves using only 64-bit LLVM arithmetic, which LLVM 18 can emit for BPF.
The original x86 `mulq` and lifted IR matched both halves on 100,000 seeded
input pairs; the lifted fixture emitted BPF ELF. A different opcode and a
section-bearing template remained inline asm. The MC probe newly accepts
only form 713 (`MUL64r`, four inventory sites). Raw native fixture:
`tools/componentizer/plan/test_asm_mul64.py`.

The latest residue still starts with these unlifted opcode classes; counts
are reachable sites and selected BusyBox roots, not mutually exclusive first
failures:

| Unlifted MC opcode | Sites | Affected BusyBox roots |
| --- | ---: | ---: |
| `ADD32mr` (`%gs`) | 17 | 645 |
| `CALL64pcrel32` | 12 | 641 |
| `MOV32rs` | 9 | 642 |
| `LEA64r` | 8 | 66 |
| `MOV64rd` | 6 | 641 |
| `MOV64rc` | 5 | 641 |
| `WRPKRUr` | 5 | 16 |
| `MOV64cr` | 5 | 641 |
| `OR16mr` (`%gs`) | 5 | 642 |
| `MOV32mr` (`%gs`) | 5 | 642 |

Parsed scalar ADD now carries its unsigned overflow flag into a subsequent
`ADC` MC opcode. Both 32- and 64-bit carry chains lower to integer IR;
the MC probe newly accepts forms 944 (`ADD32rr,ADC32ri`, one inventory
site) and 946 (`ADD64rr,ADC64ri8`, two inventory sites). Native original
and lifted functions matched on 100,000 seeded inputs plus edge values for
`ADC32ri8`, `ADC32ri`, `ADC64ri8`, and `ADC64rr`; all emitted
BPF ELF. An ADC with no preceding defined carry and a section-bearing
template remained inline asm. Raw differential output:
`results/p-asm-lifter-20261003/mul64-full/adc-native-differential.log`.

The frozen full-set trial began with only form 713 changed in its lowering
table, but stopped before guest execution when the pinned IR and matching
image disappeared from `/tmp`. Its saved partial coverage is **not** a set
result. The last P-controlled same-image result was **258/999 compiled and
100/999 stock-verifier admitted**, before these MUL/ADC rules. A new full
trial must use bytes matching `experiments/m2-busybox-set/canonical.json`.

## GS per-CPU arithmetic and moves (2026-10-04)

P now binds a parsed `%gs` memory operand to helper 154 when its IR address
comes from a named `.data..percpu` global, including GEP field offsets. The
canonical driver runs U first; U marks per-CPU globals it converts to typed
`.ksyms`, and P converts any remaining named globals before its helper call.
Runtime-loaded and unknown pointers, other segments, and section
directives remain unchanged inline asm. The MC `ADD32/64mr` and immediate ADD
forms use sequentially consistent `atomicrmw` at proved natural alignment;
`MOV32mr/mi` uses one volatile store. GS INC/DEC still belong to U's existing
preemption effects. Once P matched the former exact `addl` and `addq` forms
under both volatile and nonvolatile modes, their U text matchers were removed.

Native x86 differential fixtures compared the original asm with U/P-lifted
IR on 100,000 seeded inputs each for GS ADD32/64 register and immediate,
field-offset ADD32, MOV32 register and immediate, and U's existing GS read.
They passed; the positive fixture also emitted BPF ELF, while unknown,
runtime-loaded, and `%fs` operands stayed asm. The existing P memory MOV/RMW,
P scalar MC, and U machine counter/lowering fixtures passed. Raw output:
`results/p-asm-lifter-20261004/gs-native-differential-production-order.log`.
This rerun uses the production U-before-P pass order and verifies all three
named globals end in `.ksyms`; the earlier P-before-U fixture order missed
that requirement. The pinned canonical inputs are still absent, so this
binding correction has no measured compiled or verifier-admitted delta.

The 958-form MC probe now conditionally accepts GS forms 276, 277, 708, 709,
762, and 934 (78 source sites, 22 previously `unmapped`). Its synthetic
named per-CPU operand establishes only opcode capability; the real P pass
rechecks provenance and alignment at each site. The trial table also includes
the previously landed, still unmeasured MUL/ADC forms 713, 944, and 946.
A standalone paired preflight diagnostic on the saved inventory changes
direct unmapped functions **850→836** and blocked closure rows
**12,236→12,215**; selected blocked roots **672→671**. These preflight
numbers are not compiled or verifier-admitted counts and use fewer classifier
options than the canonical runner. Raw tables:
`results/p-asm-lifter-20261004/{control,gs}-preflight.tsv`.

| Remaining unlifted opcode | Sites | Affected BusyBox roots |
| --- | ---: | ---: |
| `CALL64pcrel32` | 12 | 641 |
| `MOV32rs` | 9 | 642 |
| `LEA64r` | 8 | 66 |
| `MOV64rd` | 6 | 641 |
| `MOV64rc` | 5 | 641 |
| `WRPKRUr` | 5 | 16 |
| `MOV64cr` | 5 | 641 |
| `OR16mr` (`%gs`) | 5 | 642 |
| `SWAPGS` | 4 | 7 |
| `XADD32rm` (`%gs`) | 3 | 641 |

The heuristic residue also has 26 empty and 16 unparsed reachable sites;
these are excluded from the opcode table. Counts are nonexclusive direct-call
closure reachability, not first failures. Full table:
`results/p-asm-lifter-20261004/unlifted-opcodes.tsv`.

The canonical 999-function KVM set cannot be rerun because the pinned linked
IR in `experiments/m2-busybox-set/canonical.json` is absent. The last
P-controlled same-image result was **258 compiled / 100 stock-verifier
admitted**, before this and the MUL/ADC step. A later standard M2 run measured
**260/101** with a changed compiler stack, so it does not isolate these P
rules. Their compiled and admitted movement is **unknown**; the
standalone preflight improvement does not establish either metric.

## Hub-first locked CMPXCHG (2026-10-04)

The canonical preflight's largest assigned hub is `prb_reserve`: 245 of the
999 selected roots name it as their first unmapped reason. Its two form-873
sites use a 64-bit old-value `lock cmpxchgq` after U removes `.smp_locks`
metadata. P's existing parsed `CMPXCHG64rm` atomic compare-exchange now
accepts LLVM MC's LOCK flag (0x10). The MC form probe models only the
metadata removal for preflight; U remains responsible for modifying the
actual asm call before P runs. The probe accepts form 873 and the previously
ready 64-bit flag-output form 27; pointer-valued forms 26/28 remain on their
existing path.

Original native x86 and U-then-P lifted IR agree on 100,000 seeded
matching/nonmatching inputs for the 64-bit locked old-value and flag-output
forms. The fixture includes the original `.smp_locks` sequence, the former
unlocked 32/64-bit forms, and two guarded negative cases. Lifted positive
forms emitted BPF ELF. Raw: `results/p-asm-lifter-20261004/locked-cmpxchg/native-differential.log`.

Using the frozen matching-image inventory and the same machine table as the
canonical run, changing only form 873 to `ir_mc_lift` moves direct unmapped
functions **815→802** and blocked closure functions **12,214→12,191**.
Among the 999 selected roots, all **245** whose first reason was
`prb_reserve` advance to another first reason; **0** become preflight-clear.
The next reasons for those 245 are `__show_regs` (65),
`flush_tlb_kernel_range` (60), `switch_mm_irqs_off` (58),
`bpf_selem_unlink_nofail` (52), `___d_drop` (7), `refill_sheaf` (2), and
`handle_mm_fault` (1). Across the full 20,802-function inventory, 23
closures clear. This replay is a static counterfactual for the new rule;
raw paired files are under `results/p-asm-lifter-20261004/locked-cmpxchg/`.

The canonical KVM set still cannot run because its pinned linked IR is
missing. The later standard M2 result is **260/999 BPF compiled and 101/999
stock-verifier admitted** on the same image with a changed compiler stack.
Compiled
and admitted movement from this landing is therefore **unknown**; 245
advanced first failures are not 245 compiled objects or verifier admissions.

## GS XADD after the hub cut (2026-10-04)

The existing parsed `XADD32rm`/`XADD64rm` rule now accepts `%gs` when the
memory operand is naturally aligned and comes from a named per-CPU global or
field. It uses helper 154 for the current-CPU address and one sequentially
consistent BPF atomic fetch-add. Unknown pointers and other segment
registers remain inline asm. Original native x86 and U-before-P lifted IR
matched old values and memory contents on 100,000 seeded inputs each for
32-bit, 64-bit, and field-offset cases; BPF ELF codegen passed. The original
unsegmented XADD fixtures and guarded negative forms also passed. Raw:
`results/p-asm-lifter-20261004/gs-xadd/native-differential.log`.

The MC probe conditionally accepts form 764 (`xaddl` through `%gs`, 66 source
sites). In a paired static replay of the canonical machine table *after* the
locked-CMPXCHG change, direct unmapped functions fall **802→749** and blocked
closure functions **12,191→11,923**. The **63** selected roots whose first
reason was `bpf_selem_unlink_nofail` advance: 62 next name
`flush_tlb_kernel_range`, one names `switch_mm_irqs_off`; **0** selected
roots become preflight-clear. Across the whole inventory, 268 closures clear.
The probe supplies a synthetic named per-CPU operand, so this is an opcode
capability estimate; each actual IR site must pass P's provenance and
alignment checks. Raw replay and residue:
`results/p-asm-lifter-20261004/gs-xadd/`.

After both hub rules, the remaining first reasons among selected roots are
`___d_drop` (70) and `__d_lookup` (12), whose executable instructions are
embedded in U-owned `runtime_ptr_*` and `runtime_shift_*` sections;
`refill_sheaf` (17), whose `CMPXCHG16B` needs a per-opcode KOperation; and
`extract_entropy` (17), whose `RDSEED`/`RDRAND` also lack a direct BPF
instruction. Q owns per-opcode KOperations; P leaves these forms unchanged.
Q's control-register/TLB hubs are `switch_mm_irqs_off` (172),
`flush_tlb_kernel_range` (155), and `flush_tlb_mm_range` (29) after the two
replays.

The remaining diagnostic opcode residue begins with `CALL64pcrel32` (12
sites, 641 selected roots), `MOV32rs` (9, 642), `LEA64r` (8, 66),
`MOV64rd` (6, 641), `MOV64rc` (5, 641), and `WRPKRUr` (5, 16).
These are reachable sites and nonexclusive closure counts, not first
failures. The matching linked IR is still absent, so the latest complete
standard M2 result is **260/999 BPF compiled / 101/999 stock admitted**;
this step's compiled and admitted movement is **unknown**.

## GS memory OR and retirement of exact OR32 (2026-10-04)

The parsed memory RMW lifter now handles `OR32mr` and `OR64mr`. For a named,
naturally aligned `%gs` per-CPU object it emits one sequentially consistent
atomic OR through helper 154. The former exact `orl $1, %gs:$0` U rule is
removed after volatile and nonvolatile OR32 fixtures matched P's result.
Original native x86 and U-before-P lifted IR agreed on 100,000 seeded inputs
for OR32 and OR64 under both side-effect modes. The positive fixtures emitted
BPF ELF; the prior GS and ordinary RMW fixtures still pass. Raw:
`results/p-asm-lifter-20261004/gs-or/native-differential.log`.

The MC probe newly accepts forms 826 and 862 (`OR64mr`, four source sites,
previously unmapped); forms 865 and 871 (`OR32mr`) move from U's exact rule
to `ir_mc_lift`. The current generator plus machine-table pass preserves all
four as `ir_mc_lift`. A paired static replay *after* the CMPXCHG and GS XADD
steps moves direct unmapped functions **749→746** and blocked closures
**11,923→11,921**. Three selected roots advance: `update_process_times` and
`tick_periodic` next stop at `arch_scale_freq_tick`; `hrtimer_run_queues`
becomes **preflight-clear**. This is one preflight-clear root, with no
compiler or verifier claim. The probe uses a synthetic named per-CPU operand;
the actual P pass checks provenance and alignment. Raw replay and updated
residue: `results/p-asm-lifter-20261004/gs-or/`.

| Unlifted MC opcode | Sites | Affected selected roots |
| --- | ---: | ---: |
| `CALL64pcrel32` | 12 | 641 |
| `MOV32rs` | 9 | 642 |
| `LEA64r` | 8 | 66 |
| `MOV64rd` | 6 | 641 |
| `MOV64rc` | 5 | 641 |
| `WRPKRUr` | 5 | 16 |
| `MOV64cr` | 5 | 641 |
| `SWAPGS` | 4 | 7 |

These are nonexclusive reachable-site counts, not first failures. The pinned
linked IR is still absent; the latest complete standard same-image result is
**260/999 compiled / 101/999 stock-verifier admitted**. This landing's
compiled and admitted movement is **unknown**.
