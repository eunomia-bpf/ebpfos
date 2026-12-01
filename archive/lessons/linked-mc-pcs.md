# Linked MC branches needed virtual instruction addresses

A selected replacement branch can leave .altinstr_replacement and enter .text. Evaluating its displacement with a section-relative PC after ELF linking loses the intended target because the relocation that identified the destination section has already been resolved.

## What happened

On 2026-10-10 [37b6cc4d](https://github.com/eunomia-bpf/ebpfos/commit/37b6cc4d) repaired linked-ELF branch decoding. The first native-register control failed; after virtual-PC evaluation and mapping the target executable section into the logical CFG, eleven host controls passed. The KVM family lifted selected cross-section JMPs from linked ELF extents and reported 1,024 separate native/eBPF pairs with zero differences. Raw controls are in `results/p-inert-ex-20261010.tar.gz`; [the configured test](../../tools/componentizer/plan/test_asm_configured_cfg.py) and [P batch](../../experiments/p-asm-files/BATCH.md) retain scope.

All 120 image rows kept their prior body status and new admission was zero. This workstream inspected records without repeating the compiler or KVM experiment.

## Root cause

ET_REL section offsets and linked ELF virtual addresses were treated as interchangeable, after the cross-section relocation had disappeared.

## Options and trade-offs

Keeping section-relative PCs is appropriate for relocatable objects with their relocations, but wrong for linked displacements. Using linked virtual PCs and locating executable destination sections adds decoder effort and preserves configured Linux control flow. Transfers outside executable sections remain unresolved rather than receiving invented register/context facts. The change fits P1/P4, uses LLVM MC and the stock backend/verifier, and supplies no measured product speedup or admission gain.

## Decision and rule location

[Design Compilation/P1/P4](../../docs/design.md) owns ELF section conventions and source-faithful lifting. The decoder distinguishes linked ELF from ET_REL; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns unchanged verifier semantics and honest zero gain.

## Notice it early

Compare the same cross-section branch in .o and linked ELF, including the final instruction address and target section, before attributing lost caller facts to the source ABI.

## Related lessons

[explicit relocations](explicit-relocations.md), [nontext sections](nontext-sections.md), [configured machine features](configured-machine-features.md), [debug type recovery](debug-type-recovery.md).
