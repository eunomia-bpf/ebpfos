# The generic cgroup runner treated policy PASS as denial

Reusing a subsystem runner also reuses its return-value convention. A policy action enum where zero means continue is incompatible with a generic filter runner where zero means reject.

## What happened

The June 13 [ABI survey](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-13-namei-ext-bpf-abi-survey.md) identified bpf_prog_run_array_cg converting zero to EPERM while namei_ext defined zero as PASS. The [implementation report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-13-namei-ext-bpf-abi-implementation.md) used a custom action runner and preserved cgroup run context; its modified-kernel functional cases passed in `results/phase1/20260613T154631Z-104213e4/functional.jsonl`. This was a source-inspected incompatibility avoided in implementation, not a reported wrong-denial run or stock program-type result.

The [whole survey at b3f3e450](https://github.com/eunomia-bpf/ebpfos/blob/b3f3e45085a4fb80c8c0e2dee41a041040d10fe8/docs/tmp/2026-06-13-namei-ext-bpf-abi-survey.md) also specified the state the proposed adapter had to preserve: read the current task's effective cgroup program array under RCU, install bpf_cg_run_ctx for local-storage helpers, return PASS with no effective program, and stop at the first non-PASS action. That last ordering rule was a proposal, not an enduring supported ABI: the later [attachment hardening](attach-api-implicit-policy-composition.md) rejected implicit multi-policy composition. Return adaptation and policy composition are separate decisions; changing what zero means does not resolve conflict order or inherited policies.

The [whole ABI implementation report](https://github.com/eunomia-bpf/ebpfos/blob/b3f3e45085a4fb80c8c0e2dee41a041040d10fe8/docs/tmp/2026-06-13-namei-ext-bpf-abi-implementation.md) records the custom runner and bpf_cg_run_ctx preservation, plus the modified-kernel functional pass. It describes the earlier PASS/HIDE/DENY stage with REDIRECT still reserved. The [final Phase 1 design](https://github.com/eunomia-bpf/ebpfos/blob/b3f3e45085a4fb80c8c0e2dee41a041040d10fe8/docs/phase1_design.md) instead exposes PASS=0 and REDIRECT=1, with one policy and an action-return range. These records must not be combined into a claim that the earlier action set and composition remained enabled. The original guest stream and June runner implementation were not newly recovered or rerun in this audit.

## Root cause

The existing filter API and proposed action ABI assigned opposite meaning to zero. This follows directly from the cited survey, independently of load-time memory safety.

The complete generic runner at the later shared [070ca0e2 kernel pin](https://github.com/eunomia-bpf/ebpfos-linux/blob/070ca0e24090c5b801ef2430b8fe1a87b7a513c2/kernel/bpf/cgroup.c) shows why the convention must be read with its context. It initializes run_ctx.retval from the caller, enters an RCU section that prevents migration, selects the effective array, installs the run context and records each program item. If ret_flags is requested, it collects upper result bits and retains the low bit. A zero result sets retval to -EPERM only for errno-returning hooks and only if retval is not already an error. It then restores the prior run context and exits the RCU section. This is a later source cross-check, not evidence that every zero return on every BPF hook becomes EPERM, or a source reconstruction of the old custom runner.

## Options and trade-offs

An explicit action adapter preserved the historical policy contract with extra kernel code. Reencoding actions to the generic filter contract would constrain available actions and require caller changes. Silently reusing the runner would violate the OS outcome. Today typed compiled exports should preserve source return/error contracts under the existing stock verifier; the retired custom subsystem runner is not an allowed replacement architecture. No performance claim follows from this compatibility inspection.

An adapter has to preserve both the return protocol and those run-context effects. Mapping an action enum onto a boolean filter can lose distinct OS outcomes even when the load-time verifier accepts both numeric values. This is an inference from the documented action meanings and generic runner, not an observed misexecution. An explicit source-faithful adapter costs code and maintenance; a shared generic runner is simpler only when its full input/output and context contract already matches. Discarding established error values or local-storage context would require its own source argument. None of the [historical reports](https://github.com/eunomia-bpf/ebpfos/blob/b3f3e45085a4fb80c8c0e2dee41a041040d10fe8/docs/tmp/2026-06-13-namei-ext-bpf-abi-implementation.md) measures adapter overhead or supplies ordering/concurrency comparisons.

The [whole functional fixture](https://github.com/eunomia-bpf/ebpfos/blob/b3f3e45085a4fb80c8c0e2dee41a041040d10fe8/tests/functional/namei_ext_functional.c) loads a two-instruction constant-PASS probe for attach-ABI tests; successful load checks admission, not invocation of the action runner. Its later functional paths separately exercise actual attached-policy behavior. This distinction prevents a load verdict from being promoted to a return-convention execution result. Today's [compiled functions, typed exports and execution contexts](../../docs/design.md) must retain the source's actual return/error and context effects; a dedicated native subsystem runner is not the current implementation route.

## Decision and rule location

The historical action runner handled the convention explicitly and was later retired. [design P1/P2/P6](../../docs/design.md) owns faithful source contracts and [AGENTS.md Product architecture](../../AGENTS.md) owns compiled kernel/runtime behavior.

## Notice it early

Read both caller and callee conventions, including zero, negative errors and action ranges. Test the actual continuation and rejection paths instead of assuming a numeric return transfers unchanged across APIs. Include the caller’s initial error/result and helper run context when reviewing an adapter; a no-program result and an admitted constant-return program answer different questions. These are proposed early checks, not newly executed controls.
