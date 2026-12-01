# Guarded integer round trips

After the byte-address projections are lowered, the original backward copy
loop reaches its tail with a remaining count `r` between 0 and 31. The lifted
assembly computes `zext32(trunc32(r - 32) + 32)`. LLVM's backend retains a
64-bit versus zero-extended 32-bit difference in the pointer adjustment.
The stock verifier follows both scalar ranges separately, allowing a negative
destination offset, and rejects the tail store. Raw failure:
`results/p-asm-memory-projections-20261007/bpf-verifier.log`.

The C++ `ebpfos-guarded-integer-roundtrips` pass recovers an original integer
from a narrowing/zero-extension round trip only where ScalarEvolution proves
`unsigned(value) < 2^n` at that instruction, using existing source guards.
It also recognizes constant addition before and after truncation when the
two constants cancel modulo the narrow width. It checks scalar integer types
and equal original/result widths; different constants, unknown bounds and
intervening freezes remain excluded. All proofs are collected before edits
invalidate the analysis, and tracked values follow earlier replacements.

For the same guarded cancelling-add form, the pass also replaces the narrow
result with a direct truncation of the original value. A tail size comparison
can then share the original count with its full-width address calculation.
Otherwise the separately reconstructed 32-bit count gets its own verifier
identity; its size test does not refine the 64-bit offset. That observed
rejection is retained in
`results/p-asm-memory-count-addresses-20261007/bpf-verifier.log`.

For a defined source execution, truncation retains `value mod 2^n`, modular
constant cancellation preserves that residue, and the proved bound makes its
zero extension exactly `value`. Dropping arithmetic poison flags only refines
executions where the old expression was poison; no defined value changes.
The rule changes no guard, memory access, ordering or loop trip count. It adds
no runtime test, scalar assumption or pointer authority. Ordinary optimization
can then eliminate differences between identical scalar values before pointer
arithmetic reaches the verifier. The rule has no function or opcode cases.

Host tests compare 1,024 wrapped-tail loop results and narrowing boundaries
around `2^32`, and retain unknown bounds, different addends and frozen forms.
These are bounded compiler diagnostics; the assembly workstream records actual
stock admission and separate native/eBPF KVM execution.
