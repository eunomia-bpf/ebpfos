# v-vma-type-controls-2d3e88d-20261007.tar.gz

Reviewed 2026-10-10 from `results/v-vma-type-controls-2d3e88d-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained v vma type controls 2d3e88d 20261007 experiment output.
Original experiment context: [2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md), [TYPE-CLOSURE-VMA-NOTIFY.md](../../../experiments/v-verifier/TYPE-CLOSURE-VMA-NOTIFY.md).

Recorded invocation/tool observation (`v-vma-type-controls-2d3e88d-20261007/v-private-bit-chains-20261007/reject-CHAIN_CALL.log`):

0.	Program arguments: opt-18 -load-pass-plugin .build/v-type-closures/closure_asm.so -passes=v-closure-asm,verify .build/v-type-closures/reject-CHAIN_CALL.bc -o .build/v-type-closures/reject-CHAIN_CALL-output.bc

Host bit-chain control: 24,192 word-array pairs, zero differences and seven unsupported controls. The summary explicitly declines a KVM execution claim.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `v-vma-type-controls-2d3e88d-20261007/v-private-bit-chains-20261007/summary.json` | `differences` | 0 |
| `v-vma-type-controls-2d3e88d-20261007/v-vma-notify-2d3e88d-20261007/lower-mc.log` | `diagnostic` | LLVM ERROR: unsupported closure instruction; original asm retained |
| `v-vma-type-controls-2d3e88d-20261007/v-vma-notify-2d3e88d-20261007/lower-mc.log` | `diagnostic` | 0.	Program arguments: opt-18 -load-pass-plugin /workspaces/repository/.build/v-type-closures/closure_asm.so -passes=v-closure-asm,verify /workspaces/repository/.build/v-type-closures/closure.bc -o /workspaces/repository/ |
| `v-vma-type-controls-2d3e88d-20261007/v-private-bit-chains-20261007/reject-LOCKED.log` | `diagnostic` | LLVM ERROR: unsupported closure instruction; original asm retained |
| `v-vma-type-controls-2d3e88d-20261007/v-private-bit-chains-20261007/reject-LOCKED.log` | `diagnostic` | 0.	Program arguments: opt-18 -load-pass-plugin .build/v-type-closures/closure_asm.so -passes=v-closure-asm,verify .build/v-type-closures/reject-LOCKED.bc -o .build/v-type-closures/reject-LOCKED-output.bc |
| `v-vma-type-controls-2d3e88d-20261007/v-private-bit-chains-20261007/reject-SHARED.log` | `diagnostic` | LLVM ERROR: unsupported closure instruction; original asm retained |


[Key extract](v-vma-type-controls-2d3e88d-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 52 regular members; 32 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `3194d179`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
