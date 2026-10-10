# The generic cgroup runner treated policy PASS as denial

Reusing a subsystem runner also reuses its return-value convention. A policy action enum where zero means continue is incompatible with a generic filter runner where zero means reject.

## What happened

The June 13 [ABI survey](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-13-namei-ext-bpf-abi-survey.md) identified bpf_prog_run_array_cg converting zero to EPERM while namei_ext defined zero as PASS. The [implementation report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-13-namei-ext-bpf-abi-implementation.md) used a custom action runner and preserved cgroup run context; its modified-kernel functional cases passed in `results/phase1/20260613T154631Z-104213e4/functional.jsonl`. This was a source-inspected incompatibility avoided in implementation, not a reported wrong-denial run or stock program-type result.

## Root cause

The existing filter API and proposed action ABI assigned opposite meaning to zero. This follows directly from the cited survey, independently of load-time memory safety.

## Options and trade-offs

An explicit action adapter preserved the historical policy contract with extra kernel code. Reencoding actions to the generic filter contract would constrain available actions and require caller changes. Silently reusing the runner would violate the OS outcome. Today typed compiled exports should preserve source return/error contracts under the existing stock verifier; the retired custom subsystem runner is not an allowed replacement architecture. No performance claim follows from this compatibility inspection.

## Decision and rule location

The historical action runner handled the convention explicitly and was later retired. [design P1/P2/P6](../design.md) owns faithful source contracts and [AGENTS.md Product architecture](../../AGENTS.md) owns compiled kernel/runtime behavior.

## Notice it early

Read both caller and callee conventions, including zero, negative errors and action ranges. Test the actual continuation and rejection paths instead of assuming a numeric return transfers unchanged across APIs.
