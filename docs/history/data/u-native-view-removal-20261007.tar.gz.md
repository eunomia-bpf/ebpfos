# u-native-view-removal-20261007.tar.gz

Reviewed 2026-10-10 from `results/u-native-view-removal-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained u native view removal 20261007 experiment output.
Original experiment context: [2026-10-06-transitional-removal.md](../../../docs/history/2026-10-06-transitional-removal.md), [TYPE-ANALYSIS-HOST.md](../../../experiments/v-verifier/TYPE-ANALYSIS-HOST.md).

Recorded invocation/tool observation (`u-native-view-removal-20261007/compiler-identity.log`):

COMMAND ['clang', '--version']

This is the original diagnostic/reporting output named by the archive. Its selected counts, tool observations and failures are retained in the CSV; no guest success or differential result is inferred from an exit status or verifier processing line.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `u-native-view-removal-20261007/runtime-model.log` | `diagnostic` | COMPONENT_RUNTIME_CONTROL_PASS calls=100000 mixed=0 rollback=1 stateless=1 epoch_gap=1 partial_export_released=1 resume_failure=1 partial_quiesce_reopened=1 candidate_abort=6 |
| `u-native-view-removal-20261007/source-return.log` | `diagnostic` | actual struct-pointer call result carried once; executable instructions, attributes, guards and stores unchanged; idempotent; null, union and scalar returns excluded |
| `u-native-view-removal-20261007/source-return.log` | `diagnostic` | control \[{'call_parameters': 4, 'container_relations': 0, 'field_accesses': 1, 'global_storage_roots': 0, 'import_prototypes': 0, 'integer_pointer_values': 0, 'koperation_pointer_results': 0, 'loop_pointer_values': 0, ' |
| `u-native-view-removal-20261007/source-return.log` | `diagnostic` | typed \[{'call_parameters': 4, 'container_relations': 0, 'field_accesses': 1, 'global_storage_roots': 0, 'import_prototypes': 0, 'integer_pointer_values': 0, 'koperation_pointer_results': 0, 'loop_pointer_values': 0, 'po |
| `u-native-view-removal-20261007/source-return.log` | `diagnostic` | ordinary O2 inlining retains caller-scoped view; read-only candidates leave IR unchanged; 2000 host source comparisons and null guards PASS; no KVM/admission claim |
| `u-native-view-removal-20261007/elf-entrypoints.log` | `diagnostic` | caller: unsupported relocation in section syscall/ebpfos_dispatch_caller |


[Key extract](u-native-view-removal-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 25 regular members; 25 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `375525a9`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
