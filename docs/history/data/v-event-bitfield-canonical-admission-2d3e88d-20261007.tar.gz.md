# v-event-bitfield-canonical-admission-2d3e88d-20261007.tar.gz

Reviewed 2026-10-10 from `results/v-event-bitfield-canonical-admission-2d3e88d-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained v event bitfield canonical admission 2d3e88d 20261007 experiment output.
Original experiment context: [2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md), [TYPE-CLOSURE-EVENTS.md](../../../experiments/v-verifier/TYPE-CLOSURE-EVENTS.md).

Recorded invocation/tool observation (`v-event-bitfield-canonical-admission-2d3e88d-20261007/join-command.txt`):

python3 experiments/m2-busybox-set/closure_evidence.py --archive results/v-event-bitfield-closures-2d3e88d-20261007.tar.gz --canonical-load results/v-event-bitfield-canonical-admission-2d3e88d-20261007 --out results/v-event-bitfield-canonical-admission-2d3e88d-20261007/closure-outcomes.json

This is the original diagnostic/reporting output named by the archive. Its selected counts, tool observations and failures are retained in the CSV; no guest success or differential result is inferred from an exit status or verifier processing line.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `v-event-bitfield-canonical-admission-2d3e88d-20261007/canonical.json` | `count` | 1012 |
| `v-event-bitfield-canonical-admission-2d3e88d-20261007/stock-verifier.log` | `diagnostic` | processed 274 insns (limit 1000000) max_states_per_insn 2 total_states 18 peak_states 18 mark_read 0 |
| `v-event-bitfield-canonical-admission-2d3e88d-20261007/closure-outcomes.json` | `results\[0].compiled_source_functions\[0]` | rb_event_length |
| `v-event-bitfield-canonical-admission-2d3e88d-20261007/closure-outcomes.json` | `results\[0].compiled_source_functions\[1]` | ring_buffer_event_length |
| `v-event-bitfield-canonical-admission-2d3e88d-20261007/closure-outcomes.json` | `results\[0].admitted_source_functions\[0]` | rb_event_length |
| `v-event-bitfield-canonical-admission-2d3e88d-20261007/closure-outcomes.json` | `results\[0].admitted_source_functions\[1]` | ring_buffer_event_length |


[Key extract](v-event-bitfield-canonical-admission-2d3e88d-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 15 regular members; 11 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `722c3463`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
