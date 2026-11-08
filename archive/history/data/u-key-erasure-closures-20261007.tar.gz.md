# u-key-erasure-closures-20261007.tar.gz

Reviewed 2026-10-10 from `results/u-key-erasure-closures-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained u key erasure closures 20261007 experiment output.
Original experiment context: [2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md), [2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md), [KEY-ERASURE-CLOSURES.md](../../archive/experiments/u-imports/KEY-ERASURE-CLOSURES.md).

Recorded invocation/tool observation (`u-key-erasure-closures-20261007/compiler.log`):

Ubuntu clang version 18.1.3 (1ubuntu1)

The original recorded control covers `crng_fast_key_erasure`, `chacha_block_generic`, `chacha_permute`. Its summary records 3 compiled, 3 admitted, 1024 cases, 0 differences. Recorded scope: private key rotation and output/state writes, including state-alias output; RNG locking/entropy/ownership unproven.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `u-key-erasure-closures-20261007/summary.json` | `compiled` | 3 |
| `u-key-erasure-closures-20261007/summary.json` | `admitted` | 3 |
| `u-key-erasure-closures-20261007/summary.json` | `cases` | 1024 |
| `u-key-erasure-closures-20261007/summary.json` | `differences` | 0 |
| `u-key-erasure-closures-20261007/state-review.json` | `differences` | 0 |
| `u-key-erasure-closures-20261007/audit.tsv` | `rows` | 0 |


[Key extract](u-key-erasure-closures-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 87 regular members; 87 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw retained for the historical replay/report inputs named by [closure-compilation-attempts.json](../../../experiments/m2-busybox-set/closure-compilation-attempts.json), [closure-controls.json](../../../experiments/m2-busybox-set/closure-controls.json), [closure-outcomes.json](../../../experiments/m2-busybox-set/closure-outcomes.json), [review-key-erasure.py](../../../experiments/m2-busybox-set/review-key-erasure.py). Those tools inspect the original member files; no new replay is being run.
