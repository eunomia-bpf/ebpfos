# px1-notifier-sleeping-unregister-20261010d

Raw: `results/px1-notifier-sleeping-unregister-20261010d/`. Date, storage and raw availability: [inventory](INDEX.md).

The native module compares blocking and SRCU notifier chains during a sleeping callback, concurrent unregister, a late call and a pinned timer wake. Commands retain four-vCPU `-enable-kvm -cpu host` execution against the existing diagnostic image; guest identity remains in the original CSV. Kind 0 is blocking and kind 1 is SRCU, as declared by the retained source. No BPF compiler or stock admission is involved.

The corrected final join skips a second wait when the early late-caller wait already consumed its token. The complete run passes. Blocking unregister waits with the old callback still reachable and a later caller blocked; SRCU removes reachability first and permits a later caller to return while the old callback still sleeps. That old callback writes state on wake before unregister returns. Final calls enter no removed callback.

The [case CSV](px1-notifier-sleeping-unregister-20261010d.cases.csv) names phase reachability, callback activity, shared-state updates, completion snapshots, errors and timestamps while retaining failure/exit records separately. The [completion lesson](../../lessons/px1-completion-token-second-wait.md) records the observed double-wait bug. Module text, chain heads, notifier block and state stay resident throughout; this native behavior does not establish safe component replacement or unloading. Observations remain valid for this fixture and image, without a general lifetime proof. This review ran no compiler or guest.

CSV extracts: [px1-notifier-sleeping-unregister-20261010d.001.csv](px1-notifier-sleeping-unregister-20261010d.001.csv), [px1-notifier-sleeping-unregister-20261010d.cases.csv](px1-notifier-sleeping-unregister-20261010d.cases.csv).

Reader inspection version: 9.
Table format revision: 2.

The subsequently [pushed owner analysis](../../../experiments/proto/archive/runtime/notifier-sleeping-unregister/analysis.md) and [measurement CSV](../../../experiments/proto/archive/runtime/notifier-sleeping-unregister/measurements.csv) preserve all attempts, including repeated partial module-initializer sequences in the failed guests. These sequences remain partial attempts rather than completed independent matrices.
