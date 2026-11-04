# RT progress before candidate retirement

From `docs/implementation.md`:

| RT | assistant (assistant model) | Keep both process-group components valid through controller unlink/history drain. | `7ffa3113e`: two scoped KVM boots;two exports/two versions/zero new names,frozen39c8e7b84 union3695. Held writer/waiter survive unlink and exact three-step controller rollback to native/history0;four function/version counters gain209 calls afterward.306 workload entries/131 CLI calls,254 worker/60 VMA/8 lock/8 journal checks;24 maps/12 fds reverse,two partial inverses retry,two restoration refusals recover.58 host controls pass/one historical-manager control skips. Shared status counts reads existing removable probes;current policy price/per-call cost unmeasured. Native VM writer,C bootstrap journal,task-routing/migration/reclamation and full PoCs5/6 remain open. [Evidence/CSVs](../experiments/rt-live/memory-retirement-20261019-01-analysis.md);[prior row](history/2026-10-19-rt-controller-unlink-progress.md). |

From `docs/acceptance-pocs.md`:

| 5 | Joint runtime state and effect rollback | RT | Controller unlink plus memory rollback checks pass; full shared-object inversion/migration unaccepted. | Separate-native KVM pair passes254 worker/60 VMA/8 lock/8 journal checks after controller history drains while writers are held/waiting.306 workload entries;24 maps/12 fds reverse,two real partial inverses retry,two restoration refusals recover. Native VM writer,C bootstrap journal and SQL shared-write undo remain. [Current evidence](../experiments/rt-live/memory-retirement-20261019-01-analysis.md). | `7ffa3113e`;prior744dfba4c/8353534b2;full PoC5 unaccepted;[prior row](history/2026-10-19-rt-controller-unlink-progress.md). |

From `docs/acceptance-pocs.md`:

| 6 | Per-process shared-state compatibility | RT | Two process-group leases survive controller unlink/history drain; full independent mutable algorithms unaccepted. | Existing original/eager mmap+munmap components retain two groups sharing a writable inode. Shared pipeline unlinks both controller exports,empties history and observes209 subsequent calls across all four function/version pairs. Two KVM boots/306 workload entries/131 CLI calls;two exports/new0;58 host controls pass/one skips. Current cost unmeasured;prior8353534b2 benefit6.59%/7.24% and11.54x bad tail remain separate. [Current evidence](../experiments/rt-live/memory-retirement-20261019-01-analysis.md). | `7ffa3113e`;prior744dfba4c/8353534b2;full PoC6 unaccepted;[prior row](history/2026-10-19-rt-controller-unlink-progress.md). |
