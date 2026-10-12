# Original assembly declarations

Raw: `results/p-native-prototypes-20261012/` (gzip throughout).
[Key CSV](native-prototypes-20261012.csv).

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Capture original C declarations as typed variables; read their function-pointer prototypes | 0 claimed | Host: 15 BTF/LLVM shapes and native-symbol relocations agree; KVM/registration pending |

One configured Clang 18 build captures 12 distinct boundaries plus three
memory aliases from original headers and `copy_mc.c`; no handwritten prototypes
or kernel linkage. Pahole `global_var` recovers the initially omitted variables.
Initial typedef-comparison and absent configured-key failures, and 42 ignored
context-guard attribute warnings, remain in raw. Width/qualifier, existing-FUNC,
missing/duplicate and relocation controls pass.

SC must resolve actual-image prototypes, spans, return identity, fixups and
CPU/context before registration; WK measures. In particular, `u32 regs[8]`
decays to a pointer: retain the original 32-byte contract separately.
