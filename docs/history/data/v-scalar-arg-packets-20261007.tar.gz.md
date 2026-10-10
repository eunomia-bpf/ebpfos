# v-scalar-arg-packets-20261007.tar.gz

Reviewed 2026-10-10 from `results/v-scalar-arg-packets-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained v scalar arg packets 20261007 experiment output.
Original experiment context: [2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md).

Recorded invocation/tool observation (`v-scalar-arg-packets-20261007/core/after-packet-distinct.log.gz`):

0.	Program arguments: opt-18 -load-pass-plugin=.build/v-bit-count-20261007/packets.so -passes=ebpfos-scalar-arg-packets,verify .build/v-bit-count-20261007/core-11301/types.bc -o .build/v-bit-count-20261007/core-11301/after.bc

This is the original diagnostic/reporting output named by the archive. Its selected counts, tool observations and failures are retained in the CSV; no guest success or differential result is inferred from an exit status or verifier processing line.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `v-scalar-arg-packets-20261007/differential/comparison.json.gz` | `differences` | 0 |
| `v-scalar-arg-packets-20261007/differential-final/comparison.json.gz` | `differences` | 0 |
| `v-scalar-arg-packets-20261007/differential-typed/comparison.json.gz` | `differences` | 0 |
| `v-scalar-arg-packets-20261007/host/ir.log.gz` | `diagnostic` | !33 = !DIDerivedType(tag: DW_TAG_member, name: "result", scope: !27, file: !6, line: 4, baseType: !5, size: 64, offset: 320) |
| `v-scalar-arg-packets-20261007/host/baseline.log.gz` | `diagnostic` | error: <unknown>:0:0: in function seven i64 (i64, i32, i64, i32, i8, i16, i64): stack arguments are not supported |
| `v-scalar-arg-packets-20261007/host/baseline.log.gz` | `diagnostic` | error: tools/componentizer/idioms/fixtures/scalar_arg_packets.c:12:15: in function __v_scalar_driver i32 (ptr): 0x590c88510b50: i64 = GlobalAddress<ptr @seven> 0, tools/componentizer/idioms/fixtures/scalar_arg_packets.c: |


[Key extract](v-scalar-arg-packets-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 176 regular members; 103 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `3f21b98a`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
