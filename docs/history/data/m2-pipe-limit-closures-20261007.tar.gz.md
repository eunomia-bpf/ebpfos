# m2-pipe-limit-closures-20261007.tar.gz

Reviewed 2026-10-10 from `results/m2-pipe-limit-closures-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained m2 pipe limit closures 20261007 experiment output.
Original experiment context: [2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md), [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md), [PIPE-LIMITS.md](../../../experiments/m2-busybox-set/PIPE-LIMITS.md).

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

The original recorded control covers `too_many_pipe_buffers_soft`, `too_many_pipe_buffers_hard`. Its summary records 2 compiled, 2 admitted, 2048 cases, 0 differences. Recorded scope: Private compiled caller and linked source globals; no concurrency, arbitrary caller, complete subsystem or switching claim.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `m2-pipe-limit-closures-20261007/summary.json` | `compiled` | 2 |
| `m2-pipe-limit-closures-20261007/summary.json` | `admitted` | 2 |
| `m2-pipe-limit-closures-20261007/summary.json` | `cases` | 2048 |
| `m2-pipe-limit-closures-20261007/summary.json` | `differences` | 0 |
| `m2-pipe-limit-closures-20261007/summary.json` | `state_differences` | 0 |
| `m2-pipe-limit-closures-20261007/final-closure.tsv` | `counts.kind.definition` | 3 |


[Key extract](m2-pipe-limit-closures-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 54 regular members; 34 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `cbdec426`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
