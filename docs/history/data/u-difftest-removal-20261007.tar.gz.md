# u-difftest-removal-20261007.tar.gz

Reviewed 2026-10-10 from `results/u-difftest-removal-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained u difftest removal 20261007 experiment output.
Original experiment context: [2026-10-06-transitional-removal.md](../../../docs/history/2026-10-06-transitional-removal.md), [STATUS.md](../../../tools/difftest/STATUS.md).

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

This is the original diagnostic/reporting output named by the archive. Its selected counts, tool observations and failures are retained in the CSV; no guest success or differential result is inferred from an exit status or verifier processing line.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `results/u-difftest-removal-20261007/host-controls.log` | `diagnostic` | DIFTTEST_PASS pipe linux vs linux: 0 divergences ops=400 seed=7 out=.build/u-endstate-difftest/control/pipe-self |
| `results/u-difftest-removal-20261007/host-controls.log` | `diagnostic` | DIVERGENCE line 1 |
| `results/u-difftest-removal-20261007/host-controls.log` | `diagnostic` | DIFTTEST_PASS eventfd linux vs linux: 0 divergences ops=400 seed=7 out=.build/u-endstate-difftest/control/eventfd-self |
| `results/u-difftest-removal-20261007/host-controls.log` | `diagnostic` | DIVERGENCE line 5 |
| `results/u-difftest-removal-20261007/host-controls.log` | `diagnostic` | DIFTTEST_PASS block linux vs linux: 0 divergences ops=400 seed=7 out=.build/u-endstate-difftest/control/block-self |
| `results/u-difftest-removal-20261007/host-controls.log` | `diagnostic` | DIVERGENCE line 14494 |


[Key extract](u-difftest-removal-20261007.tar.gz.key.csv): 15 rows, 2,046 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 2 regular members; 1 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after analysis and CSV were pushed (commit `4d1587c8`); 1,028,096 allocated bytes freed. The historical raw path above identifies the original run; the committed key extract remains available.
