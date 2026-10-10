# v-loop-array-bounds-20261010.tar.gz

Raw: `results/v-loop-array-bounds-20261010.tar.gz`. Date, storage and raw availability: [inventory](INDEX.md).

The [fixed-array loop report](../../../experiments/v-verifier/LOOP-ARRAY-BOUNDS-20261010.md) analyzes this completed archive separately from the earlier [host preparation](v-loop-array-bounds-20261010.md). The compiler uses LLVM loop ranges to prove nonwrapping row offsets and expose unsigned exit comparisons within the actual fixed allocation. The saved CSVs retain host exclusions, compilation/lowering checks, failed prototype/ID/log-buffer attempts, stock load results and separate fixture comparisons.

The actual prepared Linux `find_irq_entry` body loads as an independently checked global in canonical stock KVM; its current-rule baseline fails at the jump limit. That Linux entry is load-only. Separate native/eBPF fixture runs compare array exports and six-word outcomes, including defined early exits with `INT_MAX` counts, and report no differences. Lowering-stage byte comparisons relate the final tested Linux object to the prepared input; they do not establish execution of its diagnostic entry. Failed generic attempts execute no BPF cases and remain failures. A larger diagnostic log buffer resolves the saturated-log attempt without changing verifier budgets.

The scoped load and differential observations hold for these saved inputs and compiler flags. They supply no whole-image admission delta, current closure-complete count or eBPF-kernel boot. WK owns that measurement. Canonical IR/BTF/images were read in place; this archive review ran no compiler or guest.

CSV extracts: [v-loop-array-bounds-20261010.tar.gz.001.csv](v-loop-array-bounds-20261010.tar.gz.001.csv), [LOOP-ARRAY-BOUNDS-20261010.csv](../../../experiments/v-verifier/LOOP-ARRAY-BOUNDS-20261010.csv).

Reader inspection version: 9.
Table format revision: 2.
