# u-fentry-removal-20261007.tar.gz

Reviewed 2026-10-10 from `results/u-fentry-removal-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained u fentry removal 20261007 experiment output.
Original experiment context: [2026-10-06-transitional-removal.md](../../../docs/history/2026-10-06-transitional-removal.md).

Recorded invocation/tool observation (`results/u-fentry-removal-20261007/counter-regression/compiler.log`):

Ubuntu clang version 18.1.3 (1ubuntu1)

The original recorded control covers `__file_ref_put`, `__file_ref_put_badval`. Its summary records 2 compiled, 2 admitted, 1024 cases, 0 differences. Recorded scope: private counter protocol only; ownership/destruction/concurrency unproven.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `results/u-fentry-removal-20261007/counter-regression/summary.json` | `compiled` | 2 |
| `results/u-fentry-removal-20261007/counter-regression/summary.json` | `admitted` | 2 |
| `results/u-fentry-removal-20261007/counter-regression/summary.json` | `cases` | 1024 |
| `results/u-fentry-removal-20261007/counter-regression/summary.json` | `differences` | 0 |
| `results/u-fentry-removal-20261007/counter-run.log` | `diagnostic` | {"functions": \["__file_ref_put", "__file_ref_put_badval"], "pilot": "counters", "compiled": 2, "admitted": 2, "running": 2, "cases": 1024, "differences": 0, "external_source_implementations": 0, "source_scalar_fields":  |
| `results/u-fentry-removal-20261007/entries-host.log` | `diagnostic` | caller: unsupported relocation in section syscall/ebpfos_dispatch_caller |


[Key extract](u-fentry-removal-20261007.tar.gz.key.csv): 461 rows, 59,216 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 37 regular members; 36 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after analysis and CSV were pushed (commit `4d1587c8`); 4,362,240 allocated bytes freed. The historical raw path above identifies the original run; the committed key extract remains available.
