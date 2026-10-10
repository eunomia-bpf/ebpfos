# Unmount success was rejected by the wrong mountpoint exit code

Command exit codes encode a tool-specific contract, not a universal Boolean convention.

## What happened

On 2026-08-08 [d85a1b9e](https://github.com/eunomia-bpf/ebpfos/commit/d85a1b9e) retained successful unmount, absent exact mount, `mountpoint_status=32`, removed root and absent image. The harness required 1 and marked cleanup failed. [The raw record](https://github.com/eunomia-bpf/ebpfos/blob/d85a1b9e/docs/tmp/2026-08-08-kubernetes-configmap-quantitative-preflight-03.md) distinguishes this from the separate ext4-root predicate.

## Root cause

For the configured util-linux tool, 32 meant the existing path was not a mountpoint: exactly the desired state.

## Options and trade-offs

Checking the documented/configured status and actual mount absence costs little. Treating every nonzero status as success could hide an operational failure. The fix preserves cleanup semantics, changes no Linux or stock verification, and supplies no new performance evidence under P6.

## Decision and rule location

The historical guest and finalizer use 32 for this outcome. [AGENTS.md](../../AGENTS.md) owns observed failures and claim scope.

## Notice it early

Test the exact utility/version against mounted, unmounted and missing paths before encoding its status.

## Related lessons

[ext4 lost found cleanup](ext4-lost-found-cleanup.md), [workload oracle boundaries](workload-oracle-boundaries.md).
