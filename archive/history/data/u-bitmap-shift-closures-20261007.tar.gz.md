# u-bitmap-shift-closures-20261007.tar.gz

Reviewed 2026-10-10 from `results/u-bitmap-shift-closures-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained u bitmap shift closures 20261007 experiment output.
Original experiment context: [2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md), [2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md), [BITMAP-SHIFT-CLOSURES.md](../../archive/experiments/u-imports/BITMAP-SHIFT-CLOSURES.md).

Recorded invocation/tool observation (`u-bitmap-shift-closures-20261007/compiler.log`):

Ubuntu clang version 18.1.3 (1ubuntu1)

The failed composed private-buffer pilot compiled three functions but admitted and ran none. Its 1,024 native oracle cases produced zero differential pairs; differences are unknown, not zero. No source-body admission or idiom coverage follows.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `u-bitmap-shift-closures-20261007/summary.json` | `compiled` | 3 |
| `u-bitmap-shift-closures-20261007/summary.json` | `admitted` | 0 |
| `u-bitmap-shift-closures-20261007/summary.json` | `differences` | None |
| `u-bitmap-shift-closures-20261007/summary.json` | `compiled_before_memory_loops` | 0 |
| `u-bitmap-shift-closures-20261007/summary.json` | `native_oracle_cases` | 1024 |
| `u-bitmap-shift-closures-20261007/summary.json` | `first_stock_failure` | original __bitmap_shift_right word-loop read: value_size=144 off=144 size=8 |


[Key extract](u-bitmap-shift-closures-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 77 regular members; 66 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `8bc235a3`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
