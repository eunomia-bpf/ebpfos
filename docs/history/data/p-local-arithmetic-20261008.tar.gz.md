# p-local-arithmetic-20261008.tar.gz

Reviewed 2026-10-10 from `results/p-local-arithmetic-20261008.tar.gz`; named run date 2026-10-08. No new execution.

## Scope

Retained p local arithmetic 20261008 experiment output.
Original experiment context: [2026-10-08-assembly-batch-before-short-report.md](../../../docs/history/2026-10-08-assembly-batch-before-short-report.md), [2026-10-10-p-inline-asm-rounds.md](../../../docs/history/2026-10-10-p-inline-asm-rounds.md).

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

The original scoped compiler report records 120 selected, 21 lifted, 52 unavailable. These are this diagnostic set, not whole-image WK counts. Admission was explicitly not measured.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `p-local-arithmetic-20261008/cli-report.json` | `failure_clusters.call requires a linked scalar C register ABI` | 1 |
| `p-local-arithmetic-20261008/cli-report.json` | `failure_clusters.exception recovery required at offset 13: type/data 3, fixup section .text offset 192` | 4 |
| `p-local-arithmetic-20261008/cli-report.json` | `failure_clusters.exception recovery required at offset 15: type/data 3, fixup section .text offset 30` | 1 |
| `p-local-arithmetic-20261008/cli-report.json` | `failure_clusters.exception recovery required at offset 15: type/data 3, fixup section .text offset 89` | 1 |
| `p-local-arithmetic-20261008/cli-report.json` | `failure_clusters.exception recovery required at offset 16: type/data 3, fixup section .text offset 102` | 1 |
| `p-local-arithmetic-20261008/cli-report.json` | `failure_clusters.exception recovery required at offset 20: type/data 3, fixup section .text offset 192` | 4 |


[Key extract](p-local-arithmetic-20261008.tar.gz.key.csv): 10,081 rows, 901,032 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 826 regular members; 67 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw retained: 5 extraction limitations. Key extract exceeded 900,000 bytes; raw retained. p-local-arithmetic-20261008/compiler-source/componentizer/migrate/rules.tsv: column meanings unknown; row count includes the first positional record. p-local-arithmetic-20261008/compiler-source/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: column meanings unknown; row count includes the first positional record. Full limitation fields are in the CSV.

