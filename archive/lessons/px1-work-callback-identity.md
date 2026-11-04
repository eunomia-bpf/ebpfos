# Callback rebinding changed which execution cancellation could find

Changing a callback address while its old body is running can change Linux's execution-identity lookup, even when both callbacks have the same prototype. A synchronous cancellation can then miss the old execution; type compatibility and whole-call version selection alone do not establish its lifetime.

## What happened

On 2026-10-10 [93d1df35](https://github.com/eunomia-bpf/ebpfos/commit/93d1df35) published
the [native KVM prototype](../../experiments/proto/archive/runtime/work-callback-identity/README.md),
[analysis](../../experiments/proto/archive/runtime/work-callback-identity/analysis.md) and adjacent
[18-row CSV](../../experiments/proto/archive/runtime/work-callback-identity/measurements.csv)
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

## Root cause

The [Linux implementation](../../kernel/kernel/workqueue.c) matches both work
address and stored function against the worker's captured current function.
Changing the function changes which old execution collision handling and
item flushing can find. The [source non-reentrance contract](../../kernel/Documentation/core-api/workqueue.rst)
explicitly requires an unchanged function. The negative control deliberately
breaks that condition; it is not a kernel bug under the documented contract.

## Options and trade-offs

Direct rebinding is a small publication operation but produced overlap and a missed old body in all six controls. Keeping a stable outer entry preserved kernel-facing identity and captured one inner version per call here, at the cost of an extra dispatch; ordinary-call overhead was not measured. Draining with the old identity intact also worked, at the cost of waiting for the held body before publication. The measured 10 ms hold is imposed test delay, not an intrinsic switch cost. Both routes require compiler/runtime integration and lifetime accounting; neither is a landed product mechanism. Their unchanged native behavior supplies no stock-verifier acceptance evidence. These trade-offs are tied to the cited three-policy control and [Design P4/P5/P6](../../docs/design.md).

Runtime replacement must preserve identity-sensitive source relationships or
quiesce them before publication. A stable entry is only this experiment's
native comparator, not a product proposal or blanket compiler lowering.
Linux's own update to a different callback may intentionally change identity;
that source operation still needs its original semantics. Identity, whole-call
version selection and lifetime protection are separate obligations.

## Decision and rule location

[Design Safety](../../docs/design.md) owns whole-call epochs, effect rebinding and retirement after quiescence; the [effect ledger catalog](../history/idioms/effect-ledger-catalog.md) records source registration relationships. The prototype supplies a bounded native counterexample, not a general lowering. The compiler must also preserve Linux updates that intentionally change callback identity, rather than enforce stable identity for every source operation.

## Notice it early

Hold the old callback behind a gate, change the callback while keeping the item and queue fixed, and observe new entry before releasing the old one. Compare item cancellation with final queue-wide flushing. Record both the callback stored in the item and the execution identity captured by the worker; the cited controls make those roles distinct.

The busy API is advisory, counters/timestamps exclude function tails, and a
watchdog remote-CPU timeout limits timing precision. Actual direct overlap was
observed with the old gate closed; final queue flush supplied the join. Code
reclamation, BTF migration and global registration discovery remain untested.
## Related lessons

[Running successors](px1-running-work-pending-successor.md), [entry snapshots](px1-callback-entry-snapshot.md), [queue identity](delayed-work-and-queue-retirement.md#px1-workqueue-identity), [item join scope](delayed-work-and-queue-retirement.md#px1-workqueue-join-scope).
