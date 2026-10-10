# m2-declared-default-round-trip-20261007.tar.gz

Reviewed 2026-10-10 from `results/m2-declared-default-round-trip-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained m2 declared default round trip 20261007 experiment output.
Original experiment context: [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md), [README.md](../../../tools/componentizer/migrate/README.md).

Recorded invocation/tool observation (`m2-declared-default-round-trip-20261007/compiler.log`):

Ubuntu clang version 18.1.3 (1ubuntu1)

Private-allocation forward/current-state/reverse-projection prerequisite: 768 paired cases, 40 post-state words, zero differences, 320 successful projections and 448 invalid inputs. It records retained-state changes and full allocation checks before mutation; kernel-headline gain and switching proofs remain zero.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `m2-declared-default-round-trip-20261007/summary.json` | `differences` | 0 |
| `m2-declared-default-round-trip-20261007/summary.json` | `paired_cases` | 768 |
| `m2-declared-default-round-trip-20261007/summary.json` | `invalid_input_cases` | 448 |
| `m2-declared-default-round-trip-20261007/bpf-stock-verifier.log` | `diagnostic` | processed 220616 insns (limit 1000000) max_states_per_insn 12 total_states 8193 peak_states 258 mark_read 0 |
| `m2-declared-default-round-trip-20261007/canonical-stock-verifier.log` | `diagnostic` | processed 220616 insns (limit 1000000) max_states_per_insn 12 total_states 8193 peak_states 258 mark_read 0 |

[Key extract](m2-declared-default-round-trip-20261007.tar.gz.key.csv): 390 rows, 40,683 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 52 regular members; 33 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after analysis and CSV were pushed (commit `2323b85c`); 4,857,856 allocated bytes freed. The historical raw path above identifies the original run; the committed key extract remains available.
