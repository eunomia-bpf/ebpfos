# m2-pointer-layout-census-20261007.tar.gz

Reviewed 2026-10-10 from `results/m2-pointer-layout-census-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained m2 pointer layout census 20261007 experiment output.
Original experiment context: [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md).

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

Retained historical pointer/layout analysis, not a new census or an admission result. Its saved edge columns describe caller, callee and observed trace-call count; no runtime pointer authority or switching proof follows.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|


[Key extract](m2-pointer-layout-census-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 26 regular members; 21 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Table review

[Saved edges](m2-pointer-layout-census-20261007.tar.gz.edges.csv) retains the original headerless caller/callee/trace-call table, including its first data record. The archived `partition-check.py` parses each trace line into callee and caller, increments `found[caller, callee]`, then writes those names and the count in that order. The key extract records the schema source and aggregates. These are observations from the historical trace, not current call rates, stock admission or a new census.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `7e486770`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
