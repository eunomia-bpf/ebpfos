# Opcode compiler diagnostics

This record covers the historical MC KOperation binding/catalog diagnostics. Current assembly lifting and admission work is tracked by [P](../../../../experiments/p-asm-files/STATUS.md) and [WK](../../../../experiments/wk-whole-kernel/STATUS.md). These controls add no BusyBox closure-complete credit.

| Rule / control | Functions newly admitted | Differential test |
|---|---|---|
| Preserve source architecture, non-text sections and explicit relocations in MC decisions | Zero new end-state admissions claimed | Host controls retain/refuse the original encoding; explicit-relocation regression: three cases, 22 host checks |
| Delete stale optional reports when reusing an output directory | 0 | 20 host controls; no KVM rerun |
| Quote tabs, newlines and quotes in C++ report fields | 0; executable catalog unchanged | 24 host controls; no KVM rerun |
| Last saved opcode control | Canonical image admitted 15 probes but did not execute them (`-524`, `CONFIG_NET=n`); test-enabled development image admitted 64 | 16 bounded cases on each of four CPUs; scalar cache-pointer control rejected (`-13`) |

Open: catalog/fixture admission does not establish source closure admission. Bounded opcode controls are not a semantic proof. Canonical and development image outcomes remain separate.

Raw: `results/q-kop-explicit-reloc-20261005/`, `results/q-kop-section-encoding-20261005/`, `results/q-kop-stale-report-20261005/`, `results/q-kop-report-fields-20261005/`. All identities, previous opcode cases, failures and restrictions are retained in history.

[Full technical record and rounds](../../../history/2026-10-10-p-planner-kop-opcodes-rounds.md#status).
