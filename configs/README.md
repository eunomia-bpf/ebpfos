# Kernel configurations

The `aot-*.config` fragments select the cumulative configuration ladder. `busybox-minimal.config`, `kvm-minimal.config` and `ebpfos.config` support the existing build recipes.

[STATUS.md](STATUS.md) and [KERNEL-DELTA.md](KERNEL-DELTA.md) record configuration evidence and differences. Image configuration is implemented in [tools/aot/rung.py](../tools/aot/rung.py).
