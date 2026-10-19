# RT progress before post-launch worker delegation

From `docs/implementation.md`:

| RT | assistant (assistant model) | Accept live generations and retire obsolete exact candidates without clearing the current binding. | `a804e09a5`:shared task commit plus exact-handle retire;4 accepted KVM boots and2 retained setup diagnostics. Two SQLite groups keep old views after six obsolete producer handles retire;209 post-retirement calls. Accepted current4/5 survive old-root drain;all8 IDs later exhaust. Observed297 workload/131 CLI calls,including2 fresh-root calls;85 host controls pass/one skips. Two exports/new0,frozen6458ea716 union3695;per-call/current benefit unmeasured. Full PoCs5/6,native VM writer,migration,arbitrary-entry routing and physical-page reclamation remain open. [Evidence/CSVs](../experiments/rt-live/memory-generation-20261019-01-analysis.md);[prior row](history/2026-10-19-rt-generation-commit-progress.md). |

From `docs/acceptance-pocs.md`:

| 5 | Joint runtime state and effect rollback | RT | Accepted-generation and resource rollback checks pass;full shared-object inversion/migration unaccepted. |4 accepted KVM boots:each pair254 worker/60 VMA/8 lock/8 journal checks;observed24 maps/12 fds reversed,two partial inverses retry,two restoration failures recover. Named commit refuses uncertain restoration;later rollback restores accepted current. Native VM writer,C journal and SQL undo remain. [Evidence](../experiments/rt-live/memory-generation-20261019-01-analysis.md). | `a804e09a5`;prior526fc28b1;full PoC5 unaccepted;[prior row](history/2026-10-19-rt-generation-commit-progress.md). |

From `docs/acceptance-pocs.md`:

| 6 | Per-process shared-state compatibility | RT | Obsolete generations retire while accepted current and old workers coexist;full independent mutable algorithms unaccepted. | Shared task commit drops controller undo history;exact candidate retire preserves active/history leases and refuses malformed selectors. Two groups run209 calls after retirement;fresh accepted root runs2 calls. Old IDs exhaust while current stays selected;all8 later exhaust in observed/probe-free pairs.297 workload/131 CLI calls;85 host controls pass/one skips;two exports/new0,cost unmeasured. [Evidence](../experiments/rt-live/memory-generation-20261019-01-analysis.md). | `a804e09a5`;prior526fc28b1;full PoC6 unaccepted;[prior row](history/2026-10-19-rt-generation-commit-progress.md). |
