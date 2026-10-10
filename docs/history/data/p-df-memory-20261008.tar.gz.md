# p-df-memory-20261008.tar.gz

Reviewed 2026-10-10 from `results/p-df-memory-20261008.tar.gz`; named run date 2026-10-08. No new execution.

## Scope

Retained p df memory 20261008 experiment output.
Original experiment context: [2026-10-08-assembly-batch-before-short-report.md](../../../docs/history/2026-10-08-assembly-batch-before-short-report.md), [2026-10-10-p-inline-asm-rounds.md](../../../docs/history/2026-10-10-p-inline-asm-rounds.md).

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

This is the original diagnostic/reporting output named by the archive. Its selected counts, tool observations and failures are retained in the CSV; no guest success or differential result is inferred from an exit status or verifier processing line.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `p-memory-rmw-20261008/trace-whole.log` | `diagnostic` | P_ASM_IRQ_REGION	bpf_selem_unlink_nofail	2 |
| `p-memory-rmw-20261008/trace-whole.log` | `diagnostic` | P_MEMCPY_LOOP	trace_event_raw_event_bpf_xdp_link_attach_failed |
| `p-memory-rmw-20261008/trace-whole.log` | `diagnostic` | P_MEMCPY_LOOP	perf_trace_bpf_xdp_link_attach_failed |
| `p-memory-rmw-20261008/initial-whole.log` | `diagnostic` | P_ASM_IRQ_REGION	bpf_selem_unlink_nofail	2 |
| `p-memory-rmw-20261008/initial-whole.log` | `diagnostic` | P_MEMCPY_LOOP	trace_event_raw_event_bpf_xdp_link_attach_failed |
| `p-memory-rmw-20261008/initial-whole.log` | `diagnostic` | P_MEMCPY_LOOP	perf_trace_bpf_xdp_link_attach_failed |


[Key extract](p-df-memory-20261008.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 2,645 regular members; 316 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `7ffdb3a0`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
