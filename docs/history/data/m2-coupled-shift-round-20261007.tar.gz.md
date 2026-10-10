# m2-coupled-shift-round-20261007.tar.gz

Reviewed 2026-10-10 from `results/m2-coupled-shift-round-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained m2 coupled shift round 20261007 experiment output.
Original experiment context: [2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md), [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md), [COUPLED-SHIFTS.md](../../../experiments/m2-busybox-set/COUPLED-SHIFTS.md).

Recorded invocation/tool observation (`m2-coupled-shift-round-20261007/producer/compiler.log`):

Ubuntu clang version 18.1.3 (1ubuntu1)

The original source control covers `__bitmap_shift_left`, `__bitmap_shift_right`, `__bitmap_complement`: 3 compiled, 3 admitted, 1024 cases and 0 recorded differences. Recorded scope: private integer-buffer loops and tail writes; shared authority and arbitrary sizes unproven.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `m2-coupled-shift-round-20261007/summary.json` | `confirmed_closure_complete` | 70 |
| `m2-coupled-shift-round-20261007/producer/summary.json` | `compiled` | 3 |
| `m2-coupled-shift-round-20261007/producer/summary.json` | `admitted` | 3 |
| `m2-coupled-shift-round-20261007/producer/summary.json` | `cases` | 1024 |
| `m2-coupled-shift-round-20261007/producer/summary.json` | `differences` | 0 |
| `m2-coupled-shift-round-20261007/summary.json` | `load_rejected` | 805 |

[Key extract](m2-coupled-shift-round-20261007.tar.gz.key.csv): 4,882 rows, 595,034 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 73 regular members; 62 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw retained: 3 extraction limitations. m2-coupled-shift-round-20261007/census.json: 135814219 m2-coupled-shift-round-20261007/closures.json: 69133788 m2-coupled-shift-round-20261007/milestone.json: 112589245 Full limitation fields are in the CSV.

