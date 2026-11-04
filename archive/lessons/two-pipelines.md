# Separate census and execution pipelines produced incomparable counts

A synthetic-entry census and a separately rebuilt native-entry runtime can report compilation, admission and execution for different objects, compiler recipes and argument contracts.

## What happened

The [retired two-pipeline report](../history/m2-busybox-two-pipeline-20261005.md) records its retirement on 2026-10-05 and distinguishes 115 source-bearing admissions, 107 probe-only admissions and 28 composed functions. Its route image differs from the census image. [Unified rounds](../history/m2-busybox-unified-rounds.md) and [native cohort history](../history/runtime-before-end-state/NATIVE-COHORT.md) retain the convergence attempts and their limits. The [2026-10-06 removal](../history/2026-10-06-transitional-removal.md) later removed the unified native route itself.

## Root cause

Inference: selecting the best census object then rebuilding its executable entry broke the evidence chain for a claimed end-to-end result. Unified native measurement repaired that reporting issue but retained an abandoned architecture.

## Options and trade-offs

Separate pipelines make targeted diagnostics easy but duplicate ABI/code generation and cannot support one product count. A single shared C++ pipeline reduces maintenance and lets reports refer to the actual object. Native-entry convergence still adds bridge cost and fails P1; the end-state path compiles source units, links real compiled callees and measures stock admission and separate native differential execution. Its integration effort is warranted by fidelity and comparability.

## Decision and rule location

[Design Compilation and Measurement](../../docs/design.md) define the common source pipeline; native entry rebuilds are excluded under Not part of the design.

## Notice it early

For each metric row compare the actual source, pass order, object and caller contract. A source-name join alone cannot show that an admitted object executed.

## Related lessons

[source less admissions](source-less-admissions.md), [native caller bridges](native-caller-bridges.md), [measurement identity drift](measurement-identity-drift.md).

The diagnostic target/order recurrence is recorded separately in [target triple before a specific pass](target-triple-before-specific-pass.md).


The October18 [shared measurement relocation](../../experiments/eval/framework-measurement/analysis.md) removes another duplicated control path:client,builder,reader andfour-arm runner live inruntime/,with thin compatibility entry points. The relocated C++ client andcompatibility translation unit reproduce the actual previously executed binary byte for byte;12 earlier RAW/MONOTONIC tables reproduce exactly. Four fresh shared-CLI KVM boots then execute240 checked batches,with real named target admission,entry restoration and163,840 counted compiled calls. This establishes the measured global named subset,not per-process evolution orall-eBPF closure. New ratio1.461 versus1.440 withidentical client iswindow/copy variation,not relocation speedup.

The first aggregate reader check inthat relocation refuses a session-launch plan where the coverage reader expects a workload plan(functions/rounds). The exact actually consumed inner plan isalready archived;publishing it asplan.json andthe outer launcher assession.json repairs the metadata join. Both initial host failure andlater pass remain in the same raw;no KVM output ischanged.

The [shared task-scoped measurement](../../experiments/eval/framework-task-evolution/analysis.md)
finds a smaller extraction-layer recurrence:the generic reporter writes plain
`measurement-task-engagement.csv`,then the domain reader mistakenly passes it to
the gzip guest-export reader. The actual BadGzipFile and path are retained in
`results/wk-framework-task-evolution-20261018T105901Z/host-reader-refusal.json.gz`.
Reading the generated plain CSV repairs extraction with0 new compiler/KVM calls;
the four successful native/compiled guests are unchanged. Artifact layers and
formats,like caller contracts,cannot be inferred from a shared filename suffix.
