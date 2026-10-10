# sc-field-effects-20261007.tar.gz

Reviewed 2026-10-10 from `results/sc-field-effects-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained sc field effects 20261007 experiment output.
Original experiment context: [2026-10-10-sc-static-calls-rounds.md](../../../docs/history/2026-10-10-sc-static-calls-rounds.md), [FIELD-EFFECTS.md](../../../experiments/sc-static-calls/FIELD-EFFECTS.md).

Recorded invocation/tool observation (`sc-field-effects-20261007/static-controls/__SCK__open-rejection.log`):

0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-field-effects-20261007/pass.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-field-effects-20261007/static-controls/lowered.bc -disable-output

This is the original diagnostic/reporting output named by the archive. Its selected counts, tool observations and failures are retained in the CSV; no guest success or differential result is inferred from an exit status or verifier processing line.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `sc-field-effects-20261007/controls.log` | `diagnostic` | Read-only discovery; nominal fields; two/single target sets; null; open parameter and erased-store refusals: pass |
| `sc-field-effects-20261007/controls.log` | `diagnostic` | Direct dispatch/singleton; both target closures; erased writes/address observation left unresolved: pass |
| `sc-field-effects-20261007/controls-final.log` | `diagnostic` | Read-only discovery; nominal fields; two/single target sets; null; open parameter and erased-store refusals: pass |
| `sc-field-effects-20261007/controls-final.log` | `diagnostic` | Direct dispatch/singleton; both target closures; erased writes/address observation left unresolved: pass |
| `sc-field-effects-20261007/static-controls.log` | `diagnostic` | M2 graph retains both dependencies and an open target edge; product closure extraction: pass |
| `sc-field-effects-20261007/static-controls.log` | `diagnostic` | Typed lowering, permitted target selection, unpermitted/open refusals: pass |


[Key extract](sc-field-effects-20261007.tar.gz.key.csv): 7,755 rows, 901,254 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 447 regular members; 207 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw retained: 12 extraction limitations. sc-field-effects-20261007/producer-census.json: 143665713 sc-field-effects-20261007/census-final.json: 143665713 sc-field-effects-20261007/static-discovery-final.json: 311190345 Full limitation fields are in the CSV.

