# v-page-address-type-controls-2d3e88d-20261007.tar.gz

Reviewed 2026-10-10 from `results/v-page-address-type-controls-2d3e88d-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained v page address type controls 2d3e88d 20261007 experiment output.
Original experiment context: [2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md), [2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md), [TYPE-CLOSURE-PAGE-ADDRESS.md](../../../experiments/v-verifier/TYPE-CLOSURE-PAGE-ADDRESS.md).

Recorded invocation/tool observation (`v-page-address-type-controls-2d3e88d-20261007/v-page-address-equality-2d3e88d-20261007/transfer-private-tag-facts.log`):

0.	Program arguments: opt-18 -load-pass-plugin /workspaces/repository/.build/v-type-closures/pointer_low_bits.so -passes=ebpfos-private-tag-facts,dce,verify /workspaces/repository/.build/v-type-closures/before-private-tag-facts.bc -o /workspaces/repository/.build/v-type-closures/final.bc

Host-only regression diagnostic; the summary explicitly declines a KVM execution claim. 256 host inputs, 2560 scalar observations, 0 differences, 6 excluded controls.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `v-page-address-type-controls-2d3e88d-20261007/v-private-argument-equality-unit-20261007/summary.json` | `differences` | 0 |
| `v-page-address-type-controls-2d3e88d-20261007/v-private-argument-equality-abi-unit-fixed-20261007/summary.json` | `differences` | 0 |
| `v-page-address-type-controls-2d3e88d-20261007/v-private-tag-base-unit-20261007/private-unit-summary.json` | `cases` | 254 |
| `v-page-address-type-controls-2d3e88d-20261007/v-private-tag-base-unit-20261007/private-unit-summary.json` | `differences` | 0 |
| `v-page-address-type-controls-2d3e88d-20261007/v-multiple-tag-mask-unit-20261007/private-unit-summary.json` | `cases` | 254 |
| `v-page-address-type-controls-2d3e88d-20261007/v-multiple-tag-mask-unit-20261007/private-unit-summary.json` | `differences` | 0 |


[Key extract](v-page-address-type-controls-2d3e88d-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 247 regular members; 130 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `98bb4e37`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
