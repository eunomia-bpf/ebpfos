# Kernel configurations

The `aot-*.config` fragments select the cumulative configuration ladder. `busybox-minimal.config`, `kvm-minimal.config` and `ebpfos.config` support the existing build recipes.

Image configuration is implemented in [tools/aot/rung.py](../tools/aot/rung.py). The `kernel/` gitlink records the kernel revision; current results are in the [generated function table](../docs/function-status.md).

The October 1 [task status](../archive/configs/2026-10-01-STATUS.md) and [kernel delta](../archive/configs/2026-10-01-KERNEL-DELTA.md) are retained historical records.
