# Moving the odd recurrence step changed proof work without changing code size

[Prototype and analysis](../../experiments/proto/paired-odd-placement/README.md),
[eight-row CSV](../../experiments/proto/paired-odd-placement/results.csv), raw
`results/proto-paired-odd-placement-20261010/`. LLVM 18.1.3/O2/BPF v3,
unchanged stock Linux 7.1.8 #10 in one-vCPU KVM; no product compiler change
or WK admission gain.

A pure unsigned recurrence with a source-defined 0–63 step count was
implemented as pairs plus one odd step, placed either after or before the
loop. All eight programs loaded and matched 32,768 native cases, including
odd, nonzero even and zero counts. Both placements kept two 64-bit scalar
arguments, one shared call, identical caller bytes before relocation,
19 callee slots, 81 whole-program slots and 414 JIT bytes. Loaded callee
bytes matched emitted bytes. LLVM fused each pair into the same multiply
and add constants; moving the odd branch changed callee ordering and
register assignments.

For ascending caller masks, static processed instructions rose 330→356,
total/peak states 22/22→24/23 and maximum states/instruction fell 5→4.
For descending masks, static processed instructions fell 322→315,
total states stayed 19 and peak states fell 19→17, with maximum four.
Independently verified globals stayed at 259 processed instructions and
maximum three, but total/peak states rose 11/11→12/12 for either mask
assignment. No verifier limit was reached.

Equal source work and equal code size do not imply equal verifier work.
The direction of the static cost change depends on the caller's branch
arrangement in this fixture. Aggregate level-one statistics do not reveal
the exact pruning cause, and JIT bytes do not measure cycles. The odd step
can move here because every update applies the same pure function; real
Linux loops need their effects, early exits and ordering preserved.
