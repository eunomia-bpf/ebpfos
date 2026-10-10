# KOperation whole-tree round 4

The generator now supplies a verifier proof sequence and native x86 emit for
64-bit bit test, set, and reset. These handle x86 bit indexes across word
boundaries. Twenty of 38 measured candidate asm forms are descriptor-backed;
three pointer-valued atomic forms, 12 per-CPU/current forms, two compiler
barriers, and one hardware barrier still lack the required pointer or ordering
contract. The remaining candidate forms are listed in `candidates.tsv`.

Kernel `8d3607b8e` passed a real 4-vCPU KVM guest run at
`results/p-kop-20261001/round-10-bit64/`. The verifier accepted four bit
proofs. Each JIT image contained the selected native instruction bytes and
returned the expected old bit; the final two-word map value matched the
native operation, including bit 67. The preceding xadd concurrency probe
still matched 4,000 KOperation calls against a native atomic counter; all
12 prior 32/64-bit atomic cases passed. This bounds the evidence to tested
map-value pointers and indexes.

The Clang/LLVM smoke run at
`results/p-kop-20261001/compiler-smoke-round4/` lowered all 20 ready forms
to BPF ELF: one xadd, six atomic64, eight atomic32, and five bit64 calls.
Whole-tree round raw output is
`results/p-kop-20261001/{whole-tree-round-4,whole-tree-round-4-kvm}/`.
**26/139 reach BPF codegen**, up one (proc coredump filter); all 26 were
tried in KVM. **0/139 reach verifier acceptance; 0/139 take over.** Twenty-three
ELFs stop at missing external BTF, one at missing program type, one at an
unsupported extern section, and one has no recognized program. Of the 113
codegen stops, 53 are x86 register constraints, 28 unmapped asm, 26 BPF call
ABI, three memcpy builtin, two signed division, and one return ABI. The raw
IR is gzip compressed; ELF objects and failure logs remain intact.
