# px1-rollback-published-reference-20261010a

Recorded from `results/px1-rollback-published-reference-20261010a`. Storage, age and raw availability are in the [inventory](INDEX.md).

This native four-vCPU KVM module publishes a generation-2 object through an RCU owner pointer, injects failure by restoring generation 1, completes an RCU grace period and drops the replacement's staging reference. A completion-gated reader acquires before publication, during publication or after rollback. One method retains an owning reference acquired under RCU; the control retains no pointer and reloads the owner before use. Both use the same native layout and copied scalar state. Diagnostic Linux `b809cfaaf37b-dirty` #63 uses GCC 13.3.0; no BPF compilation or admission ran.

The [case CSV](px1-rollback-published-reference-20261010a.cases.csv) shows that a saved reference acquired during publication still selects and updates generation 2 after owner restoration and the grace period. Its final release permits replacement destruction with the updated value; generation 1 stays unchanged. Reload controls subsequently select generation 1, and replacement storage is freed before use. Saved acquisitions in the other phases also use generation 1. Reference/destruction checks pass, the module result is pass and the guest reports zero exit. This demonstrates safe lifetime with abandoned state still observable, rather than a dangling-pointer use or complete rollback.

Recorded grace and replacement-retention intervals include controlled gate handoff and imposed reader sleep; destruction timestamps precede native `kfree` and do not time completion of that call. Current assessment: RCU completion does not revoke escaped owning references or reverse their writes. The [rollback lesson](../../lessons/px1-rollback-published-reference.md) applies this result to publication. The reload control intentionally changes object selection and is not an automatic semantics-preserving Linux rewrite. No code replacement, changed layout, automatic alias revocation, general switch latency or eBPF kernel result follows.

Published related evidence: [analysis.md](../../../experiments/proto/archive/runtime/rollback-published-reference/analysis.md).

Published related evidence: [measurements.csv](../../../experiments/proto/archive/runtime/rollback-published-reference/measurements.csv).

Earlier observation extracts: [px1-rollback-published-reference-20261010a.001.csv](px1-rollback-published-reference-20261010a.001.csv).

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
