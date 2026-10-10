# sc-enclosing-source-effects-20261009.tar.gz

Reviewed 2026-10-10 from `results/sc-enclosing-source-effects-20261009.tar.gz`; named run date 2026-10-09. No new execution.

## Scope

Retained sc enclosing source effects 20261009 experiment output.

Recorded invocation/tool observation (`sc-enclosing-source-effects-20261009/static_calls-tests/__SCK__open-rejection.log`):

0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-enclosing-source-effects-20261009/guarded.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-enclosing-source-effects-20261009/static_calls-tests/lowered.bc -disable-output

Static effect audit: 304 scoped unknown writes, zero discarded unknown writes, 170 scoped owners and 43 scoped core effects. It records 36 lowered and 3,514 unresolved indirect calls, 374 bindings, zero newly closed target sets and zero newly admitted functions.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `sc-enclosing-source-effects-20261009/summary.json` | `functions_newly_admitted` | 0 |
| `sc-enclosing-source-effects-20261009/summary.json` | `initial_test_failure` | Existing copy/clear tests expected partial writes to be globally unattributed; assertions now check exact affected fields while keeping sets open. Initial failed log retained. |
| `sc-enclosing-source-effects-20261009/checks.json` | `initial_failures_retained\[0]` | initial-indirect_calls-tests.log |
| `sc-enclosing-source-effects-20261009/checks.json` | `initial_failures_retained\[1]` | initial-indirect_calls-tests.json |
| `sc-enclosing-source-effects-20261009/guarded-run.json` | `elapsed_seconds` | 155.65469964407384 |
| `sc-enclosing-source-effects-20261009/core-members.tsv` | `counts.kind.defined` | 2140 |


[Key extract](sc-enclosing-source-effects-20261009.tar.gz.key.csv): 6,888 rows, 900,310 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 636 regular members; 147 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw retained: 3 extraction limitations. sc-enclosing-source-effects-20261009/before-discovery.json: 118350814 sc-enclosing-source-effects-20261009/guarded-discovery.json: 118432468 Key extract exceeded 900,000 bytes; raw retained. Full limitation fields are in the CSV.

