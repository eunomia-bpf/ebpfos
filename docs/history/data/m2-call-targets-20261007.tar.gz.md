# m2-call-targets-20261007.tar.gz

Reviewed 2026-10-10 from `results/m2-call-targets-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained m2 call targets 20261007 experiment output.
Original experiment context: [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md), [CALL-TARGETS.md](../../../experiments/m2-busybox-set/CALL-TARGETS.md), [README.md](../../../tools/componentizer/idioms/README.md).

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

The read-only known-target analysis closes 4 formerly indirect sites in 4 functions; 3,464 sites in 2,192 functions remain unresolved. It gains zero structurally closed image roots and generates no dispatch or admitted code.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `m2-call-targets-20261007/canonical.json` | `count` | 1012 |
| `m2-call-targets-20261007/CALL-TARGETS.md` | `diagnostic` | **4 formerly indirect sites in 4 functions have complete statically known target sets.** 3464 sites in 2192 functions remain unresolved. 0 configured-image roots gain a structurally closed graph (all known target alterna |
| `m2-call-targets-20261007/CALL-TARGETS.md` | `diagnostic` | This C++ LLVM pass only measures. It does not generate dispatch, change instructions, classify a direct BPF call, bind native code, or prove call context/ABI/admission. Target sets contain **all** PHI/select alternatives |
| `m2-call-targets-20261007/CALL-TARGETS.md` | `diagnostic` | The existing headline and conditional idiom coverage use the original conservative graph. This supplementary known-target graph expands candidate dependencies without assigning an unknown callee an empty idiom set or pro |

[Key extract](m2-call-targets-20261007.tar.gz.key.csv): 112 rows, 12,103 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 11 regular members; 7 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

DA removed the raw after the analysis and CSV were pushed (recorded publication `e29c0cba`); the shared inventory records 176,128 allocated bytes freed. The historical raw path above identifies the original run; the committed key extract remains available.

