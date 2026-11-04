# RT rows before active-journal copy repair

From docs/implementation.md:

| RT | assistant (assistant model) | Protect delegated component leases and continue original memory-writer ownership work. | `80ba5c027`: same-thread copied transfer closed its queued view lease,then original closed reused unrelated memfd;host and real KVM reproduce. Cold record binds creator/address;20 checks over4 real transfers now pass.4 boots(2 failed-diagnostic/2 accepted),47 host passes/1 skip;native/compiled SQLite20 CLI batches/1080 results,1208 calls/1136 CLI,8 final IDs absent. Existing exports2/new names0/cost unmeasured;full PoCs5/6/current->mm writer ownership stay open. Prior4.88%/5.37% benefit separate. [Evidence/CSVs](../experiments/rt-live/transfer-alias-20261019-01-analysis.md);[prior row](history/2026-10-19-rt-transfer-alias-progress.md). |

From docs/acceptance-pocs.md:

| 5 | Joint runtime state and effect rollback | RT | Bounded real lease-ownership repair passed;full shared-object inversion/migration unaccepted. | Same-thread copied transfer closes real queued component lease and reused memfd before repair. New cold-record ownership check refuses copies before release/ACK I/O;20 checks/4 actual transfers pass,then20 CLI batches/1080 results. Old run remains failed;both runs drain and lose8 root IDs. No kernel-layout migration/shared-write inverse. [Evidence](../experiments/rt-live/transfer-alias-20261019-01-analysis.md). | `80ba5c027`;prior2bbadc11c/a04382c38;full PoC5 unaccepted;[prior row](history/2026-10-19-rt-transfer-alias-progress.md). |

From docs/acceptance-pocs.md:

| 6 | Per-process shared-state compatibility | RT | Bounded application benefit retained;mutable-writer/two-algorithm acceptance open. | Two SQLite groups receive actual original/eager component views after copy/stale-copy refusals. Native/compiled pair passes20 CLI batches/1080 results,1136 CLI calls,20 lease checks;8 final root IDs absent. Existing2/new0 names;cost unmeasured. Prior4.88%/5.37% benefit separate. Native lower VM synchronization/lifetimes remain;no independent mutable algorithms/migration. [Evidence](../experiments/rt-live/transfer-alias-20261019-01-analysis.md). | `80ba5c027`;prior2bbadc11c/a04382c38;full PoC6 unaccepted;[prior row](history/2026-10-19-rt-transfer-alias-progress.md). |
