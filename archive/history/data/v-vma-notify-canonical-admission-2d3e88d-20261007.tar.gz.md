# v-vma-notify-canonical-admission-2d3e88d-20261007.tar.gz

Reviewed 2026-10-10 from `results/v-vma-notify-canonical-admission-2d3e88d-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained v vma notify canonical admission 2d3e88d 20261007 experiment output.
Original experiment context: [2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md), [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md), [TYPE-CLOSURE-VMA-NOTIFY.md](../../../experiments/v-verifier/TYPE-CLOSURE-VMA-NOTIFY.md).

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

This is the original diagnostic/reporting output named by the archive. Its selected counts, tool observations and failures are retained in the CSV; no guest success or differential result is inferred from an exit status or verifier processing line.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `v-vma-notify-canonical-admission-2d3e88d-20261007/canonical.json` | `count` | 1012 |
| `v-vma-notify-canonical-admission-2d3e88d-20261007/stock-verifier.log` | `diagnostic` | processed 1563 insns (limit 1000000) max_states_per_insn 6 total_states 116 peak_states 115 mark_read 0 |
| `v-vma-notify-canonical-admission-2d3e88d-20261007/joined-outcomes.json` | `results\[0].compiled_source_functions\[0]` | vma_fs_can_writeback |
| `v-vma-notify-canonical-admission-2d3e88d-20261007/joined-outcomes.json` | `results\[0].compiled_source_functions\[1]` | vma_needs_dirty_tracking |
| `v-vma-notify-canonical-admission-2d3e88d-20261007/joined-outcomes.json` | `results\[0].compiled_source_functions\[2]` | vma_wants_writenotify |
| `v-vma-notify-canonical-admission-2d3e88d-20261007/joined-outcomes.json` | `results\[0].admitted_source_functions\[0]` | vma_fs_can_writeback |


[Key extract](v-vma-notify-canonical-admission-2d3e88d-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 10 regular members; 7 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `722c3463`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
