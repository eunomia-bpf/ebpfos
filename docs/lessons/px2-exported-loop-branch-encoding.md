# Exported loop labels changed the native branch encodings

The [native loop-placement prototype](../../experiments/proto/native-loop-placement/README.md)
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

Inspect object relocations and final instruction lengths before treating a
source-level label or alignment request as an unchanged machine loop. Exporting
a reporting symbol need not make it the branch operand. Shortening these
native branches was a fixture correction; no BPF bytecode, verifier, JIT,
kernel or product compiler was changed. Current P4/P6 obligations stay in
[design.md](../design.md), and real execution evidence in
[AGENTS.md](../../AGENTS.md).

Both raw runs remain compressed under
`results/proto-native-loop-placement-20261010/` and
`results/proto-native-loop-placement-short-20261010/`. Separate guests and
changed instruction lengths prevent a causal cross-run branch-width price.
