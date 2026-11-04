# Reversing pipe capacity does not reverse the progress growth permitted

A reverse setter is not a semantic inverse when its forward operation lets other calls make visible progress. Matching old scalar fields or waiting for grace cannot erase completed writes and consumed bytes. The [native capacity-restoration analysis](../../experiments/proto/archive/process-versions/pipe-growth-restore/analysis.md) measures this distinction.

## What happened

On 2026-10-10, native GCC/G++ 13.3 and four-vCPU QEMU 8.2.2 KVM used Linux 7.1.8-b809cfaaf37b-dirty #63. The [three-attempt report and CSV](../../experiments/proto/archive/process-versions/pipe-growth-restore/analysis.md) preserve a 2,280-byte native-frame build failure, a guest timeout with zero case rows, and the corrected guest. The timeout's retained writer reference is a source-derived explanation, not a traced blocked instruction; see [writer-file lifetime](px1-sleeping-pipe-views.md).

The [36-case native KVM prototype](../../experiments/proto/archive/process-versions/pipe-growth-restore/README.md)
grew a full two-slot pipe to four slots, then requested the old capacity.
A worker slept either before any progress or after producing two full pages;
no-worker cases were controls. Growth let all 24 workers return and queue a
third buffer. Every immediate old-capacity request then returned `EBUSY`.
All 12 no-worker controls restored capacity successfully.

Actual RCU grace preserved the new queue and methods. Reading one original
page allowed all 36 subsequent resize attempts to restore the old capacity,
but did not undo the read or remove any completed worker output. Eight
full-page-tail cases recovered the initial scalar queue counts while their
queue/history still differed: the reader had received the first old page,
and the queue held the second old page plus the new tail. All 327,744 returned
bytes matched, with 36 EOFs and zero errors.

## Root cause

The source capacity setter can wake an entered operation. Its reverse
setter is therefore not an inverse of all enabled progress. Preserving
before/after capacity or waiting for grace cannot retract completed calls or
consumed bytes. For the [design's rollback requirement](../../docs/design.md#safety),
publication, resumed operations and their effects must fit the transition's
commit boundary. This is an inference from the native observation, not an
implemented admission rule or a counterexample to a verified migration.

## Options and trade-offs

Holding producers until commit could prevent this particular early progress
at synchronization/disruption cost; this control does not establish a faithful
protocol for doing so. Destructive draining can permit shrink, but changes
history. Keeping the grown state and restoring only capacity after ordinary
consumption preserves the current Linux history, while leaving the completed
write intact. These choices are not interchangeable inverses.

A compiled transition must specify when resumed operations become committed effects and what rollback can still reverse. That requires more lifetime and synchronization analysis than reversing a size field. Neither extra copies nor a verifier exception settles externally visible history; no stock admission or compiled performance cost was measured here. [Design switching](../../docs/design.md#safety) requires the fuller inverse, while this native control supplies a bounded design implication.

[Analysis and adjacent CSV](../../experiments/proto/archive/process-versions/pipe-growth-restore/analysis.md)
cover the native build failure, writer-reference timeout and corrected guest.
Failed restore calls took 1,150–7,840 ns in that run; clock notices and native
scheduling establish no latency guarantee. The observer edits no pipe fields
and pins no pages. This is one native writer with resident methods, not BTF
migration, arbitrary concurrent rollback, compiled switching or code retirement.

## Decision and rule location

No product rollback implementation was selected. [Design Safety](../../docs/design.md#safety) owns migration, publication and rollback; ordinary capacity restoration remains the Linux operation measured by the [producer](../../experiments/proto/archive/process-versions/pipe-growth-restore/analysis.md).

## Notice it early

Test rollback after the forward operation wakes an already-entered user. Keep byte/page/method history beside scalar counters, and include a no-worker control. The [36-case CSV](../../experiments/proto/archive/process-versions/pipe-growth-restore/measurements.csv) records why eight matching counter snapshots still have a changed history.

## Related lessons

[Sleeping pipe resize](px1-sleeping-pipe-ring-resize.md), [shrink rollback](px1-pipe-shrink-rollback.md), [rollback and completed work](switching-rollback-state.md), [writer-file lifetime](px1-sleeping-pipe-views.md).
