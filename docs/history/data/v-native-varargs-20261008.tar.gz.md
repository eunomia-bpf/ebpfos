# v-native-varargs-20261008.tar.gz

Reviewed 2026-10-10 from `results/v-native-varargs-20261008.tar.gz`; named run date 2026-10-08. No new execution.

## Scope

Retained v native varargs 20261008 experiment output.
Original experiment context: [2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md).

Recorded invocation/tool observation (`v-varargs-20261008/host-product2/twice-ir.log`):

!2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !9, splitDebugInlining: false, nameTableKind: None)

Host varargs controls explicitly decline stock admission. A separate barrier-SSA cohort records 200,000 host pairs and zero differences, with stock admission and KVM execution false. ABI shape observations and the barrier cohort remain separate in the CSV.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `v-varargs-20261008/barrier-ssa2/summary.json` | `differences` | 0 |
| `v-varargs-20261008/barrier-ssa2/summary.json` | `host_paired_cases` | 200000 |
| `v-varargs-20261008/differential-ssa2/comparison.json` | `differences` | 0 |
| `v-varargs-20261008/differential-product2/comparison.json` | `differences` | 0 |
| `v-varargs-20261008/before-kvm.log` | `diagnostic` | libbpf: prog '__v_scalar_driver': BPF program load failed: -EACCES |
| `v-varargs-20261008/before-kvm.log` | `diagnostic` | libbpf: prog '__v_scalar_driver': failed to load: -EACCES |


[Key extract](v-native-varargs-20261008.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 148 regular members; 91 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `047570db`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
