# m2-code-copy-census-20261007.tar.gz

Reviewed 2026-10-10 from `results/m2-code-copy-census-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained m2 code copy census 20261007 experiment output.
Original experiment context: [2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md), [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md), [LOCAL-LAYOUTS.md](../../../experiments/m2-busybox-set/LOCAL-LAYOUTS.md).

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

This historical read-only grouping uses 20,965 original LLVM bodies and 2,084 edge records. The saved partition describes ftrace-visible BusyBox calls, with 7 unmapped calls and zero parse failures; it is neither all-call coverage nor a verified component package.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `m2-code-copy-census-20261007/edges.tsv` | `rows` | 2084 |
| `m2-code-copy-census-20261007/PARTITION.md` | `diagnostic` | Pin `20261006-2d3e88d9f`; 20,965 original LLVM bodies. **Analysis grouping, not a verified component package.** No native binding or code generation. |
| `m2-code-copy-census-20261007/PARTITION.md` | `diagnostic` | The C++ structure pass recovers each function’s original debug compilation unit, the callback tables and their declared members, stores/atomic stores/assembly outputs and IR instruction size. Each configured source compi |
| `m2-code-copy-census-20261007/PARTITION.md` | `diagnostic` | Unmapped trace calls: 7; parse failures: 0. Merges: 0. This is the share of ftrace-visible calls on the recorded BusyBox workload, not all calls: inlined bodies, notrace code and unrecorded callers are outside it. It is  |
| `m2-code-copy-census-20261007/PARTITION.md` | `diagnostic` | Initializer leaf byte offsets follow LLVM struct/array layouts. Direct function aliases and acyclic PHI/select alternatives retain named targets, but unknown/cyclic alternatives never become complete. NULL assignments to |
| `m2-code-copy-census-20261007/canonical.json` | `count` | 1012 |

[Key extract](m2-code-copy-census-20261007.tar.gz.key.csv): 190 rows, 22,950 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 31 regular members; 23 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw retained: 3 extraction limitations. m2-code-copy-census-20261007/fields.json: 77901759 m2-code-copy-census-20261007/partition.json: 55499566 m2-code-copy-census-20261007/edges.tsv: column meanings unknown; row count includes the first positional record. Full limitation fields are in the CSV.

