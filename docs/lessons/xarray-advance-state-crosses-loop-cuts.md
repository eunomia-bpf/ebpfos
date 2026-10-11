# A copied XArray cursor did not carry the loop's advance flag

An XArray marked search has a live source local beyond its public cursor.
Treating every bounded-step entry as a fresh advance skips candidates.

## What happened

The [2026-10-11 native marked-walk prototype](../../experiments/proto/xarray-marked-steps/analysis.md),
raw `results/proto-xarray-marked-steps-20261011/`, measures 1,440 cases in a
real KVM guest. Six private array shapes and restarted/positioned cursors
are searched under one uninterrupted RCU scope. A source-style walk and
separate bounded function agree on every traversal-event array, result and
full final cursor. The exported Linux function independently agrees on all
results/cursors. There are 1,647 pending returns and zero unexpected failures.

Resetting `advance` at step entry changes 320 results/cursors even while
retaining `struct xa_state`. Twenty-four cases rewind a multi-index sibling
to its range head, 603 retain the same index across ascent/descent, and 96
need more loop visits than tree levels. Counts include three quantum variants
of each query. The longest search uses nineteen visits in a seven-level tree.
This is native reader-state evidence, not BPF admission or a universal bound.

## Root cause

`advance` distinguishes advancing beyond an already processed slot from
searching the candidate at the current slot. Root entry, ascent and marked-slot
movement can make it false; descent must retain that value. The public cursor
stores index/node/offset, but not this local. Ordinary index/depth monotonicity
also fails: multi-index normalization moves to a lower range-head index,
and tree traversal can ascend and descend without changing the index.

## Options and trade-offs

Resetting the flag uses less live state but changes
the tested search. Retaining cursor, flag, initialization/completion phase,
maximum and mark preserves the observed native behavior at 73 conservative
logical bytes before padding, excluding output/diagnostics. That is no BPF
transport measurement. Inferring an actual structural ranking relation adds
compiler work; bounding visits by tree height truncates the tested walk.
No performance benefit or general ranking proof is measured here.

## Decision and rule location

[Design Execution/P3/P4/P7](../design.md) owns faithful bounded steps, unchanged
verification limits and preserved reader context. The compiler and U own the
actual node-pointer and re-entry contracts. This finding supplies source
constraints and no new verifier exception, source guard or admission credit.

## Notice it early

Inspect locals live across the actual backedge in addition to public iterator
fields. Exercise resumed positions, root searches, ascent/descent, range
siblings and free-slot searches. Compare final cursor state as well as return
value: a completed free-slot search can return NULL with a valid node cursor,
so NULL alone is not a pending/absence/completion protocol.

## Related lessons

[Source completion versus loop caps](loop-caps-short-io.md),
[live continuation resources](continuation-live-resource-transport.md),
[actual-core cuts](px2-cold-outlining-proof-work.md),
[pre-loop scalar snapshots](checkpoint-scalar-snapshots.md).
