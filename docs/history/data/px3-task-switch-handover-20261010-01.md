# Task handover: failed IR preparation

Raw: `results/px3-task-switch-handover-20261010-01/`.

Clang 18.1.3 linked the small native C++ ring-0 fixture, with an RWX segment warning, then rejected the IR-only compilation because its command contained the link-only `-no-pie` argument under `-Werror,-Wunused-command-line-argument`. No KVM guest followed this attempt. The [measurement extract](px3-task-switch-handover-20261010-01.measurements.csv) records that failure; [commands](px3-task-switch-handover-20261010-01.commands.csv) preserve the actual preparation inputs.

The [producer analysis](../../../experiments/proto/archive/native-abi/task-switch-handover/analysis.md) distinguishes this failure from the [successful retry](px3-task-switch-handover-20261010-02.md). The retry removes link-only flags from the IR command without changing the guest's handover instructions. This remains a driver-option diagnostic, with no task-switch execution or verifier result attributable to this attempt. The [suspended-frame lesson](../../lessons/task-switch-suspended-frame-proof.md) records the preparation trap and the separate continuation obligations.

Storage, date and raw status are in the [index](INDEX.md). Raw retirement follows publication of the analysis and all extracts, subject to age and active-use limits. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.
