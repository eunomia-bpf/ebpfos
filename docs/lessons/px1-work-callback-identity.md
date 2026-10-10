# Callback rebinding changed which execution cancellation could find

The [native KVM prototype](../../experiments/proto/work-callback-identity/README.md),
[analysis](../../experiments/proto/work-callback-identity/analysis.md) and adjacent
[18-row CSV](../../experiments/proto/work-callback-identity/measurements.csv)
cite retained compressed raw at `results/px1-work-callback-identity-20261010a/`.
Four-vCPU KVM Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 ran the native
module; no compiled eBPF admission or execution was attempted.

In six direct-rebinding controls, changing `work.func` while the old body
remained held permitted new code to run on another worker with peak activity
two. Busy reporting became zero despite that held old body. After new-body
completion, synchronous item cancellation returned in 0.71–1.13 us with the
old body still active. All code and state remained allocated; no unsafe free
followed that result. Final queue-wide flush joined both worker returns.

Six stable outer-entry controls kept kernel-facing callback identity unchanged
while capturing one inner version per call; successors serialized and every
call retained version 1 or 2. Six controls drained the old body with its
unchanged function before rebinding and also avoided overlap. All 36 callback
entries retained their tags. Correct drain took 10.417–11.403 ms including a
deliberate 10 ms release hold; these are not latency bounds.

The [Linux implementation](../../kernel/kernel/workqueue.c) matches both work
address and stored function against the worker's captured current function.
Changing the function changes which old execution collision handling and
item flushing can find. The [source non-reentrance contract](../../kernel/Documentation/core-api/workqueue.rst)
explicitly requires an unchanged function. The negative control deliberately
breaks that condition; it is not a kernel bug under the documented contract.

Runtime replacement must preserve identity-sensitive source relationships or
quiesce them before publication. A stable entry is only this experiment's
native comparator, not a product proposal or blanket compiler lowering.
Linux's own update to a different callback may intentionally change identity;
that source operation still needs its original semantics. Identity, whole-call
version selection and lifetime protection are separate obligations.

The busy API is advisory, counters/timestamps exclude function tails, and a
watchdog remote-CPU timeout limits timing precision. Actual direct overlap was
observed with the old gate closed; final queue flush supplied the join. Code
reclamation, BTF migration and global registration discovery remain untested.
This extends [running successors](px1-running-work-pending-successor.md) and
[entry snapshots](px1-callback-entry-snapshot.md), under
[design P4/P5/Safety](../design.md). The LS-owned index is unchanged.
