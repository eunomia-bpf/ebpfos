# Indirect-call and BTF diagnostics

The native dispatch, counted-call fixtures, frozen compiler driver and ELF
repair recipes are removed. Old measurements and the native-entry interface
are [history](../../docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md).

The retained global-variable fixtures, read-only C/libbpf BTF diagnostic and
host tests exercise compiler debug records and source symbol identities.
They provide no native imports, runtime binding or source-closure admission.
Current compilation is through the C++ LLVM toolchain; native Linux runs
separately as the differential oracle.

See [current closure measurement](../m2-busybox-set/STATUS.md) and
[idiom designs](../../docs/idioms/README.md).
