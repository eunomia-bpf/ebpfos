# p-ir-debug-linkage-20261002.tar.gz

Reviewed 2026-10-10. Raw: `results/p-ir-debug-linkage-20261002.tar.gz`. Storage, availability and freed allocation are in the [index](INDEX.md).

This replay corrected debug metadata after the entry-root pass made the saved `hrtimer_active` and `xfrm_policy_lookup_inexact_addr` closures local. The [committed experiment analysis](../toolchain-before-end-state/orphaned-bindings/p-entry-root/ir-debug-linkage.md) records LLVM 18.1.3 metadata remapping, verification/code-generation diagnostics and two real four-vCPU KVM loads on the saved experimental image. No guest or compiler was rerun in this review.

The [supplemental CSV](p-ir-debug-linkage-20261002.tar.gz.diagnostics.csv) names object path, BTF function ID, linkage and prototype ID from the headerless linkage tables. Archived C readers print the path and `FUNC id/linkage/proto` fields using libbpf's function type, `btf_vlen` and prototype type ID. Static source-function metadata and global probe-entry metadata agree pairwise with the earlier objects. The retained current/prior code disassembly texts also compare equal; this checks the saved text comparison, not a new code-generation run. The original positional extract remains below, and these named cells resolve its schema hold.

Metadata consistency did not admit either program. The timer load rejects a scalar nested-base access; the xfrm load rejects the source retry loop as infinite. Both guest logs reach the recorded end marker, with failed load outcomes retained in the CSV. An expected guest debug exit is not successful BPF execution. The distinction between LLVM linkage and debug/BTF visibility still matters today, but this historical arena/entry diagnostic establishes no current stock admission, whole-image gain or eBPF kernel boot. Images, IR, BTF and executables were not copied.

Reader inspection version: 9.

Table format revision: 2.

Key-data format revision: 2.

CSV extracts: [p-ir-debug-linkage-20261002.tar.gz.001.csv](p-ir-debug-linkage-20261002.tar.gz.001.csv), [p-ir-debug-linkage-20261002.tar.gz.diagnostics.csv](p-ir-debug-linkage-20261002.tar.gz.diagnostics.csv).
