# v-wide-integers-20261008.tar.gz

Reviewed 2026-10-10 from `results/v-wide-integers-20261008.tar.gz`; named run date 2026-10-08. No new execution.

## Scope

Retained v wide integers 20261008 experiment output.
Original experiment context: [2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md).

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

Host wide-integer controls record 60,000 paired product cases and 188,400 shift cases with zero differences, two checked words and zero BPF libcalls across six functions. These are compiler diagnostics, not stock admission or KVM execution.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `v-wide-integers-20261008/host-shifts/summary.json` | `differences` | 0 |
| `v-wide-integers-20261008/host-shifts/summary.json` | `host_paired_cases` | 60000 |
| `v-wide-integers-20261008/host-shifts/summary.json` | `host_paired_shift_cases` | 188400 |
| `v-wide-integers-20261008/core-diagnostic/result.json` | `compiled` | True |
| `v-wide-integers-20261008/differential-shifts/comparison.json` | `differences` | 0 |
| `v-wide-integers-20261008/differential-carries/comparison.json` | `differences` | 0 |


[Key extract](v-wide-integers-20261008.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 80 regular members; 59 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `047570db`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
