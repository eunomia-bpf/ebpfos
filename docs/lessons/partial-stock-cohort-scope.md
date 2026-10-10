# An early stock checkpoint was not a whole-image delta

A selected subset can provide useful stock-verifier feedback while the complete batch is still running. Its admitted fraction and gained/lost functions cannot replace the whole-image result or isolate the effect of one compiler rule.

## What happened

On 2026-10-05 the [incomplete combined checkpoint](../history/m2-busybox-unified-rounds.md#20556063ed76--incomplete-combined-checkpoint), frozen at `20556063ed76`, had 101 completed compiler outcomes and 930 pending roots in its 1,031-root cohort. The first comparison counted 990 changed outcomes by including those 930 unknowns. The reporter correction excluded a comparison when either compiler outcome was pending: 60 known changes remained, all 1,031 rows stayed in `end-to-end.tsv`, and compiler totals, admission and running deltas remained unknown. Evidence: `results/m2-unified-combined-20261005/combined-partial/report/{summary.json,changes.tsv,end-to-end.tsv}` and `report-tests.log` (18 host reporting tests). The snapshot identifies the frozen compiler; the archive does not identify a separate correction commit. No guest result was claimed for that checkpoint.

On 2026-10-10 [47b094c2](https://github.com/eunomia-bpf/ebpfos/commit/47b094c2) published early stock results for 512 prepared original entries, selected by new compilation, changed instruction count, prior admission and then ID. The checkpoint admitted 115 own bodies in 248.930 seconds: six gained and nine lost versus the completed `212020` run within that selected cohort. Six losses were own CPU-offset rejections; three were unmeasured. Eighteen saturated 8-MiB logs stayed uncached, while 494 raw verdicts were available for reuse. The complete admission/closure delta remained pending.

[d201500e](https://github.com/eunomia-bpf/ebpfos/commit/d201500e) corrected M2's description from active compilation-only results to active partial results, retaining its completed stock coverage. Evidence: `results/wk-early-stock-20261010T0144/summary.json.gz`, [WK report](../../experiments/wk-whole-kernel/STATUS.md), [M2 report](../../experiments/m2-busybox-set/STATUS.md), and [retained WK rounds](../history/2026-10-10-wk-whole-kernel-rounds.md). The lessons lane read the compressed summary; it did not rerun the loads.

A later overlap checkpoint, published on 2026-10-10 in [9c63f046](https://github.com/eunomia-bpf/ebpfos/commit/9c63f046), retained complete raw records for 7,810 originals and seven auxiliaries while the full batch continued preparing loads: 7,305 reused triplets and 512 new stock-KVM triplets. Named checks admitted 1,854 original bodies and six auxiliaries. The same original-name cohort gained 12 and lost 14 admissions against `212020`; nine losses had own-body stops (eight offset rejections, one without a terminating diagnostic) and five remained unmeasured. Thirty-five saturated `ENOSPC` logs stayed uncached; 7,782 complete raw verdicts were reusable. The diagnostic publisher was stopped before its remaining queued groups could duplicate the full batch's stock phase; complete archives were audited and its interrupted serial retained as unmeasured. A raw-only recovery corrected its numeric-ID selection/comparison scope without rerunning KVM. Generated control objects and units were deleted after the compressed tables were published. [Summary and raw audit](../../results/wk-ready-stock-20261010/summary.json.gz), [named losses](../../results/wk-ready-stock-20261010/cohort-losses.json.gz), [scope correction](../../results/wk-ready-stock-20261010/cohort-scope-control.json.gz), [stop record](../../results/wk-ready-stock-20261010/stop.json.gz). These are partial measurements and cache reuse, not a whole-image delta or single-rule elapsed time.

On 2026-10-10 [41978ee0](https://github.com/eunomia-bpf/ebpfos/commit/41978ee0), the next selected checkpoint loaded 21 of 25 newly compiled originals from active run `035509` in one canonical stock KVM guest. All 21 JSON/verifier/libbpf triplets were complete; named global checks admitted `native_calibrate_tsc`, `rfds_apply_mitigation`, and `tsa_apply_mitigation`. The other 18 had no own-body verdict because of missing compiled dependencies, and four gains were unprepared at selection. The stock phase took 6.303 seconds; it excludes earlier staging and later reporting and is not a completed one-rule rerun time. Compressed raw, independent triplet joins and cache keys are under `results/wk-gains-20261010T044009Z/`, cited in [its analysis and adjacent CSV](../history/wk-runs/wk-gains-20261010T044009Z.md). Entries were loaded without execution; complete whole-image admission/closure and single-rule timing remained pending.

On 2026-10-10 [4b27fb8c](https://github.com/eunomia-bpf/ebpfos/commit/4b27fb8c) publishes WK `035509`'s completed compilation checkpoint: 13,875 of 20,965 original functions and 226 auxiliary bodies, total 14,101. The original-function delta is +24 (25 gained/one lost), not a stock admission delta; loads and closure results remain pending. The [frozen analysis](https://github.com/eunomia-bpf/ebpfos/blob/6885107d/docs/history/wk-runs/wk-20261010T035509Z.md) and [CSV](https://github.com/eunomia-bpf/ebpfos/blob/6885107d/docs/history/wk-runs/wk-20261010T035509Z.csv) retain the counts and named changes. The 2,043.315-second cache clock ends before preparation and is not complete incremental timing. Keep originals, auxiliaries and completed phases separate when using an active batch as feedback.

## Root cause

The checkpoints have incomplete global coverage: the October 5 snapshot lacked compiler outcomes, the first October 10 stock checkpoint prioritized selected entries, and the ready-object snapshot excludes unprepared and incomplete groups. Missing outcomes cannot be compared as measured failures. Inference: treating those rows as a new headline would conflate early feedback with the fixed whole-image denominator; multiple compiler changes also prevent single-rule attribution.

## Options and trade-offs

Waiting for every verdict gives the complete metric but delays useful blocker feedback. A scoped checkpoint provides earlier evidence and can reuse actual complete verdicts, at additional reporting and cache bookkeeping effort. Extrapolating its fraction or combining it with an old completed denominator is easy and unsupported. Retaining separate completed and active reports preserves [Design P9 and Measurement](../design.md), with unchanged Linux semantics and stock limits. Elapsed checkpoint time measures that recipe, not compiler-rule speed or runtime performance.

## Decision and rule location

The checkpoint remains explicitly diagnostic and selected; WK owns the complete batch and M2 retains completed coverage until replaced by complete results. [Design Measurement](../design.md) and [Implementation Headline](../implementation.md) own the two full-image metrics.

## Notice it early

Read the selection and denominator before reporting a gain. Keep measured rejection, not-yet-checked and log-limited results distinct; publish a full delta only after the complete comparison is available.

## Related lessons

[Measurement identity drift](measurement-identity-drift.md), [own-body attribution](global-verification-attribution.md), [log capacity](px2-verifier-log-capacity.md), [missing load-group bodies](missing-load-group-bodies.md).
