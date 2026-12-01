# Scaled nonzero guards

In the lifted fill pilot, the source checks `x & 56 != 0`, shifts that result
right by three and decrements the quotient to zero. The stock verifier narrows
the masked value's interval to `[1,56]`, but its quotient interval still includes
zero. The impossible zero-count loop then wraps and reaches a rejected store
at offset 262 in a 256-byte map. Raw failure:
`results/p-asm-set-pointer-visible-20261007/bpf-verifier.log`.

The C++ function pass `ebpfos-scaled-nonzero-guards` normalizes an existing
zero equality/inequality test when a dominated logical shift uses the same
value. LLVM KnownBits must prove that all bits discarded by that shift are
zero. For shift amount `k`, this proves `x == 0` if and only if
`(x >> k) == 0`. The pass computes the existing quotient before the guard,
uses it in that guard, and shares it with dominated uses of the old shift.
The shift is less than the integer width. No source predicate or loop count
changes, and no additional test, assumption or runtime bound is introduced.
Logical shifting is pure and non-trapping; moving it does not move any memory
effect. The pass is applied after optimization so the guard and loop retain
their common scalar expression for BPF code generation.

Host tests compare 1,024 complete guarded countdown executions and guard bytes,
including all possible zero/seven quotient values. Unknown discarded bits and
shifts that precede the guard remain unchanged. Admission still depends on
the stock verifier and is reported separately by the assembly workstream.
