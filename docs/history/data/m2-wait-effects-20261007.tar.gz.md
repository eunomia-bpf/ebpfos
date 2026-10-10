# m2-wait-effects-20261007.tar.gz

Reviewed 2026-10-10 from `results/m2-wait-effects-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained m2 wait effects 20261007 experiment output.
Original experiment context: [2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md), [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md), [WAIT-EFFECTS.md](../../../experiments/m2-busybox-set/WAIT-EFFECTS.md).

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

Historical static wait-effect analysis, not a newly implemented handover. Its saved dependencies and effect observations are compiler-analysis facts; they establish neither an abstract-state-preserving restart nor execution under switching.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `m2-wait-effects-20261007/initial-import-error.log` | `diagnostic` | test_wait_effects (unittest.loader._FailedTest.test_wait_effects) ... ERROR |
| `m2-wait-effects-20261007/initial-import-error.log` | `diagnostic` | ERROR: test_wait_effects (unittest.loader._FailedTest.test_wait_effects) |
| `m2-wait-effects-20261007/initial-import-error.log` | `diagnostic` | ImportError: Failed to import test module: test_wait_effects |
| `m2-wait-effects-20261007/initial-import-error.log` | `diagnostic` | SyntaxError: invalid syntax. Perhaps you forgot a comma? |
| `m2-wait-effects-20261007/initial-import-error.log` | `diagnostic` | FAILED (errors=1) |
| `m2-wait-effects-20261007/initial-fixture-error.log` | `diagnostic` | opt-18: tools/componentizer/idioms/wait-effects-fixture.ll:61:1: error: unable to create block named 'entry' |


[Key extract](m2-wait-effects-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 25 regular members; 19 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `2d208465`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
