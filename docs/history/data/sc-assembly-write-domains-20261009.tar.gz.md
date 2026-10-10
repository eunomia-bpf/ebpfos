# sc-assembly-write-domains-20261009.tar.gz

Reviewed 2026-10-10 from `results/sc-assembly-write-domains-20261009.tar.gz`; named run date 2026-10-09. No new execution.

## Scope

Retained sc assembly write domains 20261009 experiment output.

Recorded invocation/tool observation (`sc-assembly-write-domains-20261009/static_calls-tests/__SCK__open-rejection.log`):

0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-assembly-write-domains-20261009/guarded.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-assembly-write-domains-20261009/static_calls-tests/lowered.bc -disable-output

Historical assembly-effect scoping: 8 newly scoped writes, 4 core effects, zero newly closed target sets and zero newly admitted functions. The priority report counts known paths to unresolved sites, not gains. Two discovery JSON members exceed 119 MB each and remain unreviewed; the key extract reached its cap. Raw remains retained for these limits.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `sc-assembly-write-domains-20261009/summary.json` | `functions_newly_admitted` | 0 |
| `sc-assembly-write-domains-20261009/summary.json` | `initial_control_failure` | Synthetic module lacked the native x86 target triple. Eligibility correctly refused decoding; corrected module setup, not product refusal. Initial log/source retained. |
| `sc-assembly-write-domains-20261009/priority/summary.json` | `top\[0].site_count` | 28 |
| `sc-assembly-write-domains-20261009/priority/summary.json` | `top\[0].caller_count` | 24 |
| `sc-assembly-write-domains-20261009/priority/summary.json` | `top\[0].target_count` | 5 |
| `sc-assembly-write-domains-20261009/priority/summary.json` | `top\[1].site_count` | 1 |


[Key extract](sc-assembly-write-domains-20261009.tar.gz.key.csv): 7,095 rows, 900,356 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 641 regular members; 151 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw retained: 3 extraction limitations. sc-assembly-write-domains-20261009/before-discovery.json: 119023316 sc-assembly-write-domains-20261009/guarded-discovery.json: 119025886 Key extract exceeded 900,000 bytes; raw retained. Full limitation fields are in the CSV.

