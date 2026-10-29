# One mm user can still have lazy kernel-thread borrowers

Linux kernel threads can keep an `active_mm` after dropping their `mm`.
They borrow its page tables in lazy TLB mode. Therefore `mm_users == 1`
does not establish that only the owning task can execute through that mm's
kernel half. A normal user-mm TLB flush can skip lazy CPUs.

L8 found this hazard during review, before its publication control was run.
Its cold binding path marks an mm private before synchronously draining lazy
borrowers. The scheduler then keeps new unresolved kernel threads in the
global mm. The drain moves existing lazy borrowers there too. Resolved work
explicitly uses the retained mm, and restores the global mm before accepting
another item. Owner exclusion and draining remain necessary when changing a
choice.

The [L8 KVM control](../../experiments/v-linking/l8/analysis.md) keeps a Native
borrower on CPU 2 with preemption disabled while its owning task on CPU 1
publishes a changed direct entry. The task reaches the changed body; the
borrower reaches the original body before and after publication. Separate
queued-work, hard-IRQ and softirq controls exercise inheritance and return.
The unsafe earlier version was not executed, so this is a reviewed hazard
with a positive control, not a measured before/after failure.

Interrupt switches also need Linux's loaded-mm bookkeeping. The ordinary
IRQ/softirq path uses x86's temporary-mm mechanism. NMI can interrupt that
bookkeeping itself; its separate save/restore path inspects the actual kernel
half and temporarily uses the existing `LOADED_MM_SWITCHING` sentinel while
the global root has no user half. This keeps the existing NMI user-access
guard conservative. The NMI path was compiled, but was not separately
triggered by this control.

This establishes the stated four-level, non-PCID, non-PTI prototype controls.
It supplies neither a general Linux mm-lifetime proof nor support for mutable
kernel mapping paths. [AGENTS.md](../../AGENTS.md) owns the existing execution
evidence and call-path rules; no additional publication gate is introduced.
