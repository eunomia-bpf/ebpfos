# A pending robust operation was another root into old storage

A robust-list walk is not a complete inventory of a thread's outstanding
lock operations. `list_op_pending` can name an unlinked held node, or retain
a second address while the linked registration has moved.

## Evidence and cause

The native KVM [pending-operation prototype](../../experiments/proto/robust-futex-pending/README.md)
on 2026-10-10 completed 36 cases on Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63
after correcting a probe assertion. Completed raw evidence:
`results/px1-robust-futex-pending-20261010b/console.log.gz`; adjacent
`analysis.json` checks every complete record. The earlier failed run and exact
compressed source remain in `results/px1-robust-futex-pending-20261010a/`.

The child owner registered constructed Linux robust-list ABI states: after
acquisition but before linking, or after linking but before clearing pending.
Proc confirmed it blocked before the parent copied the held word and moved
its shared-key waiter. Linked entries were rebound where present. Both
allocations and the head remained live, and the relative futex offset stayed
unchanged. Each case had an untouched reference in the same initial stage.

In all six unlinked/stale cases, owner exit marked the old word dead and left
the new word held by the dead owner; the moved waiter stayed asleep. Clearing
pending instead left both words held and the waiter asleep in all six cases.
Rebinding pending directed the death state and wake to the replacement.
With a linked replacement but stale pending pointer, all six exits marked both
allocations dead despite successful replacement wake delivery. Rebinding both
references left old storage unchanged. Thus checking only the linked list,
replacement bytes and successful waiter return would miss a retained old root.

The inspected [exit path](../../kernel/kernel/futex/core.c) reads both the
registered head's linked entries and `list_op_pending`. It skips a linked entry
equal to pending to avoid handling that node twice, then handles the pending
address separately. Changing linked nodes does not change that other pointer.
The test did not trace individual cleanup calls; the final word changes and
wake outcomes are measured, and the inspected checkout source explains them
without asserting exact source equality with every file in the existing image.

## A wake did not finish every cleanup action

The first run's assertion incorrectly required the resumed old-address read
to equal the word after the owner was reaped. It failed after 27 completed
cases; the failing value itself was not emitted. The corrected linked/stale
cases recorded four reads of the original held value and two reads of the
death value, while all six final old words were dead. The linked replacement
can wake the task before the subsequent pending cleanup updates old storage.
This is another instance of the
[protocol-phase observation trap](protocol-oracle-phase-state.md), not a Linux
failure. Final state and an earlier suspended call's observation are distinct.

## Options, rule location and limits

Retaining the original word and pending reference preserved the native
unlinked control. Rebinding the pending pointer while the owner was blocked
directed that unfinished operation to new storage. Clearing pending before
the operation had become linked removed the only cleanup root. A general
migration would need to preserve the operation's stage and all its references,
not infer completion from new fields or queue membership. Saved frame pointers
still require separate reasoning; see the
[owner-exit registration lesson](px1-robust-futex-exit-registration.md).

[Design Safety and P4/P5](../design.md) own faithful state, registrations and
retirement. This adds native evidence, not a product rule or verified migration.
No actual pthread recovery, PI mutex, zero-owner unlock window, offset change,
concurrent owner update, BTF migration, code replacement or memory reclamation
was tested. The completed run reaped 72 owners and joined 72 waiters; manual
wakes merely drained the negative controls.

Relocation setup took 2.55–473.89 us; natural candidate returns
0.044–12.947 ms. Large scheduling outliers and both remote-CPU clocksource
watchdog notices remain in raw output; timings establish no bounds. Only the
failed run needed one exact serial-notice repair in its parsing view.
