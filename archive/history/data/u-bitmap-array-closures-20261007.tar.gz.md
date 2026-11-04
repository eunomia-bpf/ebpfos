# u-bitmap-array-closures-20261007.tar.gz

Reviewed 2026-10-10 from `results/u-bitmap-array-closures-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained u bitmap array closures 20261007 experiment output.
Original experiment context: [2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md), [2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md), [BITMAP-ARRAYS.md](../../../experiments/m2-busybox-set/BITMAP-ARRAYS.md).

Recorded invocation/tool observation (`u-bitmap-array-closures-20261007/compiler.log`):

Ubuntu clang version 18.1.3 (1ubuntu1)

The original recorded control covers `bitmap_from_arr32`, `bitmap_to_arr32`, `__bitmap_complement`. Its summary records 3 compiled, 3 admitted, 1024 cases, 0 differences. Recorded scope: private integer-buffer loops and tail writes; shared authority and arbitrary sizes unproven.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `u-bitmap-array-closures-20261007/summary.json` | `compiled` | 3 |
| `u-bitmap-array-closures-20261007/summary.json` | `admitted` | 3 |
| `u-bitmap-array-closures-20261007/summary.json` | `cases` | 1024 |
| `u-bitmap-array-closures-20261007/summary.json` | `differences` | 0 |
| `u-bitmap-array-closures-20261007/audit.tsv` | `rows` | 0 |
| `u-bitmap-array-closures-20261007/writes.tsv` | `numeric_float_summary.bytes.count` | 7 |


[Key extract](u-bitmap-array-closures-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 101 regular members; 101 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `5b71d8e9`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
