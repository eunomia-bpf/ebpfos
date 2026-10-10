# A BTF forward declaration did not provide the needed kernel feature

A type name can appear in kernel BTF without a complete definition or the runtime interface a program needs. Finding the name is insufficient to build or run an extension.

## What happened

The [July 1 runtime reproduction](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-agent-runtime-environment-workload-reproduction.md) records AgentCgroup source `5af9e7b8f37a`: after submodule initialization, scheduler/process components built, but the memory-controller target failed because the running kernel BTF exposed only a forward declaration of `struct memcg_bpf_ops`. Raw: `results/reproduction/2026-07-01-official-workloads/agentcgroup-agentcg-make-memcg.log`. Trace analysis and daemon/wrapper tests were retained as independent successes; full memory-controller reproduction was withheld.

## Root cause

The external program depended on a kernel interface absent as a complete type in the running kernel. This is the report’s direct diagnosis, not evidence of a stock verifier bug.

## Options and trade-offs

Using a kernel that supplies the interface may reproduce the external system but changes the tested platform. Reusing only its available traces/components costs less and narrows claims. Fabricating headers would not create the missing kernel behavior. Today’s compiler must report actual stock admission and may not weaken analyses or add project-specific verifier interfaces; the external controller is not a required product substrate.

## Decision and rule location

The source was retained for trace/workload shaping, with the memory-controller limit explicit. [AGENTS.md Safety invariant](../../AGENTS.md) and [design L1](../design.md) own today’s policy-free substrate and stock-verifier boundary.

## Notice it early

Check complete BTF type definitions and the required runtime operation before a build or load claim. Report unsupported targets separately from independently passing components.
