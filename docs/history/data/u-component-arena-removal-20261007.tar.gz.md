# u-component-arena-removal-20261007.tar.gz

Reviewed 2026-10-10 from `results/u-component-arena-removal-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained u component arena removal 20261007 experiment output.
Original experiment context: [2026-10-06-transitional-removal.md](../../../docs/history/2026-10-06-transitional-removal.md).

Recorded invocation/tool observation (`u-component-arena-removal-20261007/upstream-wrapper-version.log`):

v1.31

Historical removal audit: 19 deleted code paths, five archived reports, 146 host tests and zero new KVM runs or cleanup admission gain. The summary repeats an earlier 29/21,462 headline; it is not current WK evidence.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `u-component-arena-removal-20261007/summary.json` | `btf_expected_failures` | 2 |
| `u-component-arena-removal-20261007/summary.json` | `u_compiled` | 17 |
| `u-component-arena-removal-20261007/summary.json` | `u_admitted` | 17 |
| `u-component-arena-removal-20261007/array-host.log` | `diagnostic` | ERROR: test_native_extent_and_genuine_members (__main__.ArrayStorage.test_native_extent_and_genuine_members) |
| `u-component-arena-removal-20261007/array-host.log` | `diagnostic` | FAILED (errors=1) |
| `u-component-arena-removal-20261007/host-build.log` | `diagnostic` | caller: unsupported relocation in section syscall/ebpfos_dispatch_caller |


[Key extract](u-component-arena-removal-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 21 regular members; 21 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `375525a9`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
