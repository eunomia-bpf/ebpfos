# Exported loop labels changed the native branch encodings

A reporting symbol's linkage can change the assembler's branch encoding even when its target is nearby. Assuming a requested loop alignment implies a fixed instruction layout can invalidate the intended timing control.

## What happened

On 2026-10-10 [b5d4298e](https://github.com/eunomia-bpf/ebpfos/commit/b5d4298e), the [native loop-placement prototype](../../experiments/proto/archive/loops/native-loop-placement/analysis.md)
initially branched to exported labels so the harness could report actual loop
addresses. Clang/LLVM 18.1.3's x86 assembler emitted `R_X86_64_PLT32`
relocations for those references. The static linked executable retained
six-byte conditional branches and five-byte jumps, even with nearby targets.
The fold loops occupied 40/45 bytes for one/two backedge branches.

Local `.L` branch targets plus exported aliases at the same positions produced
the intended two-byte branches. Fold lengths became 36/38 bytes. Both native
KVM runs matched 32,768 individual input cases and 3,232 timed sums each;
actual symbol addresses confirmed all 16 requested fold offsets modulo 64.

The corrected run had one-branch medians of 68.744–76.620 cycles per call and
two-branch medians of 70.250–81.961. At offset 28 the extra jump starts at the
next 64-byte boundary, with paired extra cost +5.772 cycles (middle half
4.999–6.371). Other offsets had noisy spreads, sometimes crossing zero.
This measures a native control, not the cause of the earlier
[resident-JIT timing spread](px2-resident-jit-timing-spread.md).

## Root cause

The exported branch targets required relocatable symbol references; LLVM kept the wider branch encodings through this static link. Local targets allowed the intended short encoding, while separate aliases preserved address reporting. The raw disassembly establishes the forms, not a universal linker behavior.

## Options and trade-offs

Branching to exported symbols conveniently shares a name with the harness but changed this fixture's code shape. Local branch targets with exported aliases require little assembly work and preserve control-flow semantics while separating reporting from encoding. A linker relaxation change would involve different toolchain work and still need final-byte checks. This native diagnostic changes no stock BPF verdict or product compiler rule. Its two guests cannot isolate branch-width cost; native placement timings cannot be subtracted from BPF timings. Inspecting source-faithful instruction forms supports [Design P4/P6](../../docs/design.md).

## Decision and rule location

Inspect object relocations and final instruction lengths before treating a
source-level label or alignment request as an unchanged machine loop. Exporting
a reporting symbol need not make it the branch operand. Shortening these
native branches was a fixture correction; no BPF bytecode, verifier, JIT,
kernel or product compiler was changed. Current P4/P6 obligations stay in
[design.md](../../docs/design.md), and real execution evidence in
[CONTRIBUTING.md](../../CONTRIBUTING.md).

Both raw runs remain compressed under
`results/proto-native-loop-placement-20261010/` and
`results/proto-native-loop-placement-short-20261010/`. Separate guests and
changed instruction lengths prevent a causal cross-run branch-width price.

## Notice it early

Disassemble object relocations and the final linked executable. Confirm actual loop addresses, branch widths and skipped padding before timing; keep the initial failed-shape control alongside the corrected one.

## Related lessons

[Explicit relocations](explicit-relocations.md), [linked MC PCs](linked-mc-pcs.md), [resident JIT timing](px2-resident-jit-timing-spread.md), [native scratch boundaries](px2-native-scratch-access-boundaries.md).
