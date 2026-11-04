# Average overhead was stated without its aggregation

An overhead percentage without its statistic can make a workload average look like a bound on every workload. A comparison with another system also cannot predict the cost of compiling and replacing Linux components. The October 6 review exposed both limits in its performance comparison. [Original comparison](https://github.com/eunomia-bpf/ebpfos/blob/29122172643577ff66ebe8e70fd0d599791f6b53/docs/related-work/extensibility-and-specialization.md), [qualified comparison](https://github.com/eunomia-bpf/ebpfos/blob/5fe6b43044e9d593692cc4c1949b99aa462fa433/docs/related-work/new-capabilities.md).

## What happened

On 2026-10-06, 29122172 described KASR's Xen 4.8.2/Linux 4.4.0-87 evaluation as reporting under 1% overhead on SPECINT, httperf and bonnie++, without naming the aggregation. At 23:52 UTC, 5fe6b430 qualified the capability comparison: its cited SPECint and httperf averages were 0.23% and 0.90%, whereas the respective maxima were 1.47% and 1.94%. It explicitly excluded interpreting under 1% as a worst-case bound or transferring those counts to verified BusyBox. These are the historical review's reported literature values, not measurements executed or independently reproduced by this lane. The earlier survey shorthand remained in the last era revision ae6717ef; the correction landed in the capability document. [Whole original survey](https://github.com/eunomia-bpf/ebpfos/blob/29122172643577ff66ebe8e70fd0d599791f6b53/docs/related-work/extensibility-and-specialization.md), [correction commit](https://github.com/eunomia-bpf/ebpfos/commit/5fe6b43044e9d593692cc4c1949b99aa462fa433), [whole final survey](https://github.com/eunomia-bpf/ebpfos/blob/ae6717ef8543d00dea9f0e4fe1589138b0904737/docs/related-work/extensibility-and-specialization.md).

## Root cause

Inference: compressing a comparison into one percentage omitted which distribution it summarized. The corrected means and maxima demonstrate that the same evaluation supports different statements depending on the statistic; neither establishes an upper bound for unmeasured executions. [Qualified comparison](https://github.com/eunomia-bpf/ebpfos/blob/5fe6b43044e9d593692cc4c1949b99aa462fa433/docs/related-work/new-capabilities.md).

## Options and trade-offs

A short average helps compare typical evaluated costs, but needs the workload, baseline and aggregation beside it. Adding maxima or a distribution costs reporting effort and exposes variation; an observed maximum still supplies no universal latency guarantee. Reproducing a matched comparison costs experiment effort and can address current Linux fidelity and performance, while a literature ratio cannot establish stock admission or compiled execution. Today's [Design Performance and Measurement and testing](../../docs/design.md) requires the same-source native Linux comparison, with actual compiled closures counted separately. The historical revision adopted qualified values and rejected an eBPFOS forecast. [Correction](https://github.com/eunomia-bpf/ebpfos/commit/5fe6b43044e9d593692cc4c1949b99aa462fa433).

## Decision and rule location

The October comparison was clarified, with the surviving survey shorthand documented above. [Design Performance](../../docs/design.md) owns the present comparison target; [AGENTS.md Execution evidence](../../AGENTS.md) owns honest execution evidence. Present compiled-kernel performance remains open under [the implementation plan](../../docs/implementation.md); that status is an inference from the current milestone, not a new timing result.

## Notice it early

Read the evaluated workload rows before repeating a headline percentage. Name the mean, median, percentile or maximum, its baseline and its scope. Check whether any retained row exceeds a purported bound, and keep another system's results separate from the proposed compiler's measurements. [Historical mean/maximum counterexample](https://github.com/eunomia-bpf/ebpfos/blob/5fe6b43044e9d593692cc4c1949b99aa462fa433/docs/related-work/new-capabilities.md).
