# u-kfifo-compiler-removal-20261007.tar.gz

Reviewed 2026-10-10 from `results/u-kfifo-compiler-removal-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained u kfifo compiler removal 20261007 experiment output.
Original experiment context: [2026-10-06-transitional-removal.md](../../../docs/history/2026-10-06-transitional-removal.md).

Recorded invocation/tool observation (`results/u-kfifo-compiler-removal-20261007/compiler/identity.txt`):

d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea  /workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc

This is the original diagnostic/reporting output named by the archive. Its selected counts, tool observations and failures are retained in the CSV; no guest success or differential result is inferred from an exit status or verifier processing line.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `results/u-kfifo-compiler-removal-20261007/host-loader.log` | `diagnostic` | caller: unsupported relocation in section syscall/ebpfos_dispatch_caller |
| `results/u-kfifo-compiler-removal-20261007/host-loader.log` | `diagnostic` | COMPONENT_CLOSURE_ENTRYPOINTS_HOST_PASS entry_one_helpers=1 entry_two_helpers=2 shared_helper=1 unreachable_excluded=1 fail_closed=1 unused_imports_allowed=1 unresolved_import_rejected=1 |
| `results/u-kfifo-compiler-removal-20261007/host-loader.log` | `diagnostic` | COMPONENT_CLOSURE_ENTRYPOINTS_CHECK_PASS entries=2 helpers=2 object=ONE |
| `results/u-kfifo-compiler-removal-20261007/compiler/summary.tsv` | `rows` | 7 |
| `results/u-kfifo-compiler-removal-20261007/final/original-codegen.log` | `diagnostic` | error: invalid operand in inline asm: 'bsrq $1,${0:q}' at line 1487023 |
| `results/u-kfifo-compiler-removal-20261007/final/original-codegen.log` | `diagnostic` | <inline asm>:1:2: error: invalid register/token name |


[Key extract](u-kfifo-compiler-removal-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 81 regular members; 81 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `375525a9`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
