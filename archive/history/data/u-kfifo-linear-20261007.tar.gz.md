# u-kfifo-linear-20261007.tar.gz

Reviewed 2026-10-10 from `results/u-kfifo-linear-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained u kfifo linear 20261007 experiment output.
Original experiment context: [2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md), [KFIFO-LINEAR-CLOSURES.md](../../archive/experiments/u-imports/KFIFO-LINEAR-CLOSURES.md).

Recorded invocation/tool observation (`u-kfifo-linear-20261007/compiler.log`):

Ubuntu clang version 18.1.3 (1ubuntu1)

The original recorded control covers `__kfifo_init`, `__kfifo_in_r`, `__kfifo_out_r`, `__kfifo_out_peek_r`, `__kfifo_len_r`, `__kfifo_skip_r` and 3 further functions (names in CSV). Its summary records 9 compiled, 9 admitted, 1024 cases, 0 differences. Recorded scope: private caller-owned buffer constructed and consumed by source exports; allocation/ownership transfer/concurrency unproved.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `u-kfifo-linear-20261007/summary.json` | `compiled` | 9 |
| `u-kfifo-linear-20261007/summary.json` | `admitted` | 9 |
| `u-kfifo-linear-20261007/summary.json` | `cases` | 1024 |
| `u-kfifo-linear-20261007/summary.json` | `differences` | 0 |
| `u-kfifo-linear-20261007/audit.tsv` | `rows` | 0 |
| `u-kfifo-linear-20261007/writes.tsv` | `numeric_float_summary.bytes.count` | 18 |


[Key extract](u-kfifo-linear-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 49 regular members; 48 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `3194d179`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
