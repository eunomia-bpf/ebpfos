# px1-notifier-sleeping-unregister-20261010a

Raw: `results/px1-notifier-sleeping-unregister-20261010a/`. Date, storage and raw availability: [inventory](INDEX.md).

This preparation attempted to build the native sleeping-notifier module against the retained diagnostic kernel build. The build log reports a conflicting declaration for the helper named `start_thread`, colliding with the architecture's existing function. No console or workload verdict is present. The CSV preserves this failed build; it establishes no KVM execution, unregister result or BPF admission. The later attempts use a renamed helper. This review performed no build or guest run.

CSV extracts: [px1-notifier-sleeping-unregister-20261010a.001.csv](px1-notifier-sleeping-unregister-20261010a.001.csv).

Reader inspection version: 9.
Table format revision: 2.

The subsequently [pushed owner analysis](../../../experiments/proto/archive/runtime/notifier-sleeping-unregister/analysis.md) and [measurement CSV](../../../experiments/proto/archive/runtime/notifier-sleeping-unregister/measurements.csv) preserve all attempts, including repeated partial module-initializer sequences in the failed guests. These sequences remain partial attempts rather than completed independent matrices.
