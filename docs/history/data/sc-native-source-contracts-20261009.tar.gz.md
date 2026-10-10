# sc-native-source-contracts-20261009.tar.gz

Reviewed 2026-10-10 from `results/sc-native-source-contracts-20261009.tar.gz`; named run date 2026-10-09. No new execution.

## Scope

Retained sc native source contracts 20261009 experiment output.

Recorded invocation/tool observation (`sc-native-source-contracts-20261009/static-tests/__SCK__open-rejection.log`):

0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-native-source-contracts-20261009/guarded.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-native-source-contracts-20261009/static-tests/lowered.bc -disable-output

Static effect comparison records 452 removed effects and 0 added effects. Indirect calls lowered: 36; unresolved indirect calls: 3514; static bindings: 374. Newly closed target/call sets and newly admitted functions are zero. Effect-count changes are not admission gains.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `sc-native-source-contracts-20261009/summary.json` | `functions_newly_admitted` | 0 |
| `sc-native-source-contracts-20261009/summary.json` | `initial_failures` | Diagnostic omitted an LLVM operator header; initial plugin compilation used DenseMap.emplace instead of try_emplace; corrected logs retained |
| `sc-native-source-contracts-20261009/guarded-run.json` | `elapsed_seconds` | 173.4773764051497 |
| `sc-native-source-contracts-20261009/static-tests.log` | `diagnostic` | Typed lowering, permitted target selection, unpermitted/open refusals: pass |
| `sc-native-source-contracts-20261009/static-tests.log` | `diagnostic` | Read-only discovery, both select targets, prototype, callers, updates, open parameter: pass |
| `sc-native-source-contracts-20261009/static-tests.log` | `diagnostic` | Field initializers/stores/arguments retained; distinct fields/objects separated; mutable selection refused: pass |


[Key extract](sc-native-source-contracts-20261009.tar.gz.key.csv): 7,188 rows, 900,343 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 632 regular members; 144 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw retained: 3 extraction limitations. sc-native-source-contracts-20261009/before-discovery.json: 118505295 sc-native-source-contracts-20261009/guarded-discovery.json: 118350814 Key extract exceeded 900,000 bytes; raw retained. Full limitation fields are in the CSV.

