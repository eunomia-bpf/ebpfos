# proto-bpf-loop-four-static-dispatch-20261010

Recorded from `results/proto-bpf-loop-four-static-dispatch-20261010/`. Storage, age and raw availability are in the [inventory](INDEX.md).

This complete KVM fixture compares a static noinline record selector with a global noinline selector in the same bound-40, four-visit, remainder-last walk. Both use a pointer to commands, a 64-bit count, an internal masked scalar record index, the same recurrence bodies and `-fno-strict-overflow`. Clang/LLVM 18.1.3 emits BPF v3; the guest is stock Linux 7.1.8 #10 built October 6, with unchanged verifier and budgets.

The [admission CSV](proto-bpf-loop-four-static-dispatch-20261010.admission.csv) shows that both selectors load, with substantially more completed verification work for static linkage. The retained BTF table explicitly distinguishes `static_record` linkage 0 from `inline_record` linkage 1. The stock source separately verifies reachable globals, while static calls retain caller context. Entry text bytes agree before relocation; relocation targets differ. Loaded instruction size, caller frame and JIT size agree. Those observations support a linkage-dependent work difference; final statistics and one safe-function message do not expose every internal state or establish its precise pruning cause. `rc=0` is the successful load verdict; the retained nonzero errno after success is not a rejection.

Both admitted BPF variants and separately compiled native variants match the independent oracle over requested counts through the bound and forward, backward, alternating and seeded-random walks. Input, length and command preservation checks are retained in `checks.txt.gz` and its observation extract. The audit also covers oracle cases outside the requested execution range. No timing was requested, so fewer verifier states or identical JIT sizes supply no cycle comparison.

Current assessment: the fixture remains evidence that a real function boundary and its BTF linkage affect stock verification work. It is not a generic Linux lowering, WK admission gain, eBPF kernel boot or proof of all writes and interleavings. The preceding [global outlining lesson](../../lessons/px2-global-record-dispatch-admits-with-more-stack.md) supplies the earlier inline-versus-global comparison; this saved static control answers its remaining attribution question without changing verifier semantics.

Earlier observation extracts: [proto-bpf-loop-four-static-dispatch-20261010.001.csv](proto-bpf-loop-four-static-dispatch-20261010.001.csv).

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.

Published related evidence: [px2-static-record-dispatch-admits-with-more-work.md](../../lessons/px2-static-record-dispatch-admits-with-more-work.md).

Published related evidence: [proof-delta.csv](../../../experiments/proto/archive/loops/bpf-loop-four-static-dispatch/proof-delta.csv).
