Archived from archive/experiments/i-indirect; canonical location: archive/experiments/i-indirect.
The original entry and historical links remain compatibility aliases.

# Indirect-call and BTF diagnostics

The native dispatch, counted-call fixtures, frozen compiler driver and ELF
repair recipes are removed. Old measurements and the native-entry interface
are [history](../../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md).

The retained global-variable fixtures, read-only C/libbpf BTF diagnostic and
host tests exercise compiler debug records and source symbol identities.
They provide no native imports, runtime binding or source-closure admission.
The flexible-array and static-storage tests use ordinary source and upstream
pahole. Suites requiring the deleted native storage debug/import plugins and
their linker wrappers are removed; missing BTF types are not reconstructed by
a frozen producer. Native image refresh uses ordinary upstream LLD.
Upstream pahole v1.31 does not report full initialized flexible-array
allocation sizes or these function-local storage names. Their original
assertions remain explicit expected failures; passing controls check genuine
prefix/global types, ELF extents and separate native fixture execution.
Neither limitation grants object bounds or source-function admission.
Current compilation is through the C++ LLVM toolchain; native Linux runs
separately as the differential oracle.

See [current closure measurement](../../../experiments/m2-busybox-set/STATUS.md) and
[idiom designs](../../idioms/README.md).
