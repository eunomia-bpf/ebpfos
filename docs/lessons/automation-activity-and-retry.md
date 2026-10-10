# Supervisor activity and retry timing did not track real work

A supervisor can launch competing work from stale process evidence or postpone an authorized continuation because its retry clock starts at the wrong event. Both reduce delivery without repairing a compiler failure.

## What happened

On 2026-08-16 [commit c6426a2f](https://github.com/eunomia-bpf/ebpfos/commit/c6426a2f) rejected stale AgentSight PID files; [commit 953aa79c](https://github.com/eunomia-bpf/ebpfos/commit/953aa79c) on 08-17 backed off exhausted goal workers. On 09-05 [commit 9c54d717](https://github.com/eunomia-bpf/ebpfos/commit/9c54d717) corrected the ten-minute retry interval from when an exited chain was noticed to the previous launch attempt, retaining suppression by actual active cloud/local/build/test/KVM work. [Operator continuation instructions](../user-instruction.md) document the ten-minute threshold and fallback direction. Commit subjects support the first two defects; their wider behavioral cause is inferred, not a measured service-availability result.

## Root cause

The orchestrator mixed durable process labels, actual liveness and launch/observation timestamps. The September timing error is directly documented; the stale-PID/exhaustion interpretation follows the repair subjects.

## Options and trade-offs

Aggressive retries reduce idle time but can duplicate active writers or spin on exhausted capacity. Activity-aware continuation and explicit retry timing cost orchestration work; real credentials/capacity constraints must remain visible. These repairs affect task scheduling, not Linux fidelity, stock verification or demonstrated product performance.

## Decision and rule location

[AGENTS.md Precedence/Git workflow](../../AGENTS.md) owns automatic authorized work and shared-state care; [implementation](../implementation.md) is the current TODO. Historical ten-minute deployment settings are not new repository gates.

## Notice it early

Compare recorded PIDs with actual work and audit launch, exit and observation times separately. Preserve real active implementation while resuming useful work.
