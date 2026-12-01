# A launch that lacked executable code was already marked started

The successor launch routine changed its launch state and reset diagnostics before checking whether its JIT entry existed. Rejecting the missing entry could therefore leave a started-state marker even though no entry was invoked; a later call could treat that marker as work already done.

## What happened

The October16 [RT missing-export repair/CSVs](../../experiments/rt-live/missing-export-analysis.md)
repeats the unperformed-operation state error during cold linking. A failed BTF
lookup skips resolver acquisition, but the zero-initial request descriptor looks
like an acquired lease and aborts another accepted update. Before KVM reproduces
errors1/applied0 while restoring278 entries. Only an issued resolver request can
acquire that lease; preserving the existing uncertainty handling for actual
requests lets the corrected batch retain the refused resident and publish its
valid arrival. Native/normal/forced-failure KVM passes4,448 entry checks and
restores278; no per-function differential, timing or full retirement proof.
This repairs actual progress state, rather than accepting a missing export or
changing the source-call path.

On 2026-09-24 [ddffdc54](https://github.com/eunomia-bpf/ebpfos/commit/ddffdc54b9aec82d04f478d539fc1977fa1b727f) moved the check for both `__ebpfos_successor_launch_jit_entry` and `__ebpfos_successor_launch_jit_insnsi` ahead of `launch_state = 1`, trace resets and the fuel assignment. Failure returned `BAD_EXEC`. The patch contains no new regression fixture, raw run or KVM outcome; this lesson records the source-order defect and its repair.

The [whole launch routine at that revision](https://github.com/eunomia-bpf/ebpfos/blob/ddffdc54b9aec82d04f478d539fc1977fa1b727f/tools/component-gen/target_successor_executor.py) returns `OK` early whenever launch state is already nonzero, invokes the JIT only after setting state 1, and sets state 2 after an invocation completes. Inference from that control flow: the old missing-JIT return could make a subsequent attempt skip the entry and could leave error-trace state misleading. No retained execution is claimed to have demonstrated either consequence.

## Root cause

A fallible availability check followed externally observed state changes. The code conflated “ready to invoke” with “started” before establishing the former. This is a runtime state-ordering defect, distinct from whether any submitted program passed the stock verifier. [Source repair](https://github.com/eunomia-bpf/ebpfos/commit/ddffdc54b9aec82d04f478d539fc1977fa1b727f).

## Options and trade-offs

Checking the entry before changing state is a small repair that leaves rejection state intact and changes no intended entry behavior. Rolling back every changed field after failure requires more bookkeeping and can restore an inconsistent subset. Keeping a started marker after rejection is inexpensive but misdescribes progress. For failures after real invocation begins, the state must describe actual effects rather than promise rollback; source writes cannot be erased by resetting a flag. No option here establishes stock admission, Linux equivalence or a measured performance difference. [Inspected routine](https://github.com/eunomia-bpf/ebpfos/blob/ddffdc54b9aec82d04f478d539fc1977fa1b727f/tools/component-gen/target_successor_executor.py).

Today's [compiled-runtime and bootstrap design](../../docs/design.md) must preserve real state transitions and failures. This small availability check protects a concrete attempted invocation; it is not authority to restore the retired interpreter/JIT-placement route or add unrelated provenance gates. Faithful compiled bootstrap needs greater closure and OS-state work than this ordering fix.

## Decision and rule location

The historical check moved before started-state mutation. That executor is retired; [Design P4/P8 and runtime switching](../../docs/design.md) owns current failure and progress semantics, while [CONTRIBUTING.md](../../CONTRIBUTING.md) requires honest execution claims. **Open:** actual compiled bootstrap and its failure paths; no successful launch follows from this patch.

## Notice it early

For each return before an entry is invoked, list the state and diagnostic fields already changed. A missing-entry control should leave launch unstarted and retain prior diagnostics, then permit the appropriate later attempt. Controls after a real invocation must retain its actual effects. These are proposed checks derived from the [repair](https://github.com/eunomia-bpf/ebpfos/commit/ddffdc54b9aec82d04f478d539fc1977fa1b727f), not newly run tests.

## Related lessons

[Publication followed by resume failure](publication-success-resume-failure.md), [complete package preparation](graph-publication-atomicity.md), [launch preparation diagnostics](silent-guest-launch-preconditions.md).
