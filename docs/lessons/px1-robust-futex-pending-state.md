# A pending robust operation was another root into old storage

A robust-list walk is not a complete inventory of a thread's outstanding
lock operations. `list_op_pending` can name an unlinked held node, or retain
a second address while the linked registration has moved.

## What happened

The native KVM [pending-operation prototype](../../experiments/proto/archive/process-versions/robust-futex-pending/README.md)
on 2026-10-10 completed 36 cases on Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63
after correcting a probe assertion. Completed raw evidence:
`results/px1-robust-futex-pending-20261010b/console.log.gz`; adjacent
`analysis.json` checks every complete record. The earlier failed run and exact
compressed source remain in `results/px1-robust-futex-pending-20261010a/`.
Commit `e58da3b6380d895ec7fb5359f79d8d221689338f` records this GCC
13.3.0/C++17, QEMU 8.2.2 native control; no compiled-eBPF admission resulted.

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

The earlier failed oracle compared observations from different cleanup
phases; its correction is recorded in [the phase-state lesson](protocol-oracle-phase-state.md).

## Root cause

The inspected [exit path](../../kernel/kernel/futex/core.c) reads both the
registered head's linked entries and `list_op_pending`. It skips a linked entry
equal to pending to avoid handling that node twice, then handles the pending
address separately. Changing linked nodes does not change that other pointer.
The test did not trace individual cleanup calls; the final word changes and
wake outcomes are measured, and the inspected checkout source explains them
without asserting exact source equality with every file in the existing image.

## Options and trade-offs

Retaining the original word and pending reference preserved the native
unlinked control. Rebinding the pending pointer while the owner was blocked
directed that unfinished operation to new storage. Clearing pending before
the operation had become linked removed the only cleanup root. A general
migration would need to preserve the operation's stage and all its references,
not infer completion from new fields or queue membership. Saved frame pointers
still require separate reasoning; see the
[owner-exit registration lesson](px1-robust-futex-exit-registration.md).
Retaining old storage postpones reclamation. Rebinding every stage-specific
root costs coordination with the owner; clearing an unlinked pending pointer
is cheap but loses Linux's cleanup behavior. Neither choice establishes a
stock-verifier pointer contract. Measured native times do not establish
compiled replacement performance. These are the design's faithful-state
obligations, with the bounded outcomes in the [prototype](../../experiments/proto/archive/process-versions/robust-futex-pending/README.md).

## Decision and rule location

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

## Notice it early

Enumerate the registered head, linked nodes and pending pointer independently.
Construct both acquired-but-unlinked and linked-but-pending states; check
final old storage even when the new waiter wakes. Keep the earlier resumed
read separate from post-exit words. These checks exposed the stale root and
the oracle error in `e58da3b6`, without tracing every cleanup call.

## Related lessons

[Owner-exit registrations](px1-robust-futex-exit-registration.md), [protocol
phase state](protocol-oracle-phase-state.md), [saved futex pointers](px1-futex-key-saved-pointer.md),
[effect registrations and retirement](effect-ledger-retirement.md).
