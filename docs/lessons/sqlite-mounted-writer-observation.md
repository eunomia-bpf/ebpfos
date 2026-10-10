# The observer opened a database still owned by the mounted writer

A separate command can fail to inspect a filesystem’s backing database while the mounted service holds its required database locks. Observer availability must be consistent with the storage interface’s real concurrency rules.

## What happened

The 2026-06-30 [AgentFS reproduction](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-30-filesystem-workload-reproduction-report.md) reports the CLI receiving a database-locking error while the FUSE mount held the SQLite database. The corrected smoke unmounted and then validated through the CLI. Raw `results/reproduction/2026-06-30-fs-workload-repro/agentfs-fuse-smoke-success.log`. The report establishes that observation order, not a general concurrent SQLite failure or completed eBPF filesystem.

## Root cause

The test attempted a second access path during the active database owner’s lock interval. The retained report identifies that interval.

## Options and trade-offs

Inspecting after unmount costs lifecycle coordination and supplies a final-state oracle, not concurrent visibility evidence. Reading through the mounted interface tests its visible state while the owner is active. A genuinely supported concurrent database reader requires the proper storage/API contract at additional implementation effort. Disabling locking risks changing semantics. Current Linux differential testing must preserve real ownership and synchronization; stock verifier acceptance alone proves neither these database semantics nor performance.

## Decision and rule location

The historical smoke moved CLI validation after unmount. [Design P4/Measurement](../design.md) and [AGENTS.md honest scope](../../AGENTS.md) own the observation claim. The external database is not a current product dependency.

## Notice it early

Identify which process owns the backing storage and which reader contract the oracle uses. Keep final-state inspection separate from a claim about visibility during concurrent updates.
