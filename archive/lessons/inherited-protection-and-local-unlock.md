# Inherited protection does not own a local unlock

An entry can supply IRQ or RCU protection without giving its callee ownership of that protection. A local unlock or flags restore must consume the callee's own acquisition, and leave inherited state intact.

## What happened

[8d6e80d3](https://github.com/eunomia-bpf/ebpfos/commit/8d6e80d3), the [inherited IRQ/RCU prototype](../../experiments/proto/archive/native-abi/inherited-irq-rcu/analysis.md),
ran the same three stock-admitted programs from task context and a real hard
timer interrupt in KVM. On 2026-10-10, all 36,864 calls preserved IRQ state,
explicit RCU nesting and preemption state, with correct results. Task calls
had an outer native RCU read lock (nesting 1); hard-interrupt calls had IRQs
disabled and RCU watching, with nesting 0 in this run.

Four separately loaded negative functions rejected with `EINVAL`: restoring
scalar zero instead of an IRQ-save token; exiting with a saved token;
unlocking RCU without a local lock; and exiting with a local RCU lock held.
The unmatched RCU unlock rejected even though the non-sleepable program type
assumes RCU protection. The source's `in_rcu_cs()` and explicit-lock tracking
use separate tests. Actual interrupt-side protection does not require a
positive task RCU nesting counter.

## Root cause

The trap is treating “entry already protects this access” as “this function
may release the entry's protection.” A native carrier must provide the
context promised by the program type. Locally acquired IRQ and RCU scopes
still need balanced release; their exit must preserve inherited state.
The same program descriptors ran in both contexts, so admission did not
specialize the functions to the native hard-interrupt caller.

Evidence: compressed `results/px3-inherited-irq-rcu-20261010-01/`, including
all verifier diagnostics. The image was Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, build #63, with stock verifier semantics.
This tests balanced scopes, not arbitrary entry contracts or RCU pointer
lifetimes. Hard interrupts over nonzero explicit nesting remain unmeasured.
No new verifier policy or repository rule follows from this control.

## Options and trade-offs

Treating inherited protection as an owned token avoids an acquisition but permits an unmatched release and is rejected in these controls. Keeping local balanced pairs preserves the tested Linux entry state with existing stock semantics; it costs emitted operations and compiler scope tracking. The reported times include clock overhead and VM noise, use fixed invocation order, and are not isolated cycle costs. Propagating context through verified compiled callers requires more analysis and real entry contracts; the native carrier has not established those. This fits [Design P3/P4/P7](../../docs/design.md).

## Decision and rule location

Context typing and balanced local operations remain in [Design Execution and P7](../../docs/design.md). This bounded control confirms existing token/scope behavior; it adds no verifier extension or general RCU lifetime proof.

## Notice it early

Test the same admitted program under both enabled and inherited-disabled IRQ state. Record explicit nesting separately from RCU watching and program-type protection, and use rejected unmatched releases as load-only controls.

## Related lessons

[IRQ tokens](koperation-scalar-and-irq-token.md),
[nested interrupt context](hardirq-nests-over-softirq.md),
[execution context](../../docs/dev/lessons/execution-context.md).
