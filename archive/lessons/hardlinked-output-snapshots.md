# Rebuilding mutable outputs overwrote their hardlinked snapshots

A hardlink retains another name for the same file, not an independent snapshot. Rewriting a build output in place can therefore corrupt the control artifact saved under a different directory.

## What happened

The 2026-10-05 [f1c022ab step-scope report](https://github.com/eunomia-bpf/ebpfos/blob/f1c022ab/experiments/v-verifier/BTF-STEP-SCOPES.md) records three initially hardlinked output snapshots overwritten by a trial rebuild. The workstream rebuilt them with the frozen final recipe and checked that all three reproduced their pre-trial SHA-256 values. The restored 747-object snapshot matched every prior hash. Raw repair and restoration checks: `results/v-btf-intrinsic-params-20261005.tar.gz`. Restoration is the measured recovery; an intact control throughout the trial is not claimed.

The same report used hardlinks for immutable source cuts in one active build root, and compressed completed logs/results. That use does not justify hardlinking producer-owned writable outputs. Full canonical IR and images remained outside results, as required by shared-disk constraints.

## Root cause

The record identifies shared output storage changed by a rebuild. Inference: a path copied into a snapshot directory was treated as independent even though both paths named the same inode.

## Options and trade-offs

Hardlinking truly immutable small inputs saves disk and is safe while no writer changes them. Independent small output copies or compressed completed artifacts cost space but preserve controls. Producing fresh outputs by replacement instead of in-place writes can protect existing hardlinks, but every writer must follow that discipline. Replaying frozen inputs can recover a lost control only when actual resulting artifacts agree, as checked here; replay is not automatically deterministic. These choices affect evidence retention, not Linux semantics, stock acceptance or runtime performance, and fit [Design Measurement](../../docs/design.md).

## Decision and rule location

The historical snapshots were restored and compared with pre-trial values. [CONTRIBUTING.md](../../CONTRIBUTING.md) protects shared work and raw execution evidence; [implementation.md](../../docs/implementation.md) owns disk constraints. This problem requires protecting actual mutable evidence, not copying canonical IR/BTF/images or adding a product identity gate.

## Notice it early

Check filesystem identity when retaining a small control artifact, and identify whether its producer rewrites that file. Preserve the completed artifact before a trial rebuild; test the actual write behavior before relying on hardlinks as snapshots.

## Backend publisher recurrence

The Native49 AOT frame repair repeated this failure in the shared backend
builder: its final `cp` rewrote an output inode held by the active IMAGE and
compiler profiles. The observed backend hash changed while binding was
running. The [backend-publication PoC](../experiments/p-compiler/backend-publication/analysis.md)
records the cancelled continuation, old-writer reproduction and real KVM
controls. The existing `build-native-backend.sh` now copies to a fresh sibling
and atomically replaces its output name, preserving executable mode and prior
hardlinks. This protects future publications; it does not restore already
mutated profiles or prove the pending frame-address repair.
