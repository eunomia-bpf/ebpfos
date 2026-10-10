# Callback pointer-merge dispatch preparation and failed controls

Recorded from `results/sc-merge-dispatch-20261010/`. Saved host commands compile LLVM 18 C++ read-residence controls against small C fixtures/objects using libbpf BTF. This is compiler-query preparation with no scoped Linux stock load or KVM execution.

The [field query](sc-merge-dispatch-20261010.field-query.csv) retains closed/encoded field observations, targets, producers and dispatcher names from `control.json`. The existing read control initially asserts `directTargets==3` and fails after lowering reports. That failure is an observed host control result; the query's closed fields do not certify the intended direct-dispatch comparison. A later control-build attempt fails because the metadata operand iterator yields a temporary pointer value; the [iterator lesson](../../lessons/named-metadata-iterator-yields-pointer-values.md) preserves the actual toolchain diagnostic.

The [later commands](sc-merge-dispatch-20261010.commands.csv) select compatible, observer and mismatched controls plus a baseline build, but retain no return status for those invocations in this snapshot. Empty later build logs cannot supply a terminal passing comparison. Original diagnostic extracts remain in the index.

Current assessment: active source/control work, with final outcomes not retained. The producer subsequently moved the expanded output to `results/sc-merge-dispatch-20261010.tar.gz`; this record retains the earlier failed-control snapshot, and the later archive awaits its own review. No automatic merged-dispatch correctness, source pointer authority, stock admission, execution or WK gain is inferred.

Storage, date and raw status are in the [index](INDEX.md). The expanded raw was archived by its owner; current availability is in the index. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.

The producer subsequently archived completed paired controls. The [archive analysis](sc-merge-dispatch-20261010.tar.gz.md) and [paired CSV](sc-merge-dispatch-20261010.tar.gz.paired-controls.csv) retain successful host dispatch checks separately from this preparation snapshot and its failed attempts; no stock admission or guest execution is established.
