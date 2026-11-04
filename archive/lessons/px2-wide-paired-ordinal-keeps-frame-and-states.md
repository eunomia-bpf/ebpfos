# Widening the paired-loop command ordinal kept its frame and state totals

A wider source ordinal can survive optimization without reducing spills or the verifier's state totals. Here equal BPF slot counts also concealed larger JIT/native text, while six fewer processed instructions supplied no meaningful solution to the large verification cost.

## What happened

On 2026-10-10, [afffaf21](https://github.com/eunomia-bpf/ebpfos/commit/afffaf2118fcf533eaf1601e352286ed8de87dbe) published the following bounded KVM comparison, after a separate failed harness build.

The [ordinal-width prototype](../../experiments/proto/archive/loops/bpf-loop-paired-ordinal-width/README.md)
changes only a command ordinal and its inlined helper parameter from unsigned
32-bit to unsigned long 64-bit. An odd first visit precedes two-visit countdown
groups; captured count and groups remain 64-bit, cursor 32-bit. Clang 18.1.3/
LLVM 18 BPF v3 code runs in one real KVM guest reporting Linux 7.1.8 #10.
Stock verifier, JIT and budgets remain unchanged.

[Admission data](../../experiments/proto/archive/loops/bpf-loop-paired-ordinal-width/admission.csv)
show all six forms admit at bounds 31/32/33. Wide forms use 657,775 processed
instructions at 31 and 805,233 at 32/33: exactly six fewer than controls.
Total states, peak states and maximum states per instruction are identical
in every pair. Successful logs retain final statistics only; the observed
difference does not identify a state-pruning cause.

Both forms have 162 entry slots, 24 direct call sites, 16-byte frames and
two static stack loads/stores. Wide entry JIT text grows from 765 to 768
bytes; native text grows from 641 to 673 bytes. Optimized IR and BPF retain
the chosen ordinal width, and odd-visit ordinal initialization moves around
cursor selection. Command addresses still use masks; group countdown and
spills remain unchanged. [Saved code](../../experiments/proto/archive/loops/bpf-loop-paired-ordinal-width/loop-code.csv)
records 19 differing unlinked bytes and equal relocation records in each
pair. Width and initialization order change together, despite equal sizes.

## Root cause

The source type change altered generated arithmetic width and ordinal initialization order while retaining the countdown, masked addresses and spills. Equal state totals and six fewer processed instructions do not isolate a pruning mechanism; assigning one would be inference without detailed successful verifier states. [Code and proof differences](../../experiments/proto/archive/loops/bpf-loop-paired-ordinal-width/README.md).

All 3,168 BPF and 3,168 separately executed native cases match an independent
4,096-case oracle. These valid guarded cases establish no Linux equivalence,
intermediate-write proof or speedup. Source width alone did not remove the
large verification cost or the spills. Equal BPF slot counts did not imply
equal machine-code sizes, and the result supplies no generic lowering or WK gain.

Raw: `results/proto-bpf-loop-paired-ordinal-width-20261010-2/`. The cited README
and adjacent CSVs analyze the KVM run; compressed sources, compiler output,
stock logs, public dumps and generated work remain. No full-image batch,
canonical input copy, kernel/product change or bytecode rewriting.

## Options and trade-offs

The 32-bit form keeps smaller JIT/native entries here; the 64-bit form saves six processed instructions but keeps the same frame/state totals and adds three JIT bytes and 32 native bytes. Both preserve the tested guarded visits, whose counts cannot overflow either ordinal. Choosing a width by source spelling or slots alone ignores these measured costs. An advancing command pointer is a proposed different addressing design, not a tested improvement in this report. Generic Linux lowering would require actual source bounds/effects and broader compiler effort under [Design P2/P4/P6](../../docs/design.md); no runtime speed or admission gain follows from this fixture.

## Decision and rule location

Neither width became a product preference. The [prototype README](../../experiments/proto/archive/loops/bpf-loop-paired-ordinal-width/README.md) owns its bounded comparison; [Design](../../docs/design.md) owns faithful compilation and stock admission, and [AGENTS.md](../../AGENTS.md) owns honest execution scope. The million-instruction verifier limit remains unchanged.

## Notice it early

Check optimized IR width, ordinary emitted bytes/relocations, loaded/JIT sizes, spills and stock work separately. Preserve empty/one-visit controls and distinguish the failed host build from the corrected guest run. Do not promote final snapshots to an intermediate-write or concurrency proof.

## Related lessons

[Odd-visit placement](px2-odd-first-visit-saves-stack-increases-work.md), [derived ordinals and pointer progress](px2-derived-ordinal-restores-pointer-progress.md), [entry renaming](px2-entry-renaming-changed-integer-type.md), [counter width](px2-loop-counter-width.md).
