# Bounds for exact fields of global record arrays

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Refine only the row index of a direct complete integer-field read from an actual fixed global array. Require constant member offsets and `inbounds` or a nonwrapping signed row scale; retain the original load. | **WK delta pending.** Expected two measured candidates: `mpc_ioapic_id` and `mpc_ioapic_addr`. Both independently pass scoped canonical stock KVM; old objects reproduce the negative-offset rejection. Each repaired object processes 10 instructions, with limits unchanged. | 4,096 separate native/eBPF KVM pairs, zero differences across six words; 1,562 distinct returns. Three compiled exports independently safe, 279 instructions processed. Exports configure the record array and read its selected fields/state. |

[CSV](RECORD-ARRAY-BOUNDS-20261010.csv). Raw `results/v-record-array-20261010/`, retained as `results/v-record-array-20261010.tar.gz`: `stock/` has both readers' before/after logs, `generic-final/` the separate guest comparison, and `derived/` the scoped inputs, executed artifacts and frozen compilers. Canonical IR/BTF/images were read in place. Only these two Linux readers were loaded, and their diagnostic entries were never executed; WK alone measures the whole image.

Host controls cover eight supported functions, 22 exclusions, 151 matching pairs, repeat stability and unchanged native lowering. Pointer fields, stores, partial reads, dynamic subfields, escaping addresses and per-CPU remain excluded. No new memory contract or verifier rule. LLVM 18.1.3/BPF v3; canonical stock/native image and stock test-run image #108 identities are in the CSV.

Failed diagnostics are retained: prepared IDs initially selected unrelated canonical bodies, corrected by the original function-name inventory before compilation; the first generic guest loaded but executed zero BPF cases because the runner requested the source BTF name. The corrected run uses its emitted name. [Access-domain lesson](../../archive/lessons/fixed-array-access-domain-before-refinement.md), [coordinate lesson](../../archive/lessons/instruction-coordinate-domains.md).
