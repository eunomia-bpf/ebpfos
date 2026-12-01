# Unmount success was rejected by the wrong mountpoint exit code

Command exit codes encode a tool-specific contract, not a universal Boolean convention.

## What happened

On 2026-08-08 [d85a1b9e](https://github.com/eunomia-bpf/ebpfos/commit/d85a1b9e) retained successful unmount, absent exact mount, `mountpoint_status=32`, removed root and absent image. The harness required 1 and marked cleanup failed. [The raw record](https://github.com/eunomia-bpf/ebpfos/blob/d85a1b9e/docs/tmp/2026-08-08-kubernetes-configmap-quantitative-preflight-03.md) distinguishes this from the separate ext4-root predicate.

## Root cause

For the configured util-linux tool, 32 meant the existing path was not a mountpoint: exactly the desired state.

## Options and trade-offs

Checking the documented/configured status and actual mount absence costs little. Treating every nonzero status as success could hide an operational failure. The fix preserves cleanup semantics, changes no Linux or stock verification, and supplies no new performance evidence under P6.

## Decision and rule location

The historical guest and finalizer use 32 for this outcome. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns observed failures and claim scope.

## Notice it early

Test the exact utility/version against mounted, unmounted and missing paths before encoding its status.

## Related lessons

[ext4 lost found cleanup](ext4-lost-found-cleanup.md), [workload oracle boundaries](workload-oracle-boundaries.md).

The [October27 V devpts control/CSVs](../../experiments/v-linking/tty-discipline-execution-20261027/analysis.md) observes the same error-class distinction in BusyBox. A negated mountpoint command takes the mount branch because the applet is absent, not because the directory lacks a mount. The full binding and background checks pass, but retained mountinfo shows repeated devpts mounts and rejects the intended setup repair. Reading the exact devpts mount from /proc/self/mountinfo with the already available awk replaces that unavailable utility; final readbacks require one shared mount ID across the background caller and all five foreground windows. The passing-binding/failed-setup run and its earlier completed epoch pair are retained separately. Kernel bodies and verifier semantics do not change, and these userspace diagnostics are not per-call costs.
