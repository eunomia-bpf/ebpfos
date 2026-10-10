# Guest BTF discovery depended on mounting sysfs

A missing /sys/kernel/btf/vmlinux path in a minimal guest can reflect filesystem setup rather than a kernel built without type information.

## What happened

On 2026-10-10 the prototype lane recorded the following evidence. This lessons lane did not rerun it.

The typed-memory calibration loader could not find `/sys/kernel/btf/vmlinux`
until the initramfs mounted sysfs; the image already had BTF. Evidence:
`results/proto-typed-memory-gap-rebuilt-20261010/` versus the final
`results/proto-typed-memory-gap-sysfs-20261010/`. The prototype mounts sysfs before
calibration, so missing guest filesystem setup is not mistaken for absent types.

## Root cause

The initramfs had not mounted sysfs before calibration. Mounting it exposed the BTF already present in the image.

## Options and trade-offs

Rebuilding the kernel is expensive and would not repair an unmounted filesystem. Mounting sysfs in the diagnostic guest is small orchestration work and preserves the image and stock verifier identity. BTF presence is only a prerequisite; it establishes neither typed-memory acceptance nor Linux semantic fidelity, and has no measured product performance implication.

## Decision and rule location

[AGENTS.md](../../AGENTS.md) owns honest raw failures; the prototype runner owns guest mounting before calibration. [Design Safety](../design.md) still requires actual typed memory safety.

## Notice it early

Check the guest mounts and expected BTF path before interpreting a loader discovery error as missing kernel types.

## Related lessons

[workspace dev image](workspace-dev-image.md), [px2 optional program btf](px2-optional-program-btf.md).
