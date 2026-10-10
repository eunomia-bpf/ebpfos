# m2-local-layouts-20261007.tar.gz

Reviewed 2026-10-10 from `results/m2-local-layouts-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained m2 local layouts 20261007 experiment output.
Original experiment context: [2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md), [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md), [LOCAL-LAYOUTS.md](../../../experiments/m2-busybox-set/LOCAL-LAYOUTS.md).

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

The historical layout inventory records 10,399 aggregate variables, 3,663 mapped and 6,736 unresolved, across 2,156 mapped functions. Debug storage may be fragmented, undefined or optimized out; pointer authority, complete updates, admission and switching remain unproven.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `m2-local-layouts-20261007/summary.json` | `mapped_function_count` | 2156 |
| `m2-local-layouts-20261007/summary.json` | `additional_required_function_count` | 1907 |
| `m2-local-layouts-20261007/build.log` | `diagnostic` | tools/componentizer/idioms/local_layouts.cpp:107:27: error: cannot use incomplete type 'llvm::Module' as a range |
| `m2-local-layouts-20261007/build.log` | `diagnostic` | /usr/bin/../lib/gcc/x86_64-linux-gnu/13/../../../../include/c++/13/bits/unique_ptr.h:97:16: error: invalid application of 'sizeof' to an incomplete type 'llvm::Module' |
| `m2-local-layouts-20261007/canonical.json` | `count` | 1012 |
| `m2-local-layouts-20261007/build-final.log` | `diagnostic` | tools/componentizer/idioms/local_layouts.cpp:119:27: error: cannot use incomplete type 'llvm::Module' as a range |

[Key extract](m2-local-layouts-20261007.tar.gz.key.csv): 114 rows, 13,520 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 24 regular members; 19 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after analysis and CSV were pushed (commit `2323b85c`); 188,416 allocated bytes freed. The historical raw path above identifies the original run; the committed key extract remains available.
