# Reversing a futex requeue count did not restore waiter identities

A native queue operation need not have an inverse obtained by swapping its
arguments. Counts and retained object bytes can match after rollback while
registrations belong to different objects.

## Evidence and cause

The native KVM [partial-requeue prototype](../../experiments/proto/futex-partial-requeue-rollback/README.md)
on 2026-10-10 ran 32 cases on Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63.
Raw evidence: `results/px1-futex-partial-requeue-rollback-20261010a/console.log.gz`;
the adjacent `analysis.json` checks every case and its measured times.

Waiters 1 and 2 enrolled on A, followed by resident waiter 3 on B. Proc confirmed
actual sleep before the next enrollment. All words remained 7 and no new task
joined during mutation. Distinct masks identified registrations during final
wakes; no candidate woke during requeue or reversal.

Across all eight destination offsets, moving one A waiter to B and reversing
one B waiter moved resident 3 to A and left waiter 1 on B. A still had two
registrations and B one, but membership was `{1:B, 2:A, 3:A}`. Reversing both
instead left all three on A, including B's original resident. Either reversal
selected waiter 2 on the next single A wake; all untouched controls selected
waiter 1. With an initially empty B, moving/reversing one preserved membership
but still selected waiter 2 first in all eight cases.

The inspected [requeue implementation](../../kernel/kernel/futex/requeue.c)
traverses registrations matching the source key up to the requested count.
The public call has no argument naming the waiter moved by an earlier call.
When buckets differ, `requeue_futex` removes a list node and adds it to the
destination priority list. The inspected [list insertion](../../kernel/lib/plist.c)
places equal-priority nodes after existing peers. Reversal is another insertion,
not restoration of an earlier position. When keys share a bucket, requeue can
change only the key without relocating its node. The experiment did not trace
bucket identity, and these checkout sources explain the mechanism without
asserting exact source equality with every file in the existing guest image.

## Options and trade-offs

An initially empty destination avoided mixing registrations in this test, but
did not restore the observed source position after a partial move. Moving all
destination waiters is safe as an inverse only under further ownership and
ordering conditions; the occupied-destination control violated ownership.
Preserving registrations in place avoids these particular mutations, at the
cost of retaining storage until sleeping operations drain. A migration protocol
would need to account for registration identity and any observable ordering,
including arrivals during the transition; none was implemented here.

This extends the [exclusive wait-order lesson](px1-exclusive-wait-order.md) with
a distinct rollback failure: a reverse operation can move an unrelated resident,
even when queue counts and object fields appear restored. Linux does not promise
FIFO futex wakes; these bounded observations do not declare native Linux wrong
or prove that every change of recipient violates an application contract.

## Rule location and limits

[Design Safety and P4/P5](../design.md) own faithful abstract state, registrations
and rollback. This is a diagnostic counterexample to restoring state by reversed
counts, not a new product rule or admission mechanism. No eBPF, code replacement,
shared/PI futex, signal, application predicate or storage retirement was tested.
All 192 threads joined and final wakes found no registrations.

Forward moves took 1.63–4.33 us and reverse moves 0.41–0.93 us, including clocks.
Scheduling outliers remain in the report; no timing is a bound. One exact input
notice interrupted a serial record. Analysis repairs only the parsing view and
retains its notice text; compressed raw evidence stays unchanged.
