# An upstream test command skipped the required filesystem tests

A successful upstream test invocation can skip every relevant subtest when a device or privilege dependency is unavailable. Exit success then establishes no execution of that feature.

## What happened

The July 29 [XDG source-oracle plan review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-application-file-sharing-source-oracle-rq1-plan-review.md) records a non-root container run with five FUSE skips. A root privileged builder with /dev/fuse executed all five pinned 1.18.4 subtests with zero skip/failure/timeout, then returned build-tree ownership to the host. These were host dependency tests, not the matched KVM grant/revoke experiment. The [plan](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-application-file-sharing-source-oracle-rq1-plan.md) also notes those five upstream tests did not cover revoke; the later source adapter had to test it separately.

## Root cause

The test framework treated absent execution prerequisites as skip, while the intended experiment needed positive execution of those exact cases.

## Options and trade-offs

Provide the real device and privileges in a bounded dependency environment and record executed subtests, at setup/security-isolation effort. Keeping a nonprivileged test is useful build evidence if skips remain explicit. Replacing the dependency with a mock cannot establish its filesystem behavior. A zero-skip count still cannot cover an operation absent from the upstream tests. These controls change no stock verifier semantics and establish no product performance; today’s workload claims require the actual KVM source operations.

## Decision and rule location

The historical builder required executed FUSE tests and retained separate revoke coverage. [AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) own tested subject and scope.

## Notice it early

Read every subtest status and its skip reason. Verify the required device/privilege in the execution environment and map each claimed operation to an executed case.
