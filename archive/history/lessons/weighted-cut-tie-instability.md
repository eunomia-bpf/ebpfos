# One field observation changed the chosen component boundary

A minimum-cut planner minimizes its assigned edge weights, not actual Linux runtime cost. A small workload-count change can select a different grouping at a cost tie and remove an apparent reduction in boundary crossings. [October 2 sensitivity report](https://github.com/eunomia-bpf/ebpfos/blob/ef1c30b9/archive/experiments/p-planner/cut-sensitivity/site-influence.md).

## What happened

On October 2 at 05:20 UTC, [c50dccf6](https://github.com/eunomia-bpf/ebpfos/commit/c50dccf6) scaled the earlier E2 counts by 0, 1, 2 and 10 while retaining one static unit per exact field site. Pipe's combined cut had 273 crossings at 0×/1×, but 275 at 2×/10×: ten functions moved outside, eliminating its two-crossing reduction. Eventfd, brd and dummy placements stayed unchanged; brd/dummy had no matched dynamic weights. This reused saved IR and an earlier KVM trace, with no new guest, admission or execution. Raw: `results/p-cut-sensitivity-20261002/{sensitivity,changes}.tsv`. [Whole sensitivity report](https://github.com/eunomia-bpf/ebpfos/blob/c50dccf6/archive/experiments/p-planner/cut-sensitivity/summary.md).

At 05:26, [ef1c30b9](https://github.com/eunomia-bpf/ebpfos/commit/ef1c30b9) varied each of sixteen pipe keys separately. Only one changed placement: an alloc_pipe_info task_struct.cred read observed once. Raising its count to two made the old and alternative placements both cost 126, and the solver chose the alternative; at three the old placement would cost 127. Eight pipe-field sites became crossings while that cred site stopped crossing. Raw: `results/p-cut-influence-20261002/pipe.tsv`. The report retained the original contract and described sensitivity, not another measured workload. [Whole per-site report](https://github.com/eunomia-bpf/ebpfos/blob/ef1c30b9/archive/experiments/p-planner/cut-sensitivity/site-influence.md).

## Root cause

The objective combined static sites with matched observations from one earlier workload. Its cost units were neither cycles nor a proof of ownership, synchronization or lifetime. Inference: a solver tie and a single sparse observation could dominate placement despite apparently precise crossing totals. [Objective and tie calculation](https://github.com/eunomia-bpf/ebpfos/blob/ef1c30b9/archive/experiments/p-planner/cut-sensitivity/site-influence.md).

## Options and trade-offs

Retaining the original cut keeps a reproducible planning baseline at little effort, but cannot make its weighting universal. Scaling weights and varying one site costs static solver work and exposes unstable choices; choosing a deterministic tie policy would improve repeatability without proving the grouping faster. Measuring actual compiled call costs on representative workloads requires admitted code and more execution effort. Each candidate still needs the real source bodies, field ownership and typed calls under stock verification; moving a helper outside is no permission to replace it with a native service. Today's measured grouping preserves Linux implementation and allows later inlining, at compiler/linker cost. These reports establish no performance gain. [Sensitivity limits](https://github.com/eunomia-bpf/ebpfos/blob/c50dccf6/archive/experiments/p-planner/cut-sensitivity/summary.md), [design](../../../docs/design.md).

## Decision and rule location

The era kept the published contract and recorded the alternative placements without promoting them to verified components. The native-handle planning transport was [retired on October 6](../2026-10-06-transitional-removal.md). Today's [design Components, Performance and Measurement](../../../docs/design.md) owns actual compiled grouping and measured call costs. The demonstrated weight dependence remains relevant; faster and closure-complete grouping remains **open**. [Original decision](https://github.com/eunomia-bpf/ebpfos/blob/ef1c30b9/archive/experiments/p-planner/cut-sensitivity/site-influence.md).

## Notice it early

State the cost units and workload supplying each weight. Recompute with zero dynamic counts, scaled counts and a one-site change; inspect tied solutions and which source functions actually move. Keep crossing counts, solver costs and measured runtime separate. [Original controls](https://github.com/eunomia-bpf/ebpfos/blob/ef1c30b9/archive/experiments/p-planner/cut-sensitivity/site-influence.md).
