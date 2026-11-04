# p-inline-bits-20261008.tar.gz

Reviewed 2026-10-10 from `results/p-inline-bits-20261008.tar.gz`; named run date 2026-10-08. No new execution.

## Scope

Retained p inline bits 20261008 experiment output.
Original experiment context: [2026-10-10-p-inline-asm-rounds.md](../../../docs/history/2026-10-10-p-inline-asm-rounds.md).

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

This is the original diagnostic/reporting output named by the archive. Its selected counts, tool observations and failures are retained in the CSV; no guest success or differential result is inferred from an exit status or verifier processing line.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `p-inline-bits-20261008/inventory.json` | `failure_forms\[0].asm` | .byte 0xf3,0x0f,0xa6,0xd0 |
| `p-inline-bits-20261008/inventory.json` | `failure_forms\[0].constraints` | ={ax},={cx},={si},{di},0,1,2,~{memory},~{dirflag},~{fpsr},~{flags} |
| `p-inline-bits-20261008/inventory.json` | `failure_forms\[0].first_function` | sha256_blocks_phe |
| `p-inline-bits-20261008/inventory.json` | `failure_forms\[0].reason` | MC parse failed |
| `p-inline-bits-20261008/inventory.json` | `failure_forms\[0].sites` | 1 |
| `p-inline-bits-20261008/inventory.json` | `failure_forms\[1].asm` | 1:  .byte 0xf2,0x0f,0x00,0xf7 ;  .pushsection __ex_table, "aM", @progbits, 12  .balign 4  .long (1b) - .  .long (1b) - . .macro extable_type_reg type:req reg:req .set .Lfound, 0 .set .Lregnr, 0 .irp rs,rax,rcx,rdx,rbx,rs |


[Key extract](p-inline-bits-20261008.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 8 regular members; 6 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `7fbc1e53`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
