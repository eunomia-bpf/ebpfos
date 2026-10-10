# A generic child EIO hid the stopping stage

Collapsing early child exit, readiness timeout and failed postconditions into EIO removes the evidence needed to distinguish a launch failure from a workload failure.

## What happened

The [July 28 attempt-2 record](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-build-action-rq2-kvm-preflight-attempt-2.md) reports empty Bazel logs and no action markers: after chdir, relative execl failed, but the parent surfaced only EIO. Raw `results/experiments/build-action-rq2-preflight/20260729T023952Z-build-action-rq2-preflight-v2/`. The [July 28 attempt-3 record](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-build-action-rq2-kvm-preflight-attempt-3.md) reached successful Bazel completion yet again emitted generic run-stage EIO for the marker mismatch. It explicitly required stage-specific runtime evidence in a future dependency plan. The underlying repairs belong to [path bases](workload-artifact-path-bases.md) and [marker bytes](marker-newline-versus-exact-oracle.md); this is the separate observation defect.

The July 29 [source-task attempt 2 review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-agent-workspace-source-task-rq1-preflight-attempt-2-review.md) found prepare_environment combined cgroup movement, credentials, path construction and environment changes but assigned every failure to move_errno. The repair separated the actual cgroup operation from internal_errno. This was a source-review attribution defect; it does not establish an observed cgroup failure or change the correct task outcomes recorded in that run.

The August 2 [mdtest attempt-1 record](https://github.com/eunomia-bpf/ebpfos/blob/08c4f6b4/docs/tmp/2026-08-02-rq2-mdtest-reconsideration-preflight-attempt-1.md) supplies a later compound case: launcher/QEMU returned 255 and the affinity verifier returned 1, but run.json named only vcpu-affinity-verification. Separate raw statuses preserved the root-mount panic; the repair added a combined launcher-and-verifier classification without changing the failed root. Treating the verifier as the sole cause would have hidden the actual earlier boot failure.

The July 31 [mdtest attempt 3](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-31-rq2-mdtest-cold-metadata-preflight-attempt-3.md) establishes a distinct lost-status limit: controller and verifier both confirmed the eight singleton vCPU masks, but the launcher exited before the guest barrier with empty logs and no preserved numeric exit status. The root cannot distinguish QEMU startup from immediate guest-command failure. Raw: results/experiments/mdtest-cold-metadata-rq2-preflight/20260731T002221Z-mdtest-preflight03/. Its cause remains unresolved; later source pinning fixes do not retroactively diagnose this raw failure.

The same [July 30 portal review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-30-application-file-sharing-source-oracle-rq1-implementation-review.md) found readiness polling clearing D-Bus GError objects without recording them. The repair logged each actual error before clearing it. The source review identifies discarded diagnostic information, not a proved readiness failure or its cause. Retaining the producer’s original error costs little outside timed work and prevents a generic timeout from hiding a transport, permission or service error.

## Root cause

The parent’s error interface discarded the child exit and specific failed predicate. Both attempt reviews identify this evidence limitation.

## Options and trade-offs

A short aggregate code simplifies control flow but obscures causality. Preserving the first failed stage, errno, child exit and relevant raw files adds modest orchestration work and localizes the actual fault. Logging every internal step can add timer work, so observation belongs outside the measured interval. More detailed errors do not prove Linux equivalence or stock admission; they prevent a setup failure from becoming a false application or performance claim.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) owns raw failures and observed checks; [design Measurement](../design.md) owns faithful independent outcomes. The historical workload route was retired; these runner repairs establish no stock compilation or product speed.

## Notice it early

Test a missing executable and a successful child with a deliberately false postcondition. Verify their raw records distinguish the two before collecting timings.
