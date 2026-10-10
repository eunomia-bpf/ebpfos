# v-rcu-callback-lists-scalar-20261007.tar.gz

Reviewed 2026-10-10 from `results/v-rcu-callback-lists-scalar-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained v rcu callback lists scalar 20261007 experiment output.
Original experiment context: [2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md), [TYPE-CLOSURE-RCU-CALLBACK-LISTS.md](../../../experiments/v-verifier/TYPE-CLOSURE-RCU-CALLBACK-LISTS.md).

Recorded invocation/tool observation (`v-rcu-callback-lists-scalar-20261007/compiler.log`):

Ubuntu clang version 18.1.3 (1ubuntu1)

The original recorded control covers `rcu_cblist_init`, `rcu_cblist_enqueue`, `rcu_cblist_flush_enqueue`, `rcu_cblist_dequeue`. Its summary records 4 compiled, 4 admitted, 2048 cases, 0 differences.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `v-rcu-callback-lists-scalar-20261007/summary.json` | `compiled` | 4 |
| `v-rcu-callback-lists-scalar-20261007/summary.json` | `admitted` | 4 |
| `v-rcu-callback-lists-scalar-20261007/summary.json` | `cases` | 2048 |
| `v-rcu-callback-lists-scalar-20261007/summary.json` | `differences` | 0 |
| `v-rcu-callback-lists-scalar-20261007/summary.json` | `state_differences` | 0 |
| `v-rcu-callback-lists-scalar-20261007/per-function.json` | `\[0].cases` | 2048 |


[Key extract](v-rcu-callback-lists-scalar-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 55 regular members; 34 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Table review

The linked CSV preserves the explicit `containing_function`, `inlined_source` and `instructions` header, named data cells and original lines. The earlier unknown-schema hold came from the reader vocabulary. This describes saved inline provenance, not new Linux coverage, source equivalence or a fresh stock verdict.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `5266bb2d`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
