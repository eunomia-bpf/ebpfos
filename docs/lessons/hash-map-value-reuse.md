# A retained HASH-map pointer did not retain earlier record contents

## Problem

A running entry can hold a valid map value pointer after its key binding is
replaced. The one-replacement control preserved the old fields, but that did
not establish immutable record contents through later replacements. Correct
pending counts and final reservation/release totals can still hide a changed
work payload. Independent native record snapshots can hide that mutation too.

## Measured evidence

[Two replacements during an old claim](../../experiments/proto/migration-access-map-storage-reuse/README.md)
holds an admitted entry on CPU 2 after its successful claim and before its
field reads. CPU 1 publishes and completes a successor at the same HASH key,
then publishes another. Both contributions remain correctly counted. In each
of two attempts, all sixteen late-read JIT cases under default preallocation
and all sixteen under BPF_F_NO_PREALLOC read the last increment through the
old pointer. The old and last entries apply that increment twice, replacing
the original increment and finishing four above the accepted sum. The marker
stays intact, pending drains to zero and access releases exactly once.

All sixteen saved-field JIT controls per attempt retain the original increment
and preserve the sum. Every native case preserves it because each invocation
owns an independent record snapshot. Thus each attempt has 32 unlike native/JIT
pairs and sixteen matching pairs. This compares storage models; it does not
establish equivalent native and BPF memory semantics or diagnose a Clang bug.
The old snapshots cannot serve as an oracle for kernel map storage reuse.

The initial compiled controller exits ten after all 48 cases because its
non-preallocated expectation was wrong; queried map flags really are one.
That failure, its sixteen expectation errors and all raw observations remain.
Changing only the controller expectation and rerunning preserves the behavior;
both corrected guests pass. Field bodies, ABI, native/BPF objects and emitted
IR are unchanged. Both attempts retain 192 execution cases / 2,880 snapshots /
384 reports / 2,688 entries; all 96 stock loads admit at unchanged budgets.
Timeouts, recursion misses and unexpected helper/execution errors are zero.
The analysis and nine CSVs retain both attempts and the actual disagreements.

## Mechanism and limits

Linux's preallocated HASH replacement exchanges the current element with a
per-CPU spare; another replacement can reuse the old element. Its non-preallocated
path returns removed elements to the BPF memory cache's current-CPU free list,
which also permits reuse. This source reading is consistent with the changed
held-pointer fields. No pointer addresses are exported, and the experiment
does not prove arbitrary allocation lifetime, scheduling or map behavior.

Bounds and pointer validity do not make field values an immutable snapshot.
A backend for compiled continuations must preserve the source's record lifetime
and mutation protocol. Switching the tested map flag alone did not retain old
values. Saving scalars worked for this finite fixture, whose contract retains
the published increment, but moving Linux loads before calls or waits can change
what they observe. It is not a general lowering. Native differential evidence
must include mutations visible through the source's retained records rather
than silently replacing them with independent copies.

Repeated source synchronization, other CPUs/map types, allocation errors,
cancellation, owner death, generated continuations, actual workqueue drain,
whole-call quiescence and retirement remain open. The current safety and source
semantics requirements remain in [design.md](../design.md); this adds no rule,
verifier extension, budget increase or product implementation.
