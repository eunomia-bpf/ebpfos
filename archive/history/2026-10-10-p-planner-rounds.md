# p-planner — retained report and round record

Archived on 2026-10-10. These are historical snapshots; current work follows [the implementation plan](../../docs/implementation.md). No technical sections were removed. Paths in commands retain their original repository working-directory meaning; Markdown links are rebased.

<a id="asm-lifter-mc-table"></a>

## Original report: `archive/experiments/p-planner/ASM-LIFTER-MC-TABLE.md`

<a id="asm-lifter-mc-table-mc-form-classification-2026-10-03"></a>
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

<a id="asm-lifter-mc-table-defined-bit-counts"></a>
## Defined bit counts

The MC lifter also lowers `TZCNT32rr`, `TZCNT64rr`, `LZCNT32rr`, and `LZCNT64rr` to fixed-width IR. Zero yields the operand width, matching native x86. The 64-bit TZCNT inventory form (ID 298) now receives `ir_mc_lift` instead of the old exact-text KOperation label; the preflight clear set remains unchanged. All 44 differential fixtures passed 100,000 random inputs each (plus defined-zero checks for the four bit-count forms), and direct BPF codegen passed.

The committed `d169bddb` full canonical run emitted **261/999** BPF objects and admitted **100/999** with the stock verifier (ordinary 261/94; BTF retry +0/+6). All four guest batches reached `F_GUEST_END` and exited 0. Raw: `results/p-asm-lifter-20261003/canonical-current/`.

Only thirteen preflight-clear selected roots reach the TZCNT form. A paired real-KVM trial with the same driver, image, U/ABI/root passes, and bound imports changed only the P plugin and TZCNT table row. Old KOperation and first IR version each compiled 12/13 and admitted 2/13. The first IR version made `pcpu_alloc_area` hit the per-case verifier timeout. A fixed-width, branchless arithmetic count restores its prompt `verifier_pointer_type` verdict; the SWAR variant also compiled 12/13 and admitted 2/13, with `F_GUEST_END` and QEMU exit 0. Raw: `results/p-asm-lifter-20261003/{tzcnt-control,tzcnt-swar}/`. This bounded paired comparison moves compiled and admitted counts **+0/+0**. LLVM O2 recognizes the arithmetic as `cttz`, which BPF LLVM 18 cannot select; the existing driver successfully retries the pre-O2 IR for these units.

The current generated table has zero `kop_bit_scan*`, `ir_bsr*`, or `kop_tzcnt64` rows. Their old P fallback branches have been removed after the matching regression fixtures passed. The branchless full-set run emitted **257/999** BPF objects and admitted **100/999** after its BTF retry; all four KVM batches reached `F_GUEST_END` and exited 0. Four compile differences from the preceding full run are outside the changed bit-count closure; old and new P plugins produce byte-identical IR on each frozen input. Raw: `results/p-asm-lifter-20261003/canonical-final/`.

<a id="asm-lifter-mc-table-immediate-move-and-unary-not"></a>
## Immediate move and unary NOT

The MC lifter now handles `MOV32ri`, `MOV64ri`, `NOT32r` and `NOT64r` as integer IR, including the existing two-instruction `mov $~constant; not` template. Form 772 changes from `unmapped` to `ir_mc_lift`; no other table row changes. Its nine sites occur in seven whole-tree functions. The original template, a 64-bit immediate move, and their lifted functions matched natively; both NOT widths matched on 100,000 seeded inputs each, and the lifted fixtures emitted BPF ELF. Raw table: `results/p-asm-lifter-20261003/not-mov-full/lifter-table/`; fixture: `tools/componentizer/plan/test_asm_lifter.py`.

Preflight direct unmapped entries fell **889→883** and closure entries **12,324→12,320**. Four cleared entries are closure functions, not selected BusyBox roots; all **676** selected roots that were preflight blocked remain blocked. One selected root moves to its next blocker. The complete matching-image KVM set changed **257→258 compiled** and **100→100 stock admitted**. Its sole extra object is `___task_rq_lock`, whose six-function direct-call closure does not reach any form-772 function; the attributable metric movement for this rule is **+0 compiled / +0 admitted**. The 80-function dead-entry BTF retry admitted six. All four guest batches reached `F_GUEST_END` and exited 0. Raw: `results/p-asm-lifter-20261003/not-mov-full/`.

The remaining high-frequency residue is still memory or privileged state: `CALL64pcrel32` (12 sites, 641 affected selected roots), `MOV32rs` (9, 642), `LEA64r` (8, 66), `MOV64rd` (6, 641), `INC64m` (6, 646), `CMPXCHG64rm` (6, 646), `OR16mr` (5, 642), and `MOV32mr` (5, 642). These are reachable-site counts, not mutually exclusive first failures. Memory operands, `%gs`/per-CPU accesses, flag outputs, and atomic MC opcodes remain the next instruction classes; section metadata remains with U.

<a id="asm-lifter-mc-table-memory-cmpxchg"></a>
## Memory CMPXCHG

The binder now handles one memory output, its matching memory input, an accumulator input/output, a desired register value, and optional zero-flag output. The parsed `CMPXCHG32rm`/`CMPXCHG64rm` instruction becomes an LLVM sequentially consistent atomic compare-exchange; the flag and old value come from that one operation. Distinct memory pointers, an unhandled clobber, a LOCK prefix, and metadata sections fail closed. The native original and lifted IR matched on 100,000 seeded matching/nonmatching inputs for each width and return shape (four fixtures); BPF codegen passed. Raw differential log: `results/p-asm-lifter-20261003/cmpxchg-full/native-differential.log`.

The MC probe moves forms 705 and 885 (`CMPXCHG64rm`, 39 inventory sites total) from `unmapped` to `ir_mc_lift`; no other table row changes. Direct unmapped preflight entries fall **883→877**, closure entries **12,320→12,316**, and four nonselected perf helper entries clear. All **676** selected BusyBox roots with a preflight stop remain blocked, including the `perf_output_begin` path, which also needs ordinary memory RMW instructions.

The matching-image 999-function KVM run changes **258→259 compiled** and **100→100 stock admitted** after its BTF retry (ordinary 259/94, retry 80/81 objects and six admissions). The only extra object is `uprobe_munmap`; its ten-function direct-call closure contains neither lifted form, so the attributable set movement is **+0 compiled / +0 admitted**. All four guest batches reached `F_GUEST_END` with QEMU exit 0. A shared libbpf build collision interrupted the first guest attempt; the saved objects were resumed with identical inputs. Raw result and table: `results/p-asm-lifter-20261003/cmpxchg-full/`. The non-CMPXCHG opcode residue above remains; LOCK-prefixed CMPXCHG still awaits U's section normalization and atomic lifting.

<a id="asm-lifter-mc-table-ordinary-memory-rmw"></a>
## Ordinary memory RMW

The same MC path now binds matching indirect memory output/input constraints and a register or encodable immediate source. Parsed `ADD64mr`, `SUB64mr`, `INC64m`, and `DEC64m` become volatile load/update/store IR at alignment 1, preserving unaligned x86 accesses. LOCK, `%gs`, distinct memory pointers, and a memory clobber fail closed. Ten native fixtures across 32/64-bit register and immediate variants matched on 100,000 seeded inputs each, all emitted BPF ELF, and four negative fixtures stayed inline asm. Raw: `results/p-asm-lifter-20261003/rmw-full/native-differential.log`.

Forms 5, 8, 9, and 706 (22 inventory sites) change from `unmapped` to `ir_mc_lift`; all other table rows stay unchanged. Direct unmapped preflight entries fall **877→848** and closure entries **12,316→12,259**. Five selected BusyBox roots clear preflight (**676→671** blocked): `perf_event_task_tick`, `perf_adjust_freq_unthr_context`, `perf_event_task`, `perf_event_comm`, and `__set_task_comm`. All five then fail LLVM 18 BPF codegen in `__irq_work_queue_local` with `Not supported instr: <MCInst 26>`; this is a compiler diagnostic, not verifier evidence.

The complete same-image KVM set changes **259→260 compiled** and **100→100 stock admitted** after BTF retry (ordinary 260/94; retry 82/82 objects and six admissions). The only extra object is `_raw_read_lock`, whose seven-function direct-call closure contains none of these RMW forms; the attributable compiled/admitted movement is **+0/+0**. No verified function is gained or lost. All four guest batches reached `F_GUEST_END` with QEMU exit 0. Raw result and final table: `results/p-asm-lifter-20261003/rmw-full/`. The top unaffected unlifted opcode rows from the prior whole-tree diagnostic remain `CALL64pcrel32` (12 sites, 641 affected selected roots), `MOV32rs` (9, 642), `LEA64r` (8, 66), `MOV64rd` (6, 641), `OR16mr` (5, 642), and `MOV32mr` (5, 642); these are reachable-site counts, not mutually exclusive first failures. LOCK-prefixed and `%gs` memory effects remain unlifted.

<a id="asm-lifter-mc-table-ordinary-memory-mov"></a>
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

<a id="asm-lifter-mc-table-memory-arithmetic-sign-output"></a>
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

<a id="asm-lifter-mc-table-xadd-old-value-output"></a>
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

<a id="asm-lifter-mc-table-unsigned-64-bit-wide-multiply"></a>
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

<a id="asm-lifter-mc-table-gs-per-cpu-arithmetic-and-moves-2026-10-04"></a>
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

<a id="asm-lifter-mc-table-hub-first-locked-cmpxchg-2026-10-04"></a>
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

<a id="asm-lifter-mc-table-gs-xadd-after-the-hub-cut-2026-10-04"></a>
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

<a id="asm-lifter-mc-table-gs-memory-or-and-retirement-of-exact-or32-2026-10-04"></a>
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

<a id="gs-load"></a>

## Original report: `archive/experiments/p-planner/GS-LOAD.md`

<a id="gs-load-mc-per-cpu-scalar-load-2026-10-04"></a>
# MC per-CPU scalar load (2026-10-04)

The cut-mode pinned 1,031-root control compiled 868 functions and admitted 146
with the stock verifier. Preflight marked 94 roots `unmapped_x86_operation`, but
without preflight only 54 of those still stop at inline assembly after entry
optimization. Of the 70 actual inline-asm failures, 40 have one of eight
`MOV8rm`, `MOV16rm`, `MOV32rm`, or `MOV64rm` `%gs` source forms in their own
body. The form-level counts are nonexclusive: 40 affected roots is their union.

The P lifter binds the register output and indirect memory input from their
constraints, expands the template, and accepts only a single parsed X86 MC
`MOV*rm` with the bound registers, zero displacement, and a GS segment
override. The pointer must resolve to a named per-CPU global or a GEP rooted
there. It calls BPF helper 154 with that BTF per-CPU symbol and emits a volatile
scalar load. This also permits reading the `this_cpu_off` per-CPU scalar;
subsequent address arithmetic still faces the stock verifier. Runtime-loaded
and unknown pointers, other segments, sections, and other opcodes remain asm.

`test_asm_gs_load.py` compiles the original templates and lifted IR natively
and compares 100,000 seeded values each for 8, 16, 32, 64, and
`this_cpu_off` 64 bit loads. Negative pointer and FS cases remain unlifted;
the positive IR emits BPF ELF. `test_asm_lifter.py` also passes. The MC probe
accepts form IDs 291, 292, 293, 697, 710, 758, 819, and 857, with 293
source sites across the whole image. It uses a synthetic named per-CPU symbol
at form preflight; the production pass repeats pointer provenance checks at
each site.

In a cut-mode KVM trial of the 40 previously asm-blocked roots, **12 compile**
and **0 pass the stock verifier**, versus 0/0 in the paired full control.
Eight of those 12 hit verifier or native-import pointer failures, three fail
libbpf's extern BTF lookup for packed native imports, and one reaches an
unknown-opcode verdict. Six of the eight pointer-class cases first hit denied
native kernel function calls, while two hit unbounded map-pointer arithmetic.
`this_cpu_off` itself resolves as a BTF var in the guest. The full compiler
pass emits **881/1,031** objects, up from 868. Twelve are these GS-load roots;
the thirteenth, `alloc_pid`, previously stopped at `entry_failed` on an
`Invalid no_cfi record` in F before P ran, so its improvement is not
attributable to the load rule. Remaining inline-asm first failures fall from
70 to 57: 12 compile and `arch_scale_freq_tick` advances to a separate backend
selector error. All nine real KVM batches reached `F_GUEST_END` and exited 0.
The **stock-verifier admitted set is identical** at **146/1,031**, with no
gained or lost root. The latest separate composed route remains 25 providers
and 21 exercised; composition was not rerun because no root gained admission.
This step moves the pinned cut metric **+13 compiled total (+12 attributable),
+0 admitted, +0 composed providers**. Raw targeted run:
`results/p-asm-lifter-20261004/gs-load/target-cut/`; full run:
`results/p-asm-lifter-20261004/gs-load/canonical-cut/`.

The 57 remaining cut roots with `unmapped_inline_asm` produce this opcode
residue in their first optimized BPF codegen attempt. Sites count emitted
error occurrences, so they can differ from original source call counts;
roots are nonexclusive. A `*` means the log gives an instruction family but
does not retain enough operand detail to name one exact MC opcode. Section
templates remain U's work. Full names and less frequent rows are in
`results/p-asm-lifter-20261004/gs-load/opcode-residue.tsv`.

| Opcode or family | Error sites | Affected BusyBox roots |
| --- | ---: | ---: |
| `CLI` | 35 | 32 |
| `STI` | 38 | 28 |
| `PUSHF64` | 60 | 27 |
| `MOV32*` | 9 | 5 |
| `ADD32*` | 5 | 4 |
| `SHR32*` (section template) | 4 | 4 |
| `MOV16*` | 7 | 3 |
| `FXRSTOR64` | 2 | 2 |
| `XCHG64*` | 2 | 2 |

<a id="irq-cfg"></a>

## Original report: `archive/experiments/p-planner/IRQ-CFG.md`

<a id="irq-cfg-mc-bound-irq-regions-with-conditional-work"></a>
# MC-bound IRQ regions with conditional work

The C++ lifter now handles multiple mutually exclusive restore guards and
IF-enabled arms containing work before STI. It parses PUSHF64/POP64r,
CLI and STI with LLVM MC. The flags may be observed only through their IF
bit; exported flags, incomplete regions and section forms remain unsupported.
Every completion path crosses one restore, and a consumed token cannot reach
another restore before a fresh save. Enabled arms have one STI, no outside
entry, and no path completing without it. Original calls, loads, stores and
PHI choices in an effectful arm remain conditional. The bypass consumes the
same stock IRQ token with IF disabled. An image-bound PUSHF64 KOperation
preserves the IF test; its absence leaves the effectful region unchanged.
There is no flags-slot read, assumed initial IF, synthetic return, verifier
change, source/IR regex or per-template KOperation.

<a id="irq-cfg-matching-cohort-result"></a>
## Matching cohort result

Frozen recipe5d58047e, nativee8e943776, 1,020 roots. Only the IRQ-region
function and its BTF-ID plumbing were replaced in the frozen C++ lifter;
other plugins, native image, source IR and feature vector remained fixed.
The two affected roots were extracted/rebuilt with that recipe; 1,018 root
outcomes and the unchanged emitted objects were reused verbatim. Both control
rebuilds reproduce their recorded first compiler failure.

| Root | Control | Candidate |
| --- | --- | --- |
| call_rcu | CLI/STI codegen stop | Built; KOperation33211 not registered at load |
| sched_balance_rq | Dynamic stack allocation | Same failure; additional region lifted |

| Metric | Recorded control | Fresh candidate | Change |
| --- | ---: | ---: | ---: |
| Compiled | 825 | 826 | +1 |
| Stock admitted | 24 | 24 | 0 |
| Bound together | 24 | 24 | 0 |
| Exercised and clean running | 23 | 22 | -1 observed |

All826 emitted objects were freshly stock-loaded. All24 admissions remained;
their object bytes match the control archive. Both four-vCPU/2GiB locked KVMs
exit0/F_GUEST_END, no console recovery. Composition:7,550 compiled calls,
zero fallbacks, BusyBox output equal, divergence-1. `kernfs_active` and
`tracefs_d_revalidate` were unexercised; the latter was also unexercised in
control. No runtime loss or gain is attributed to a changed admitted object.
Stock Linux7.1.8/LLVM18.1.3; arena compat provides isolation, not verification.

Eight fixtures compile the original privileged templates natively and the
lifted IR to BPF. 800,000 host IF-state comparisons cover both initial IF
values, multiple exits, shared tests and effectful CFG arms; twelve unsupported
cases remain unlowered. Host mocks are diagnostics, not execution of CLI/STI.
The new call_rcu body has not executed because its load fails. Current L1
registers PUSHF64's descriptor for SYSCALL, not component TRACING; registration
through the existing proof/service pair is the next admission blocker.

<a id="irq-cfg-printed-residue"></a>
## Printed residue

| Opcode | Printed sites | Affected codegen roots |
| --- | ---: | ---: |
| CLI | 28 | 24 |
| STI | 25 | 17 |
| STAC | 1 | 1 |
| LFENCE | 1 | 1 |
| FNINIT | 1 | 1 |

These are retained LLVM diagnostics, with overlap and earlier failures;
they are not a complete opcode census. Caller-held IRQ scopes remain Q/L1's.
The matching guest still has zero missing-EXIT diagnostics; three actual
infinite tree loops require retained writable pointer authority for steps.

Raw `results/p-irq-cfg-20261006.tar.gz`: all826 exact ELF objects in
`objects.tar.gz`, full build/load/composed tables, guest transcripts, compiler
config/source, fixtures and source-body inventory. No image or large IR copied.
Control: `results/m2-unified-e8e-5d580-20261006.tar.gz` and its retained objects.

<a id="parser-lifetime"></a>

## Original report: `archive/experiments/p-planner/PARSER-LIFETIME.md`

<a id="parser-lifetime-mc-symbol-lifetime-repair-2026-10-06"></a>
# MC symbol lifetime repair (2026-10-06)

<a id="parser-lifetime-compiler-defect-and-correction"></a>
## Compiler defect and correction

AddressSanitizer reproduces a **heap-use-after-free** in `liftUserRead`:
`parse` destroys its `MCContext`, then the lifter calls `MCExpr::getKind()`
on a freed `MCSymbolRefExpr`. Release-mode differential success did not make
this memory access valid. The separate stack-CALL and GS consumers already
copy symbolic information in the live parser observer.

The user-read CALL lifter now copies its target in that observer and inspects
only the returned instruction count afterwards. The constraint-bound ABI,
width check and native-helper semantics remain. Section/data directives stay
unsupported; U must handle them first. No exact-text form, verifier rule,
limit, kernel code or ELF instruction is changed.

The existing user-read test now runs a C++ ASan fixture:8 accepted CALL/CALLQ
forms across8/16/32/64-bit reads,20 unrelated/addend/multiple-instruction/
section/data forms retained. The original reproducer fails ASan; the fixed
one exits0. Native comparisons pass100,000 inputs per width (**400,000**),
including null/fault status, with MC preflight and LLVM/BPF codegen checks.
These are host diagnostics, not KVM execution claims.

<a id="parser-lifetime-main-metric-and-affected-roots"></a>
## Main metric and affected roots

Latest completed R unified round remains **824 compiled /25 stock admitted /
23 composed running**,1,006 roots/106,793 events on `6531fb1b5`, compiler
`625204a4`, native image `unified-db39f5fc`, Linux7.1.8/LLVM18.1.3.
Both completed R KVM guests exit0;25 bound together,7,090 compiled calls,
zero fallbacks, identical BusyBox output. Source:
`results/r-landed-6531-20261006.tar.gz`, `runtime/NATIVE-COHORT.md`.
**No matching cohort rerun or compiled/admitted/running gain is claimed for
this repair.** The new1,020/e8e cohort is being measured by R/M2 separately.

LLVM lazy bitcode APIs scanned all1,006 source roots (zero missing functions),
under the shared memory lock. The corrected rule recognizes5 sites:

| Root | Sites | Recorded first failure in R's control |
|---|---:|---|
| `__x64_sys_rt_sigreturn` | 2 | Native BTF function missing at entry |
| `copy_fpstate_to_sigframe` | 2 | BPF stack limit at codegen |
| `fpu__restore_sig` | 1 | CX register constraint at codegen |

This is an own-body inventory, not a callee-closure coverage proof. None of
these three roots reached stock load in that completed control. Correcting
compiler memory safety does not establish that those barriers are removed.
The repair removes an observed correctness defect; metric credit is zero.

<a id="parser-lifetime-assigned-terminal-and-loop-frontier"></a>
## Assigned terminal and loop frontier

R's complete stock log again has **zero `last insn is not an exit`** messages.
The store/atomic endpoint labels are not terminal program instructions. An
artificial return would not establish writable-field authority.

Of13 `bounds_or_loop` roots,3 explicitly reject an infinite loop:
`__dequeue_entity`, `anon_vma_interval_tree_remove`, `vma_interval_tree_remove`.
All three traverse/mutate trees. Their saved pointer state requires persistent
writable authority; the readonly cast in the current continuation pass cannot
supply it. The remaining10 diagnoses concern pointer bounds, not loop counts.
The bounded-step compiler must retain a real typed pointer/ownership contract
through L1 re-entry before these tree programs can be admitted.

| Unlifted opcode in R's codegen diagnostics | Printed sites | Roots |
|---|---:|---:|
| CLI | 24 | 23 |
| STI | 22 | 15 |
| STAC | 1 | 1 |
| LFENCE | 1 | 1 |
| FNINIT | 1 | 1 |

These counts come from printed diagnostic lines, not a whole-tree opcode
census; roots overlap and an earlier failure may hide later sites. Caller-held
IRQ scopes need Q/L1's state contract; fault/alternative sections need U. No
standalone CLI/STI is treated as a scalar operation or silently discarded.

Raw host results, original ASan trace, selected source inventory, and copied
R control diagnostics: **`results/p-loop-frontier-20261006.tar.gz`**.
Large IR/images remain in canonical storage. P retains one active build tree.

<a id="stack-calls"></a>

## Original report: `archive/experiments/p-planner/STACK-CALLS.md`

<a id="stack-calls-mc-assembly-call-abi-2026-10-06"></a>
# MC assembly CALL ABI (2026-10-06)

<a id="stack-calls-result"></a>
## Result

Matching 1,006-function cohort, 106,793 events, source `6531fb1b5`, native
variant `unified-db39f5fc`, LLVM18.1.3/Linux7.1.8:
**791/22/21 → 798/22/21** compiled / stock admitted / composed running.
Change: **+7 compiled, +0 admitted, +0 running**. No function newly passes load.

Both real KVM guests completed with exit0 and no console recovery, under the
shared KVM lock, four vCPUs and 2 GiB. All22 admitted objects are byte-identical
to the control; all22 bind together,21 are exercised,5,165 compiled calls,
zero native fallbacks, identical BusyBox output. Call totals vary with scheduling
(the control had4,410); that difference is not a function-count gain.
Kernel-image SHA256: `f248441b52a08157a1e35a3b71d771d5e106ed5cc3c0fa2a0db0ed0f7a1277f4`.

| Newly compiled root | Stock result |
|---|---|
| `__local_bh_enable_ip` | Missing native BTF for `preempt_schedule_thunk` |
| `__queue_work` | Same |
| `d_alloc_parallel` | Same |
| `dput_to_list` | Same |
| `finish_dput` | Same |
| `try_to_wake_up` | Same |
| `alloc_pid` | Allocation kfunc permission denied |

The six CALL roots move from SP-constraint codegen failures to native-BTF
resolution. `alloc_pid` also moves from an LLVM18 `Invalid no_cfi record`
reader failure to compilation; this incidental reader outcome is reported
separately from the six opcode fixes. No previously compiled root regresses.
`sched_balance_softirq` now passes its CALL and stops at caller-held CLI/STI.
`switch_mm_irqs_off` retains its SP constraint failure and belongs to Q.

Raw: `results/p-stack-calls-20261006.tar.gz` (completed run archive).

<a id="stack-calls-compiler-rule"></a>
## Compiler rule

The whole-module MC pass binds the fixed SP input/output by LLVM constraints
and parses the CALL with LLVM's X86 assembler. Assembly `.S` definitions are
outside C LTO, so it also disassembles referenced functions from the matching
native ELF. Symbol/relocation lookup resolves the instruction's real target.
PUSH64r, MOV64rr, CALL64pcrel32, POP64r and RET64 are executed symbolically:
C caller-saved registers are clobbered at the call, every GPR must be restored,
and the temporary stack must balance. Only one nullary void C call is supported.
Unknown instructions, writes, branches, unbalanced restores, call addends,
mutably patched static-call entries and incompatible prototypes remain unsupported.

This proves a C-callable ABI for the **original assembly wrapper**. It does
not remove that wrapper: the callee can observe its return address or frame.
The native differential now checks that distinction; the discarded underlying-callee
candidate was never run in a guest or committed. The final rule preserves the
original target and exactly one effect.

The cut records that target as a normal native dependency. An inferred ABI
allows code production without inventing native BTF or a kfunc ID; the actual
stock load still requires the matching kernel's BTF and registration. The
late lifter runs after U's paired-resource pass. It removes only a closed
read-SP/CALL/write-SP identity. Live numeric SP and joined identities remain
unimplemented. Section directives remain U's responsibility. No legacy paired
preemption rule is removed, and no terminal instructions or verifier limits change.

<a id="stack-calls-verification"></a>
## Verification

Host diagnostics: 20,000 random native comparisons of two save/restore layouts,
live values, SP, exactly one effect and callee-observed return site. Thirteen
unsupported wrappers remain. Both module-assembly relocations and linked native
ELF displacements are tested, along with absent-BTF cut metadata and BPF codegen.
The existing return-only fixtures remain covered. The MC inventory names CALL
without declaring its native ABI ready when wrapper bytes are unavailable.

LLVM AST scanning selects every cut unit containing the changed annotation,
plus whole-source affected roots and unreadable units: 139 roots. The remaining
867 source units have no changed rule; their exact objects/reports are retained
from the matching frozen control. KOperation data and the native ABI dictionary
are reused verbatim from that same recipe; this landing changes neither producer.


<a id="stack-calls-residue-and-attribution"></a>
## Residue and attribution

The final late-lifter log records13 lifted `CALL64pcrel32` sites across8 cut
units: six newly compiled roots, `sched_balance_softirq`, and already compiled
`sched_balance_rq`. U's paired-resource pass consumes other annotated CALLs
before P; whole-module annotations are not compilation or execution gains.

| Remaining instruction/convention | Observed sites | Affected roots | Evidence/scope |
|---|---:|---:|---|
| CLI/STI caller-held scope | 2 | 1 | `sched_balance_softirq`, newly exposed; Q/L1 scope contract |
| SP operand (opcode unresolved) | Not measured | 1 | `switch_mm_irqs_off` first codegen failure; not inferred from a register name |
| REP MOVSB with exception/alternative sections | Not recounted | 14 | Control CX first-failure class; U convention handling still required |

These rows describe the measured frontier, not a new whole-tree opcode census.
The complete first-failure table is `composed/composed-outcomes.tsv`; it retains
29 invalid-register/token roots,14 CX-output roots,1 SP-output root, and12
bounds/loop load failures. Source sites for the unchanged867 roots were not
rescanned. The assigned terminal109 cases were already shown to be store/atomic
log endpoints with zero missing-EXIT diagnostics (`TERMINAL-ENDPOINTS.md`).
The new full-cohort log has75 store endpoints and44 atomic endpoints. This
landing grants no writable-field authority and adds no artificial return.

The matching frozen recipe isolates P from concurrent compiler/runtime work.
The final current product splitter/lifter tests also pass, including coexistence
with I's module-assembly-independent runtime-constant lowering (524,288 native
comparisons) and the existing return-only regressions. The next admission work
requires real native BTF/authority for the preserved assembly targets, or a
semantics-preserving instruction implementation; substituting an underlying C
callee would lose its observed frame. Writable resumable state remains dependent
on L1's typed authority and re-entry contract.

<a id="string-stores"></a>

## Original report: `archive/experiments/p-planner/STRING-STORES.md`

<a id="string-stores-mc-string-stores-2026-10-06"></a>
# MC string stores (2026-10-06)

<a id="string-stores-result"></a>
## Result

On the matching 1,006-root BusyBox cut cohort (106,793 native events), the
change moves **790 compiled /22 admitted /21 running to 791 /22 /21**.
`dup_task_struct` moves past codegen; its first stock load failure is now
`calling kernel function kmem_cache_alloc_node_noprof is not allowed`.
There is no admission or composed-running gain.

| Matching run | Compiled | Stock admitted | Bound together | Running | Compiled calls | Fallbacks |
|---|---:|---:|---:|---:|---:|---:|
| R control | 790 | 22 | 22 | 21 | 4,805 | 0 |
| P string stores | 791 | 22 | 22 | 21 | 4,410 | 0 |

Both candidate guests exit 0 without console recovery. The composed guest
passes the workload and matches native BusyBox output. Call-count variation
earns no gain. The stock-only guest loads all 791 objects; the composed guest
substitutes all 22 admitted objects together. All 22 control-admitted objects
are byte-identical. Kernel/verifier: matching Linux 7.1.8, pin `6531fb1b5`,
native variant `/workspaces/canonical/20261006-6531fb1b5/unified-db39f5fc/`;
LLVM/Clang 18.1.3. Each guest holds the shared KVM lock, with four vCPUs and
2 GiB. No kernel change, verifier change or budget increase.

Raw: `results/p-string-stores-20261006.tar.gz`, including stock and composed
transcripts, per-root build/load tables, final objects, compiler configuration,
native differential logs, and failed intermediate candidates. Control:
`results/r-unified-6531-20261006.tar.gz`. Large source IR and kernel images
remain in the canonical input location, not results.

<a id="string-stores-compiler-change"></a>
## Compiler change

`asm_string_store.h` binds AX/CX/DI and optional SP by LLVM constraints,
expands operands, and uses LLVM's X86 MC assembler parser. REP STOSB/W/L/Q
become an ordinary LLVM store loop; an optional SHR64ri on RCX supplies the
count. Zero count bypasses memory, the index retains all 64 bits, each store
is volatile and aligned to one byte, and output CX/DI/SP follow the native
instruction semantics. Entry uses the native C ABI's clear direction flag.
Direction-changing streams, REPNE, address-size changes and section
directives remain unlifted. Lane U handles the section conventions first.

The pass also removes a closed `read_register("rsp")` / unchanged asm SP
output / `write_register("rsp")` identity. The read must occur immediately
before the asm and have one use; the SP extract must feed only the nearby
write, with no intervening operation except result extracts/debug records.
Live SP values and intervening allocations retain their native operations.
This removes an observed BPF register constraint failure without inventing
a BPF value for native SP. CFG-changing calls are processed from a snapshot
before the existing per-block instruction traversal.

A native differential rejected the first candidate's zero-extension of live
i32 AX inputs to STOSQ: register coalescing can retain nonzero upper RAX bits.
Those inputs now remain opaque. The supported narrow case is constant i32
zero, whose native zero-register materialization clears the upper half on
this LLVM version; the matching native body and constant-zero fixture were
checked. General narrow live inputs are not treated as wider values.

The legacy clear-page exact-text alternative rule remains: alternatives
containing a native CALL are not proven by these STOS differentials. This
step does not claim to have retired every ready exact-text form.

<a id="string-stores-verification-and-attribution"></a>
## Verification and attribution

- **90,009 native comparisons:** four STOS widths, masked shift count,
  constant-zero AX, permuted SP outputs, pinned constraints, and the explicit
  named-SP identity pair. Random inputs, unaligned addresses, guard bytes,
  output operands and null-pointer zero counts agree.
- Nine unsupported opcode/constraint fixtures and two open SP identities
  remain unlowered or retain the native named-register operations.
- LLVM verification and seven direct BPF codegen fixtures pass; the MC
  inventory probe regression also passes. The aggregate differential runner
  includes the new test.
- The complete frozen R recipe rebuilds the cohort. After adding the SP
  identity cleanup, all five affected units are rebuilt with the final
  plugin. No previously compiled root is lost.

Five STOSQ sites occur across five units: `dup_task_struct`,
`kernel_init_pages`, and `shmem_get_folio_gfp` retained in the three shmem
roots. The four previously compiled roots still compile; their first
rejections remain respectively pointer bounds, native import permissions,
native import permissions and scalar memory access. Of the 790 existing
objects, 782 are identical. Four other differing objects (`complete_walk`
and three serial8250 roots) contain no new STOS lowering and remain recursive
BPF-call rejects. Their byte variance is recorded, not credited to this
change. All admitted objects are identical.

<a id="string-stores-remaining-frontier"></a>
## Remaining frontier

These are first-failure root counts, not an exhaustive MC opcode inventory;
one root can contain additional forms behind its first failure.

| Opcode or convention | Roots | Status |
|---|---:|---|
| STOSQ with optional SHR64ri | 5 affected units | Lifted; one new compilation |
| CX output constraint | 14 | Remaining copy/string/exception conventions |
| Live native SP output constraint | 8 | Requires meaningful native SP semantics |
| `runtime_shift_*` instruction plus section convention | 4 | U section pass prerequisite |
| Invalid register/token | 28 | Includes caller-held architecture scopes; not a single opcode |
| Bounds or loop load failure | 12 | Unchanged by this landing |

The two observed infinite tree loops require persistent typed writable
pointer authority before their continuations can preserve native writes.
Existing readonly snapshots cannot supply that authority. Some other bounds
failures occur before a loop; splitting the loop cannot repair those accesses.
No fabricated trusted pointer, clamped native input, or fake return is added.
The earlier assigned 109 terminal cases were store/atomic access denials,
not missing exits; see [TERMINAL-ENDPOINTS.md](../archive/experiments/p-planner/TERMINAL-ENDPOINTS.md).

<a id="user-read"></a>

## Original report: `archive/experiments/p-planner/USER-READ.md`

<a id="user-read-mc-user-read-call-lifting-2026-10-04"></a>
# MC user-read call lifting (2026-10-04)

The pinned cut-mode residue has three selected roots with an x86
`CALL64pcrel32` to the `__get_user_nocheck_{1,4,8}` thunk. The thunk takes a
user address in AX and returns a scalar in DX, an error in AX, and the original
SP. Its exception path returns `-EFAULT` and a zero scalar. P now binds that
fixed-register constraint, expands the immediate size modifier, and asks the
LLVM X86 MC parser for the opcode and target symbol before lifting it to
`bpf_probe_read_user`. The result tuple retains the thunk's error, zero-on-fault
value, and SP output. Other `CALL64pcrel32` targets remain inline assembly.

The MC form probe recognizes 8, 16, 32 and 64 bit results as
`CALL64pcrel32`; `koperation_generate.py` marks only inventory forms 711, 811,
and 874 newly ready relative to its prior MC probe. The pinned inventory has
8, 32 and 64 bit instances. The regression test compiles the original x86
call and lifted IR natively and compares 100,000 seeded values per width.
A local thunk shim exercises the valid read and
simulated `-EFAULT` path. The lifted fixture emits BPF ELF; an unrelated call
target remains unlifted. The earlier scalar MC suite also passes.

On the matching-image targeted cut, `fpu__restore_sig` now compiles; the real
KVM stock verifier then rejects its native `fpu__clear_user_states` import.
`__x64_sys_rt_sigreturn` reaches an earlier LLVM IR error, and
`copy_fpstate_to_sigframe` reaches a separate backend selection error. Raw
targeted build and guest output: `results/p-asm-lifter-20261004/user-read/`.

The paired complete pinned 1,031-root cut runs use the exact names from U's
`canonical-cut/coverage.tsv` and the same original P table,
`b691a797` passes, matching Linux `f696333e3` image, U splitter, and
post-O2 dead-stackframe pass. Their only compiler difference is the new P
plugin. Preflight is disabled in both because it still marks these roots
blocked by other asm sites that later optimization can remove. With preflight
on, the MC probe clears six whole-image functions but none of the selected
roots; see `results/p-asm-lifter-20261004/user-read/preflight-trial.tsv`.
Raw paired runs: `results/p-asm-lifter-20261004/user-read/{control,candidate}-full/`.

| Measure | Prior control | Candidate | Attributable change |
| --- | ---: | ---: | ---: |
| BPF compiled | 868 | 868 | 0 |
| Stock verifier admitted | 146 | 146 | 0 |
| Composed providers | 25 in separate route | not rerun | no new admitted provider |

The paired control completed all nine KVM batches at 868 compiled / 146
admitted. The preceding preflighted 857/140 run skipped selected roots that
can compile after optimization; its 11-object and six-admission difference
from this control is not an effect of the user-read lifter. All 1,031 paired
rows have identical compiled, guest-load, and verifier-admission statuses;
all nine guest logs in each run end with `F_GUEST_END`. Three first-failure
labels differ, without changing any status. Of the 868 BPF objects, one
unrelated `down_read_trylock` object has different instruction layout and
the same pointer-type verifier failure. `fpu__restore_sig` compiles with both
P versions when preflight is disabled. The new lift therefore removes a real
unmapped opcode but adds no compiled or admitted root in this cohort.

The latest separate composed-route measurement remains 25 providers and 21
exercised. Composition was not rerun: this pass admitted no new provider,
and neither `fpu__restore_sig` nor the differing `down_read_trylock` object is
in that selected route.

<a id="boundary-summary"></a>

## Original report: `archive/experiments/p-planner/boundary-summary.md`

<a id="boundary-summary-lane-p-boundary-planner-2026-10-02"></a>
# Lane P boundary planner, 2026-10-02

The in-Kbuild E2 ownership pass and P ops inventory provide exact IR access sites, direct call sites, and typed constant ops slots. The planner discovers entry roots, closes over direct calls and known callback targets within each source unit, and uses a weighted source/sink min-cut. Declared private structs are pinned inside; other encountered structs are pinned outside. Each exact access costs one static site plus the matched E2 KVM execution count. Direct call edges and imports have one static unit of cost. `contract.yaml` is a planning contract for Z, M1 and M2, not an admitted component.

| Target | Local roots / external slots | Combined closure inside / outside | Local crossings before → after | Combined crossings before → after | Combined L1 / handle / inline / unresolved |
|---|---:|---:|---:|---:|---:|
| eventfd | 5 / 1 | 19 / 18 | 25 → 25 | 34 → 34 | 5 / 28 / 29 / 1 |
| pipe | 7 / 1 | 65 / 78 | 253 → 253 | 275 → 273 | 49 / 200 / 119 / 24 |
| brd | 1 / 0 | 2 / 77 | 7 → 7 | 7 → 4 | 0 / 2 / 1 / 2 |
| dummy | 7 / 2 | 20 / 26 | 5 → 5 | 5 → 5 | 3 / 2 / 12 / 0 |

Four external ops slots resolve to unique definitions with matching LLVM function signatures: `noop_llseek` in `fs/read_write.c`, `iter_file_splice_write` in `fs/splice.c`, and `eth_mac_addr` / `eth_validate_addr` in `net/ethernet/eth.c`. Their source-unit closures have 1, 45, 18 and 4 functions. The combined cut includes these closures, cross-unit calls between functions already in the closure, exact field sites, external imports, and private-state sites outside the closure. It does not transitively compile every external call; the remaining imports are listed. LLVM opaque-pointer signature matches do not prove BTF compatibility or pointer provenance.

The same-build vmlinux BTF check found exact return and argument type IDs for the eventfd and pipe external slots. Both dummy slots use BTF type ID 1202 for the expected first argument and 13736 for the function argument. A recursive comparison found matching BTF type shapes, including qualifiers, member layouts, array shapes, enum values and nested function prototypes. The raw IDs and field names are in `btf-entry-checks.tsv`. This resolves the recorded prototype-shape question; pointer provenance and callable admission remain open.

The combined cut reduces two counted pipe crossings and three brd crossings by placing helpers outside. These are planning choices, not verified replacements; pipe has 24 unresolved imports after the cut. The `inlined_helper` count is inside the boundary and does not contribute to crossing totals. Counts are exact IR sites and call sites, not runtime calls. E2 dynamic weights came from its earlier real KVM trace in `archive/history/retired-experiments/e2-ownership/scale-dynamic-sites.tsv`; this planner rerun did not execute a guest. `brd_device` still has no exact owned IR access. Transaction APIs, locks, lifetime and typed bindings still need validation. Arena compat safety is isolation, not verification.

Known effect kinds now take precedence over a native export match: the same source symbol may be a proposed L1 lock, wait, wake, signal, fasync or network effect even when Linux exports it. This corrects 3 eventfd, 37 pipe and 1 dummy import-site classifications. It does not change the cut or claim an implemented service binding. Raw rerun: `results/p-service-20261002/plan/`.

The measured wait and net-effect catalog now also classifies `do_wait_intr_irq`,
`__init_waitqueue_head`, `init_wait_entry`, `schedule`, and
`netif_carrier_on/off` by effect kind. In the combined cut this moves two
eventfd, seven pipe, and two dummy import sites from proposed handle calls
to proposed L1 services. Cut positions, before/after crossings, unresolved
imports and BTF checks are unchanged. The detailed binding gap is in
`effect-classification/summary.md`.

Raw planner output: `results/p-planner-cross-tu-20261002/combined-plan/` (untracked). The rerun reused the earlier in-Kbuild IR and inventory from `results/p-planner-20261001/`. Machine-readable counts are in `boundary-summary.tsv`; the full per-site proposal is in `contract.yaml` under `combined_cut`.

<a id="irq-regions"></a>

## Original report: `archive/experiments/p-planner/irq-regions.md`

<a id="irq-regions-opcode-bound-local-irq-regions-2026-10-06"></a>
# Opcode-bound local IRQ regions (2026-10-06)

The C++ x86 pass binds an entire local save/restore region through LLVM MC:
`PUSHF64 / POP64r`, `CLI`, and an IF-bit-guarded `STI`. Constraints bind the
flag output; decoded opcodes select the transition. Templates are not matched.
Stock `bpf_local_irq_save/restore` carry the verifier's stack flag token.
No kernel change, verifier change, new descriptor or per-template KOperation.

The saved flags may feed only an AND with 512 and its equality/inequality
branch. The restore must postdominate the disable, and its enable block must
contain only STI. Join PHIs must select the same value from both source edges.
Exported flags, unmatched exits, extra instructions, differing join values
and section directives remain unchanged. Resource tokens are not serialized
into continuation frames; the existing loop split rejects their live storage.

<a id="irq-regions-matching-canonical-cut-measurement"></a>
## Matching canonical cut measurement

LLVM 18.1.3 / Linux 7.1.8, kernel `c850dcfc0`, frozen instrumented image:
`/workspaces/canonical/20261006-c850dcfc0/unified-4b8b168e/`.
Image SHA256: `45921f40df156573e8299f4c3b81ba141231c668b97e2c9bfb32758405a2e13d`.
The comparator applies only this IRQ patch to R's frozen `4b8b168e` C++
recipe. The earlier PAUSE/graph step is excluded from this causal comparison.

| 992-root cut | Compiled | Stock admitted / bound | Clean running | Calls | Fallbacks |
|---|---:|---:|---:|---:|---:|
| Completed matching control | 768 | 22 / 22 | 21 | 4,973 | 0 |
| IRQ-only patch | 778 | 22 / 22 | 21 | 5,054 | 0 |

**Change: +10 compiled / +0 admitted / +0 composed running.**
All 768 prior objects are byte-identical; the admitted set is unchanged.
The complete candidate load checks all 778 objects, then binds all 22 admissions
in one composed KVM run. Native BusyBox output matches; workload passes;
both candidate guests exit zero, four vCPUs / 2 GiB, shared KVM lock held.
The differing call totals are workload coverage variation, not compiler credit.
None of the newly lifted roots is admitted or executed.

<a id="irq-regions-roots-and-remaining-failures"></a>
## Roots and remaining failures

The C++ IR/MC census finds 15 complete regions across 13 cut roots. Three
unreadable no_cfi units retain their recorded extraction/lowering failure.
Ten roots move from x86 codegen rejection to stock load:

| Roots | New first failure |
|---|---|
| raise_softirq | permission: __do_trace_softirq_raise |
| flush_smp_call_function_queue | permission: __flush_smp_call_function_queue |
| perf_event_exec | permission: perf_pin_task_context |
| get_random_u16, get_random_u32, get_random_u64 | permission: crng_make_state |
| invoke_rcu_core | cpumask variable offset |
| lru_add_drain_cpu | mem_or_null access |
| crng_make_state | scalar argument expected stack pointer |
| rcu_core | too many different kernel function calls |

The other matched roots still fail: current_save_fsgs (FS segment MOV),
default_send_IPI_single_phys (other architecture asm), sched_balance_rq
(dynamic stack). Candidate first codegen failures retain 28 invalid-token
roots, CX outputs 15 / inputs 3, RSP outputs 7, AX outputs 1 / inputs 3,
four section-patched SHR forms and one each ES/FS MOV. These are first-failure
root counts, not a complete unlifted-opcode/site inventory. Bare CLI/STI,
exported flags and native user-access thunks still need their context binding.

<a id="irq-regions-verification-limits-and-evidence"></a>
## Verification limits and evidence

Four forms compile both original native templates and lifted IR. LLVM verify
and BPF codegen pass; a host IRQ-state model checks 400,000 cases, including
initial IF=0/1. Seven negative fixtures preserve incomplete regions.
CLI/STI are privileged: no userspace execution differential for those opcodes
is claimed. The state model is a diagnostic, not native opcode execution;
no legacy exact IRQ rule is retired on that evidence.

Raw: `results/p-next-20261006.tar.gz`: frozen C++ patch/configuration,
MC census, complete object identity comparison, stock/compiler failures,
matching control guest, and full candidate stock/composed guests. Initial
wrong-native-address and overly restrictive join-PHI trials are diagnostics.
Completed P objects/plugins and old variants were retired; no large IR/images
or deleted product Python generators are included. Arena compat isolates;
it does not establish verification or a new execution gain.

<a id="loop-graph-steps"></a>

## Original report: `archive/experiments/p-planner/loop-graph-steps.md`

<a id="loop-graph-steps-continuations-for-nested-loops-and-read-only-pointer-walks"></a>
# Continuations for nested loops and read-only pointer walks

<a id="loop-graph-steps-implementation"></a>
## Implementation

`p-loop-steps` now falls back to a graph split when the existing single-loop
lowering cannot describe a root. Every natural-loop backedge spends one shared
64-backedge budget. On a yield, the compiled function saves a header ordinal
and live LLVM values in the existing L1 frame (at most 64 bytes). Re-entry
resumes the original header. Source exit predicates, side effects, prelude
snapshots and the native final return remain intact. The entry publishes its
native result only after completion. Derivable bounds retain numeric iterators.

The pass plans all headers before mutation and repairs SSA after installing all
resume edges. A full-width SSA budget preserves the stock verifier's scalar
range through spills; an initial 32-bit stack counter still received an
infinite-loop rejection. Both diagnostics are retained.

Loaded pointer snapshots require current native BTF pointee metadata, offset
zero, address space zero and recursively read-only uses. Resume uses stock
`bpf_rdonly_cast`: an untrusted read-only BTF view, with no write/trusted-pointer
or acquired-reference authority. Stack storage, opaque calls, resource scopes,
irreducible CFGs, multiple latches and oversized frames remain unsupported.
The existing single-loop path continues to reconstruct affine argument pointers.

PAUSE is lifted by LLVM MC opcode into an empty side-effecting compiler memory
barrier. It is a spin hint with no architectural state change, not a fence or
an opaque KOperation. Streams containing other instructions, prefixes, data or
section switches are left alone. The former exact `kop_pause` rule is removed;
its ready template is retained as a native regression fixture.

<a id="loop-graph-steps-verification-2026-10-06"></a>
## Verification (2026-10-06)

Seven native graph fixtures pass 7,000 comparisons: nested/sibling loops, breaks,
early returns, retained volatile scalar/pointer snapshots, prelude once, and
boolean native-result publication once after completion. A direct-input pointer
PHI fixture checks that the private step drops the source nocapture promise
when pointer bits escape into its saved frame; restored pointers also drop
the source invocation's noalias promise. Two negative fixtures
reject unknown pointer types and writes through captured pointers. LLVM
verification and BPF emission pass. Existing step/entry differential tests pass.
PAUSE passes 200,000 native comparisons, including the exact formerly ready
form and varied spacing/multiple instructions; fences and exception sections
remain untouched.

On R's instrumented Linux 7.1.8 / kernel `9acfc86b3` image, LLVM 18.1.3:

| Matching one-function cut | Compiled | Stock admitted | Bound / clean running |
|---|---:|---:|---:|
| Control `hrtimer_active` | 1 | 0 | 0 / 0 |
| New graph + MC PAUSE | 1 | 1 | 1 / 1 |

The control fails `infinite loop detected at insn 7`. The new object has two
headers and a 24-byte frame. The exact admitted object runs with one compiled
call, zero fallback and no divergence; BusyBox native control matches. This
single observed native call does **not** establish that the guest took a yield.
Yield/resume semantics are exercised by the native differential fixtures.
All guests use real KVM, the shared guest lock and 2 GiB memory.
Image SHA256: `5eddfcaf493bb3f28857db619b6c917a7dd5fbf4ce995790c3d42ffe1fca3f16`.

The earlier canonical 9ac image separately confirms admission 0 -> 1, but
lacks `/dev/ebpfos-cohort`, so its composition attempt failed. A mismatched
KOperation-ID attempt and the 32-bit budget rejection are recorded diagnostics,
not execution evidence.

<a id="loop-graph-steps-complete-matching-cut-cohort"></a>
## Complete matching cut cohort

| 981-root arm | Compiled | Stock admitted | Bound | Clean running | Compiled calls |
|---|---:|---:|---:|---:|---:|
| Control | 755 | 23 | 23 | 20 | 2,066 |
| Graph + MC PAUSE | 755 | 24 | 24 | 22 | 6,027 |

Measured change: **+0 compiled / +1 admitted / +2 observed running**.
`hrtimer_active` is the only new admission and runs 12 times, zero fallback.
All 23 previous admissions remain; their candidate/control ELF objects are
byte-identical. The other newly exercised function is **kernfs_active**, 32
calls versus zero in control, with an unchanged object. Its coverage change
is not a causal compiler gain. The attributable running gain is one function.
No compiled or admitted function was lost. Both stock-load and composed
four-vCPU/2-GiB KVM runs complete with exit zero, native BusyBox output equal,
zero fallback and divergence -1. The difference in total call counts is not
attributed to the compiler rule.

Three roots get graph splits. `ktime_expiry_to_cycles` remains rejected for
`R3 type=scalar expected=fp`; `ktime_get_coarse_real_ts64_mg` remains rejected
for the time effect's UNKNOWN output pointer. The two writable tree walks
still need persistent typed writable state; no authority is fabricated.

The initial copy was taken during R extraction: it omitted 250 roots and had
59 stale units. The final replay freezes R's complete cut (970 available units,
11 extraction failures), compares unit hashes, rebuilds 309 control inputs and
all available candidate inputs. Three invalid no_cfi units still fail lowering.
Every graph-transformed root was rebuilt after dropping private-step argument
capture/alias promises. The orchestration snapshot includes the new C++ header.
No missing unit is reported as a compiler gain or regression.

<a id="loop-graph-steps-remaining-assembly-surface"></a>
## Remaining assembly surface

There are **zero** `Not supported instr: <MCInst N>` error sites/roots in this
matching replay. Operand/constraint failures occur before usable MC opcode
binding; they are not silently counted as lifted instructions. The recorded
first-error surfaces are:

| Surface (not a whole-tree opcode inventory) | Affected roots |
|---|---:|
| Invalid x86 register/token | 39 |
| Fixed CX constraints, output / input | 15 / 3 |
| Fixed RSP output | 7 |
| Fixed AX constraints, output / input | 1 / 3 |
| Section-patched SHR32 operand | 4 |
| ES segment MOV32 operand | 1 |

Sites cannot be reconstructed reliably from these first errors. The section
and architecture surfaces remain with U/Q; user-access thunks must preserve
faulting/partial-write semantics and cannot be replaced blindly by probe writes.
Raw first errors and MC-stop census are retained, not an invented opcode count.

Latest previously completed R headline: **990 roots, 764 compiled / 23 stock
admitted / 21 clean running**, kernel `636e0e8a3`, producer `859b5dff`, raw
`results/r-unified-636e-providers-20261005.tar.gz`. That is a different pin;
the one-function matching-image gain above must not be added to its counts.

Raw evidence: `results/p-loop-live-20261006.tar.gz`. Source pin for this pair is
981 functions / 9ac; the current M2 992 / c850 pin awaits R integration.
No product Python generators, source/IR regular expressions, custom verifier,
verifier-limit changes, kernel builds or bytecode repairs are used in this step.

<a id="loop-inner-iterators"></a>

## Original report: `archive/experiments/p-planner/loop-inner-iterators.md`

<a id="loop-inner-iterators-bounded-inner-loops-2026-10-05"></a>
# Bounded inner loops (2026-10-05)

<a id="loop-inner-iterators-measured-result"></a>
## Measured result

Paired replay of R's completed array pin (`9b5306aa`): **1,062 cut roots**,
LLVM **18.1.3**, frozen producer **49127d63**, kernel **dd9ff6c42** / Linux
7.1.8. Every load and composed run uses R's actual image, SHA-256
`90717257cc01231afc0f804d1a68d87e6d615e990d37382ec4b4399e2f226897`.

| Metric | R completed round | Range-guard control | This replay |
| --- | ---: | ---: | ---: |
| Compiled | 791 | 791 | 791 |
| Stock admitted | 21 | 22 | 22 |
| Bound together | 21 | 22 | 22 |
| Clean running | 18 | 18 | 19 |

**This change adds zero compiled roots and zero admissions.** All 22 admitted
objects are byte-identical to the control. Its extra observed running root,
`cycles_to_nsec_safe`, was uncalled in the control; this is coverage variation,
not a compiler gain. The +1 admission versus R is the earlier `6032268b`
range guard: `reusable_anon_vma` has **14 compiled calls / zero fallback**.

All admitted objects are substituted together in real four-vCPU / 3 GiB KVM.
The final run records **1,836 compiled calls / zero fallbacks**, native-equal
BusyBox output, divergence -1 and both guest exits zero. Uncalled/excluded:
`kernfs_active`, `ksoftirqd_should_run`, `tracefs_d_revalidate`. These are
workload observations, including background calls, not a general correctness
proof.

<a id="loop-inner-iterators-c-compiler-change"></a>
## C++ compiler change

The iterator pass visited only top-level loops, but its lowering rejects loops
containing children. It therefore missed bounded inner loops. It now visits
the original source leaves, retaining block identities and refreshing LLVM
LoopInfo/ScalarEvolution after each lowering. Generated iterator loops are not
new candidates. Existing source predicates, first iterations, arithmetic
widths, proven bounds and exit cleanup remain intact.

Source leaves have disjoint lifetimes. They now share one iterator stack slot,
plus a second slot when a large proven bound needs two concurrent iterators.
Every exit destroys the active resources before another leaf initializes them.
This fixes an observed regression: discovery alone made `__zap_vma_range`
exceed the BPF stack limit; shared storage restores its compilation. No
arbitrary iteration cap, verifier change or stack-budget increase is used.

Seven new native differential fixtures compare **7,000 cases**: unknown outer
trip count, three loop levels, siblings, bypass, breaks, returns, volatile
arrays and one-time prelude effects. The harness checks balanced cleanup,
non-overlap and reuse of the same storage. LLVM verification and BPF emission
pass. The old control fails the fixture because it never lowers the inner
loop. Existing **12,000 comparisons**, oversized-bound rejection and twelve
large-bound cases also pass. Run the new fixture with
`python3 tools/componentizer/plan/test_loop_nested_iterators.py`.

<a id="loop-inner-iterators-scope-and-remaining-failures"></a>
## Scope and remaining failures

A C++ IRReader/LoopInfo/SCEV census selected **82 source roots**, including
20 with bounded inner candidates. All 82 were rebuilt; remaining objects were
reused verbatim. The control rebuilds the 20 nested candidates with the old
traversal and `6032268b` guard; the other 62 have identical recorded iterator
lowerings to R. The final recipe changes only the loop plugin. Of 791 prior
objects, 51 change; there are no compiled gains or losses.

The new pass lowers **36 additional loops in 17 roots**. Nine reach codegen
success and remain rejected on native-call authority, pointer tagging,
pointer arithmetic, field writes/atomics or object-range checks. Eight still
fail codegen on existing assembly/ABI/stack problems. Two candidates fail
entry construction; `n_tty_write`'s candidate shape remains unsupported.
The observed 14 first `bounds_or_loop` failures remain. Persistent loaded
pointer state, multiple resumable loops and the tree walks/`hrtimer_active`
are still open. Source section metadata remains lane U's responsibility;
architectural instructions remain lane Q's responsibility.

Raw: **`results/p-inner-iterators-20261005.tar.gz`**: census, both producer
snapshots, native tests, compiler rows/failures, original regression replay,
control and final matching-image guests, counters and object comparisons.
An initial large-bound test used a retired default plugin path and failed;
the explicit final plugin rerun passed, with both logs retained. Completed
outputs are compressed; large IR/images stay outside results. Removed Python
generators were neither restored nor called.

<a id="loop-iterator-range"></a>

## Original report: `archive/experiments/p-planner/loop-iterator-range.md`

<a id="loop-iterator-range-numeric-iterator-ranges-2026-10-05"></a>
# Numeric iterator ranges (2026-10-05)

<a id="loop-iterator-range-result"></a>
## Result

Paired replay of R's completed **dd9ff** round: **1,009 cut roots**, the
same final producer recipe, stock tracing entry, exact native addresses and
runtime image. Only the C++ loop plugin changes. LLVM/Clang **18.1.3**;
frozen compiler **eb543980**, kernel source **dd9ff6c42**. Actual guest image
SHA-256: `5fada650ffdca2a0f11a007312e7f18c3365212126284178140e33560daca2c8`.

| Metric | R baseline | P replay | Change |
| --- | ---: | ---: | ---: |
| Compiled | 761 | 761 | 0 |
| Stock admitted | 18 | 19 | +1 |
| Bound together | 18 | 19 | +1 |
| Clean running | 16 | 17 | +1 |

**`reusable_anon_vma`** changes from
`invalid unbounded variable-offset read from stack R2` to admitted and
**14 compiled calls / zero fallback** in the composed BusyBox workload.
Every previous admission remains admitted. Of 761 prior objects, 701 remain
byte-identical and 60 change. The only other recorded stock diagnostic change
is an instruction-number change in `chacha_permute`'s terminal store; it
remains rejected. There are no compiled gains or losses.

All 19 admitted objects are reloaded together, using their emitted entries.
The composed run exercises 18 roots, records 2,429 compiled calls and the
existing 17 `sigaction_compat_abi` fallbacks. That root and uncalled
`tracefs_d_revalidate` are excluded from the clean count. BusyBox output equals
native, first divergence is -1, both four-vCPU / 3 GiB KVM exits are zero,
and console recovery is empty. Aggregate call-count differences include
background/coverage variation; the new clean root has 14 actual calls.

<a id="loop-iterator-range-compiler-rule"></a>
## Compiler rule

`bpf_iter_num_next` terminates a loop in the stock verifier, but the integer
loaded through its returned pointer has no scalar range. The pass used that
integer to reconstruct affine source PHIs. In `reusable_anon_vma`, this lost
the bound on an index into a three-element stack array.

The C++ LLVM pass now checks the zero-extended ordinal against ScalarEvolution's
proven maximum backedge count before reconstructing source PHIs or addresses.
The original first iteration, source exit predicates, arithmetic widths,
iterator spans and cleanup remain intact. Real iterator/source traversals
satisfy the check, including a large bound's last partial chunk. This exposes
an actual source bound; it adds no iteration budget or verifier modification.
The emitted array index is 0..2, with a four-byte element stride.

Twelve native fixtures perform **12,000 comparisons**, including the new
three-element volatile 32-bit stack array, descending induction, bypass,
multiple loops and early exits. LLVM verification passes. Twelve large-bound
native cases cover full spans, partial spans and early cleanup. Oversized
unhandled bounds remain unchanged.

<a id="loop-iterator-range-scope-and-evidence"></a>
## Scope and evidence

Rebuilt all **83** roots whose recorded loop pass used numeric iterators.
The remaining 13 first `bounds_or_loop` rejects include four actual infinite
loop reports (three tree walks and `hrtimer_active`). Persistent loaded-pointer
state and nested resumable loops remain open. Other array/container failures
still need a memory-range or pointer proof; this rule does not establish it.
Remaining architectural assembly belongs to the Q/U work recorded in the
prior opcode residue reports.

R's newer completed round appeared during a 6dff diagnostic rebuild, so the
measurement switched to dd9ff. A preparation-config attempt used the earlier
native-address table; it was discarded before KVM. The final replay uses R's
recorded post-link identities and final recipe. Both host attempts are retained.
Removed product Python generators are neither restored nor called.

Raw: **`results/p-iterator-range-20261005.tar.gz`**: final recipe, patch,
83 build rows/logs, all 761 stock loads, both guests, counters and comparisons,
plus native tests and the discarded host attempts. Large IR/images stay outside
results; completed guest/function outputs and superseded P objects are retired.

<a id="x86-bit-test"></a>

## Original report: `archive/experiments/p-planner/x86-bit-test.md`

<a id="x86-bit-test-memory-bit-test-instruction-lifting-2026-10-05"></a>
# Memory bit-test instruction lifting (2026-10-05)

<a id="x86-bit-test-compiler-change"></a>
## Compiler change

The C++ lifter binds memory and index operands through LLVM's constraint
parser, expands operand references, and records instructions from LLVM's X86
MC assembler parser. BT32mr, BT32mi8, BT64mr and BT64mi8 now lower to a load,
shift and carry result. The exact-template `bit_test` read rule is removed;
atomic BTS/BTR updates retain their existing lowering.

Register indices address a signed bit-string offset, including preceding
words. Immediate indices mask to the low five/six bits in the same word.
Opcode width controls operand truncation and the load. Loads allow unaligned
addresses, preserve asm volatility, and preserve compiler memory clobbers.
Only the defined carry output is accepted. Extra instructions, raw byte/value
emissions, section switches and segmented operands remain untouched.

The ready table's sole legacy read form, including its whitespace,
constraints, byte result and sideeffect flag, remains a native fixture.
Eight fixtures perform **800,000 native original-asm versus lifted-IR
comparisons**, covering all four opcodes, negative offsets, unaligned loads,
immediate masking, register-width modifiers and literal indices. Eight
negative fixtures cover unsupported flags, segments, instruction bundles,
metadata/data directives and noncanonical flag result types. LLVM verification,
BPF emission and the frozen producer with an empty template table pass.
An attempted wider flag-result fixture fails in LLVM's native backend with
`Glue output operand is of invalid type`; that diagnostic is retained and
those forms are rejected.

<a id="x86-bit-test-paired-cohort"></a>
## Paired cohort

The measurement starts from P's `6032268b` iterator-range replay of R's
completed dd9ff round: **1,009 cut roots**, same image, final native identities
and producer recipe. Only the lifter changes; the proven numeric-iterator
range fix remains enabled. LLVM/Clang **18.1.3**, frozen compiler **eb543980**,
kernel source **dd9ff6c42**, guest image SHA-256
`5fada650ffdca2a0f11a007312e7f18c3365212126284178140e33560daca2c8`.

The C++ source census finds **55 BT64mr sites across 39 roots**. These include
private helpers in cut units. All 39 affected roots are rebuilt; previously
21 compiled and 18 stopped in codegen, with no stock admissions in that group.
The census also retains three existing `Invalid no_cfi record` reader failures;
11 cohort roots have no extracted unit. Neither is treated as a lifted root.

| Metric | Before | After | Observed change |
| --- | ---: | ---: | ---: |
| Compiled | 761 | 761 | 0 |
| Stock admitted | 19 | 19 | 0 |
| Bound together | 19 | 19 | 0 |
| Clean running | 17 | 16 | -1 |

All previous admissions remain admitted. **740/761 objects are byte-identical**;
the 21 changed objects are rejected, including all rebuilt compiled roots.
Every admitted object is byte-identical. The three changed stock diagnostics
are `set_task_cpu` (now stops earlier at a cpumask variable-offset access,
before the native trace-import permission failure), `ttwu_queue_wakelist`
(register renumbering at the same cpumask rejection) and `do_dup2`
(instruction renumbering at the same terminal atomic update). No root is
unblocked through compilation or admission by this landing.

All 19 admitted objects reload and bind together. The workload exercises 17,
with **3,096 compiled calls / 17 existing sigaction fallbacks**, equal BusyBox
stdout and divergence -1. `kernfs_active`, previously exercised, is uncalled
in this run; its object is unchanged. It and `tracefs_d_revalidate` are excluded
from clean running, alongside the existing sigaction fallback root. Thus the
observed running count decreases by one with coverage, without losing an
admission. `reusable_anon_vma` retains 14 compiled calls / zero fallback.
Both four-vCPU / 3 GiB KVM guests exit zero; console recovery is empty.

R published a newer completed round during this paired measurement:
**791 compiled / 21 admitted / 18 clean running over 1,062 roots**
(`9b5306aa`, `runtime/NATIVE-COHORT.md`,
`results/r-unified-array-20261005.tar.gz`). Its source/native metadata,
authority and recipe differ. This patch is not measured on that newer pin;
it becomes the next baseline rather than an attributed gain here.


<a id="x86-bit-test-opcode-residue"></a>
## Opcode residue

The following C++ MC diagnostic examines the source bodies of the **53**
roots whose recorded first codegen failure is `invalid register/token name`.
It removes calls handled by the MC frontdoor, then binds and parses remaining
source instructions. It runs before section, architectural and template
lowerings: these are remaining MC-frontdoor occurrences, not counts of sole
blockers or predictions of admissions. A site can contribute multiple opcodes;
root counts overlap. `UNBOUND` records missing diagnostic bindings/parses and
is not an opcode. CLI/STI and architectural scopes remain Q work; section and
exception bundles remain U work.

| MC opcode | Occurrences | Affected roots |
| --- | ---: | ---: |
| UNBOUND | 148 | 35 |
| CLI | 38 | 35 |
| STI | 36 | 27 |
| MOV32mr | 28 | 14 |
| POP64r | 27 | 24 |
| PUSHF64 | 27 | 24 |
| CALL64pcrel32 | 23 | 10 |
| ADD32mi8 | 12 | 6 |
| TRAP | 6 | 4 |
| PAUSE | 4 | 4 |
| CMPXCHG32rm | 2 | 1 |
| MOV64mr | 2 | 2 |
| BTS64mi8 | 2 | 1 |
| RDFSBASE64 | 1 | 1 |
| AND32mr | 1 | 1 |
| FNINIT | 1 | 1 |
| LDMXCSR | 1 | 1 |
| JCC_1 | 1 | 1 |
| LAR32rr | 1 | 1 |
| XOR32rr | 1 | 1 |

<a id="x86-bit-test-remaining-work-and-evidence"></a>
## Remaining work and evidence

No general nested/loaded-pointer resumable-state support is added here.
The three tree walks and `hrtimer_active` still need typed persistent state;
source iteration semantics and stock verifier limits are unchanged.

Raw: **`results/p-loop-next-20261005.tar.gz`** contains the producer patch and
recipe, census and MC diagnostic sources, native comparisons, all affected
build results, full stock loads, the composed guest and verdict comparison.
Large IR/images remain outside results. Completed P guest/function outputs
and the superseded object archive are retired after compression. Removed
product Python generators are neither restored nor called.

<a id="x86-dynamic-gs"></a>

## Original report: `archive/experiments/p-planner/x86-dynamic-gs.md`

<a id="x86-dynamic-gs-dynamic-per-cpu-mov-operands-2026-10-05"></a>
# Dynamic per-CPU MOV operands (2026-10-05)

The C++ instruction lifter now accepts dynamic pointer operands for GS memory
MOV stores. Constraint binding and LLVM's X86 MC parser still determine the
instruction, width, source and destination. The existing GS address lowering
uses stock helper 154 (`bpf_this_cpu_ptr`) and reapplies field offsets. Its
input must pass the verifier's per-CPU BTF pointer check. No pointer cast,
new kernel service, template rule or verifier change is introduced. Writes
retain their existing volatile semantics and memory-clobber barriers.

This targets the `ignore_task_cpu` helper visible in 18 import-cut source
units, rather than ranking its two templates by whole-tree site frequency.
The LLVM API census finds 18 `MOV32mi` and 18 `MOV32mr` sites. This census
covers the completed R cohort; it is not a whole-tree inventory.

<a id="x86-dynamic-gs-differential-checks"></a>
## Differential checks

Six fixtures compile the original x86 template and the lifted LLVM IR to
native objects and compare random inputs: 32/64-bit register and immediate
stores, a field offset, and a tied register return. Each invocation passes
**600,000 comparisons**, including surrounding bytes, with four different
GS bases. Both current source and the frozen R compiler pass. A C++ LLVM
fixture checks the actual helper inputs and volatile stores before adapting
the helper for userspace execution. LLVM verification and BPF emission pass.
These host tests are diagnostics, not guest admission evidence.

The existing nine memory-MOV fixtures pass **900,000 comparisons**. Their
negative segment fixture now uses FS, which remains unsupported; dynamic GS
is covered by the new positive fixtures. LOCK MOV, section-bearing calls,
distinct memory bindings and incompatible tied-output widths remain excluded.
The new test is wired into the aggregate differential runner.

<a id="x86-dynamic-gs-paired-cohort-method"></a>
## Paired cohort method

Baseline: completed R `results/r-unified-6dff-20261005`, 994 executed roots,
LLVM 18.1.3, source `6dffecb30`. The same native image and frozen C++ recipe
are used. Only the dynamic-operand argument in the memory-MOV lowering
changes. All 18 eligible source units are rebuilt through the actual cut,
entry, publish, lowering and codegen order. The 751 previous objects are
retained verbatim and all emitted objects are attempted in the stock guest.
Every admitted object is then loaded and bound together in a second guest.

| Outcome | Before | After | Change |
| --- | ---: | ---: | ---: |
| Compiled | 751 | 764 | +13 |
| Stock admitted | 19 | 19 | 0 |
| Bound together | 19 | 19 | 0 |
| Clean running, observed | 16 | 17 | +1 coverage |

All **751** previous objects are byte-identical and all previous stock
verdicts are unchanged. There are no compiled losses. The extra exercised
provider is the already-admitted `kernfs_active` (32 calls, no fallback).
None of the 13 new objects is admitted, so no running-provider gain is
attributed to the compiler change. `tracefs_d_revalidate` remains uncalled;
the existing 17 `sigaction_compat_abi` fallbacks exclude that provider from
the clean-running count.

The composed guest loads and binds all 19 admissions, exercises 18, and
records 3,595 compiled calls. BusyBox output matches native control, first
divergence is -1, and both four-vCPU / 3 GiB KVM guests exit zero. The image
SHA-256 is `fe1c96e094658c523ae17f3883a434447fa567cd4a10b4c72145873c7e09fbd1`.

Newly compiled roots: `__flush_smp_call_function_queue`, `__mark_inode_dirty`,
`__split_vma`, `call_timer_fn`, `direct_file_splice_eof`, `dup_mmap`,
`handle_edge_irq`, `i_callback`, `new_slab`, `path_openat`, `put_fs_context`,
`sync_lazytime`, and `task_work_run`.

Eleven stop at **too many different kernel function calls**, the stock
descriptor-count rejection. `__flush_smp_call_function_queue` stops at
unsupported `_printk` varargs; `handle_edge_irq` lacks extern BTF. These
objects are not executed. The descriptor-count class needs fewer reachable
native imports, not a larger verifier limit; this is an imports/dispatch
handoff. Exact per-root output is in `comparison.json` and the guest logs.

The first composed setup attempt lacked entry reports because R archived its
completed raw directory concurrently. The recorded reports were recovered
from R's archive and composition rerun successfully. The failed setup log is
retained. No reports or providers were synthesized to bypass the producer.

<a id="x86-dynamic-gs-residue"></a>
## Residue

The rebuilt `rcu_core` unit retains a byte GS store in `ignore_task_cpu.8189`:
LLVM MC identifies **MOV8mr** for its constraint-bound instruction. The
remaining `serial8250_tx_chars` stop is the BPF stack limit;
`vfs_readlink` retains a user-access CX constraint. `finish_task_switch` and
`pick_link` still fail entry generation. None of these failures is hidden.

| Opcode | Unlifted sites | Affected roots | Scope |
| --- | ---: | ---: | --- |
| MOV32mi / MOV32mr, dynamic GS | 0 / 0 | 0 | All 18 eligible source units |
| MOV8mr, dynamic GS | 1 | 1 (`rcu_core`) | Diagnosed rebuilt residue; next P form |

Section-wrapped shifts, user-access exception conventions and architectural
IRQ/control instructions retain U/Q ownership. This table reports the forms
examined in this step, not the complete whole-tree inventory.

An initial probe of `copy_mm` used an older comparison compiler that lacked
the already-landed memory-loop rule. R's completed newer build already emits
that root. The redundant memory-pass refactor was reverted; no extra pass or
old Python generator was added. Its captured diagnosis and the older
18-root rebuild are retained as diagnostics, not a second cohort measurement.

Raw output: `results/p-instruction-20261005.tar.gz`. No image or large IR is
stored in the raw archive. Current objects are kept compressed under the
active P build directory after verification; older P build outputs are retired.

<a id="x86-narrow-move"></a>

## Original report: `archive/experiments/p-planner/x86-narrow-move.md`

<a id="x86-narrow-move-byte-and-word-memory-mov-lifting-2026-10-05"></a>
# Byte and word memory MOV lifting (2026-10-05)

The C++ lifter binds 8/16-bit `r`/`q` register operands and `i`, `ri` or `qi`
immediates, then parses the expanded instruction with LLVM's X86 MC parser.
`MOV8mr`, `MOV8mi`, `MOV16mr` and `MOV16mi` become LLVM stores. Promoted
byte/word constants use the encoded immediate at the instruction's width.
Tied outputs retain their input register value. GS destinations use the
existing helper 154 path; dynamic inputs must retain stock per-CPU BTF pointer
provenance. Writes remain volatile and aligned to one byte, with memory
clobber barriers preserved. No pointer cast or kernel/verifier change is added.

The exact `movb $1, %gs:$0` / `=*m,qi,...` and
`movw $1, %gs:$0` / `=*m,ri,...` rules are removed from the machine pass.
Their original forms remain native differential fixtures, including named
per-CPU globals. The machine pass runs first and leaves those calls to the
opcode lifter. Its 32/64-bit legacy rules remain for their separate migration.
Section directives still belong to U; IRQ/control instructions belong to Q.

<a id="x86-narrow-move-verification-and-cohort-method"></a>
## Verification and cohort method

Sixteen native fixtures cover the four opcodes: register/immediate stores,
negative and promoted high constants, constant register operands, tied returns,
field offsets, ordinary memory and named per-CPU globals. Guard bytes and
unaligned word destinations are checked. **1,600,000 random comparisons per
invocation** pass on current and frozen lifters and on machine-then-lifter
pipelines. LLVM verification and BPF emission pass. Helper adaptation for
userspace uses LLVM APIs; these host checks are diagnostics, not admission.
Existing MOV fixtures pass another 900,000 comparisons and six dynamic GS
fixtures pass 600,000. Unsupported segments, LOCK MOV, sections, distinct
memory bindings and incompatible tied widths stay excluded.

Baseline is P `c007f949`, paired with R's completed 994-root 6dff/cabd producer,
LLVM 18.1.3 and the actual matching native runtime image. The image SHA-256 is
`fe1c96e094658c523ae17f3883a434447fa567cd4a10b4c72145873c7e09fbd1`.
The LLVM API census compares old/new memory-MOV readiness in all source cuts:
31 sites across 29 roots, including dead or already-lowered forms. All 29
units are rebuilt through the frozen entry, publication, lowering and codegen
order; the two retired machine rules are the only other producer change.
Unchanged objects are reused verbatim. All emitted objects are attempted in
stock KVM, then every admission is loaded and bound together in another KVM.
The newer dd9f pin has no completed unified execution result; no paired gain
is projected onto it.

| Outcome | Before | After | Measured change |
| --- | ---: | ---: | ---: |
| Compiled | 764 | 764 | 0 |
| Stock admitted | 19 | 19 | 0 |
| Bound together | 19 | 19 | 0 |
| Clean running, observed | 17 | 16 | -1 coverage |

All previous stock verdicts are unchanged; there are no compile losses.
**763 of 764** prior objects are byte-identical. The changed
`__mark_inode_dirty` object has identical disassembled instructions and
relocations and remains rejected. All 19 admitted objects are byte-identical.
The unchanged `kernfs_active` is uncalled this round (32 calls previously);
`tracefs_d_revalidate` remains uncalled. The observed coverage decrease is
not attributed to this producer change. Clean running matches R's completed
baseline of 16, and there is no compiler-attributed running gain.

Composition binds all 19 admissions, exercises 17, and records 2,703 compiled
calls with the existing 17 `sigaction_compat_abi` fallbacks. BusyBox output
matches native control and first divergence is -1. Both four-vCPU / 3 GiB
KVM guests exit zero. The stock-only guest attempts all 764 objects; its zero
bound count is not reported as composed execution.

The byte store in `rcu_core` now lifts, but its three CLI and three STI
codegen stops remain. This landing unblocks **zero complete roots**. The
remaining tested root failures are fixed AX/RSP/CX conventions, FNINIT,
serial8250 stack usage and two entry ABI errors. None is hidden or bypassed.

<a id="x86-narrow-move-examined-opcode-residue"></a>
## Examined opcode residue

These counts describe this step's source census and final codegen diagnostics,
not the whole-tree inventory. A diagnostic occurrence is an emitted asm error;
roots can appear in more than one row.

| Opcode | Examined source sites | Unlifted diagnostic occurrences | Affected rejected roots |
| --- | ---: | ---: | ---: |
| MOV8mr | 19 | 0 | 0 |
| MOV8mi | 10 | 0 | 0 |
| MOV16mr | 1 | 0 | 0 |
| MOV16mi | 1 | 0 | 0 |
| CLI | — | 8 | 4 |
| STI | — | 6 | 4 |
| FNINIT | — | 1 | 1 |

CLI/STI remain in `do_exit`, `invoke_rcu_core`, `rcu_core` and
`ret_from_fork`; FNINIT remains in `kernel_fpu_begin_mask`. These are Q's
architectural operations. `ret_from_fork` also retains a fixed AX error;
`switch_mm_irqs_off` and `vfs_readlink` retain RSP/CX errors. P's next loop
work still requires typed persistent-pointer state for unbounded tree walks.

The first diagnostic used the pre-resolution native-address index. It stopped
at a missing indirect-target address; the baseline's recorded effective
identity table was recovered before the final paired rebuild. The failed
attempt is retained. No removed generator is restored or called.

Raw output: `results/p-narrow-mov-20261005.tar.gz`. No image or large IR is
stored there. Current cohort objects remain compressed in the active P build
directory; completed guest/function outputs and the superseded object archive
are retired after measurement. One P kernel fixture build variant is retained.

<a id="x86-tied-move"></a>

## Original report: `archive/experiments/p-planner/x86-tied-move.md`

<a id="x86-tied-move-memory-mov-with-a-tied-register-output-2026-10-05"></a>
# Memory MOV with a tied register output (2026-10-05)

The C++ MC lifter now binds a register that is both an asm output and a tied
input while the instruction writes memory. `MOV32mr`/`MOV64mr` write that
input and return it unchanged. Immediate memory MOVs also preserve the tied
register. The selected instruction can leave an alternative's constant
operand unused; it is still bound by its constraint before MC parsing.

This covers the selected APIC store in `__default_send_IPI_dest_field` without
matching its template text. The instruction, memory address, register and
immediate are validated from the MC operands before changing IR. Section
directives remain U's responsibility. Existing memory-MOV fixtures remain.

<a id="x86-tied-move-verification"></a>
## Verification

Nine native fixtures compare the original inline asm against lifted IR on
100,000 random inputs each: **900,000 comparisons pass**. The four new
fixtures compare the tied return and adjacent memory as well as the stored
value, across 32/64-bit register and immediate stores. Existing ordinary
memory-store fixtures pass. LLVM verification and direct BPF emission pass.
Untied outputs, distinct memory bindings, incompatible memory widths,
unsupported instruction streams, LOCK MOV and section-bearing calls remain
untouched. Both the current source and the exact frozen cohort plugin pass.

Raw evidence: `results/p-x86-registers-20261005/`, including
`native-move.log`, `native-frozen.log` and frozen compiler inputs. No kernel
change, deleted Python generator or ELF repair is involved.

<a id="x86-tied-move-cohort"></a>
## Cohort

The paired rebuild holds R's de109 compiler recipe and **1,015-root cohort**
fixed, changing only the lifter. M2 repinned the shared cohort during this
run; these results must not be presented as a fresh build of the newer pin.
The matching de109 KVM image is used for the admission comparison.

| Outcome | Before | After | Change |
| --- | ---: | ---: | ---: |
| Compiled | 779 | 780 | +1 |
| Stock admitted | 7 | 7 | 0 |
| Codegen failures | 195 | 194 | -1 |
| Entry/lowering failures | 39 / 2 | 39 / 2 | 0 |
| Composed/running | Unmeasured | Unmeasured | Unmeasured |

`__default_send_IPI_dest_field` is the only stage change. Its two previously
unlifted memory MOVs now compile; admission stops at **calling kernel function
`apic_mem_wait_icr_idle_timeout` is not allowed**. There are no compiled
losses. Of the previous 779 objects, 774 are byte-identical; five differ
(`complete_walk` and four serial8250 roots). The full matching-image KVM
round loads all 780 objects, admits the same seven functions, and changes
none of the previous 779 first admission outcomes. Compiler inputs do not
drift during the build. Guest exit is zero; the image SHA-256 is
`d9246653cfbc2282df8826d84ecb3c3facae8653b8f8c1be0a2b9fe020d33739`.

The loader installs zero native bindings. Its native-control equality is
not a composed BusyBox oracle. Newer M2 compatibility loads of R's unchanged
de109 objects on c58c/4a73 also report 779 emitted / seven admitted and no
source execution. This change has not been measured in a fresh newer-pin
build. See `experiments/m2-busybox-set/STATUS.md`; raw
`results/m2-repin-{c58c,4a73}-20261005/r-de109/load/`.

<a id="x86-tied-move-diagnosed-residue"></a>
## Diagnosed residue

LLVM 18's X86 MC parser supplies the identities below. Counts are remaining
sites diagnosed by BPF codegen in the paired round, not a whole-tree inventory.
Roots overlap; later convention failures can follow the first failure.

| Unlifted opcode | Diagnostic sites | Affected roots | Handoff |
| --- | ---: | ---: | --- |
| CLI | 38 | 34 | Q: IRQ transition scope |
| STI | 41 | 32 | Q: IRQ transition scope |
| RDFSBASE64 | 1 | 1 | Q: architectural state |
| LDMXCSR | 1 | 1 | Q: architectural state |
| FNINIT | 1 | 1 | Q: architectural state |
| STAC | 1 | 1 | U/Q: user-access scope |
| LFENCE | 1 | 1 | P, after U's user-access convention |
| CLAC | 2 | 1 | U/Q: user-access scope |

Four first failures in `___d_drop`, `__d_lookup`, `__d_lookup_rcu` and
`__d_rehash` still contain `runtime_shift_*` section directives around
`SHR32ri`; they are left to U. Fixed CX/RSP/AX constraint failures need their
operand/call/exception conventions bound before an opcode can be assigned.
`copy_mm`'s raw `MCInst 1536` has no established opcode namespace in its
diagnostic, so it is not relabelled using X86's unrelated numeric table.

Another **12 roots** fail at backend `unimplemented opcode: 22`. The matching
LLVM headers identify this as **ISD::RETURNADDR**, not an X86 MC opcode.
An LLVM IR API inventory confirms 14 `llvm.returnaddress(0)` source sites
across those 12 roots (`source-returnaddr.tsv`).
Native source-caller context is required; replacing it with a BPF frame or
zero would change the source meaning. This is the next generic context
lowering candidate alongside persistent typed state for pointer retry loops.
Raw `diagnostic-opcodes-after.json`, `mc-names.tsv`, `dag-identities.txt`,
`inventory.json` and per-root compiler logs retain this distinction.
