# Wait handoff candidate from provider IR (2026-10-02)

The planner now scans same-build provider IR for wait-service functions whose
direct calls include IRQ spin unlock, `schedule`, and IRQ spin relock. This
generic pattern identifies `do_wait_intr_irq` for both eventfd calls in the
local and combined cuts: four contract occurrences, two underlying call
sites. Its consumer and provider LLVM signatures are `i32 (ptr, ptr)`.
The other 26 local-plus-combined wait import occurrences do not match this
handoff pattern.

E2's call-site `must_lock` value is `-` at both eventfd sites, so this report
does not establish a held lock precondition. The provider call set alone does
not prove call ordering or that unlock and relock address the same lock.
Linux's `do_wait_intr_irq` source uses `wq->lock` around an interruptible
sleep; a component service still needs a typed wait-queue/entry binding,
matching IRQ state, lock identity, and signal/return semantics. The field
crossing counts, type audits and 337-candidate coverage are unchanged. Raw
planner rerun: `results/p-wait-handoff-20261002/`. No guest execution or
verifier admission is claimed.

The follow-up planner pass retains each relevant E2 IR call record for this
same-build provider. Its listing has `spin_unlock_irq` at
`kernel/kernel/sched/wait.c:358`, `schedule` at `:359`, and `spin_lock_irq` at
`:360`; all four local/combined contract occurrences now carry that listing.
The pass iterates basic blocks while recording calls, so this listing and its
debug locations do not establish path order, the same lock operand, or the
held-lock precondition. Raw rerun: `results/p-wait-order-20261002/`.

A later bounded recompilation of the provider's LLVM IR establishes that
the three calls occur in one basic block and that unlock and relock receive
the same SSA pointer; see `wait-lock-identity.md`. Caller-held lock identity
and a typed wait binding remain open.
