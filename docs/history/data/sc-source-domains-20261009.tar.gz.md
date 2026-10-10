# sc-source-domains-20261009.tar.gz

Reviewed 2026-10-10 from `results/sc-source-domains-20261009.tar.gz`; named run date 2026-10-09. No new execution.

## Scope

Retained sc source domains 20261009 experiment output.

Recorded invocation/tool observation (`sc-source-domains-20261009/mixed-dependency.log.gz`):

0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/results/sc-source-domains-20261009/guarded.so -load-pass-plugin=/workspaces/repository/results/sc-source-domains-20261009/kop-bindings.so -load-pass-plugin=/workspaces/repository/results/sc-source-domains-20261009/asm-files.so -passes=ebpfos-koperation-bindings,ebpfos-asm-file-batch,ebpfos-static-call-lower,ebpfos-indirect-lower,ebpfos-indirect-discovery,verify -disable-output /workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc

Static effect comparison records 395 removed effects and 8 added effects. Indirect calls lowered: 36; unresolved indirect calls: 3514; static bindings: 374. Newly closed target/call sets and newly admitted functions are zero. Effect-count changes are not admission gains.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `sc-source-domains-20261009/summary.json` | `functions_newly_admitted` | 0 |
| `sc-source-domains-20261009/summary.json` | `initial_failures` | Mixed-generation dependency plugin ABI aborted before SC analysis; compiler controls initially lacked a BTF record pointer and debug compile unit, plus one local identifier collision; corrected and retained |
| `sc-source-domains-20261009/guarded-run.json` | `elapsed_seconds` | 151.99906500056386 |
| `sc-source-domains-20261009/static-tests.log` | `diagnostic` | Typed lowering, permitted target selection, unpermitted/open refusals: pass |
| `sc-source-domains-20261009/static-tests.log` | `diagnostic` | Read-only discovery, both select targets, prototype, callers, updates, open parameter: pass |
| `sc-source-domains-20261009/static-tests.log` | `diagnostic` | Field initializers/stores/arguments retained; distinct fields/objects separated; mutable selection refused: pass |


[Key extract](sc-source-domains-20261009.tar.gz.key.csv): 7,796 rows, 900,316 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 638 regular members; 150 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw retained: 3 extraction limitations. sc-source-domains-20261009/before-discovery.json: 118463348 sc-source-domains-20261009/guarded-discovery.json: 118505295 Key extract exceeded 900,000 bytes; raw retained. Full limitation fields are in the CSV.

