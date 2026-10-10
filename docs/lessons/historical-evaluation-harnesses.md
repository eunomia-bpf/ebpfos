# Historical evaluation harnesses and measurement limits

The retired pathname-policy evaluations accumulated many orchestration and reporting faults: a plausible timing or resource total could describe another operation, omit workers or hide missing observations. This summary replaces 34 separate harness lessons; the [mapping](../history/before-2026-10-consolidation.csv) retains each problem, date, verdict and published evidence. Compiler measurement and actual KVM/storage failures keep separate detailed lessons.

## What happened

On June 15 the [performance survey](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-namei-ext-performance-root-cause-survey.md) found that quantiles of 20 batch averages had been described as syscall tails. Bigger batches changed the observation unit, not the missing individual-call distribution. Raw: `results/phase1/20260615T-kvm-bench-release-sample-pilot/bench.jsonl`. Related June reports separated compile jobs from repetitions, sample counts from confidence intervals, and lookup counts from omitted directory-view updates; their evidence remains in the [published chronology](https://github.com/eunomia-bpf/ebpfos/blob/4505a83a/docs/history/before-2026-10-problems.md).

July's harness repairs concerned child-error stages, duplicate/missing rows, integer keys treated as booleans, unreadable logs, mismatched record syntax and unrelated summary rows overwriting a selected rate. The [July 26 FxMark implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-26-rq2-fxmark-implementation.md) withheld aggregate client resources because the parent did not reap every worker; its matrix was not a complete parent `wait4` accounting scope. Raw: `results/experiments/fxmark-rq2/20260726T-rq2-fxmark-full-v2/`. Other resource observations mixed daemon windows, changing thread/rank membership or observer work; the mapping keeps those distinctions.

On August 7 the [ConfigMap review](https://github.com/eunomia-bpf/ebpfos/blob/5657e577/docs/tmp/2026-08-07-kubernetes-configmap-quantitative-plan-review.md) moved exhaustive audits after the entire timing matrix, since work outside one timer could affect later samples. This was a review repair, not a measured cache-effect result. The [August 8 formal review](https://github.com/eunomia-bpf/ebpfos/blob/94f21a66/docs/tmp/2026-08-08-kubernetes-configmap-quantitative-formal01-result-review.md) retained 20 modified-kernel KVM boots: the favorable 256-path preloaded-policy ratio was 0.720, but charging median load/attach per volume gave a diagnostic ratio of 1.099. Smaller sizes lost too. Raw: `results/experiments/kubernetes-configmap-quantitative/20260808T142207Z-w4-quantitative-formal01/`. That result was neither cold-start nor universal advantage.

## Root cause

Inference: collectors and conclusions sometimes exceeded the unit, process scope or lifecycle actually observed. Missing, zero, completed and unmeasured are different states. Parser defects and intentional restricted boundaries have different causes; the source mapping preserves them.

## Options and trade-offs

Batching reduces timestamp cost but measures batch means. Independent per-call samples or complete process accounting cost instrumentation and can perturb the work. Deferring audits preserves their correctness evidence while reducing interference; matched observer costs are another available choice. A hot/preloaded interval is useful when the deployment reuses that state, while full startup charges work it repeats. These choices change fidelity and measurement effort, not what the stock verifier accepts. Current [performance attribution](performance-attribution.md), [measurement identity](measurement-identity-drift.md) and [storage backing](benchmark-storage-backing.md) retain compiler/KVM implications in detail.

## Decision and rule location

The historical repairs narrowed quantities, retained negative rows and withheld missing totals. Unmeasured individual-call tails, whole-process totals and extrapolated capacity remain unestablished historical claims; no present performance result is inferred. [Design measurement](../design.md#measurement-and-testing) and [AGENTS.md execution evidence](../../AGENTS.md#execution-evidence) own today's rule, without making these old harnesses product gates.

## Notice it early

Name the timed unit, actual completed work, process membership and included lifecycle before interpreting a number. Check real producer output with unrelated rows, missing fields and contradictory verdicts. Draw the full boot/timing/audit sequence rather than only the timer boundaries; the cited failures show why.
