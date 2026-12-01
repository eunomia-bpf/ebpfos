# Guest BTF discovery depended on mounting sysfs

A missing /sys/kernel/btf/vmlinux path in a minimal guest can reflect filesystem setup rather than a kernel built without type information.

## What happened

The [October 11 WK same-object control/CSV](../history/wk-runs/wk-guest-sysfs-20261011.md)
repeats this omission in the whole-image guest helper: dev/proc are mounted,
sysfs is not. `set_sched_topology` stays unchecked with missing kernel BTF
and -ESRCH. Mounting sysfs before loading on the identical image, BTF,
whole objects, loader and field table restores its named global admission;
`cpus_equal_capacity` retains admission in the same fresh two-load KVM batch.
The three named records, exact keys and partial closure bound pass independent
readback. The guest mount is added to the verdict protocol so old metadata
stops cannot remain cached after the repair; the running snapshot stays on
its recorded old protocol until its completed boundary. Raw:
`results/wk-guest-sysfs-20261011/`. Source entries are never executed.

On 2026-10-10 the prototype workstream recorded the following evidence. This lessons workstream did not rerun it.

The typed-memory calibration loader could not find `/sys/kernel/btf/vmlinux`
until the initramfs mounted sysfs; the image already had BTF. Evidence:
`results/proto-typed-memory-gap-rebuilt-20261010/` versus the final
`results/proto-typed-memory-gap-sysfs-20261010/`. The prototype mounts sysfs before
calibration, so missing guest filesystem setup is not mistaken for absent types.

An earlier October 4 instance appears in the [whole S era report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/s-composed-perf/README.md): `lazy-root/` lacked the fixture’s sysfs mount and libbpf could not read vmlinux BTF. The corrected fixture mounted sysfs/proc; `lazy-root-fixed/` observed 36 native fallbacks before publication and 47 compiled calls afterward, epoch 1/provider 3, with successful drain. Raw directories are under `results/s-root-entry-20261004/`; the report’s surrounding direct-entry comparison uses its own unchanged image, so this is neither a new canonical admission nor a BusyBox speedup. This was a missing guest filesystem dependency, not absent kernel BTF. Checking the mount before rebuilding avoids substantial image work and preserves the oracle/verifier identity. The native function route is retired in [design](../../docs/design.md), while mounted BTF discovery remains relevant to current diagnostics.

## Root cause

The [October 11 GS store control](../archive/experiments/u-imports/percpu-stores-20261011.md)
repeated this setup failure while reusing a guest helper that mounted only
proc/dev. `results/u-percpu-stores-20261011/candidate-serial.log.gz` retains the
missing-BTF message; `retry-sysfs/` mounts sysfs on the same image and reaches
all fifteen real load cases. The initial run contributes no verifier verdict.

The initramfs had not mounted sysfs before calibration. Mounting it exposed the BTF already present in the image.

## Options and trade-offs

Rebuilding the kernel is expensive and would not repair an unmounted filesystem. Mounting sysfs in the diagnostic guest is small orchestration work and preserves the image and stock verifier identity. BTF presence is only a prerequisite; it establishes neither typed-memory acceptance nor Linux semantic fidelity, and has no measured product performance implication.

## Decision and rule location

[CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest raw failures; the prototype runner owns guest mounting before calibration. [Design Safety](../../docs/design.md) still requires actual typed memory safety.

## Notice it early

Check the guest mounts and expected BTF path before interpreting a loader discovery error as missing kernel types.

## Related lessons

[workspace dev image](workspace-dev-image.md), [px2 optional program btf](px2-optional-program-btf.md).

The 2026-10-12 [V definition-input differential/CSV](../../experiments/v-verifier/DEFINITION-PARAMETERS-20261012.md)
repeats the omission in `run-scalar-differential.py`: its first guest returns
`-ESRCH`, zero BPF cases and an empty verifier log. Adding `/sys` and mounting
sysfs exposes BTF on the same frozen image; the next attempt reaches a real
native-import prototype mismatch instead. Both attempts remain in
`results/v-definition-parameters-20261012/raw.tar.gz`. The shared helper now
mounts sysfs before loading.

The October15 [NULL-use differential attempt/CSVs](../../experiments/v-verifier/CHECKED-NULL-USES-20261015.md) repeats this minimal-guest omission. Mounting sysfs restores discovery of the unchanged image BTF and the original object loads; its subsequent EPERM is the independent terminal-effect execution restriction, not another BTF refusal. Raw: results/v-null-use-poc-20261015/differential-missing-sysfs/.

The [October 19 checked-alias differential](../archive/experiments/u-imports/checked-alias-contracts-20261019/analysis.md) reuses a legacy guest helper that mounts dev/proc only. Its first compiled query cannot discover kernel BTF and runs no BPF cases. Creating `/sys` and mounting sysfs on the same image completes all 2,048 records against the already retained separate-native records. Both guest serials and output archives remain under `results/u-const-forwarding-20261019/differential/`; the failed discovery is not a body rejection.
