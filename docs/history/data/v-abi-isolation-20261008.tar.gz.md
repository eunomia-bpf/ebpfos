# v-abi-isolation-20261008.tar.gz

Reviewed 2026-10-10 from `results/v-abi-isolation-20261008.tar.gz`; named run date 2026-10-08. No new execution.

## Scope

Retained v abi isolation 20261008 experiment output.
Original experiment context: [2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md).

Recorded invocation/tool observation (`v-abi-isolation-20261008/existing/ir.log`):

!2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !12, splitDebugInlining: false, nameTableKind: None)

Host contract controls explicitly decline stock admission claims. The CSV keeps each named control cohort, included/excluded shapes and byte/instruction-preservation observations separate. These checks do not establish KVM execution or admission of the source exports.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `v-abi-isolation-20261008/host/summary.json` | `identified_width_mismatch_untouched` | True |
| `v-abi-isolation-20261008/existing/summary.json` | `typed_linker_refuses_tail_width_and_extension_mismatches` | True |
| `v-abi-isolation-20261008/collision-differential/comparison.json` | `differences` | 0 |
| `v-abi-isolation-20261008/existing/ir.log` | `diagnostic` | !33 = !DIDerivedType(tag: DW_TAG_member, name: "result", scope: !27, file: !6, line: 4, baseType: !5, size: 64, offset: 320) |
| `v-abi-isolation-20261008/host/ipa-ir.log` | `diagnostic` | !119 = !DIDerivedType(tag: DW_TAG_member, name: "result", scope: !113, file: !7, line: 5, baseType: !6, size: 64, offset: 320) |
| `v-abi-isolation-20261008/host/fixed-ir.log` | `diagnostic` | !31 = !DIDerivedType(tag: DW_TAG_member, name: "result", scope: !25, file: !7, line: 5, baseType: !6, size: 64, offset: 320) |


[Key extract](v-abi-isolation-20261008.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 151 regular members; 94 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `3194d179`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
