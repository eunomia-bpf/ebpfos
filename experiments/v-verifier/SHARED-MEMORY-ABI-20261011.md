# Shared memory-call ABI

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Remove the size cutoff for bound, acyclic wide-memory calls; inline eligible direct calls while retaining original interfaces and source effects. | Pending WK's next containing full run. Scoped `ebpfos_btf_struct_access` and `btf_struct_ids_match` now compile; no Linux load claimed. | 8,192 separate native/eBPF KVM pairs, zero differences across six outputs. Four globals independently safe; 1,857 processed instructions, unchanged limits. |

WK `081925Z` has 69 original linked-register-call failures and 59 argument-ABI failures. Core samples of the larger cluster use custom user-access register interfaces, not C prototypes. In the next cluster, both selected BTF callers fail at shared `btf_struct_walk`; matching compiler pairs now emit them. All their remaining direct callees are compiled in WK's checkpoint. Twenty host controls pass, including retained exports/address uses, source-write declarations, binding exclusions and recursion refusals. WK `052645Z` still admits all four earlier V regression repairs; current admission results remain pending.

The existing generic memory control uses a large helper from two callers, with 4,096 pairs per caller and per alias choice. Native Linux executes the original helper; BPF retains 48 volatile stores in each expanded caller. LLVM 18.1.3; separate native Linux #10 and BPF Linux #108 KVM guests, four vCPUs. No pointer/write contract or per-CPU change. Initial incomplete host launches and a corrected diagnostic metadata assertion remain in raw evidence.

[Key CSV](SHARED-MEMORY-ABI-20261011.csv), [paired observations](SHARED-MEMORY-ABI-20261011.cases.csv). Raw `results/v-linked-call-abi-20261011/`, compressed as `results/v-linked-call-abi-20261011.tar.gz`: frozen sources/binaries, scoped inputs/stages, host controls, executed artifacts and complete guest/verifier logs. Canonical IR/BTF/images stayed in place; WK remains the sole whole-image batch.
