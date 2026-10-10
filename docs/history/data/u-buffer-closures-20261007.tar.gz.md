# u-buffer-closures-20261007.tar.gz

Reviewed 2026-10-10 from `results/u-buffer-closures-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained u buffer closures 20261007 experiment output.
Original experiment context: [2026-10-10-kernel-writes-before-typed-control.md](../../../docs/history/2026-10-10-kernel-writes-before-typed-control.md), [BUFFER-CLOSURES.md](../../../experiments/u-imports/BUFFER-CLOSURES.md).

Recorded invocation/tool observation (`results/u-buffer-closures-20261007/fields-regression/compiler.log`):

Ubuntu clang version 18.1.3 (1ubuntu1)

The final chacha_permute/chacha_block_generic private-layout control records two compiled, two admitted, 1,024 cases and zero differences. An earlier bprm_stack_limits/vm_stat_account regression is retained separately in the CSV. Shared-object authority remains unproven.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `results/u-buffer-closures-20261007/final/summary.json` | `compiled` | 2 |
| `results/u-buffer-closures-20261007/final/summary.json` | `admitted` | 2 |
| `results/u-buffer-closures-20261007/final/summary.json` | `cases` | 1024 |
| `results/u-buffer-closures-20261007/final/summary.json` | `differences` | 0 |
| `results/u-buffer-closures-20261007/first/summary.json` | `compiled` | 2 |
| `results/u-buffer-closures-20261007/first/summary.json` | `admitted` | 2 |


[Key extract](u-buffer-closures-20261007.tar.gz.key.csv): 929 rows, 102,121 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 82 regular members; 82 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after analysis and CSV were pushed (commit `4d1587c8`); 573,440 allocated bytes freed. The historical raw path above identifies the original run; the committed key extract remains available.
