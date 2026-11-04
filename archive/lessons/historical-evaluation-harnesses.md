# Historical evaluation harnesses and measurement limits

The retired pathname-policy evaluations accumulated many orchestration and reporting faults: a plausible timing or resource total could describe another operation, omit workers or hide missing observations. This summary replaces 34 separate harness lessons; the [mapping](../history/before-2026-10-consolidation.csv) retains each problem, date, verdict and published evidence. Compiler measurement and actual KVM/storage failures keep separate detailed lessons.

## What happened

On June 15 the [performance survey](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-namei-ext-performance-root-cause-survey.md) found that quantiles of 20 batch averages had been described as syscall tails. Bigger batches changed the observation unit, not the missing individual-call distribution. Raw: `results/phase1/20260615T-kvm-bench-release-sample-pilot/bench.jsonl`. Related June reports separated compile jobs from repetitions, sample counts from confidence intervals, and lookup counts from omitted directory-view updates; their evidence remains in the [published chronology](https://github.com/eunomia-bpf/ebpfos/blob/4505a83a/archive/history/before-2026-10-problems.md).

July's harness repairs concerned child-error stages, duplicate/missing rows, integer keys treated as booleans, unreadable logs, mismatched record syntax and unrelated summary rows overwriting a selected rate. The [July 26 FxMark implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-26-rq2-fxmark-implementation.md) withheld aggregate client resources because the parent did not reap every worker; its matrix was not a complete parent `wait4` accounting scope. Raw: `results/experiments/fxmark-rq2/20260726T-rq2-fxmark-full-v2/`. Other resource observations mixed daemon windows, changing thread/rank membership or observer work; the mapping keeps those distinctions.

On August 7 the [ConfigMap review](https://github.com/eunomia-bpf/ebpfos/blob/5657e577/docs/tmp/2026-08-07-kubernetes-configmap-quantitative-plan-review.md) moved exhaustive audits after the entire timing matrix, since work outside one timer could affect later samples. This was a review repair, not a measured cache-effect result. The [August 8 formal review](https://github.com/eunomia-bpf/ebpfos/blob/94f21a66/docs/tmp/2026-08-08-kubernetes-configmap-quantitative-formal01-result-review.md) retained 20 modified-kernel KVM boots: the favorable 256-path preloaded-policy ratio was 0.720, but charging median load/attach per volume gave a diagnostic ratio of 1.099. Smaller sizes lost too. Raw: `results/experiments/kubernetes-configmap-quantitative/20260808T142207Z-w4-quantitative-formal01/`. That result was neither cold-start nor universal advantage.

The August 8 [registration-batching plan](https://github.com/eunomia-bpf/ebpfos/blob/1d2af5c1/docs/tmp/2026-08-08-kubernetes-configmap-setup-batching-plan.md) keeps another harness issue in this topic group: reusing one registry would compare first insertion with later replacement and its RCU wait. The [bounded functional diagnostic](https://github.com/eunomia-bpf/ebpfos/blob/f899d583/docs/tmp/2026-08-08-target-registration-batch-functional.md) instead used fresh per-arm cgroups in five alternating scalar/batch pairs of 64 targets, at `results/phase1/20260808T140941Z-target-batch-functional`. Scalar arms took 618.8–656.1 ms and batch arms 10.12–13.76 ms; the median paired ratio was 0.015632935. This is retained modified-kernel control-helper evidence, not faster kernel insertion or a workload/compiler performance result. The helper removes repeated child creation, cgroup moves, control opens and 10 ms polling exposures while retaining the ordered kernel writes. The [integration report](https://github.com/eunomia-bpf/ebpfos/blob/1f529c3a/docs/tmp/2026-08-08-kubernetes-configmap-setup-batching-implementation.md) kept registration in the original lifecycle timer and partitioned setup with adjacent timestamps whose four integers sum exactly to the original total. Removing setup from the timer would change the measured work. The independently observed [partial registration effects](batch-registration-retained-successful-prefix.md) belong to the OS registry lesson rather than a second harness summary.

## Root cause

Inference: collectors and conclusions sometimes exceeded the unit, process scope or lifecycle actually observed. Missing, zero, completed and unmeasured are different states. Parser defects and intentional restricted boundaries have different causes; the source mapping preserves them.

## Options and trade-offs

Batching reduces timestamp cost but measures batch means. Independent per-call samples or complete process accounting cost instrumentation and can perturb the work. Deferring audits preserves their correctness evidence while reducing interference; matched observer costs are another available choice. A hot/preloaded interval is useful when the deployment reuses that state, while full startup charges work it repeats. These choices change fidelity and measurement effort, not what the stock verifier accepts. Current [performance attribution](performance-attribution.md), [measurement identity](measurement-identity-drift.md) and [storage backing](benchmark-storage-backing.md) retain compiler/KVM implications in detail.

## Decision and rule location

The historical repairs narrowed quantities, retained negative rows and withheld missing totals. Unmeasured individual-call tails, whole-process totals and extrapolated capacity remain unestablished historical claims; no present performance result is inferred. [Design measurement](../../docs/design.md#measurement-and-testing) and [AGENTS.md execution evidence](../../AGENTS.md#execution-evidence) own today's rule, without making these old harnesses product gates.

## Notice it early

Name the timed unit, actual completed work, process membership and included lifecycle before interpreting a number. Check real producer output with unrelated rows, missing fields and contradictory verdicts. Draw the full boot/timing/audit sequence rather than only the timer boundaries; the cited failures show why.

## A changed phase count left an obsolete final marker, 2026-10-16

The [PP late-publication run/CSVs](../../experiments/pp-process-versions/late-analysis.md)
extends a five-phase policy workload to six phases. Both native workers finish
their split/import checks, but the supervisor still expects the phase-five
backing-file marker and returns20 (outer controller35). The raw native-only
attempt `results/pp-late-20261016-01/` remains; no compiled arm runs there.
Deriving the final expected marker from the phase count repairs the harness.
The separate native/compiled `results/pp-late-20261016-02/` then passes. Worker
completion alone was insufficient for a successful whole-run verdict; this
failure concerns the harness oracle, not verifier admission or kernel policy.

The [October18 one-original cold-link replay](../../experiments/wk-whole-kernel/local-atomic-authority/analysis.md) exposes a small-wave failure-injection race:publication and rollback both complete,but the forced-failure arm is killed before its first complete workload oracle block. The shared collector correctly refuses the attempt;link credit stays0. The controller must observe a completed active block before intentionally killing an otherwise healthy workload,for failure arms as well as successful arms. Retain the initial native/compiled/failure receipts and repeat with the same function bytecode;do not remove the complete-block assertion. This is a harness-completion correction,not an admission,verifier,call-path or timing rule.
