# An early stock checkpoint was not a whole-image delta

A selected subset can provide useful stock-verifier feedback while the complete batch is still running. Its admitted fraction and gained/lost functions cannot replace the whole-image result or isolate the effect of one compiler rule.

## What happened

On 2026-10-10 [47b094c2](https://github.com/eunomia-bpf/ebpfos/commit/47b094c2) published early stock results for 512 prepared original entries, selected by new compilation, changed instruction count, prior admission and then ID. The checkpoint admitted 115 own bodies in 248.930 seconds: six gained and nine lost versus the completed `212020` run within that selected cohort. Six losses were own CPU-offset rejections; three were unmeasured. Eighteen saturated 8-MiB logs stayed uncached, while 494 raw verdicts were available for reuse. The complete admission/closure delta remained pending.

[d201500e](https://github.com/eunomia-bpf/ebpfos/commit/d201500e) corrected M2's description from active compilation-only results to active partial results, retaining its completed stock coverage. Evidence: `results/wk-early-stock-20261010T0144/summary.json.gz`, [WK report](../../experiments/wk-whole-kernel/STATUS.md), [M2 report](../../experiments/m2-busybox-set/STATUS.md), and [retained WK rounds](../history/2026-10-10-wk-whole-kernel-rounds.md). The lessons lane read the compressed summary; it did not rerun the loads.

## Root cause

The checkpoint has a deliberately prioritized selection and incomplete global coverage. Inference: treating those rows as a new headline would conflate early feedback with the fixed whole-image denominator; multiple compiler changes also prevent single-rule attribution.

## Options and trade-offs

Waiting for every verdict gives the complete metric but delays useful blocker feedback. A scoped checkpoint provides earlier evidence and can reuse actual complete verdicts, at additional reporting and cache bookkeeping effort. Extrapolating its fraction or combining it with an old completed denominator is easy and unsupported. Retaining separate completed and active reports preserves [Design P9 and Measurement](../design.md), with unchanged Linux semantics and stock limits. Elapsed checkpoint time measures that recipe, not compiler-rule speed or runtime performance.

## Decision and rule location

The checkpoint remains explicitly diagnostic and selected; WK owns the complete batch and M2 retains completed coverage until replaced by complete results. [Design Measurement](../design.md) and [Implementation Headline](../implementation.md) own the two full-image metrics.

## Notice it early

Read the selection and denominator before reporting a gain. Keep measured rejection, not-yet-checked and log-limited results distinct; publish a full delta only after the complete comparison is available.

## Related lessons

[Measurement identity drift](measurement-identity-drift.md), [own-body attribution](global-verification-attribution.md), [log capacity](px2-verifier-log-capacity.md), [missing load-group bodies](missing-load-group-bodies.md).
