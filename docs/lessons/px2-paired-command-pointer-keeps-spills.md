# Advancing command pointers saved text and verification work but kept spills

The [paired command-pointer prototype](../../experiments/proto/bpf-loop-paired-command-pointer/README.md)
compares masked unsigned 32-bit command ordinals with advancing volatile byte
pointers at bounds 31/32/33. Both make an odd first visit followed by two-visit
countdown groups, preserving valid-domain command reads and recurrence writes.
No command wrapping occurs in this domain. Clang 18.1.3/LLVM 18 BPF v3 code
runs in one real KVM guest reporting Linux 7.1.8 #10, with unchanged stock
verifier, JIT and budgets; native variants execute separately, untimed.

[All six loads admit](../../experiments/proto/bpf-loop-paired-command-pointer/admission.csv).
Pointer progress saves 34,319 processed instructions at bound 31 and 105,925
at 32/33. Total states rise by 276 at 31 and fall by 367 at 32/33. Peak states
increase by 62/32; maximum states per instruction fall by two at 31 and rise
by two at 32/33. These counters measure different things. Successful logs
have final statistics only; neither smaller text nor these deltas explain a
particular pruning cause.

Pointer entries shrink from 162 to 153 BPF slots and from 765 to 727 entry
JIT bytes. Both retain 16-byte frames and two static stack loads/stores.
Native entries grow from 641 to 657 bytes. Eight recurrence bodies remain
shared with zero-byte BPF frames; each entry retains 24 direct call sites.
[Saved code](../../experiments/proto/bpf-loop-paired-command-pointer/loop-code.csv)
shows a pointer PHI and direct group command loads at pointer offsets 0/1,
with two-byte pointer progress. The control rebuilds masked ordinal addresses.
Initialization, address arithmetic, instruction order and layout also change;
this comparison does not isolate one verifier instruction or mechanism.

All 3,168 BPF and 3,168 native valid-domain checks match an independent
4,096-case oracle. Final snapshots do not prove each intermediate write or
Linux equivalence. Explicit pointer progress reduced processed work and BPF
text without removing spills; smaller BPF text did not imply smaller native
text, fewer peak states or a speedup. This is no generic lowering or WK gain.

Raw: `results/proto-bpf-loop-paired-command-pointer-20261010/`. The cited README
and adjacent CSVs analyze the KVM run; compressed sources, compiler output,
stock logs, public dumps and generated work remain. No full-image batch,
canonical input copy, kernel/product change or bytecode rewriting.
