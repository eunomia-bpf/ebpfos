# Futex restart retained the deadline but returned to the old address

Moving a sleeping wait registration does not update the arguments saved for a later kernel restart. A signal path can therefore reconstruct the old-key wait after queue migration succeeded.

## What happened

On 2026-10-10 [bf6c82f2](https://github.com/eunomia-bpf/ebpfos/commit/bf6c82f2), the native KVM [futex-signal-restart prototype](../../experiments/proto/archive/process-versions/futex-signal-restart/README.md)
moved a sleeping shared-futex waiter from an original word to a replacement,
then interrupted it about 80 ms into a 200 ms timed wait. Eight cases of
stop/continue resumed through `restart_syscall` at the original key, despite
the successful initial requeue. They timed out after 200.11–200.25 ms, including
the 20.34–21.55 ms stopped interval. Evidence:
`results/px1-futex-signal-restart-20261010a/console.log.gz`.

## Root cause

In [futex/waitwake.c](../../kernel/kernel/futex/waitwake.c), interrupted timed
`futex_wait` builds its restart record from the call's `uaddr`, value and absolute
timeout. `futex_wait_restart` uses those recorded arguments. Requeue updates
the queued waiter's key, not that saved call address; restart can reconstruct
an old-key registration. This adds a concrete restart path to the
[saved-pointer finding](px1-futex-key-saved-pointer.md).

The separate [relative-timeout replay](futex-relative-timeout-replay.md) and [handled-signal semantics](futex-handled-signal-restart.md) lessons record the other two failures found by this control.

## Options and trade-offs

Retaining the original predicate storage avoids this address mismatch. Updating only the queue is low effort but demonstrably fails across automatic restart. A defined compiled restart or complete saved-state migration needs source-specific analysis of the original address, deadline and effects; suppressing restart or inventing retry behavior can change Linux's signal contract. The native controls admit no switching code and provide no latency bound or general runtime cost. This fits [Design P4/P5 wait restart](../design.md).

Non-waking requeue probes identify the key after each restart/retry and move
it again before timeout. Separate untouched child waiters provide the native
duration references. Each policy has eight repetitions; all 64 children exit
normally and are reaped, words remain 7, and final wakes find no waiters.
Original storage is retained throughout. Private/PI futexes, new arrivals,
multiple signals and component-code or storage retirement remain untested.

## Decision and rule location

A restart obligation includes queue identity, deadline and interruption
semantics. Repairing the queued effect once cannot establish that every later
restart keeps it repaired. [Design Safety](../design.md) owns wait restart,
abstract-state preservation and effect rebinding. This is a measured Linux
restart trap, not a product runtime or admission rule. General transparent compiled restart remains open.

## Notice it early

Interrupt an already requeued sleeping call and inspect its key after restart. Compare proc syscall arguments with queue probes and retain the original memory until restart and caller references are accounted for.

## Related lessons

[Saved futex pointers](px1-futex-key-saved-pointer.md), [relative timeout replay](futex-relative-timeout-replay.md), [handled signals](futex-handled-signal-restart.md), [entry restart partial effects](px1-entry-restart-partial-effects.md).
