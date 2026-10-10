# m2-percpu-capacity-round-20261007.tar.gz

Reviewed 2026-10-10 from `results/m2-percpu-capacity-round-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained m2 percpu capacity round 20261007 experiment output.
Original experiment context: [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md).

Recorded invocation/tool observation (`m2-percpu-capacity-round-20261007/source-recheck/command-2.log`):

static_key_false	4

The private `arch_scale_cpu_capacity` control records 1 compiled/admitted function, 2,048 cases and zero result/state differences across eight owned 16-byte instances. It establishes neither live current-CPU/GS state nor migration exclusion, concurrent publication or independent public callers.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `m2-percpu-capacity-round-20261007/summary.json` | `confirmed_closure_complete` | 50 |
| `m2-percpu-capacity-round-20261007/producer/summary.json` | `compiled` | 1 |
| `m2-percpu-capacity-round-20261007/producer/summary.json` | `admitted` | 1 |
| `m2-percpu-capacity-round-20261007/producer/summary.json` | `cases` | 2048 |
| `m2-percpu-capacity-round-20261007/producer/summary.json` | `differences` | 0 |
| `m2-percpu-capacity-round-20261007/summary.json` | `load_rejected` | 805 |


[Key extract](m2-percpu-capacity-round-20261007.tar.gz.key.csv): 4,471 rows, 589,204 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 57 regular members; 50 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw retained: 2 extraction limitations. m2-percpu-capacity-round-20261007/closures.json: 69153216 m2-percpu-capacity-round-20261007/milestone.json: 112552203 Full limitation fields are in the CSV.

