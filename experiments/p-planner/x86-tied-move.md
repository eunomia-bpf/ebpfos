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
