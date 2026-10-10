# p-mc-configured-20261008T233556Z.tar.gz

Reviewed 2026-10-10 from `results/p-mc-configured-20261008T233556Z.tar.gz`; named run date 2026-10-08T23:35:56Z. No new execution.

## Scope

Retained p mc configured 20261008T233556Z experiment output.

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

This is the original diagnostic/reporting output named by the archive. Its selected counts, tool observations and failures are retained in the CSV; no guest success or differential result is inferred from an exit status or verifier processing line.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `p-mc-configured-20261008T233556Z/summary.json.gz` | `compiled` | 14464 |
| `p-mc-configured-20261008T233556Z/summary.json.gz` | `admitted` | 2491 |
| `p-mc-configured-20261008T233556Z/early-stock.json.gz` | `admitted` | 625 |
| `p-mc-configured-20261008T233556Z/inline-mc.json` | `failure_forms\[0].asm` | .byte 0xf3,0x0f,0xa6,0xd0 |
| `p-mc-configured-20261008T233556Z/inline-mc.json` | `failure_forms\[0].constraints` | ={ax},={cx},={si},{di},0,1,2,~{memory},~{dirflag},~{fpsr},~{flags} |
| `p-mc-configured-20261008T233556Z/inline-mc.json` | `failure_forms\[0].first_function` | sha256_blocks_phe |


[Key extract](p-mc-configured-20261008T233556Z.tar.gz.key.csv): 3,909 rows, 900,674 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 678 regular members; 17 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw retained: 5 extraction limitations. p-mc-configured-20261008T233556Z/auxiliary-functions.jsonl.gz: decompressed text exceeds 2000000 bytes p-mc-configured-20261008T233556Z/function-debug-names.tsv.gz: unknown header; first row retained as data. p-mc-configured-20261008T233556Z/functions.tsv.gz: decompressed text exceeds 2000000 bytes Full limitation fields are in the CSV.

