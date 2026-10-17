# Unmapping a private futex word did not remove its queued waiter

Removing an object's virtual mapping and removing an address-keyed wait
registration are separate operations. A queued old waiter can survive unmap,
then consume a new object's wake after that address is reused.

## What happened

In [48b5b01e](https://github.com/eunomia-bpf/ebpfos/commit/48b5b01e), the native KVM [unmapped-waiter prototype](../../experiments/proto/archive/process-versions/futex-unmapped-waiter/README.md)
on 2026-10-10 ran 32 cases with 96 old/new/reference threads. Raw evidence:
`results/px1-futex-unmapped-waiter-20261010a/console.log.gz`; all case fields and
timings are checked in that directory's `analysis.json`.

Sixteen old waiters were observed still asleep in their private futex syscall
after `munmap`, over a 5.14–5.18 ms interval; `mincore` confirmed no mapping.
In eight cases, a private wake issued while the address remained unmapped
returned 1 and the old wait returned 0, without a memory-access error. The
old caller deliberately made no post-return access through that address.

In the other eight cases, a fresh mapping and new waiter used exactly the
same address while the old waiter remained queued. Updating the new condition
to 8 and waking one task returned 1, but released the old waiter. The new task
remained asleep with condition 8 during the deliberate 5.25–5.40 ms observation
interval; a second wake was needed. Eight retain-storage and eight
drain-before-reuse controls delivered the new object's first wake to its new
waiter. All threads joined without errors/timeouts and final wakes found no
remaining registrations. Draining before reuse measured 52.38–97.53 us for
wake/join, excluding prior held time; this is not a general retirement bound.

## Root cause

In [futex/core.c](../../kernel/kernel/futex/core.c), `get_futex_key` uses the
address space and virtual word address for private keys, without looking up
a VMA. `__futex_queue` places registrations in the futex hash bucket; its
normal-priority entries use FIFO order. In
[futex/waitwake.c](../../kernel/kernel/futex/waitwake.c), `futex_wake` matches
keys and spends the requested wake count on those registrations. A dequeued
wait returns success without re-reading the original word. The observed
recipient order agrees with this kernel's source, not a universal futex
ordering promise for arbitrary priorities or implementations.

## Options and trade-offs

Retaining storage keeps old and new keys distinct, at a memory cost. Draining
old registrations before reuse delays reuse but prevents the tested collision.
A broader wake would avoid spending the entire wake count on one old waiter,
at extra scheduling cost; it was not tested here and would still leave old
callers with invalid saved pointers. Predicate rechecks handle extra wakes,
as in the [late-waker prototype](px1-futex-address-reuse.md), but cannot rescue
a task that stays asleep after its notification went to another registration.
Unmapping alone is not a wait-effect inverse.

## Decision and rule location

[Design Safety](../design.md) owns quiescence, effect rebinding and state
preservation. This adds a measured queued-registration lifetime fact, not a
product rule, eBPF admission or a reclamation algorithm. Shared/PI futexes,
signals, code replacement and old post-return memory access remain untested.
The [restart-address finding](px1-futex-restart-address-deadline.md) makes
automatic restart after unmap a separate open question.

Four exact printk notices split three serial records. Analysis reconstructs
only its parsing view and records every removed notice, including shutdown
messages; compressed raw remains unchanged. Timing includes guest clocks and
scheduling, and every outlier is retained.

## Notice it early

Check for an already queued waiter separately from a live mapping or a captured late waker. Observe the recipient of the first bounded wake after reuse, retain the old caller until it joins, and account for which registration consumed the notification.

## Related lessons

[Late old waker](px1-futex-address-reuse.md), [word versus registration](futex-word-copy-registration.md), [restart address](px1-futex-restart-address-deadline.md), [effect retirement](effect-ledger-retirement.md), [wait rebind wakeup gap](px1-wait-rebind-wakeup-gap.md).
