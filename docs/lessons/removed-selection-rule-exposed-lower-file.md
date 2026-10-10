# Deleting a selection rule exposed the ordinary lower file

Withdrawing a selected target by removing its policy rule does not hide the pathname when missing rules mean PASS. The ordinary lower file can become visible and violate the requested absence transition.

## What happened

The August 7 [Spindle explicit-HIDE repair](https://github.com/eunomia-bpf/ebpfos/blob/2483ad45/docs/tmp/2026-08-07-spindle-rq2-explicit-hide-repair.md) records preflight04 passing its loader/identity checks but finding libtest10.so after withdrawal. The missing map rule passed lookup to the existing source. The repair replaced it with a present zero-valued HIDE rule, required ENOENT, exact loader failure, unchanged target hits and positive hide activity. The [formal04 review](https://github.com/eunomia-bpf/ebpfos/blob/9838f35a/docs/tmp/2026-08-07-spindle-rq2-formal04-result-review.md) records ten namei boots observing absence and hide counters 0 to 4. Raw: results/experiments/spindle-staging-rq2/20260808T084214Z-w6-rq2-formal04/.

## Root cause

The implementation confused withdrawing the override with denying the underlying pathname. Default pass-through preserved a physically existing source file.

## Options and trade-offs

An explicit HIDE state gives the intended visibility at a map entry and policy-decision cost. Removing the lower object changes the workload and object ownership. Default deny may suit a declared-input sandbox but changes this pass-through namespace contract. Withdrawal must test actual lookup, directory behavior and backing engagement as required by its scope. The historical hook was a modified-kernel experiment, not current stock Linux compilation; its corrected transition established no macro speedup.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) owns honest observed operations; [design Verification and Measurement](../design.md) separates safety, Linux behavior and performance.The historical policy used an explicit absent-name action. Complete compiled component retirement must preserve the intended object/effect semantics rather than infer them from missing registrations.

## Notice it early

Test withdrawal while the original lower object still exists. Write the default action beside every policy-map state and observe the pathname after removing or replacing a rule.
