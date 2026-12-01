# Explicit page-fault disabling is a count, not an interrupt-context flag

Explicit page-fault nesting and inherited interrupt protection are different OS facts. Treating them as one Boolean loses scope ownership or incorrectly permits fault handling, and a verifier program type does not supply the caller's native nesting count.

## What happened

On 2026-10-10 [dc2df0a4](https://github.com/eunomia-bpf/ebpfos/commit/dc2df0a4), the [nested page-fault scope prototype](../experiments/proto/archive/native-abi/nested-pagefault-scopes/README.md)
measured inherited `current->pagefault_disabled` counts 0/1/2 in a real KVM
Linux guest. Native `copy_from_kernel_nofault` and two compiled raw tracepoint
readers preserved each count across mapped, unmapped and crossing reads.
The corrected run delivered 3,072 compiled reads and 768 hard timer callbacks,
with no measured count or IRQ/preemption/RCU boundary changes. Native outer
scopes restored their entry count of zero.

Hard timer boundaries had `faulthandler_disabled()` true even at explicit
count zero. PREEMPT_RCU task boundaries had `in_atomic()` false at all three
counts, while `faulthandler_disabled()` changed false/true/true. Disabling
page faults does not itself disable preemption. A non-sleepable verifier
program type also does not state an inherited native nesting count.

## Root cause

`kernel/include/linux/uaccess.h` implements `pagefault_disable/enable` as
increment/decrement with compiler barriers and defines
`faulthandler_disabled()` as `pagefault_disabled() || in_atomic()`.
`kernel/mm/maccess.c` balances its additional count on success and EFAULT.
The measured task-field reads are ordinary scalar observations, not tracked
scope ownership. Entry typing and single-instruction fault recovery must
preserve these distinct OS obligations; reading a count establishes no right
to decrement a caller-owned scope.

These boundary measurements do not observe the helper's transient increment,
prove every exceptional exit, establish NMI support or demonstrate that
scheduling inside a disabled-fault scope is safe. No product change resulted.
Both runs and the failed native destination assumption are analyzed in the
prototype README; its committed CSV cites the retained compressed raw paths
`results/px3-nested-pagefault-scopes-20261010-01/` and `...-02/`.

## Options and trade-offs

A single context flag is easy but conflates explicit nesting, atomic context and preemption state. Retaining the actual counter and balanced source operations preserves Linux behavior and requires entry/context analysis. A fresh locally owned scope can be added only with its balancing semantics; it must not consume a caller's existing scope. Boundary observations are inexpensive diagnostics, not stock ownership tokens. Faithful compiled entry and fault continuations fit [Design P4/P7](../../docs/design.md), without verifier changes; runtime scope costs and general exceptional-path fidelity remain unmeasured.

## Decision and rule location

Linux's [uaccess scope definitions](../../kernel/include/linux/uaccess.h) and [nofault copy](../../kernel/mm/maccess.c) define the source operations. [Design Execution/P7](../../docs/design.md) owns inherited contexts, and [CONTRIBUTING.md](../../CONTRIBUTING.md) owns measured scope. This prototype added no product rule.

## Notice it early

Exercise explicit counts 0/1/2 in both task and real hard-interrupt contexts, recording `in_atomic`, fault-handler state and before/after counts separately. Include success and EFAULT, and identify which scope each enable balances. Do not promote ordinary task-field reads to verifier-proven ownership.

## Related lessons

[Hard interrupt recovery](hard-interrupt-load-fixup.md), [inherited protection](inherited-protection-and-local-unlock.md), [failed copy destination](nofault-copy-error-destination.md), [raw entry RCU depth](raw-tracepoint-rcu-entry-depth.md).
