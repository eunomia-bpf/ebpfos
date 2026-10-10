# Moving a futex queue did not move the sleeping call's pointer

The native KVM [futex-word-migration prototype](../../experiments/proto/futex-word-migration/README.md)
observed a task asleep in a private futex wait on a word containing 7. Copying
that value to a distinct address and publishing progress 8 there woke zero
tasks in all eight copy-only controls. The waiter was still observed asleep
after a deliberate 10 ms hold; explicit wake at the original address repaired
the stranded call. Evidence:
`results/px1-futex-word-migration-20261010a/console.log.gz`.

Linux's `get_futex_key` in [futex/core.c](../../kernel/kernel/futex/core.c) derives
a private futex key from the address space and word address. Equal word values
at different addresses do not name the same wait registration. In
[futex/requeue.c](../../kernel/kernel/futex/requeue.c), `requeue_futex` updates
the queued waiter's key, moving its bucket membership when necessary.

`FUTEX_CMP_REQUEUE_PRIVATE` with zero wakes moved one waiter in each of eight
successful migration cases. The original key then woke zero tasks; writing 8
and waking the replacement returned one, and the wait syscall returned 0.
However, proc still showed the original syscall address while sleeping after
requeue, and the resumed caller's load read 7 through its saved original pointer.
The independent native reference read 8 after its normal update/wake.
Successful wait return therefore did not establish migrated predicate state.
In [futex/waitwake.c](../../kernel/kernel/futex/waitwake.c), a dequeued wake can
return success without rechecking the original word's value.

Eight comparison failures returned `EAGAIN` with both words still 7 and left
the waiter available at the old key. Eight rollback cases moved the queue back
before progress, also preserving both values at that checkpoint. Updating and
waking the original then matched reference return/value in both policies.
These reversals exclude new waiters, signals, progress arriving during migration,
multiple waiters and priority-inheritance state.

All 80 reference/candidate wait calls completed without timeout, joined, and
left no waiter found by subsequent wakes. Original storage stayed live: this
does not demonstrate safe freeing, a restarted wait loop, code retirement or
generated BTF migration. It separates queued registration identity from the
[interior/saved-pointer migration problem](px1-migration-interior-pointers.md).
An address-keyed effect and an in-flight caller can require different repairs.

One input-device message split raw record 12. The analysis records the exact
notice removed only from its parsing view; the compressed raw console retains
both fragments, following the existing
[serial attribution lesson](guest-output-attribution.md).

[Design Safety](../design.md) owns abstract-state preservation, wait restart,
effect rebinding and rollback. This adds a concrete futex lifetime observation,
not a product runtime or admission rule. LS owns the lesson index.
