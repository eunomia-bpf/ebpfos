# px1-rollback-counter-copyback-20261010a

Recorded from `results/px1-rollback-counter-copyback-20261010a/`. Storage, age and raw availability are in the [inventory](INDEX.md).

This native four-vCPU KVM fixture retains owning references to an old scalar counter and a copied replacement. The replacement writer runs first. The old writer then runs before the copyback snapshot, between snapshot and merge, or after merge. Completion gates establish those orders. Failure restores the owner pointer, completes an RCU grace period and releases staging/storage references. Four methods retain old state, overwrite it with the replacement snapshot, overwrite it with a snapshot-based combined delta, or atomically add the replacement delta. Diagnostic Linux `b809cfaaf37b-dirty` #63/GCC 13.3.0 runs native atomics; no BPF translation or admission ran.

The [case CSV](px1-rollback-counter-copyback-20261010a.cases.csv) preserves both writers' returned values, snapshots, merged/final values, separately ordered single-counter oracle, reference/destruction observations and measured intervals. Leaving old state loses the replacement update. Absolute copyback loses old updates made before merge. Snapshot-based addition loses the old update made between snapshot and merge. Atomic delta addition preserves the final counter in every saved order but cannot repair the old writer's already returned value when that operation preceded merge. When merge precedes the old writer, combined-state methods also match its observed return. This depends on the tested scalar-addition algebra and ordering; it is not generic rollback of arbitrary state.

The module's pass means the bounded fixture observed its expected discrepancies and lifetime outcomes; it does not mean every method achieved rollback equivalence. All object pairs are ultimately destroyed once, errors remain zero and the guest reports zero exit. Grace/merge intervals include instrumentation and deliberately gated ordering, with no general switch-cost inference.

Current assessment: reconciling final storage and preserving earlier operation results are separate obligations after a replacement becomes visible. Owning references keep both objects safe while they carry diverging state. These outcomes extend the [escaped-reference record](px1-rollback-published-reference-20261010a.md), with no layout change, code replacement, automatic alias revocation, whole-kernel component or performance claim. This data review ran no compiler or guest.

Earlier observation extracts: [px1-rollback-counter-copyback-20261010a.001.csv](px1-rollback-counter-copyback-20261010a.001.csv).

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.

Published related evidence: [analysis.md](../../../experiments/proto/archive/runtime/rollback-counter-copyback/analysis.md).

Published related evidence: [measurements.csv](../../../experiments/proto/archive/runtime/rollback-counter-copyback/measurements.csv).
