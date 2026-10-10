# Separate census and execution pipelines produced incomparable counts

A synthetic-entry census and a separately rebuilt native-entry runtime can report compilation, admission and execution for different objects, compiler recipes and argument contracts.

## What happened

The [retired two-pipeline report](../history/m2-busybox-two-pipeline-20261005.md) records its retirement on 2026-10-05 and distinguishes 115 source-bearing admissions, 107 probe-only admissions and 28 composed functions. Its route image differs from the census image. [Unified rounds](../history/m2-busybox-unified-rounds.md) and [native cohort history](../history/runtime-before-end-state/NATIVE-COHORT.md) retain the convergence attempts and their limits. The [2026-10-06 removal](../history/2026-10-06-transitional-removal.md) later removed the unified native route itself.

On 2026-10-10, the scalar diagnostic driver retained a source unit's native
target triple until export lowering. Its earlier BPF-only constant-table pass
therefore correctly did nothing: `HUF_selectDecoder` still failed at its table
offset, with 4,096 native cases and zero eBPF cases. The runner now selects
`-mtriple=bpf` for that pass while leaving the native oracle unchanged.
The corrected source body independently admitted and matched 4,096 separate
KVM pairs. Raw failure, pass output and corrected execution:
`results/v-type-next-20261010.tar.gz`. A matching pass list alone did not
establish matching compiler behavior; module target and pass order mattered.

## Root cause

Inference: selecting the best census object then rebuilding its executable entry broke the evidence chain for a claimed end-to-end result. Unified native measurement repaired that reporting issue but retained an abandoned architecture.

## Options and trade-offs

Separate pipelines make targeted diagnostics easy but duplicate ABI/code generation and cannot support one product count. A single shared C++ pipeline reduces maintenance and lets reports refer to the actual object. Native-entry convergence still adds bridge cost and fails P1; the end-state path compiles source units, links real compiled callees and measures stock admission and separate native differential execution. Its integration effort is warranted by fidelity and comparability.

## Decision and rule location

[Design Compilation and Measurement](../design.md) define the common source pipeline; native entry rebuilds are excluded under Not part of the design.

## Notice it early

For each metric row compare the actual source, pass order, object and caller contract. A source-name join alone cannot show that an admitted object executed.

## Related lessons

[source less admissions](source-less-admissions.md), [native caller bridges](native-caller-bridges.md), [measurement identity drift](measurement-identity-drift.md).
