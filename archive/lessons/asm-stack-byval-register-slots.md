# A stack byval argument was bound as a GP register

The assembly C-ABI binder assigned one System V register to every LLVM argument without inspecting argument attributes. A `ptr byval(i64)` argument is a stack copy; it does not occupy the ordinary pointer register slot.

## What happened

On 2026-10-10 [c8f968f2](https://github.com/eunomia-bpf/ebpfos/commit/c8f968f2), a host control accepted a declared `i32(ptr byval(i64), i32)` assembly function reading ESI as the second source argument. LLVM 18.1.3's actual native lowering puts that following integer in EDI. The binder now accepts its implemented scalar register ABI and rejects stack or hidden-argument attributes. This preserves the existing all-120 emitted overlay byte for byte. Thirteen host tests pass; this ABI failure control is a diagnostic, not an executed native/BPF mismatch. The associated valid scalar-call family has 1,024 matching KVM pairs; original-kernel admissions remain unchanged.

[Analysis and CSV](../../experiments/p-asm-files/BATCH.md) cite `results/p-caller-cfg-20261010.tar.gz`: `byval-before.log`, `byval-abi.ll`, `byval-native.s`, `test-abi-final.log` and `checks.json`. The generic binding rule is in `tools/componentizer/plan/asm_file_binding.h`; unsupported stack inputs remain an explicit compilation problem.

## Root cause

LLVM's pointer-shaped argument type did not specify its native passing location. The `byval` attribute describes an aggregate stack copy; assigning it the next general-purpose register shifted the later integer's inferred register incorrectly. The [binder repair and native assembly control](https://github.com/eunomia-bpf/ebpfos/commit/c8f968f2) establish that classification defect. Inference: accepting such a binding could read the wrong argument; no executed mismatch is claimed for this negative fixture.

## Options and trade-offs

Assigning registers by LLVM argument number is simple but changes the native ABI for this observed stack case. Implementing full stack/hidden-argument lowering would preserve more source shapes at additional compiler, frame and stock-proof effort. Refusing unsupported attributes keeps the implemented scalar ABI honest and leaves these functions explicitly uncompiled. The valid native MC fact specialization compiles one six-instruction assembly variant and rebinds eight core call sites; pointer-prototype and other source barriers remain. It grants no original admission or speed claim. These limits fit [Design P1–P4/P9](../../docs/design.md): generic C++ lowering preserves Linux before stock acceptance is counted.

## Decision and rule location

[asm_file_binding.h](../../tools/componentizer/plan/asm_file_binding.h) owns eligible scalar signatures and attribute exclusions. [The batch analysis](../../experiments/p-asm-files/BATCH.md) owns emitted-body and stock scopes; WK owns full-image gains. Unknown C/native caller bits still retain the original unresolved declaration.

## Notice it early

Inspect argument attributes as well as types, and compare the actual native call layout for a stack aggregate followed by a scalar. Keep rejected attribute controls distinct from executed scalar-family comparisons. Check the complete emitted overlay for lost bodies after a binder change, then report any pre-body stock stop separately. A narrow source parameter is not an upper-register fact.

## Related lessons

[Native upper-register facts](narrow-asm-input-upper-register-bits.md), [BPF call ABI](bpf-call-abi.md), [incomplete native caller decoding](incomplete-native-caller-index.md), [loaded offset versus pointer](loaded-offset-versus-pointer-value.md).
