# Function-entry frequency did not identify time spent in the kernel

A frequently entered function may be cheap, while a rare function may dominate time. Entry counts alone cannot identify the hottest code by CPU cost or quantify performance coverage.

## What happened

On 2026-10-10 [f24d234c](https://github.com/eunomia-bpf/ebpfos/commit/f24d234c) retained 107,384 entry events across 1,012 functions, with zero reported drops/overruns. The selected top twenty accounted for 59,219 entries (55.1%). The [report](../experiments/proto/archive/performance/hot-twenty-admission/README.md) explicitly labels this workload-specific frequency, not measured CPU time. Raw selection and rows: `results/proto-hot-twenty-admission-20261010/`; canonical input: `/workspaces/canonical/20261006-2d3e88d9f/canonical-executed.tsv`. Its requested JIT timing produced no samples because real closures were unavailable.

## Root cause

The trace observes entry multiplicity, without duration or cycles per entry. Inference: treating its 55.1% entry share as a runtime or speedup share would combine different quantities.

## Options and trade-offs

Entry counts cheaply expose frequently crossed call edges and can guide component grouping, but they do not rank execution cost. Per-function cycles or sampled CPU time add measurement effort and perturbation concerns; inclusive versus exclusive time and workload selection still matter. Use entry frequency for its actual purpose and defer time claims until execution is measurable. This fits P5/P6’s measured grouping and native comparison, changes no Linux behavior or stock verification, and adds no admission gate.

## Decision and rule location

[Design Components and Performance](../../docs/design.md) own measured call grouping and cycle comparisons. The existing [execution-evidence rule](../../CONTRIBUTING.md) owns the claim’s scope.

## Notice it early

Name the observed unit in every ranking: entries, calls, cycles, bytes or elapsed time. Check which numerator and denominator justify a percentage before using it to prioritize performance work.

## Related lessons

[hot functions without executable closures](hot-functions-without-executable-closures.md), [performance attribution](performance-attribution.md), [failure cause clustering](failure-cause-clustering.md).
