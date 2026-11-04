# Required source objects versus explicit linked-image preparation

Recorded from `results/p-required-objects-20261010.tar.gz`. LLVM 18.1.3 host preparation references canonical `20261006-2d3e88d9f` inputs in place and the saved compiler snapshot from `p-encoded-refusals-20261010.tar.gz`. It compares explicit linked-image extents with restored small source objects, retaining ordinary relocation and exception descriptors available in those objects. The [function outcomes](p-required-objects-20261010.tar.gz.function-outcomes.csv) and [scope](p-required-objects-20261010.tar.gz.scope.csv) preserve each decoded/lifted/refused function and the old missing-input control.

The old control returns success when source objects are absent and matches explicit linked-image-only preparation. Restored objects recover additional definitions and expose later ABI, local-frame, relocation, fault-recovery and unsupported-instruction barriers. A lifted definition in this report is neither an emitted/admitted closure nor an executed replacement. The report explicitly says admission was not measured. The [input-lifetime lesson](../../lessons/cleanup-external-document-consumers.md) records the earlier missing assembly-source objects.

Current assessment: host source-object evidence only. Silent missing-input fallback can change the prepared subject; explicit linked-image controls remain distinct from source-object-required preparation. The [completed producer report](../../../experiments/p-asm-files/BATCH.md) now makes required-source preparation refuse missing/empty archives before replacing the catalog. Explicit linked-image preparation remains a separate mode. Both overlays pass host LLVM verification. No BPF stock load, KVM comparison, whole-image gain or speed claim is retained.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
