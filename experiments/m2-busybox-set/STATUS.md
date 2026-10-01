# BusyBox execution set, 2026-10-01

- Pinned kernel `72237ebe7` builds without `CONFIG_NET` or `CONFIG_BLOCK`; `scripts/build-busybox-kernel.sh` and `make kvm-test` passed. Raw checks: `results/busybox-netguard-20261001/`.
- ACPI brings all four guest vCPUs online. The trace starts after `/init` mounts tracefs, covers the BusyBox command through shell return, and has zero overrun/drop on every CPU.
- 1,239 distinct ftrace-visible functions executed; 1,077 exact-name joins to the earlier vmlinux LTO baseline, of which 145 compiled to BPF and 30 passed its stock verifier. Report: `experiments/m2-busybox-set/joined.md`; raw trace: `results/m2-busybox-set-20261001/`.
- Exact-form frontier under the current strict KOperation table: 924/1,077 matched executed functions have an unmapped form in their same-IR direct-call closure; 51 have just one distinct unmapped form. The shared preflight pass agreed on every executed function. Report: `frontier.md`; raw: `results/m2-busybox-frontier-20261001/`.
- Next: rerun compilation and stock-verifier admission for the executed set after generic P/U changes. The cross-config join is a comparison, and arena compat isolation is not verification.
