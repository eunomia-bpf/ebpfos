# Bound memory-helper calls

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Inline small bound memory helpers without requiring LLVM's `norecurse` optimization fact; retain the selected-helper cycle check | WK pending; four scoped Linux argument-count compilation failures removed | Fresh separate native/eBPF KVM guests: 8,192 pairs, zero differences |

Two sysfs callers (`sysfs_add_file_mode_ns`, `sysfs_add_bin_file_mode_ns`)
inline the complete `__kernfs_create_file` body. `acpi_run_osc` and
`acpi_osc_handshake` inline `acpi_eval_osc`. All four baselines reproduce
WK `020934` argument-count errors; candidates emit with that run's seven
lowering stages. Original helper interfaces, source write declarations and
remaining callees stay required. No Linux admission is claimed here.

Fourteen host controls pass, including self/mutual recursion exclusions,
open-callee preservation and repeated preparation. The generic control removes
only the missing optimization fact and observes all five aliased cells plus
the result through compiled exports. Stock Linux #108 independently accepts
three exports (158 processed instructions); LLVM 18.1.3, limits unchanged.
No pointer/write contract or per-CPU rule changes.

[Key data](MEMORY-CALL-NORECURSE-20261011.csv) and
[paired observations](MEMORY-CALL-NORECURSE-20261011.cases.csv) cite
`results/v-memory-inline-callers-20261011/`, compressed as its adjacent
`.tar.gz`: compiler sources, scoped inputs/lowering, executed artifacts and
guest logs. Canonical IR/BTF/images remain references. The earlier screen's
xattr baseline CSV label is corrected against its retained codegen log.
