# Whole-kernel compilation and census records

This family retains whole-kernel compilation,normal-load census and closure records from their original image cohorts. The records distinguish prepared source,own-body acceptance,complete call closures and actual execution.

The current build, boot and measurement path is the one persistent tree: tools/aot/tree.mk through tools/aot/pipeline_run.sh and the measurement command. The `run`, `resume-open-image` and `hub-checks` evaluation commands are removed.

Their historical recovery and hub watch/CLI source is preserved in
[archive/tools/eval/whole_image](../../archive/tools/eval/whole_image/README.md).
The current hub module retains the configuration, scoped-library and saved-
report functions used by existing callers; those APIs stay at their original
paths. Archived entry fragments are historical records, not runnable aliases.


## Recorded census and one workload run

The cohort wk-20261010T222602Z records20,965original definitions,14,198compiled,2,958own-body admitted and2,737closure-complete. [The census status](../m2-busybox-set/STATUS.md) and [counts](../m2-busybox-set/STATUS-222602-counts.csv) identify the matching IR,BTF and KVM image;these counts do not establish entry execution or an all-eBPF boot. The source table uses a named run identity rather than a queue job number.

Run one existing configured workload comparison:

```sh
python3 -m tools.eval image-workloads --config experiments/aot/a3d/rung1/config.json --out results/whole-image-workload-example
```

This consumes the configuration's retained matching images and workload files. It produces a finite KVM workload result,not a replay of every historical census entry. Original census raw data is `results/wk-20261010T222602Z/`;configuration measurement raw data remains under the producing persistent tree and is indexed by the corresponding report. Retrieve those matching inputs before historical replay.
