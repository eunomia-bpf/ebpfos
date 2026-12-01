# v-loop-array-bounds-20261010

Raw: `results/v-loop-array-bounds-20261010/`. Date 2026-10-10; workstream V. Current storage, age and availability are in the [inventory](INDEX.md).

This snapshot is a host-only scoped before/after pipeline check for the actual `find_irq_entry` body. Saved commands run LLVM 18 passes, the component driver against canonical BTF read in place, and BPF v3 code generation. The baseline recognizes fixed indexing for `ioapics`; the candidate additionally reports `mp_irqs` accesses. Both saved code-generation commands return success. The extract preserves pass diagnostics and command exits; those host outputs do not establish stock admission, execution, memory safety of the changed rule or a WK gain. No guest log or differential result is present in this snapshot. Raw remains held for the owner's completed experiment evidence.

CSV extract: [v-loop-array-bounds-20261010.001.csv](v-loop-array-bounds-20261010.001.csv). This data review ran no compiler or guest and copied no images, IR or BTF.

Reader inspection version: 9.

Table format revision: 2.

Key-data format revision: 2.
