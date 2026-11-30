Archived from archive/experiments/m3-busybox-set; canonical location: archive/experiments/m3-busybox-set.
The original entry and historical links remain compatibility aliases.

# Retained wide-arithmetic fixtures

`wide-mul-input.c` and `wide-mul-test.c` are plain source and independent
native-oracle fixtures for signed wide multiplication comparisons. The old
arena ABI pass and its launcher were removed; these files do not supply a
current lowering or closure-admission result.

The previous native-import, arena and isolated-admission reports are in
[history](../../history/toolchain-before-end-state/m3-busybox-set/STATUS.md).
Current instruction lifting uses the C++ LLVM MC passes in
`tools/componentizer/plan/`. Complete source closures and the current
configured-image headline are measured by
[M2](../../../experiments/m2-busybox-set/STATUS.md). Native Linux runs separately as the oracle.
