# Moving a futex queue did not move the sleeping call's pointer

A sleeping caller can retain the original predicate pointer after its kernel wait registration moves to a replacement address. Successful queue migration and a successful wake therefore do not establish that resumed source code reads the migrated state.

## What happened

On 2026-10-10 [0d9d33fd](https://github.com/eunomia-bpf/ebpfos/commit/0d9d33fd), the native KVM [futex-word-migration prototype](../../experiments/proto/archive/process-versions/futex-word-migration/README.md) compared forty candidate/reference cases. The copy-only queue failure is recorded separately in [futex word copying](futex-word-copy-registration.md). Raw: `results/px1-futex-word-migration-20261010a/console.log.gz`.

## Root cause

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

## Options and trade-offs

Retaining the original word avoids relocating in-flight source references. Queue requeue preserves the tested wake route but leaves the saved pointer unchanged. A defined restart or complete alias/caller migration could address that pointer, at substantial compiler/runtime effort and with source effects and lock protocols preserved. Inventing predicate success from syscall success is cheap and changes Linux behavior. None of these native controls admits switching code or measures a general performance cost; [Design P4/P5 and Safety](../design.md) retains those obligations.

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
[serial attribution lesson](interleaved-serial-records.md).

## Decision and rule location

[Design Safety](../design.md) owns abstract-state preservation, wait restart,
effect rebinding and rollback. This adds a concrete futex lifetime observation,
not a product runtime or admission rule. General resumed-caller migration remains open.

## Notice it early

Observe both the queued key and the caller's saved syscall argument while asleep. After wake, compare the actual predicate read with an independent reference; successful return alone is insufficient.

## Related lessons

[Futex word registration](futex-word-copy-registration.md), [migration interior pointers](px1-migration-interior-pointers.md), [entry restart partial effects](px1-entry-restart-partial-effects.md), [rollback pending work](px1-rollback-pending-work.md).
