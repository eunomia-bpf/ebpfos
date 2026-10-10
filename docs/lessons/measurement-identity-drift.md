# Different cohorts and recipes were compared as one compiler delta

Counts from different images, compiler recipes, root sets or workload windows cannot be treated as the effect of one lowering rule.

## What happened

The [999-cohort archive](../history/m2-busybox-set-999-cohort.md) explicitly says typed-dispatch 276/109 is not a delta against standard 260/101. [Canonical round notes](../history/m2-busybox-set-canonical-round-notes.md) preserve concurrently landing pass changes. [Unified history](../history/m2-busybox-unified-rounds.md) records a same-count/same-kernel cohort collision; [native cohort history](../history/runtime-before-end-state/NATIVE-COHORT.md) distinguishes uncalled providers and scheduling variation from compiler regressions. Dates span 2026-10-03–06.

The [2026-10-05 collision repair](../history/m2-busybox-unified-rounds.md) identifies two different 994-root cohorts on kernel `6dffecb30`: one had 107,116 events, the older one 106,494. Publication previously selected by count/kernel; naming archives by the actual cohort preserved both. The unchanged-object control still admitted the same 19/747 objects despite nine first-failure classifications moving after numeric KOperation IDs changed. The 981-root name projection was expressly not a matching-source rebuild or an executed result. Raw: `results/m2-repin-39fdd-20261005.tar.gz`. This is an observed collision, rather than a reason to add a product identity gate.

The [2026-07-28 Build Action review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-build-action-rq2-review-repairs.md) already found artifact capture trusting stale build provenance. It checked the actual Bazel and libfuse files being copied and recorded observed values. This repaired the experiment’s identified mismatch; it does not justify a new product provenance gate. The review had not yet run the paired KVM preflight.

The [July 2 SWE-agent reproduction](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-02-swe-agent-workload-reproduction.md) found that a cached directory named `swe-minisandbox/SWE-agent` had the SWE-MiniSandbox remote, rather than the official SWE-agent source. It used official `5f40e63360d654adcd91e30ed11473389bc4909b` for 122 passed/3 xfailed tests. Raw: `results/reproduction/2026-07-02-official-workloads/swe-agent/source-inspection.log` and partition logs. The [OpenHands backend report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-02-openhands-docker-workspace-reproduction.md) also states client source feca62017e2d and prebuilt server source 31f71fe172f1: a valid published-client/image workload result, explicitly not a same-commit source/image build. Observing the actual source pair catches this scope error without adding a product identity gate.

The earlier [June 15 W1 evidence review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-w1-branch-probe-review-fix.md) found trace-line totals mixed across runs and a paper table without its raw run ID. It aligned the actual trace counts, candidate rates, preprocessing hashes and normalized release hashes with `results/workloads/runs/20260615T-parent-key-poc/` and that run’s phase1 artifacts. The same repair separated artifact_environment=kvm from metric_basis_environment=host for the branch-probe hit-rate row: copying a host metric into guest-produced JSON did not make it a guest measurement. This is an observed reporting/cohort mismatch, not a reason for a product identity gate.

The 2026-10-05 [dc7d refresh](../history/m2-busybox-unified-rounds.md) exposed drift inside one nominal run: its first image link used `scalar_declarations10`, but the retained-IR replay used a concurrently changed shared LLVM plugin adding 58 narrowed definitions. The unpublished `native-unfrozen/` attempt preserves both logs. One private plugin built from committed `0cb378f0` then supplied both links, each reporting ten scalar declarations, with the affected cached full-LTO object invalidated. Raw: `results/m2-repin-dc7d-20261005.tar.gz`. Freezing the actual small producer prevented this observed image/IR mismatch; the repair itself changed compiled/admitted/running counts by zero. It did not require copying canonical IR or adding a product identity gate.

The 2026-09-08 [pointer-storage review](https://github.com/eunomia-bpf/ebpfos/blob/bb76099c/results/llvm-percpu-pointer-execution-20260908-v68b/review.md) identified an unused input in the runner’s identity.txt: it hashed default operation.bpf.c even when BPF_OPERATION supplied a different program. The real fixture chain was input.ll, transformed.ll, operation.o and operation.bin; its four-vCPU KVM run processed 29 instructions and produced 102 JIT bytes, preserving two stored values without dereferencing them. The runner omitted the unused default from later logs and kept the old raw record intact. Raw results/llvm-percpu-pointer-execution-20260908-v68b/. Reporting a file that was not consumed does not identify the tested compiler input; this repair grants no pointer lifetime or full-image execution result.

On October 4 the [whole V status](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/v-verifier/STATUS.md) explicitly excludes a full load whose shared libbpf archive was being rebuilt, even though it printed the same 187 admissions as the frozen integrated run. A separate matched frozen-loader pair admitted 160 then 172 of the same 867 objects, with 12 gains and no losses, but its map-section behavior introduced 164/170 invalid-map-FD failures. Raw `results/v-cut-forms-20261004/corrected-map-callx-{control,lease}-load/`. Those results isolate an arena-lease delta, not the current type-proof frontier. Matching a total does not establish matching loader behavior. Freezing the small actual archive costs little compared with copying IR/images; accepting a mutable archive loses a causal control. Neither a repeated total nor the matched lease result proves current compiled-kernel execution or speed.

The [August 8 ConfigMap formal review](https://github.com/eunomia-bpf/ebpfos/blob/94f21a66/docs/tmp/2026-08-08-kubernetes-configmap-quantitative-formal01-result-review.md) explicitly records a changed setup implementation after the third preflight: registration moved from one child helper per target to one helper issuing repeated control writes. Independent modified-kernel functional checks, AB/BA controls and host checks covered the new path; all twenty formal boots then exercised it. The review retained the frozen source baseline, workload, primary interval and oracle. This is an acknowledged forward implementation change, not evidence that the old failed preflight ran the new harness or that preflight/formal timing differences isolate one kernel improvement. Retain the tested path and comparison scope rather than treating a shared experiment name as identical code.

## Root cause

Inference: shared names and totals concealed changed experiment inputs. More observed calls can come from a different measurement window, not improved code.

## Options and trade-offs

Comparing newest totals is cheap but misleading. Frozen before/after input and one changed pass gives causal attribution at extra experiment cost. When multiple changes are unavoidable, report combined movement and new baseline honestly. Compact actual identities catch observed collisions without inventing runtime provenance gates. Design P4/P9 demands matching native source and meaningful image deltas; performance also needs comparable timing conditions.

## Decision and rule location

[Design Measurement](../design.md) requires a full rerun for canonical changes; [AGENTS.md](../../AGENTS.md) requires real compiler/verifier identities.

## Notice it early

Check denominators, actual compiler/pass recipe, image/BTF and workload scope before subtracting counts. Label projections and combined changes.

## Related lessons

[test snapshot runtime fixtures](test-snapshot-runtime-fixtures.md), [changed vmlinux](changed-vmlinux.md), [descriptor id drift](descriptor-id-drift.md), [performance attribution](performance-attribution.md).
