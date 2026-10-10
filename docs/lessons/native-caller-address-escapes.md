# LLVM users did not include every native use of a function address

Proving an assembly callee's incoming register bits from its direct callers is unsafe when another native path can obtain that function's address. LLVM users alone do not enumerate addresses installed by file assembly or retained in linked data.

## What happened

On 2026-10-10 [133e258d](https://github.com/eunomia-bpf/ebpfos/commit/133e258d) extended native register facts through ordinary C tail wrappers. Three host controls initially exposed missed address uses: assembly data pointers, RIP-relative LEA and absolute immediates. The correction retains unknown entry bits for all three. [Batch analysis](../../experiments/p-asm-files/BATCH.md) and [CSV](../../experiments/p-asm-files/c-abi-20261010.csv) cite `results/p-c-abi-20261010.tar.gz`, including `native-escapes-before.log` and final host controls. Eleven host tests pass; a separate representative family has 1,024 native/BPF KVM pairs with zero differences and canonical stock admission. Those pairs do not execute the excluded escape cases or establish an original-kernel admission gain.

## Root cause

Native entry analysis had to cover linked image uses in addition to IR calls. [The implementation diff](https://github.com/eunomia-bpf/ebpfos/commit/133e258d) checks linked allocated non-executable bytes and decoded address-producing instructions; it combines that with compatible C calls and the actual removal of discard-addressability markers. A source i32 declaration cannot supply missing physical upper bits. The three failed host controls establish these omissions, not completeness for every architecture or future encoding.

## Options and trade-offs

Trusting only LLVM users costs little but can manufacture register facts for an unobserved incoming path. Giving every escaped entry unknown bits is conservative and can reduce compilation coverage. Scanning the linked image and native transfers adds analysis effort; conservative byte matches may also exclude harmless address-like data. Proving all indirect producers would need stronger value-flow closure. The chosen exclusion preserves Linux's actual register contents and introduces no runtime overhead or stock-verifier relaxation. It fits [Design P2–P4 Compilation](../design.md); performance and full-image gains remain unmeasured.

## Decision and rule location

[NativeCallerRegisters](../../tools/componentizer/plan/asm_caller_registers.h) owns native escape/index discovery; [NativeCEntryRegisters](../../tools/componentizer/plan/asm_file_batch.h) combines it with IR uses and caller facts. Escapes retain unknown state. [Design Compilation](../design.md) owns complete machine semantics rather than trusting declared narrow types.

## Notice it early

Include assembly-installed data pointers and address materialization in negative controls. Inspect original executable/data sections and every incoming transfer before propagating a register fact through C wrappers. Confirm that discard markers actually disappeared from the linked image.

## Related lessons

[Narrow asm inputs](narrow-asm-input-upper-register-bits.md), [inline alternative input facts](inline-alternative-input-facts.md), [indirect callx](indirect-callx.md).
