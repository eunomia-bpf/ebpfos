# Passing application tests left a container behind

A test suite’s application assertions can pass while its process or container cleanup is incomplete. Passing functional coverage does not imply that the workload returned the environment to its initial state.

## What happened

The July 2 [official SWE-agent reproduction](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-02-swe-agent-workload-reproduction.md) collected 125 tests: the non-slow and slow partitions combined to 122 passes and three expected failures, with no failed tests. One generated python3.11-* container remained after the slow partition. The operator recorded its identity and removed it. Raw: results/reproduction/2026-07-02-official-workloads/swe-agent/leftover-container-before-cleanup.log and summary.json. This is host/Docker workload reproduction, not a project KVM result.

## Root cause

The report proves a leftover resource despite passing tests but does not identify which upstream cleanup path failed. Inference: application success and environment cleanup were separate coverage obligations.

## Options and trade-offs

Recording and removing the known owned container repairs this instance at small orchestration effort. Blind global container removal risks other workloads in a shared environment. Fixing the upstream lifecycle requires identifying its owner and failure path, at additional effort. Preserving functional passes alongside the cleanup defect avoids discarding real coverage or claiming a clean lifecycle. Stock verification is unrelated; no runtime performance claim follows. Today’s compiled OS must preserve actual resource ownership and teardown.

## Decision and rule location

The recorded leftover was removed; its upstream cause remains undiagnosed. [Design Components/P4](../design.md) owns real state and ownership; [AGENTS.md Execution evidence](../../AGENTS.md) owns honest scope. The retired host workload is not a current compiler blocker.

## Notice it early

Compare the workload-owned process/container set before and after completion, and preserve the identity of any leftover. Report cleanup separately from functional assertions.
