# p-inline-queries-20261008.tar.gz

Reviewed 2026-10-10 from `results/p-inline-queries-20261008.tar.gz`; named run date 2026-10-08. No new execution.

## Scope

Retained p inline queries 20261008 experiment output.
Original experiment context: [2026-10-10-p-inline-asm-rounds.md](../../../docs/history/2026-10-10-p-inline-asm-rounds.md).

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

The static comparison records unhandled sites changing from 15,287 to 15,256, 31 bound ordered-timestamp sites and native-assembly owners changing from 5,609 to 5,587. Site/owner counts are not independently admitted function counts.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `p-inline-queries-20261008/wk.log` | `diagnostic` | KVM batch complete; admitted 7 |
| `p-inline-queries-20261008/wk.log` | `diagnostic` | {"scope": "all emitted assembly definitions; not a whole-image headline", "lifted": 21, "compiled": 19, "admitted": 7, "wk_build": "/workspaces/repository/.build/p-asm-queries-wk", "tools_rebuilt": true, "assembly_archiv |
| `p-inline-queries-20261008/kvm.log` | `diagnostic` | if 'ASM_RC=0' not in text:raise RuntimeError(f'{mode} failed: {path}') |
| `p-inline-queries-20261008/kvm.log` | `diagnostic` | RuntimeError: bpf failed: /workspaces/repository/results/p-inline-queries-kvm-20261008/bpf-kvm.log |
| `p-inline-queries-20261008/controls.log` | `diagnostic` | FAIL: test_mc_implicit_register_queries_and_configured_timestamp_alternatives (__main__.InlineConstraints.test_mc_implicit_register_queries_and_configured_timestamp_alternatives) |
| `p-inline-queries-20261008/controls.log` | `diagnostic` | FAILED (failures=1) |


[Key extract](p-inline-queries-20261008.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 34 regular members; 26 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `8dec38bc`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
