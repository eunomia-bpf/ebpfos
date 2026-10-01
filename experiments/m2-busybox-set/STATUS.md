# BusyBox execution set, 2026-10-01

- Pinned kernel `72237ebe7` builds without `CONFIG_NET` or `CONFIG_BLOCK`; `scripts/build-busybox-kernel.sh` and `make kvm-test` passed. Raw checks: `results/busybox-netguard-20261001/`.
- ACPI brings all four guest vCPUs online. The trace starts after `/init` mounts tracefs, covers the BusyBox command through shell return, and has zero overrun/drop on every CPU.
- 1,239 distinct ftrace-visible functions executed; 1,077 exact-name joins to the earlier vmlinux LTO baseline, of which 145 compiled to BPF and 30 passed its stock verifier. Report: `experiments/m2-busybox-set/joined.md`; raw trace: `results/m2-busybox-set-20261001/`.
- Next: use this execution set to prioritize mapped KOperations and rerun after compiler changes. The cross-config join is a comparison, and arena compat isolation is not verification.
