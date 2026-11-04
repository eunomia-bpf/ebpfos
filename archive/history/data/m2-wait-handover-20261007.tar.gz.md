# m2-wait-handover-20261007.tar.gz

Reviewed 2026-10-10 from `results/m2-wait-handover-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained m2 wait handover 20261007 experiment output.
Original experiment context: [2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md), [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md), [WAIT-HANDOVER.md](../../../experiments/m2-busybox-set/WAIT-HANDOVER.md).

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

Retained historical wait-handover analysis and tests. The frozen switching obligation list is unchanged; this archival record claims no new runtime, KVM switch, whole-call drain or migration proof.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `m2-wait-handover-20261007/audit.json` | `confirmed_closure_complete` | 70 |
| `m2-wait-handover-20261007/audit.json` | `differences` | 0 |
| `m2-wait-handover-20261007/audit.json` | `paired_cases` | 63552 |
| `m2-wait-handover-20261007/input.json` | `configured_admitted` | 70 |
| `m2-wait-handover-20261007/operations.json` | `\[4].scoped_admitted_members\[0]` | time64_to_tm |
| `m2-wait-handover-20261007/operations.json` | `\[4].blocking_idiom_candidates.reference_count` | 2 |


[Key extract](m2-wait-handover-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 34 regular members; 14 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `2b3952cf`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
