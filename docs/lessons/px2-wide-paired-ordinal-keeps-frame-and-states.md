# Widening the paired-loop command ordinal kept its frame and state totals

The [ordinal-width prototype](../../experiments/proto/bpf-loop-paired-ordinal-width/README.md)
changes only a command ordinal and its inlined helper parameter from unsigned
32-bit to unsigned long 64-bit. An odd first visit precedes two-visit countdown
groups; captured count and groups remain 64-bit, cursor 32-bit. Clang 18.1.3/
LLVM 18 BPF v3 code runs in one real KVM guest reporting Linux 7.1.8 #10.
Stock verifier, JIT and budgets remain unchanged.

[Admission data](../../experiments/proto/bpf-loop-paired-ordinal-width/admission.csv)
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
spills remain unchanged. [Saved code](../../experiments/proto/bpf-loop-paired-ordinal-width/loop-code.csv)
records 19 differing unlinked bytes and equal relocation records in each
pair. Width and initialization order change together, despite equal sizes.

All 3,168 BPF and 3,168 separately executed native cases match an independent
4,096-case oracle. These valid guarded cases establish no Linux equivalence,
intermediate-write proof or speedup. Source width alone did not remove the
large verification cost or the spills. Equal BPF slot counts did not imply
equal machine-code sizes, and the result supplies no generic lowering or WK gain.

Raw: `results/proto-bpf-loop-paired-ordinal-width-20261010-2/`. The cited README
and adjacent CSVs analyze the KVM run; compressed sources, compiler output,
stock logs, public dumps and generated work remain. No full-image batch,
canonical input copy, kernel/product change or bytecode rewriting.
