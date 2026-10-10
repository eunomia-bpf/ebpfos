# u-takeover-fixture-removal-20261007.tar.gz

Reviewed 2026-10-10 from `results/u-takeover-fixture-removal-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained u takeover fixture removal 20261007 experiment output.
Original experiment context: [2026-10-06-transitional-removal.md](../../../docs/history/2026-10-06-transitional-removal.md).

Recorded invocation/tool observation (`u-takeover-fixture-removal-20261007/identity.log`):

Ubuntu clang version 18.1.3 (1ubuntu1)

This is the original diagnostic/reporting output named by the archive. Its selected counts, tool observations and failures are retained in the CSV; no guest success or differential result is inferred from an exit status or verifier processing line.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `u-takeover-fixture-removal-20261007/runtime.log` | `diagnostic` | COMPONENT_RUNTIME_CONTROL_PASS calls=100000 mixed=0 rollback=1 stateless=1 epoch_gap=1 partial_export_released=1 resume_failure=1 partial_quiesce_reopened=1 candidate_abort=6 |
| `u-takeover-fixture-removal-20261007/metadata.log` | `diagnostic` | COMPONENT_CALL_METADATA_FIXTURE_PASS descriptors=3 |
| `u-takeover-fixture-removal-20261007/metadata.log` | `diagnostic` | COMPONENT_CALL_METADATA_FIXTURE_PASS descriptors=2 |
| `u-takeover-fixture-removal-20261007/unit-types.log` | `diagnostic` | LK_UNIT_TYPES_HOST_PASS equivalent Clang byval and per-function units merged; 20 host result cases; incompatible fields/packing/size refused; KVM unmeasured |
| `u-takeover-fixture-removal-20261007/entrypoints.log` | `diagnostic` | caller: unsupported relocation in section syscall/ebpfos_dispatch_caller |
| `u-takeover-fixture-removal-20261007/entrypoints.log` | `diagnostic` | COMPONENT_CLOSURE_ENTRYPOINTS_HOST_PASS entry_one_helpers=1 entry_two_helpers=2 shared_helper=1 unreachable_excluded=1 fail_closed=1 unused_imports_allowed=1 unresolved_import_rejected=1 |


[Key extract](u-takeover-fixture-removal-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 13 regular members; 13 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `657c72ed`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
