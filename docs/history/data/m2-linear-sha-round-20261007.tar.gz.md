# m2-linear-sha-round-20261007.tar.gz

Reviewed 2026-10-10 from `results/m2-linear-sha-round-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained m2 linear sha round 20261007 experiment output.
Original experiment context: [2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md), [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md), [IDIOMS.md](../../../experiments/m2-busybox-set/IDIOMS.md).

Recorded invocation/tool observation (`m2-linear-sha-round-20261007/linear/u-kfifo-linear-20261007/compiler.log`):

Ubuntu clang version 18.1.3 (1ubuntu1)

The original private FIFO/linear-out control covers 9 admitted functions and 1,024 matching cases. The private `sha256_ni_transform` control records 1,024 paired cases and zero differences, with original caller contexts unmeasured. The 101 closed-root count is a historical join.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `m2-linear-sha-round-20261007/summary.json` | `confirmed_closure_complete` | 101 |
| `m2-linear-sha-round-20261007/linear/u-kfifo-linear-20261007/summary.json` | `compiled` | 9 |
| `m2-linear-sha-round-20261007/linear/u-kfifo-linear-20261007/summary.json` | `admitted` | 9 |
| `m2-linear-sha-round-20261007/linear/u-kfifo-linear-20261007/summary.json` | `cases` | 1024 |
| `m2-linear-sha-round-20261007/linear/u-kfifo-linear-20261007/summary.json` | `differences` | 0 |
| `m2-linear-sha-round-20261007/sha/p-asm-sha-ni-exact-20261007/summary.json` | `differences` | 0 |

[Key extract](m2-linear-sha-round-20261007.tar.gz.key.csv): 7,321 rows, 901,365 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 704 regular members; 362 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw retained: 4 extraction limitations. m2-linear-sha-round-20261007/census.json: 135814219 m2-linear-sha-round-20261007/closures.json: 189026098 m2-linear-sha-round-20261007/compiled-census.json: 144696523 Full limitation fields are in the CSV.

