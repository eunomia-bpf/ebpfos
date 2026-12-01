# Upstream EEVDF bookkeeping repair (job 3106)

This folder holds the committed records of use case B3 of [the use-case inventory](../../../docs/evaluation/use-cases.md#b3-upstream-eevdf-bookkeeping-repair-job-3106): Two upstream commits (`9a8bc9bb4c`, `51b0e68cfa`) change the scheduler's augmented-tree bookkeeping; a stock kernel gets them only by replacing the kernel for every service.

The problem, the change and its scope, the setup, every recorded run with its job id and the other records of this use case are written in that section.

## Reproduce

From the record: `tools/eval/composition/source.py --source kernel/sched/fair.c --recipe kernel/sched/.fair.o.cmd --source-patch experiments/usecases/uc1-specialized/eevdf-augmentation-20261130/upstream-fair.patch --function __enqueue_entity --also-function __dequeue_entity --also-function min_vruntime_cb_rotate`, then `tools/eval/workloads/network.py --package <package>` (full lines in the analysis).
