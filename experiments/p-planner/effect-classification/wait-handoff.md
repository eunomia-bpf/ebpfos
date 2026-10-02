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
