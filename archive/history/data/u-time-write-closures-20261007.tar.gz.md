# u-time-write-closures-20261007.tar.gz

Reviewed 2026-10-10 from `results/u-time-write-closures-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained u time write closures 20261007 experiment output.
Original experiment context: [2026-10-06-transitional-removal.md](../../../docs/history/2026-10-06-transitional-removal.md), [2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md), [TIME-WRITE-CLOSURES.md](../../archive/experiments/u-imports/TIME-WRITE-CLOSURES.md).

Recorded invocation/tool observation (`u-time-write-closures-20261007/compiler.log`):

Ubuntu clang version 18.1.3 (1ubuntu1)

The original recorded control covers `set_normalized_timespec64`, `time64_to_tm`. Its summary records 2 compiled, 2 admitted, 1024 cases, 0 differences. Recorded scope: private source-layout fixtures in caller context; shared-object authority unproven.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `u-time-write-closures-20261007/summary.json` | `compiled` | 2 |
| `u-time-write-closures-20261007/summary.json` | `admitted` | 2 |
| `u-time-write-closures-20261007/summary.json` | `cases` | 1024 |
| `u-time-write-closures-20261007/summary.json` | `differences` | 0 |
| `u-time-write-closures-20261007/audit.tsv` | `rows` | 0 |
| `u-time-write-closures-20261007/driver.log` | `diagnostic` | {"functions": \["set_normalized_timespec64", "time64_to_tm"], "pilot": "timewrites", "compiled": 2, "admitted": 2, "running": 2, "cases": 1024, "differences": 0, "external_source_implementations": 0, "source_scalar_field |


[Key extract](u-time-write-closures-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 47 regular members; 47 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `a5188d6c`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
