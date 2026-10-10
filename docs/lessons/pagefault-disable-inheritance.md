# Explicit page-fault disabling is a count, not an interrupt-context flag

The [nested page-fault scope prototype](../../experiments/proto/nested-pagefault-scopes/README.md)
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
