# m2-record-source-replay-20261007.tar.gz

Reviewed 2026-10-10 from `results/m2-record-source-replay-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained m2 record source replay 20261007 experiment output.
Original experiment context: [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md).

Recorded invocation/tool observation (`m2-record-source-replay-20261007/command-2.log`):

buffer_data_page	16

Host source-replay comparison of selected record-field closure bodies and declarations, not a guest run. Its comparison and source table are retained; no whole-image or replaced-ELF identity is inferred.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `m2-record-source-replay-20261007/source-closure.tsv` | `counts.kind.definition` | 2 |
| `m2-record-source-replay-20261007/source-closure.tsv` | `counts.kind.inline_assembly` | 3 |
| `m2-record-source-replay-20261007/source-closure.tsv` | `counts.kind.direct` | 1 |
| `m2-record-source-replay-20261007/source-closure.tsv` | `rows` | 6 |


[Key extract](m2-record-source-replay-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 11 regular members; 6 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `7ffdb3a0`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
