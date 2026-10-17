# Moving a futex wait did not move its owner-death registration

A held robust futex has an owner-exit registration in addition to its wait
registration. Copying its word and moving the wait queue left owner-death
cleanup at the original address.

## What happened

The native KVM [robust-futex relocation prototype](../../experiments/proto/archive/process-versions/robust-futex-relocation/README.md)
on 2026-10-10 ran 32 cases on Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63.
Raw evidence: `results/px1-robust-futex-relocation-20261010a/console.log.gz`;
the adjacent `analysis.json` checks every full record and measured time.
Commit `0155fd67855e9549c4fa6a50f9a6d17de5ac4925` records the experiment;
[the history](../history/2026-10-10-proto-robust-futex-relocation-rounds.md)
retains its reproduction. The native compiler was GCC 13.3.0/C++17 and QEMU
8.2.2; these are native Linux observations, not compiled-eBPF admissions.

A child registered an explicit robust-list head with one held node in shared
anonymous memory. The word contained its TID and `FUTEX_WAITERS`. Proc confirmed
the owner blocked before mutation; `get_robust_list` confirmed its registered
head. A parent waiter slept on the original shared futex key. The test used
Linux's robust-list ABI directly, without copying a pthread mutex or attempting
its consistency/recovery protocol.

In all eight copy/requeue-only cases, owner exit marked the original word
`FUTEX_OWNER_DIED`, cleared its owner TID and left the replacement word held by
the dead owner. The moved waiter remained asleep across a 5 ms observation.
In all eight list-rebinding-only cases, exit marked the replacement word but
left the original waiter asleep and original word held. A manual wake drained
each stranded waiter without changing either word. In all eight combined
cases, exit marked the replacement and woke the moved task, but its suspended
frame still read the unchanged original held word. Retained candidates and
every untouched reference woke naturally and read the owner-death state.

## Root cause

The inspected [exit implementation](../../kernel/kernel/futex/core.c)
follows the thread's registered robust-list head, reads its node links and
`futex_offset`, and derives each held word address from the node plus offset.
`handle_futex_death` checks the owner TID, atomically retains the waiters bit
while setting the death bit, and wakes one non-PI shared-key waiter there.
The [registration syscall](../../kernel/kernel/futex/syscalls.c) stores the
head pointer; it does not discover relocated nodes from copied word values.
These inspected checkout sources explain the observed mechanism, without
asserting exact source equality with every file in the existing guest image.

## Options and trade-offs

Retaining storage and its registrations avoided these mismatches in the native
control, but postpones reclamation. Rebinding the held-lock node while the
owner was demonstrably blocked directed cleanup to new storage; it still
needed the wait registration moved too. That combination delivered the wake
without transporting the saved caller pointer, extending the
[saved futex-pointer lesson](px1-futex-key-saved-pointer.md).

A field migration alone cannot supply this ownership-reference transport.
A general protocol would also have to handle owner activity, pending robust
operations, changed offsets and mutex recovery; none is established here.
The manual wake was diagnostic cleanup, not a substitute for faithful exit
behavior, and a successful raw futex return was not a mutex acquisition.
Retaining storage costs deferred reclamation; rebinding every reference costs
coordination with the owner and suspended callers. Copying fields alone is
cheaper but failed to preserve these Linux effects. No stock-verifier memory
contract follows from this native control, and the measured setup times do
not establish replacement performance. These limits follow the [prototype](../../experiments/proto/archive/process-versions/robust-futex-relocation/README.md).

## Decision and rule location

[Design Safety and P4/P5](../design.md) own abstract-state preservation, effect
registrations and faithful Linux behavior. This adds an owner-exit reference
observation, not a product rule or eBPF admission mechanism. All storage stayed
mapped, `list_op_pending` was null and node layout unchanged. No PI mutex,
pthread recovery, concurrent owner activity, BTF migration or code retirement
was tested. All 64 child owners were reaped and 64 waiter threads joined.

Requeue took 1.86–2.98 us; combined copying/list/requeue setup 2.51–3.93 us.
Natural candidate returns took 45.80–123.80 us from immediately before owner
exit. Times include clocks and scheduling, retain outliers and establish no
bound. One exact stack-depth notice interrupted a serial record; analysis
repairs its parsing view while compressed raw output remains unchanged.

## Notice it early

Before moving a held lock, inventory the owner's exit registration separately
from wait queues and saved caller addresses. Confirm the owner and waiter are
blocked, compare old and new words after exit, and drain negative controls
without counting the manual wake as success. Those controls exposed the
distinct missing references in `0155fd67`; include pending operations before
generalizing the unchanged-layout, non-PI case.

## Related lessons

[Pending robust operations](px1-robust-futex-pending-state.md), [saved futex
pointers](px1-futex-key-saved-pointer.md), [futex copy and registration](futex-word-copy-registration.md),
[effect registrations and retirement](effect-ledger-retirement.md).
