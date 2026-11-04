# px1-drain-cross-component-20261010a

Recorded from `results/px1-drain-cross-component-20261010a/`. Storage, date and raw status are in the [index](INDEX.md).

This native four-vCPU KVM fixture uses two closed component gates, native wait queues and a shared spinlock. Each already active root captures old-generation permission, completes a local descendant and then enters the other component. Managers close independently; controlled first-root return exposes publication before the other root's later cross-entry. Policies compare origin-only permission/local drain, pair permission/local drain and pair permission/pair drain. Observation windows are finite, with a documented rescue for the blocked origin-only policy.

The [component cases](px1-drain-cross-component-20261010a.cases.csv) preserve root, local, cross and late generation tags, counts, intermediate checkpoints, waiters, publication order and measured intervals. Origin-only permission blocks the cross-calls and requires rescue. Pair permission with local-only draining progresses but allows an old cross-entry after destination publication: a zero local active count omits a future call from a still-live root elsewhere. Pair draining postpones publication until both counts reach zero; saved cross-calls precede publication and old-after-publication stays zero.

All unrelated late callers remain blocked through observation until reopening. The module pass and zero guest exit include the expected unsafe-policy observations; they are not claims that every policy safely retires code. The root's cross-entry timestamps belong to the originating component, so comparison uses its destination publication. Timings include scheduling, controller gates and any deliberate hold/rescue. This is native generation-tag execution with all bodies resident and no data/code retirement, general closure discovery, atomic publication or BPF admission. The [owner analysis](../../../experiments/proto/archive/runtime/drain-cross-component/analysis.md) and [lesson](../../lessons/px1-drain-cross-component.md) retain the obligation.

Earlier observation extracts: [px1-drain-cross-component-20261010a.001.csv](px1-drain-cross-component-20261010a.001.csv).

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.

Published related evidence: [measurements.csv](../../../experiments/proto/archive/runtime/drain-cross-component/measurements.csv).
