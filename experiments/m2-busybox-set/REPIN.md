# Canonical input handoff

Use `/workspaces/canonical/20261006-2d3e88d9f/` directly. The historical trace covers 1,012 functions / 107,384 events in a four-vCPU KVM guest; zero unmatched, dropped or overrun events. The linked IR, ELF/BTF, configuration, symbol map and matching native inputs stay in that canonical directory. Current end-state counts are in [STATUS.md](STATUS.md).

| Historical control | Result | Limitation |
|---|---|---|
| Reload unchanged 839 old objects | 25 admitted; 107 BTF resolution failures; 707 verifier-load failures | Old-object diagnostic, not a fresh matching-image build or end-state execution |
| First missing imports | 93 `acquire__raw_spin_lock`, 14 `acquire__raw_spin_lock_irq` | Retired native wrapper route; not current product dependencies |
| Broad matching round | Stopped at design correction (`b186a217`) | No completed new baseline |

Raw: [results/m2-repin-2d3e88d-20261006.tar.gz](../../results/m2-repin-2d3e88d-20261006.tar.gz) (86 files). It includes the initial `SameFileError`: the report orchestrator now skips copying an already-retained library onto itself. The full handoff record preserves all prior pins, identities, failed attempts and corrected measurements.

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#repin).
