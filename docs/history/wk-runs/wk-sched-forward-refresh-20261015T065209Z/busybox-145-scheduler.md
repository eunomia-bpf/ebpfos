# Original BusyBox regressions on the scheduler cut

This completed module cut measures **14 of the original 145 names**; the other 131 are outside its scope. Own-body admissions under the scheduler native boundary: **1**. This is not a new BusyBox-path measurement or a recovery claim for the original BusyBox boundary. [Names, original owners/commit evidence and current stops](busybox-145-scheduler.csv); [counts and same-module movement](busybox-145-scheduler-counts.csv).

Scheduler first stops: dependency not compiled: **9**; native-boundary: outside module function lacks a checked native binding: **3**; admitted: **1**; pointer_provenance: # invalid mem access 'scalar': **1**. Same-module movement: {'unchanged first stop': 14}. Original commit attributions remain evidence about the earlier entry/contract changes; changed compiler and registered image do not isolate the cause of later movement. Missing real internal callees remain dependency-not-compiled obligations.

This is a read-only join of the [completed scheduler result](analysis.md), whose raw source is `results/wk-sched-forward-refresh-20261015T065209Z/sched/`, and the [original attribution](../wk-module-cut-20261015T044116Z/regressions.md). No compiler or KVM calls are added. The latest complete BusyBox comparison still [tracks all145 separately](../wk-scheduler-cut-20261015T052501Z/busybox-145-current.md).
