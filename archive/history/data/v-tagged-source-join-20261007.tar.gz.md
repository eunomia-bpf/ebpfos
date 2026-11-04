# v-tagged-source-join-20261007.tar.gz

Reviewed 2026-10-10 from `results/v-tagged-source-join-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained v tagged source join 20261007 experiment output.
Original experiment context: [2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md), [TYPE-CLOSURE-TAGS.md](../../../experiments/v-verifier/TYPE-CLOSURE-TAGS.md).

Recorded invocation/tool observation (`v-tagged-source-join-20261007/source-btf-recheck/command-2.log`):

folio	256

Recorded analysis scope: Only these selected source bodies and fixture declarations; the replaced ELF is not re-pinned. No new execution or admission is claimed.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `v-tagged-source-join-20261007/closure-outcomes.json` | `results\[0].compiled_source_functions\[0]` | folio_anon_vma |
| `v-tagged-source-join-20261007/closure-outcomes.json` | `results\[0].compiled_source_functions\[1]` | folio_mapping |
| `v-tagged-source-join-20261007/closure-outcomes.json` | `results\[0].admitted_source_functions\[0]` | folio_anon_vma |
| `v-tagged-source-join-20261007/closure-outcomes.json` | `results\[0].admitted_source_functions\[1]` | folio_mapping |
| `v-tagged-source-join-20261007/closure-outcomes.json` | `results\[0].paired_cases` | 64 |
| `v-tagged-source-join-20261007/closure-outcomes.json` | `results\[0].paired_cases_per_function_index.0` | 32 |


[Key extract](v-tagged-source-join-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 17 regular members; 9 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `8bc235a3`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
