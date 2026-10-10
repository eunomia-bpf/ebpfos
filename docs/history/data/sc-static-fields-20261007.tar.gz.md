# sc-static-fields-20261007.tar.gz

Reviewed 2026-10-10 from `results/sc-static-fields-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained sc static fields 20261007 experiment output.
Original experiment context: [2026-10-10-sc-static-calls-rounds.md](../../../docs/history/2026-10-10-sc-static-calls-rounds.md), [CLOSURE-TEST.md](../../../experiments/sc-static-calls/CLOSURE-TEST.md), [INDIRECT-MEASUREMENT.md](../../../experiments/sc-static-calls/INDIRECT-MEASUREMENT.md).

Recorded invocation/tool observation (`sc-static-fields-20261007/controls/__SCK__open-rejection.log`):

0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-static-fields-20261007/static_calls.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-static-fields-20261007/controls/lowered.bc -disable-output

This is the original diagnostic/reporting output named by the archive. Its selected counts, tool observations and failures are retained in the CSV; no guest success or differential result is inferred from an exit status or verifier processing line.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `sc-static-fields-20261007/controls.log` | `diagnostic` | M2 graph retains both dependencies and an open target edge; product closure extraction: pass |
| `sc-static-fields-20261007/controls.log` | `diagnostic` | Typed lowering, permitted target selection, unpermitted/open refusals: pass |
| `sc-static-fields-20261007/controls.log` | `diagnostic` | Read-only discovery, both select targets, prototype, callers, updates, open parameter: pass |
| `sc-static-fields-20261007/controls.log` | `diagnostic` | Field initializers/stores/arguments retained; distinct fields/objects separated; mutable selection refused: pass |
| `sc-static-fields-20261007/controls/fields.json` | `update_site_count` | 2 |
| `sc-static-fields-20261007/controls/discovery.json` | `update_site_count` | 2 |


[Key extract](sc-static-fields-20261007.tar.gz.key.csv): 2,423 rows, 306,475 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 50 regular members; 21 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw retained: 2 extraction limitations. sc-static-fields-20261007/discovery.json: 229519253 sc-static-fields-20261007/lowered-census.json: 143624644 Full limitation fields are in the CSV.

