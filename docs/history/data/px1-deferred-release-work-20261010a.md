# px1-deferred-release-work-20261010a

Raw: `results/px1-deferred-release-work-20261010a`. Date, storage and raw availability: [inventory](INDEX.md).

This native-module build fails before KVM because `no_llseek` is undeclared in the configured headers. The CSV preserves the compiler failure and GCC/QEMU identity. There is no guest output in this attempt. The later [successful run](px1-deferred-release-work-20261010b.md) is a separate record; its success does not erase this failed build.

CSV extracts: [px1-deferred-release-work-20261010a.001.csv](px1-deferred-release-work-20261010a.001.csv), [measurements.csv](../../../experiments/proto/archive/runtime/deferred-release-work/measurements.csv).

Reader inspection version: 9.
Table format revision: 2.
