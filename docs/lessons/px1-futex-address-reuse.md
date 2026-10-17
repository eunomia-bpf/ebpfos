# Reusing an address let an old waker reach a new object's waiter

A private futex's key has no allocation generation. An empty wait queue for a
retired object is insufficient evidence that its address can be reused while
an old actor still holds that address.

## What happened

In [bd4006ce](https://github.com/eunomia-bpf/ebpfos/commit/bd4006ce), the native KVM [address reuse prototype](../../experiments/proto/archive/process-versions/futex-address-reuse/README.md)
on 2026-10-10 ran 36 cases. Raw:
`results/px1-futex-address-reuse-20261010a/console.log.gz`; field-level checks
and timing ranges are in that directory's `analysis.json`.

An old waker thread captured an original object's address before retirement.
That object had no queued waiter. Unmapping its page and mapping a fresh object
at exactly the same address let the late `FUTEX_WAKE_PRIVATE` find and wake
the new object's waiter in all twelve reuse-before-drain cases. The new word
remained 7: no old code dereferenced or wrote it. A successful wait return
therefore did not indicate progress. The new wait loop rechecked the condition,
slept again, and completed only after its own update to 8 and proper wake.
The independent reference never observed an extra return.

The matching twelve retain-storage cases and twelve drain-before-reuse cases
had zero late wake recipients and zero extra successful returns. Every task
joined and every mapping was released. Unmap/remap/initialization measured
8.05–49.72 us across the two reuse policies; releasing/joining the held actor
before reuse took 29.91–139.28 us, excluding its deliberately held duration.
These are VM observations, not bounds on a general grace period.

## Root cause

Linux's [get_futex_key](../../kernel/kernel/futex/core.c) forms the private
key from `current->mm` and the virtual word address (page base plus offset).
Its private branch does not look up the mapping's underlying allocation.
[futex_wake](../../kernel/kernel/futex/waitwake.c) matches queued keys and
bitsets, without testing that the caller belongs to the same logical object
or that its predicate changed. Reuse within one address space therefore
recreates the key even when the old allocation no longer exists. This is
native futex behavior, not a kernel bug; callers must tolerate wakes without
condition progress.

## Options and trade-offs

Retaining storage preserves address identity while its users drain, at a
memory cost. Finishing the captured old actor before reuse establishes the
needed ordering in this test and delays reuse. A normal predicate loop absorbs
the observed extra wake at a scheduling/syscall cost, but cannot repair a
stale store or establish safe retirement of arbitrary references. Merely
observing zero queued waiters misses future uses of captured addresses.

The test excludes old queued waiters, stale stores, shared or PI keys, code
replacement and generated migrations. It supplies neither eBPF admission nor
a general reclamation algorithm. That next queued-waiter question remains open.

## Decision and rule location

[Design Safety](../design.md) owns quiescence, abstract-state preservation and
effect rebinding. This observation adds a concrete object-lifetime obligation
to the [saved futex pointer](px1-futex-key-saved-pointer.md) and
[restart address](px1-futex-restart-address-deadline.md) findings; it adds no
product rule or runtime admission check.

Printk interrupted two records. The analysis retains the exact four removed
notices and reconstructs only its parsing view; compressed raw output remains
unchanged. The guest selected `kvm-clock` and later reported unstable TSC from
inter-CPU skew; all observed timing outliers are retained. The corrected
analysis schema checks every case rather than dropping incomplete records.

## Notice it early

Hold a real old actor after it captures the address, inspect both queued registrations and outstanding users, and test deliberate address reuse. Distinguish a successful wait return from predicate progress. Preserve all cases and outliers rather than equating an empty queue with retirement.

## Related lessons

[Queued waiter after unmap](px1-futex-unmap-registration.md), [saved caller pointer](px1-futex-key-saved-pointer.md), [restart address](px1-futex-restart-address-deadline.md), [effect retirement](effect-ledger-retirement.md), [interior pointers](px1-migration-interior-pointers.md).
