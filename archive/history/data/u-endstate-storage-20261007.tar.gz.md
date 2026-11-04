# u-endstate-storage-20261007.tar.gz

Reviewed 2026-10-10 from `results/u-endstate-storage-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained u endstate storage 20261007 experiment output.
Original experiment context: [2026-10-06-transitional-removal.md](../../../docs/history/2026-10-06-transitional-removal.md).

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

This is the original diagnostic/reporting output named by the archive. Its selected counts, tool observations and failures are retained in the CSV; no guest success or differential result is inferred from an exit status or verifier processing line.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `u-endstate-storage-20261007/link-test.log` | `diagnostic` | LK_LINK_HOST_PASS 20000 compiled calls; BPF codegen; no KVM claim |
| `u-endstate-storage-20261007/types-test.log` | `diagnostic` | {"call_parameters": 13, "container_relations": 1, "field_accesses": 9, "global_storage_roots": 0, "import_prototypes": 0, "integer_pointer_values": 5, "koperation_pointer_results": 0, "loop_pointer_values": 0, "pointer_v |
| `u-endstate-storage-20261007/storage-test.log` | `diagnostic` | precise PASS {'call_parameters': 0, 'container_relations': 0, 'field_accesses': 5, 'global_storage_roots': 3, 'import_prototypes': 0, 'integer_pointer_values': 2, 'koperation_pointer_results': 0, 'loop_pointer_values': 0 |
| `u-endstate-storage-20261007/storage-test.log` | `diagnostic` | forward PASS {'call_parameters': 0, 'container_relations': 0, 'field_accesses': 5, 'global_storage_roots': 3, 'import_prototypes': 0, 'integer_pointer_values': 2, 'koperation_pointer_results': 0, 'loop_pointer_values': 0 |
| `u-endstate-storage-20261007/storage-test.log` | `diagnostic` | integer_expression PASS {'call_parameters': 0, 'container_relations': 0, 'field_accesses': 5, 'global_storage_roots': 3, 'import_prototypes': 0, 'integer_pointer_values': 2, 'koperation_pointer_results': 0, 'loop_pointer |
| `u-endstate-storage-20261007/storage-test.log` | `diagnostic` | missing PASS {'call_parameters': 0, 'container_relations': 0, 'field_accesses': 1, 'global_storage_roots': 1, 'import_prototypes': 0, 'integer_pointer_values': 0, 'koperation_pointer_results': 0, 'loop_pointer_values': 0 |


[Key extract](u-endstate-storage-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 5 regular members; 5 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `657c72ed`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
