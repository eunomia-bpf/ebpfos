# Delaying affinity verification did not repair malformed QMP requests

A timing delay cannot fix a controller that never completes its protocol. A preflight that stops before the workload runs supplies no performance result.

## What happened

On 2026-07-30 [commit 2e28e520](https://github.com/eunomia-bpf/ebpfos/commit/2e28e520) delayed verification, but [attempt 2](https://github.com/eunomia-bpf/ebpfos/blob/28432e4f/docs/tmp/2026-07-30-rq2-mdtest-cold-metadata-preflight-attempt-2.md) still failed before mdtest. Installed virtme-ng 1.40 omitted QMP newlines and blocked in readline; one client saw unpinned CPUs, the other could not reconnect. [commit 28432e4f](https://github.com/eunomia-bpf/ebpfos/commit/28432e4f) replaced that controller with newline-terminated requests and actual affinity read-back. On 08-07 [commit 5b475adf](https://github.com/eunomia-bpf/ebpfos/commit/5b475adf) records a separate EPERM setting affinity, again before Spindle ran. Raw: `results/experiments/mdtest-cold-metadata-rq2-preflight/20260730T235638Z-mdtest-preflight02/` and `results/experiments/spindle-staging-rq2-preflight/20260808T060045Z-w6-rq2-preflight03/`.

## Root cause

The mdtest failure was malformed line-oriented protocol, not insufficient delay; Spindle’s later failure was execution-context permission. Both are documented before guest workload execution.

## Options and trade-offs

Retries/delays cost time without fixing framing or permissions. A working controller plus read-back costs modest orchestration effort and protects the actual CPU-placement comparison. Dropping pinning changes benchmark conditions and needs a new baseline; no Linux/verifier behavior or performance gain follows from the preflight repair.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) require actual observed runs. Historical attempt caps are not current authorization gates; affinity failures remain infrastructure diagnoses.

## Notice it early

Check complete QMP framing, close/reconnect behavior, real thread masks and permission errors before releasing the guest workload barrier.
