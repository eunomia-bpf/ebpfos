# Signed ordinal promotion depends on arithmetic compilation rules

A 32-bit source ordinal need not remain 32-bit after optimization. Signedness
changed pointer progress and verification work in a bounded fixture; its
compilation flags limit the result's applicability to Linux.

## What happened

On 2026-10-10 [9cdfbacb](https://github.com/eunomia-bpf/ebpfos/commit/9cdfbacb6d40078b136161f3286ec71f19fb9eb4), the [signedness prototype](../../experiments/proto/archive/loops/bpf-loop-paired-ordinal-signedness/README.md)
changes only an unmasked command ordinal and its inlined helper parameter from
unsigned 32-bit to signed int. Odd-first paired countdown loops use bounds
31/32/33, with nonnegative indices and no overflow. Clang 18.1.3/LLVM 18 BPF v3
uses default overflow rules. One actual KVM run on Linux 7.1.8 #10 keeps the
stock verifier, JIT and budgets unchanged; all six entries admit, and all
3,168 BPF and 3,168 separate untimed native checks match an independent oracle.

[Saved code](../../experiments/proto/archive/loops/bpf-loop-paired-ordinal-signedness/loop-code.csv)
shows signed frontend additions carrying `nsw`, promoted i64 ordinal PHIs,
and a generated advancing pointer with group command loads at offsets -1/0.
Unsigned output keeps i32 PHIs, zero extensions and repeated address formation.
Signed unlinked entry text and relocation records exactly match the preceding
unsigned 64-bit entries. This comparison does not claim loaded/JIT byte identity.
Signed entries save four BPF slots and eighteen JIT bytes but keep sixteen-byte
frames and two static stack loads/stores; native text grows thirty-two bytes.
[Processed work](../../experiments/proto/archive/loops/bpf-loop-paired-ordinal-signedness/proof-delta.csv)
falls by 32,406 at 31 and 55,775 at 32/33, while total/peak states rise.
Successful logs have final statistics only, without a pruning explanation.

Raw: `results/proto-bpf-loop-paired-ordinal-signedness-20261010/`; historical
byte reference: `results/proto-bpf-loop-paired-unmasked-width-20261010/`.
The linked reports and adjacent CSVs analyze both runs; compressed evidence
remains. No Linux function performance, whole-image gain or timing was measured.

## Root cause

The compiler output demonstrates promotion and pointer progress under default
signed overflow rules. It does not identify a particular LLVM pass or verifier
pruning cause. The pinned [kernel Makefile](../../kernel/Makefile), line 1140,
adds `-fno-strict-overflow`; this fixture omitted that flag. Its effect remains
unmeasured. Reading source signedness alone cannot establish the emitted
induction width or applicability to the kernel's arithmetic rules.

## Options and trade-offs

The signed fixture saves BPF/JIT text and processed work, while growing native
text and reported states, without reducing spills. Changing unsigned source
arithmetic generically would need actual range, wrap and effect reasoning.
The next bounded comparison should apply the kernel overflow flag before
claiming any kernel compilation benefit.

Keeping the actual unsigned source and wrap behavior is faithful and requires no compiler change; promoting only a proved bounded nonwrapping induction needs range/effect analysis and compiler work. Assuming default signed no-overflow properties under different Linux flags can change observable arithmetic. The prototype measures no cost of such an analysis and no CPU speedup. Its unchanged stock admission and mixed code/work/state costs fit [Design P2/P3/P4/P6](../design.md) only as a bounded comparison, not a source rewrite.

## Decision and rule location

This remains a prototype observation. [Design](../design.md) owns faithful
source semantics and stock admission; [AGENTS.md](../../AGENTS.md) owns real
execution evidence. The measured domain supplies no general Linux rewrite or
proof of every intermediate write, fault or concurrent behavior.

## Notice it early

Compare frontend overflow flags, optimized induction widths and final pointer
formation under the actual build options; inspect all work/state counters and
spills together. Include actual kernel overflow options before attributing a prototype transformation to Linux compilation. The effect of that flag remains unmeasured in this source snapshot.

## Related lessons

The separate later [overflow-flag comparison](px2-kernel-overflow-flag-reverses-ordinal-promotion.md) now measures the previously open flag question, and the [wide-ordinal comparison](px2-wide-ordinal-keeps-kernel-overflow-flags.md) tests pointer progress with the flag retained. Those results do not retroactively change this default-flags experiment.

[Narrow unmasked ordinals](px2-narrow-unmasked-ordinal-keeps-address-construction.md), [wide ordinal pointer bias](px2-unmasked-ordinal-becomes-biased-pointer.md), [loop counter width](px2-loop-counter-width.md).
