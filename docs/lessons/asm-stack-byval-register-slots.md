# A stack byval argument was bound as a GP register

The assembly C-ABI binder assigned one System V register to every LLVM argument without inspecting argument attributes. A `ptr byval(i64)` argument is a stack copy; it does not occupy the ordinary pointer register slot.

On 2026-10-10 a host control accepted a declared `i32(ptr byval(i64), i32)` assembly function reading ESI as the second source argument. LLVM 18.1.3's actual native lowering puts that following integer in EDI. The binder now accepts its implemented scalar register ABI and rejects stack or hidden-argument attributes. This preserves the existing all-120 emitted overlay byte for byte. Thirteen host tests pass; this ABI failure control is a diagnostic, not an executed native/BPF mismatch. The associated valid scalar-call family has 1,024 matching KVM pairs; original-kernel admissions remain unchanged.

[Analysis and CSV](../../experiments/p-asm-files/BATCH.md) cite `results/p-caller-cfg-20261010.tar.gz`: `byval-before.log`, `byval-abi.ll`, `byval-native.s`, `test-abi-final.log` and `checks.json`. The generic binding rule is in `tools/componentizer/plan/asm_file_binding.h`; unsupported stack inputs remain an explicit compilation problem.
