# Delaying verification did not repair asynchronous vCPU pinning

A delay cannot by itself repair a failed asynchronous pinning path. A preflight that stops before the workload runs supplies no performance result; an apparent protocol defect must remain an inference until the actual failure is established.

## What happened

On 2026-07-30 [commit 2e28e520](https://github.com/eunomia-bpf/ebpfos/commit/2e28e520) delayed verification, but [attempt 2](https://github.com/eunomia-bpf/ebpfos/blob/28432e4f/docs/tmp/2026-07-30-rq2-mdtest-cold-metadata-preflight-attempt-2.md) still failed before mdtest. Installed virtme-ng 1.40 failed capability negotiation; attempt 1 saw unpinned CPUs and attempt 2’s independent verifier could not reconnect. The original missing-newline diagnosis was later withdrawn: repaired upstream code also sent complete JSON without an explicit newline, and the raw artifacts did not establish endpoint ownership or why the server closed. [commit 28432e4f](https://github.com/eunomia-bpf/ebpfos/commit/28432e4f) replaced that controller with newline-terminated requests and actual affinity read-back. On 08-07 [commit 5b475adf](https://github.com/eunomia-bpf/ebpfos/commit/5b475adf) records a separate EPERM setting affinity, again before Spindle ran. Raw: `results/experiments/mdtest-cold-metadata-rq2-preflight/20260730T235638Z-mdtest-preflight02/` and `results/experiments/spindle-staging-rq2-preflight/20260808T060045Z-w6-rq2-preflight03/`.

## Root cause

The mdtest artifacts establish failed asynchronous pinning and read-back, with the exact connection/server failure undiagnosed. The July 30 [corrected attempt record](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-30-rq2-mdtest-cold-metadata-preflight-attempt-2.md) and [closing review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-30-rq2-mdtest-cold-metadata-preflight-result-review.md) withdraw the newline attribution and distinguish the v1.41 change from the later upstream connection-timing repair. Spindle’s later failure was execution-context permission. Both occurred before guest workload execution.

## Options and trade-offs

Retries/delays cost time without fixing framing or permissions. A working controller plus read-back costs modest orchestration effort and protects the actual CPU-placement comparison. Dropping pinning changes benchmark conditions and needs a new baseline; no Linux/verifier behavior or performance gain follows from the preflight repair.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../../docs/design.md) require actual observed runs. Historical attempt caps are not current authorization gates; the old QMP server-close cause remains open historically, while the replacement controller’s ordered singleton read-back was observed separately.

## Notice it early

Check complete QMP framing, close/reconnect behavior, real thread masks and permission errors before releasing the guest workload barrier.
