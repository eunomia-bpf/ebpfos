# u-dynptr-range-closures-20261007.tar.gz

Reviewed 2026-10-10 from `results/u-dynptr-range-closures-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained u dynptr range closures 20261007 experiment output.
Original experiment context: [2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md), [CLONE-WRITE-CLOSURES.md](../../../experiments/u-imports/CLONE-WRITE-CLOSURES.md).

Recorded invocation/tool observation (`u-dynptr-range-closures-20261007/final/compiler.log`):

Ubuntu clang version 18.1.3 (1ubuntu1)

The original recorded control covers `bpf_dynptr_init`, `bpf_dynptr_clone`, `bpf_dynptr_is_null`, `bpf_dynptr_is_rdonly`, `bpf_dynptr_set_rdonly`, `bpf_dynptr_set_null`. Its summary records 6 compiled, 6 admitted, 1024 cases, 0 differences. Recorded scope: private source descriptor copy/clear; ownership/shared publication/destruction unproven.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `u-dynptr-range-closures-20261007/final/summary.json` | `compiled` | 6 |
| `u-dynptr-range-closures-20261007/final/summary.json` | `admitted` | 6 |
| `u-dynptr-range-closures-20261007/final/summary.json` | `cases` | 1024 |
| `u-dynptr-range-closures-20261007/final/summary.json` | `differences` | 0 |
| `u-dynptr-range-closures-20261007/run.log` | `diagnostic` | {"functions": \["bpf_dynptr_init", "bpf_dynptr_clone", "bpf_dynptr_is_null", "bpf_dynptr_is_rdonly", "bpf_dynptr_set_rdonly", "bpf_dynptr_set_null"], "pilot": "clone", "compiled": 6, "admitted": 6, "running": 6, "cases": |
| `u-dynptr-range-closures-20261007/host-build.log` | `diagnostic` | caller: unsupported relocation in section syscall/ebpfos_dispatch_caller |


[Key extract](u-dynptr-range-closures-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 38 regular members; 38 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Published ledgers still name members inside this archive: [closure-outcomes.json](../../../experiments/m2-busybox-set/closure-outcomes.json). Their member-specific evidence references have not been remapped to committed extracts, so this raw is retained.
