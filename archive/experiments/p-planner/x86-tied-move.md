# Memory MOV with a tied register output (2026-10-05)

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The C++ MC lifter now binds a register that is both an asm output and a tied
input while the instruction writes memory. `MOV32mr`/`MOV64mr` write that
input and return it unchanged. Immediate memory MOVs also preserve the tied
register. The selected instruction can leave an alternative's constant
operand unused; it is still bound by its constraint before MC parsing.

This covers the selected APIC store in `__default_send_IPI_dest_field` without
matching its template text. The instruction, memory address, register and
immediate are validated from the MC operands before changing IR. Section
directives remain U's responsibility. Existing memory-MOV fixtures remain.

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

The paired rebuild holds R's de109 compiler recipe and **1,015-root cohort**
fixed, changing only the lifter. M2 repinned the shared cohort during this
run; these results must not be presented as a fresh build of the newer pin.
The matching de109 KVM image is used for the admission comparison.

| Outcome | Before | After | Change |
| --- | ---: | ---: | ---: |
| Compiled | 779 | 780 | +1 |
| Stock admitted | 7 | 7 | 0 |

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/p-x86-registers-20261005/`, `results/m2-repin-`.

[Full technical record and rounds](../../history/2026-10-10-p-planner-rounds.md#x86-tied-move).
