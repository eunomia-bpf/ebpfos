# u-context-diagnostic-20261007.tar.gz

Reviewed 2026-10-10 from `results/u-context-diagnostic-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained u context diagnostic 20261007 experiment output.
Original experiment context: [2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md), [CONTEXT-DIAGNOSTIC.md](../../archive/experiments/u-imports/CONTEXT-DIAGNOSTIC.md).

Recorded invocation/tool observation (`u-context-diagnostic-20261007/commands.txt`):

clang++-18 -O2 -fPIC -shared $(llvm-config-18 --cxxflags) -std=c++17 tools/componentizer/imports/entry_context.cpp $(llvm-config-18 --ldflags --system-libs --libs core passes) -Wl,-z,defs -o .build/u-context-diagnostic/before.so

This is the original diagnostic/reporting output named by the archive. Its selected counts, tool observations and failures are retained in the CSV; no guest success or differential result is inferred from an exit status or verifier processing line.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `u-context-diagnostic-20261007/summary.json` | `u_scoped_source_counts.compiled` | 41 |
| `u-context-diagnostic-20261007/summary.json` | `u_scoped_source_counts.admitted` | 41 |
| `u-context-diagnostic-20261007/summary.json` | `u_scoped_source_counts.running` | 41 |
| `u-context-diagnostic-20261007/summary.json` | `u_scoped_source_counts.delta` | 0 |
| `u-context-diagnostic-20261007/summary.json` | `m2_published_headline.admitted` | 59 |
| `u-context-diagnostic-20261007/commands.txt` | `diagnostic` | opt-18 -load-pass-plugin=.build/u-context-diagnostic/before.so -passes=u-entry-context,verify .build/u-context-diagnostic/source.bc -o .build/u-context-diagnostic/source-before.bc |


[Key extract](u-context-diagnostic-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 17 regular members; 14 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `375525a9`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
