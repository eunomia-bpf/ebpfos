# Two compiled components under one BusyBox workload

`--busybox-multi` loads the eight-entry VMA/scheduler component and the
three-entry filesystem component together. Each has one object per version,
its own compiled registration journal and its own publication epoch. Eleven
original Linux entries now execute as verified eBPF in the same guest.

Separate native/compiled KVM runs pass 138 checks: eight held exec switches,
eight held file-open switches, sixteen partial-update reversals and removal
of one component while the other stays published. Seventeen BusyBox outputs
and the existing file, type, exec and mapping cases match native Linux.
A fresh standalone eight-entry regression passes 88 checks.

[Analysis](multi-analysis.md), [component objects](../../../archive/experiments/rt-component-runtime/native-entry/multi-data/components.csv),
[independent switches](../../../archive/experiments/rt-component-runtime/native-entry/multi-data/secondary-trials.csv),
[removal](../../../archive/experiments/rt-component-runtime/native-entry/multi-data/secondary-removal.csv), [checks](../../../archive/experiments/rt-component-runtime/native-entry/multi-data/checks.csv).

```sh
python3 experiments/rt-component-runtime/native-entry/run.py --busybox-multi \
  --source-group results/rt-busybox-vma-20261014-04/source.bc.gz \
  --out results/rt-multiple-components
python3 experiments/rt-component-runtime/native-entry/extract_multi.py \
  --run results/rt-multiple-components --out /tmp/rt-multiple-tables
```

The runner additionally reuses the selected filesystem source from
`results/rt-native-entry-lifecycle-20261014-02/source.bc.gz`; it compiles both
versions through the same retained pipeline. Image and compiler prerequisites
are unchanged. `build_secondary.py` only orchestrates the existing C++ tools.
`multi_control.h` supplies workloads and observation/syscall transport; actual
binding, grace-period wait, journal updates and inverses use compiled C plus L1.

These components use compatible existing layouts and switch independently.
This does not implement atomic publication of an incompatible graph, general
source effects or all-user layout migration.
