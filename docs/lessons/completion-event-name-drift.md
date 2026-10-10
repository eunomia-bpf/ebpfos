# The completion check required an event the runner never emitted

Updating an evidence producer without updating its completion check can make the supported entrypoint fail after valid work. A renamed event is part of the report interface consumed by orchestration.

## What happened

The July 21 [Agent-workspace plan review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/build-and-evaluate/step-0004-20260721T175447-0700/experiment-001/plan-review.md) found Make requiring agentfs_source_trace_declared although the runner emitted agentfs_source_trace_artifact and agentfs_source_trace_replayed. This was an executable review finding, alongside a missing trace argument. The completion loop was repaired to consume the actual observations. The [result review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/build-and-evaluate/step-0004-20260721T175447-0700/experiment-001/result-review.md) records three completed modified-kernel KVM roots, results/experiments/agent-workspace-matrix/20260722T020120Z-rq1run1/ and its run2/run3 companions, each with 94 passing cases.

## Root cause

The producer and consumer disagreed about the event names; the intended trace validation existed but the old name could never satisfy the consumer.

## Options and trade-offs

Keep one report contract shared by the producer and consumer, with modest integration effort. Accepting either old or new names eases migration only if both really mean the required semantic observation. Removing the check would conceal missing trace execution. This repair changes no Linux behavior or stock verifier semantics; the three runs support their fixed workload slice, not general compilation or timing.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) owns bounded observations; [design Measurement](../design.md) separates actual compiled execution from diagnostic instrumentation. The historical completion names were repaired. Checks should consume real observations needed for the claim rather than create unrelated admission requirements.

## Notice it early

Run the authoritative command expansion and compare every required event with the actual producer. Distinguish an absent event from a present failing operation.
