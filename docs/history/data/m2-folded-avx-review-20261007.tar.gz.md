# m2-folded-avx-review-20261007.tar.gz

Reviewed 2026-10-10 from `results/m2-folded-avx-review-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained m2 folded avx review 20261007 experiment output.
Original experiment context: [2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md), [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md), [FOLDED-BLAKE-REVIEW.md](../../../experiments/m2-busybox-set/FOLDED-BLAKE-REVIEW.md).

Recorded invocation/tool observation (`m2-folded-avx-review-20261007/review-command.log`):

[

The original SSE private-state control for `blake2s_compress_ssse3` records 1,024 paired cases and zero differences, using a 128-byte state and 256-byte source. Caller contexts remain unmeasured. Separate SSE/AVX stock logs process 14,220/14,363 instructions; no broad SIMD or WK gain is inferred.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `m2-folded-avx-review-20261007/sse/summary.json` | `differences` | 0 |
| `m2-folded-avx-review-20261007/sse/summary.json` | `paired_cases` | 1024 |
| `m2-folded-avx-review-20261007/sse/summary.json` | `numeric_review_cases` | 1024 |
| `m2-folded-avx-review-20261007/sse/native-lift-diagnostic.json` | `differences` | 0 |
| `m2-folded-avx-review-20261007/avx/native-lift-numeric-review.json` | `cases` | 1024 |
| `m2-folded-avx-review-20261007/avx/native-lift-numeric-review.json` | `differences` | 0 |

[Key extract](m2-folded-avx-review-20261007.tar.gz.key.csv): 1,145 rows, 116,407 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 179 regular members; 108 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after analysis and CSV were pushed (commit `2323b85c`); 5,128,192 allocated bytes freed. The historical raw path above identifies the original run; the committed key extract remains available.
