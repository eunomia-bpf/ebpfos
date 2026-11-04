# v-closure-diagnostics-20261007.tar.gz

Reviewed 2026-10-10 from `results/v-closure-diagnostics-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained v closure diagnostics 20261007 experiment output.
Original experiment context: [2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md), [TYPE-CLOSURE-RCU-DEPENDENCIES.md](../../../experiments/v-verifier/TYPE-CLOSURE-RCU-DEPENDENCIES.md).

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

This is the original diagnostic/reporting output named by the archive. Its selected counts, tool observations and failures are retained in the CSV; no guest success or differential result is inferred from an exit status or verifier processing line.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `v-closure-diagnostics-20261007/rcu.log` | `diagnostic` | external source dependency: __SCT__tp_func_percpu_alloc_percpu_fail |
| `v-closure-diagnostics-20261007/rcu.log` | `diagnostic` | closure needs indirect-call resolution in __traceiter_percpu_alloc_percpu_fail |
| `v-closure-diagnostics-20261007/rcu.tsv` | `counts.kind.definition` | 5067 |
| `v-closure-diagnostics-20261007/rcu.tsv` | `counts.kind.inline_assembly` | 11752 |
| `v-closure-diagnostics-20261007/rcu.tsv` | `counts.kind.direct` | 18930 |
| `v-closure-diagnostics-20261007/rcu.tsv` | `rows` | 35749 |


[Key extract](v-closure-diagnostics-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 133 regular members; 122 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `8dec38bc`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
