# Splitting an idiom’s design and implementation delayed correction

Assigning a lowering design to one lane and its implementation to another made a compiler repair depend on a document owner rather than on resolving the source and verifier contract.

## What happened

The original lessons record V designing per-CPU and U implementing it. The 2026-10-09 [per-CPU design](../history/idioms/per-cpu-pointers.md) and [U round archive](../history/2026-10-10-u-imports-rounds.md) document retirement of 93 instance-array objects at 277 sites in [a6bd9913](https://github.com/eunomia-bpf/ebpfos/commit/a6bd9913). [Implementation lanes](../../docs/implementation.md) assigns per-CPU design and code to U and states one owner per idiom.

The same handoff problem appeared in WK reporting on 2026-10-10: the normalized cause `assembly: typed CPU/context storage binding required` was assigned to P, although the missing typed per-CPU producer belongs to U in [Implementation lanes](../../docs/implementation.md). The active compilation table contained 3,675 such failures and 58 losses into that cause. WK corrected the page labels; compiler/admission/closure counts did not change. `results/wk-20261010T001808Z/owner-attribution-control.json.gz` records the old labels, cause counts and the current owner rule. The raw compiler diagnostic remains unchanged.

## Root cause

Inference: the ownership split reinforced an incorrect representation because the implementer could not readily repair the associated contract. Shared-checkout coordination is necessary; exclusive file ownership is not.

## Options and trade-offs

Separate specialists can provide useful reviews but introduce handoffs between semantics and code. One accountable idiom owner can revise the argument, compiler and test together, reducing coordination cost without forbidding other lanes’ changes. Independent stock controls still catch unsound assumptions. This organization has no direct runtime cost and supports design P2/P4; it does not make a lowering sound by itself.

## Decision and rule location

[Implementation lane rules](../history/2026-10-25-implementation-before-organization.md) assigns one owner for design and code. [AGENTS.md Git workflow and roles](../../AGENTS.md) permits any needed file changes and coordination through committed files.

## Notice it early

When code contradicts the design, find who can repair both immediately. A lane waiting for another document edit while the required evidence is available signals a process problem.

## Related lessons

[percpu instance arrays](percpu-instance-arrays.md), [typed memory model](typed-memory-model.md), [regressions before new rules](regressions-before-new-rules.md).
