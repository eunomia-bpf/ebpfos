# Kernel LLVM passes must not instrument the userspace vDSO

AOTALL's native producer inherited `-fpass-plugin` through `KCFLAGS` while
building the x86 vDSO. The kernel entry pass emitted a patch-entry table there;
its relative dynamic relocations made the vDSO link fail. The existing vDSO
flag filter now removes kernel LLVM pass plugins alongside kernel GCC plugins.

The rebuilt vDSO has no relocations. A real KVM control loads that exact
candidate through libdl, checks its identity and compares its CPU and node
results with native syscalls on every allowed guest CPU. This checks that
entry only, not the vDSO time functions. Original failure and execution output:
`results/aotall-a3/source-extern-native-v2-build.log` and
`results/aotall-a3/vdso-control/`.
