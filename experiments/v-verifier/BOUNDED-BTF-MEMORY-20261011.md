# Bounded memory BTF candidate, 2026-10-11

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Materialize an established nonnull memory contract as a byte array: withheld | 0 claimed; neither original first-argument failure changes | 8,192 separate native/eBPF KVM pairs match all six observation words; named global safe, 34 instructions |

[Key CSV](BOUNDED-BTF-MEMORY-20261011.csv). Raw `results/v-bounded-btf-memory-20261011/`, compressed as `results/v-bounded-btf-memory-20261011.tar.gz`. Only WK's two tag-combination failures, `bpf_dynptr_adjust` and `bpf_dynptr_clone`, were compiled through the frozen `115921Z` stages with the candidate type plugin. Both retain first-argument `bpf_dynptr` + `arg:untrusted`; the candidate changes `arg:nonnull` contracts. Executable bytes match both baselines; clone's other BTF argument changes. No original loads ran. The draft and its generic control/test variant were withdrawn; no new pointer/write contract or per-CPU change remains.

The mutable scalar-only control exercises the proposed byte contract, not the originals' const opaque interface or managed dynptr lifetime. LLVM 18.1.3 BPFv3; four CPUs; native canonical image and pushed Clang L1 `abcf8e9b6`, with hashes in the CSV. Invalid/faulting objects are not executed. Initial attempts retain a stale archived-plugin path, a premature codegen label corrected by actual final llc logs, and a successful load followed by a missing emitted-name lookup (zero eBPF cases). Only the corrected paired run supports the differential. Tested compiler binary, candidate source/patch, executed bitcode/ELF, harness and serial/verifier logs are retained; canonical IR/BTF/images stayed in place. WK admission deltas for previously pushed rules remain pending.
