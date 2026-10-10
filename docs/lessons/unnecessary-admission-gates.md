# Checks without a safety property obstructed delivery

An admission or release check can consume large effort and block experiments without protecting memory safety, lifetime, context or an observed correctness defect.

## What happened

[0f6b7313](https://github.com/eunomia-bpf/ebpfos/commit/0f6b7313), 2026-07-25, removed retired C1–C8 claim/release gates still failing every run. On 2026-10-01 [648f44a1](https://github.com/eunomia-bpf/ebpfos/commit/648f44a1) removed unnecessary signed admission, measurement digests and restrictions. [Abandoned paths](../history/2026-10-01-abandoned-paths.md) and the [L1 restriction audit](../history/runtime-before-end-state/RESTRICTIONS.md) distinguish typed bounds/epoch protections from removed policy metadata. Those historical keep rows are not automatically today’s design.

The June 16 [W1 implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-16-w1-build-macrobench-implementation.md) records an earlier concrete cost: editing the design document changed the declared input hash of an otherwise passed KVM smoke, forcing a third run. Raw: `results/phase1/20260616T-w1-build-macrobench-smoke-v2/` and `...-v3/`. The June 17 [claim verdict](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-17-claim-verdict-ledger-implementation.md) documents repeated upstream digest refreshes as the shared evaluation Makefile changed. Inference: binding unrelated documentation or shared runner text to every report caused maintenance work beyond checking the actual tested implementation. These records do not imply that checking a wrong source, layout or experiment subject is unnecessary.

The [July 25 cleanup record](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-25-repository-cleanup-claim-gate-rescope.md) gives the concrete obsolete machinery: 2,164 lines of claim-verdict Make logic, table-budget rules, report filters and 91 retired verdict-field emissions still coupled individual results to repository-wide conditions. The operator chose deletion rather than keeping inactive flags; dated documents and raw `results/eval-osdi/` evidence were retained. The [archived frontier](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-25-archived-process-docs/idea-story-full.md) explains why no run could satisfy that unrelated global release condition. Removing those checks repaired delivery scope, not the missing semantic or performance evidence.

The [July 16 experiment checklist](https://github.com/eunomia-bpf/ebpfos/blob/3022791a/docs/review/全面实验清单-Motivation-Eval-概念PoC-2026-07-16.md) proposes stopping later interpretation when the PASS/native threshold fails; the accompanying [concern review](https://github.com/eunomia-bpf/ebpfos/blob/3022791a/docs/review/技术担忧清单-2026-07-16.md) nevertheless explicitly retains the direction of the scoped FUSE comparison while leaving the clean PASS residual unknown. These are review proposals, not evidence that this new stop rule actually discarded a run. Inference: a performance target tests a hypothesis; failing it can be a valid negative result rather than an invalid experiment. Missing prerequisites or mismatched subjects can invalidate a comparison for a concrete reason. Keeping those reasons separate avoids replacing scientific outcomes with unrelated publication thresholds or another mandatory gate.

The October 1 [E3 README](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/README.md) preserves `results/e3-kernel-20261001/build.log`, stopped at “admission provenance does not cover the exact public file set”. The lane left the profile directory and its credential files untouched. A direct substrate image ran the native 30,000-record baseline in `results/e3-20261001T075311Z/`; the repaired wrapper later built the routed image in `results/e3-repair-20261001/routed-build.log`. These baselines establish fixture operation, not replacement. The initial error alone does not prove a check is unnecessary; [648f44a1's audit/removal](https://github.com/eunomia-bpf/ebpfos/commit/648f44a1) supplies that decision.

## Root cause

Inference: procedural completeness and self-declared identity became substitutes for the actual safety invariant. Repetition across two architectures shows this was a process trap as well as implementation overhead.

## Options and trade-offs

Extra signatures and provenance gates can protect a defined adversarial property, but here the audit found no such property for removed fields. Deleting redundant checks reduces build/load effort. Retaining typed bounds, lifetime, coherent epochs and checks catching actual wrong layouts or IDs preserves real safety. This fits AGENTS.md and P3/P5; fewer gates alone proves no runtime speedup.

Repairing unrelated signed metadata would add effort while retaining the audited non-safety gate; deleting that gate lets real compiler and guest failures remain visible. Using the available direct image was a bounded diagnostic with a different identified image, rather than a passing wrapper build. Neither path authorizes credential edits or weakens stock verification, and neither baseline demonstrates a speed gain. [E3 README](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/README.md), [removal](https://github.com/eunomia-bpf/ebpfos/commit/648f44a1).

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) forbids checks without a real safety property or observed bug. [Design Safety](../design.md) specifies the properties to protect.

## Notice it early

For every check, name the bad execution it excludes and evidence that it is not already excluded. Archive retired claim systems instead of retaining active failing defaults.

## Related lessons

[descriptor id drift](descriptor-id-drift.md), [stale pointee layouts](stale-pointee-layouts.md), [transitional removal](transitional-removal.md).
