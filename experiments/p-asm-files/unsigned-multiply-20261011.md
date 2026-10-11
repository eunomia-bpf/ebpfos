# Unsigned multiply

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| MC MUL8/16/32/64, register and memory operands: both result halves, CF/OF and register aliases; 64-bit high product uses 32-bit limbs | **0 original admissions.** Core `__const_udelay` newly compiles to **20 instructions**; its focused load stops at missing BTF for `__ebpfos_dispatch_30`. Containing WK admission pending | **1,024/1,024 separate native/eBPF KVM pairs**, 128 per width/form, full accumulator/data registers, CF/OF and unchanged source memory. Canonical stock admits the representative (536 processed instructions). Five host flag controls pass; undefined PF/ZF/SF remain refused |

[Key CSV](unsigned-multiply-20261011.csv) cites
`results/p-unsigned-multiply-20261011/`, compressed as its adjacent `.tar.gz`.
LLVM 18.1.3; native oracle and admission use canonical Linux 7.1.8, eBPF
execution uses WK's existing L1 `3fde97bea` image. No verifier change or
budget change. The original body is loaded, never executed.

WK `175901` first exposed MUL after the per-CPU read advanced. Its frozen
pipeline and a same-source baseline without this rule both retain that
refusal; the candidate completes code generation. Frozen candidate family
and load objects equal the actual KVM-loaded bytes. Independent integer
product checks also pass all 1,024 native records.

All **120** real assembly extents run together with matching image BTF:
**35 lifted / 47 aliases / 38 unavailable**, five caller variants; no lost
definitions. The initial canonical-BTF replay is a separate 29/47/44
context. Failed memory-preflight, plugin-materialization and canonical
test-run attempts remain in raw. Canonical admission succeeds, but its
syscall test-run returns `-524`; execution therefore uses the existing L1
image. Canonical IR/BTF/images were referenced in place. No whole-image
compile/load batch was started; WK alone measures the full delta.
