# m2-inline-source-round-20261007.tar.gz

Reviewed 2026-10-10 from `results/m2-inline-source-round-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained m2 inline source round 20261007 experiment output.
Original experiment context: [2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md), [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md), [INLINE-ROOT-CLOSURES.md](../../../experiments/m2-busybox-set/INLINE-ROOT-CLOSURES.md).

Recorded invocation/tool observation (`m2-inline-source-round-20261007/replay-x86-missing-table.log`):

0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/m2-source-closure/inline-replay/x86.so -passes=p-x86-lower,verify /workspaces/repository/results/m2-inline-source-round-20261007/sections.bc -o /workspaces/repository/results/m2-inline-source-round-20261007/lifted.bc

The original normalized/saturating by-value control covers three timespec functions: 3 admitted, 1,024 cases, zero differences. The saved map-context control compiled 3 but admitted none, with no differential result; both attempts are retained.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `m2-inline-source-round-20261007/summary.json` | `confirmed_closure_complete` | 77 |
| `m2-inline-source-round-20261007/u-recorded/summary.json` | `compiled` | 3 |
| `m2-inline-source-round-20261007/u-recorded/summary.json` | `admitted` | 3 |
| `m2-inline-source-round-20261007/u-recorded/summary.json` | `cases` | 1024 |
| `m2-inline-source-round-20261007/u-recorded/summary.json` | `differences` | 0 |
| `m2-inline-source-round-20261007/u-map-control/summary.json` | `compiled` | 3 |

[Key extract](m2-inline-source-round-20261007.tar.gz.key.csv): 7,166 rows, 901,757 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 225 regular members; 151 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw retained: 7 extraction limitations. m2-inline-source-round-20261007/census.json: 135814219 m2-inline-source-round-20261007/closures.json: 186416363 m2-inline-source-round-20261007/compiled-census.json: 144675184 Full limitation fields are in the CSV.

