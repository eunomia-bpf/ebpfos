# v-dynptr-views-2d3e88d-20261007-returned-access-control.tar.gz

Reviewed 2026-10-10 from `results/v-dynptr-views-2d3e88d-20261007-returned-access-control.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained v dynptr views 2d3e88d 20261007 returned access control experiment output.
Original experiment context: [2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md), [2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md), [TYPE-CLOSURE-DYNPTR.md](../../../experiments/v-verifier/TYPE-CLOSURE-DYNPTR.md).

Recorded invocation/tool observation (`v-dynptr-views-2d3e88d-20261007-returned-access-control/compiler.log`):

Ubuntu clang version 18.1.3 (1ubuntu1)

Failed returned-access control: four compiled, zero admitted, zero running, 2,048 native cases and zero paired cases. A native oracle result does not establish BPF execution or differential success.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `v-dynptr-views-2d3e88d-20261007-returned-access-control/summary.json` | `compiled` | 4 |
| `v-dynptr-views-2d3e88d-20261007-returned-access-control/summary.json` | `admitted` | 0 |
| `v-dynptr-views-2d3e88d-20261007-returned-access-control/summary.json` | `native_cases` | 2048 |
| `v-dynptr-views-2d3e88d-20261007-returned-access-control/summary.json` | `paired_cases` | 0 |
| `v-dynptr-views-2d3e88d-20261007-returned-access-control/summary.json` | `failure` | R0 unbounded memory access, make sure to bounds check any such access |
| `v-dynptr-views-2d3e88d-20261007-returned-access-control/bpf-kvm.log` | `diagnostic` | libbpf: prog 'dynptr_view_driver': BPF program load failed: -EACCES |


[Key extract](v-dynptr-views-2d3e88d-20261007-returned-access-control.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 50 regular members; 30 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `cbdec426`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
