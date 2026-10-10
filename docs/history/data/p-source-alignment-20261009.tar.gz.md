# p-source-alignment-20261009.tar.gz

Reviewed 2026-10-10 from `results/p-source-alignment-20261009.tar.gz`; named run date 2026-10-09. No new execution.

## Scope

Retained p source alignment 20261009 experiment output.

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

This is the original diagnostic/reporting output named by the archive. Its selected counts, tool observations and failures are retained in the CSV; no guest success or differential result is inferred from an exit status or verifier processing line.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `p-source-alignment-20261009/prefix-summary.json.gz` | `differences` | 0 |
| `p-source-alignment-20261009/build.log` | `diagnostic` | .build/p-source-alignment/probe.cpp:13:18: error: cannot use incomplete type 'llvm::Module' as a range |
| `p-source-alignment-20261009/build.log` | `diagnostic` | .build/p-source-alignment/probe.cpp:25:106: error: member access into incomplete type 'llvm::Module' |
| `p-source-alignment-20261009/build.log` | `diagnostic` | /usr/bin/../lib/gcc/x86_64-linux-gnu/13/../../../../include/c++/13/bits/unique_ptr.h:97:16: error: invalid application of 'sizeof' to an incomplete type 'llvm::Module' |
| `p-source-alignment-20261009/full-image.log` | `diagnostic` | P_ASM_IRQ_REGION	bpf_selem_unlink_nofail	2 |
| `p-source-alignment-20261009/full-image.log` | `diagnostic` | P_MEMCPY_LOOP	trace_event_raw_event_bpf_xdp_link_attach_failed |


[Key extract](p-source-alignment-20261009.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 33 regular members; 28 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `8fa66de6`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
