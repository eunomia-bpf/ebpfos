# Clang treated a bitcode .o as a linker input

The [byte-swap ABI family/setup CSV](../../experiments/p-asm-files/byte-swap-20261019/setup.csv) records a native oracle build using the retained ThinLTO `kernel/bpf/tnum.o`. `clang -c` returned zero with “linker input unused” and produced no output; the following link failed. The input bytes were valid LLVM bitcode, but the `.o` suffix selected a linker input rather than an IR compilation job.

Compile that retained input with `-x ir`. The corrected command consumes the original file in place; copying canonical input to a different suffix is unnecessary. The failed and corrected commands remain under `results/p-byte-swap-20261019/{oracle-native,oracle-native-fixed}.log.gz`. A successful driver exit alone did not establish that this compilation occurred; the subsequent real link exposed the missing object. This host setup correction supplies no verifier or execution credit.
