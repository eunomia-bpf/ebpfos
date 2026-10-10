# BTF calibration needs mounted sysfs in a minimal guest

The typed-memory calibration loader could not find `/sys/kernel/btf/vmlinux`
until the initramfs mounted sysfs; the image already had BTF. Evidence:
`results/proto-typed-memory-gap-rebuilt-20261010/` versus the final
`results/proto-typed-memory-gap-sysfs-20261010/`. The prototype mounts sysfs before
calibration, so missing guest filesystem setup is not mistaken for absent types.
