# v-tree-next-library-inline-2d3e88d-20261007.tar.gz

Reviewed 2026-10-10 from `results/v-tree-next-library-inline-2d3e88d-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained v tree next library inline 2d3e88d 20261007 experiment output.
Original experiment context: [2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md), [2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md), [TYPE-CLOSURE-PRIVATE-PARENTS.md](../../../experiments/v-verifier/TYPE-CLOSURE-PRIVATE-PARENTS.md).

Recorded invocation/tool observation (`v-tree-next-library-inline-2d3e88d-20261007/compiler.log`):

Ubuntu clang version 18.1.3 (1ubuntu1)

This is the original diagnostic/reporting output named by the archive. Its selected counts, tool observations and failures are retained in the CSV; no guest success or differential result is inferred from an exit status or verifier processing line.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `v-tree-next-library-inline-2d3e88d-20261007/bpf-kvm.log` | `diagnostic` | libbpf: prog 'tree_closure_driver': BPF program load failed: -EACCES |
| `v-tree-next-library-inline-2d3e88d-20261007/bpf-kvm.log` | `diagnostic` | libbpf: prog 'tree_closure_driver': failed to load: -EACCES |
| `v-tree-next-library-inline-2d3e88d-20261007/bpf-kvm.log` | `diagnostic` | libbpf: failed to load object '/closure.o' |
| `v-tree-next-library-inline-2d3e88d-20261007/outcome.json` | `compiled_complete_source_closures` | 1 |
| `v-tree-next-library-inline-2d3e88d-20261007/outcome.json` | `admitted_closures` | 0 |
| `v-tree-next-library-inline-2d3e88d-20261007/outcome.json` | `native_cases` | 256 |


[Key extract](v-tree-next-library-inline-2d3e88d-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 60 regular members; 35 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Table review

The linked CSV preserves the explicit `containing_function`, `inlined_source` and `instructions` header, named data cells and original lines. The earlier unknown-schema hold came from the reader vocabulary. This describes saved inline provenance, not new Linux coverage, source equivalence or a fresh stock verdict.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `1a5b3f1f`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
