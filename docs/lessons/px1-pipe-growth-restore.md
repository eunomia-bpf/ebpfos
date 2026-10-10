# Reversing pipe capacity does not reverse the progress growth permitted

The [36-case native KVM prototype](../../experiments/proto/pipe-growth-restore/README.md)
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

The source capacity setter can wake an entered operation. Its reverse
setter is therefore not an inverse of all enabled progress. Preserving
before/after capacity or waiting for grace cannot retract completed calls or
consumed bytes. For the [design's rollback requirement](../design.md#safety),
publication, resumed operations and their effects must fit the transition's
commit boundary. This is an inference from the native observation, not an
implemented admission rule or a counterexample to a verified migration.

Holding producers until commit could prevent this particular early progress
at synchronization/disruption cost; this control does not establish a faithful
protocol for doing so. Destructive draining can permit shrink, but changes
history. Keeping the grown state and restoring only capacity after ordinary
consumption preserves the current Linux history, while leaving the completed
write intact. These choices are not interchangeable inverses.

[Analysis and adjacent CSV](../../experiments/proto/pipe-growth-restore/analysis.md)
cover the native build failure, writer-reference timeout and corrected guest.
Failed restore calls took 1,150–7,840 ns in that run; clock notices and native
scheduling establish no latency guarantee. The observer edits no pipe fields
and pins no pages. This is one native writer with resident methods, not BTF
migration, arbitrary concurrent rollback, compiled switching or code retirement.
