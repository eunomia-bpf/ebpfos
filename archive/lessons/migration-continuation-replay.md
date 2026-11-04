# One migration claimant did not ensure one copy

[Migration copy replay](../../experiments/proto/archive/runtime/migration-copy-replay/README.md)
selected exactly one claimant, copied its counter/marker record, published
ready and completed a new-layout write. Re-entering the copy with the saved
claim-won observation swapped the fields a second time while leaving ready
published. All 16 replays per separate native/stock-JIT guest caused a wrong
read and a following write to the marker; the counter lost that update.

The one-copy controls preserved the actual unchanged history. Checking
that the current tag was still busy skipped every completed replay and
also preserved that history. Native and JIT matched 128 trials and 2,560
state rows; all 64 stock loads admitted. The prototype's analysis and CSV
retain the record words, atomic returns, copy counts and raw location.

A successful claim can remain true as a historical observation after its
work has completed. A compiler continuation must preserve progress and
avoid reapplying completed effects on re-entry. Election alone does not
establish exactly-once execution. The ordered current-tag control proves
no exclusion between simultaneous copies and no recovery after a partial
copy. This is the completed-step replay question left open by
[claim versus readiness](migration-claim-versus-ready.md), which measured
access before the first copy instead.

## Re-entry while the migration remained busy

[Migration prefix re-entry](../../experiments/proto/archive/runtime/migration-prefix-reentry/README.md)
split the field swap into two returning steps. The prefix saved the original
counter in a journal, overwrote its source word and recorded phase 1. All
16 restarted-prefix trials per native/stock-JIT guest passed a current
busy-tag check, then overwrote the journal with the marker. The suffix
published that wrong counter; subsequent reads, writes and final state
differed from the actual unchanged history.

All 16 suffix-resume and 16 saved-phase controls preserved the counter.
The latter skipped phase 1 despite the tag still being busy. Native and
JIT matched 128 trials and 2,816 state rows; all 64 stock loads admitted.
The analysis and attempts CSV also retain the first failed host build
(missing helper include) separately from the two successful KVM boots.

Busy alone does not say which original values remain in their source
fields. Re-entry needs the completed progress and saved values, not merely
the election or readiness state. This extends the completed-copy replay
trap above rather than adding another rule. It tests re-entry after phase
1 has been recorded; interruption within that prefix, simultaneous copies,
rollback and general recovery remain unmeasured.

## Re-entry before progress was published

[Migration progress window](../../experiments/proto/archive/runtime/migration-progress-window/README.md)
held the original CPU-2 prefix after it saved the counter and overwrote its
source word, but before it published phase 1. All 16 CPU-1 reentries per
native/stock-JIT guest saw phase 0 and repeated that work while the original
invocation remained active. The saved counter became the marker, causing
wrong later reads, writes and final state. Word accesses were atomic;
native report observation introduced no concurrent ordinary C field access.

All 16 controls that first reserved phase copying=3 skipped the overlapping
re-entry. All 16 controls that joined the original invocation before
re-entry skipped phase 1. Both preserved the actual unchanged history.
The successful native/JIT pair matched 128 trials and 1,408 states with
48 held prefixes per guest and zero timeouts; all 64 corrected loads admitted.
An earlier native run matched; its compiled load rejected the hold's
map-valued callback context. The stack-context correction, rejection and
all execution evidence remain in the analysis and CSVs.

Recording completed progress after a store does not atomically checkpoint
the work. Re-entry must also respect an invocation whose updates are still
in progress. Reservation covers this measured interval; recovery when the
reserved owner fails or never finishes remains unmeasured. This extends
the same repeated-effects trap above, without adding a product rule.

## A real Linux callee repeated an output store, 2026-10-12

The [output-store compiler prototype](../../experiments/proto/archive/loops/continuation-output-store/README.md)
keeps the real `_parse_integer` caller and `_parse_integer_limit` callee, with
a separate bounded eight-byte output pointer across returning steps. Correct
forms preserve 1,248 complete histories through suspension and 7,488 completed
child/parent resumes: one direct source store, 7,706 reads and 1,248 call tuples.
The output sentinel survives pending steps; input bytes and neighboring words
remain unchanged.

A negative compiler control sends the child's completed phase back to its
original capture block. Three completed-child resumes per case add 3,744 real
stores and 23,118 reads across 1,248 cases, with no new source call or record
initialization. Every final result and output value still equals native Linux.
The recorded stores occur after successive complete read sequences. Final
snapshots hide these repeated same-value stores; completion progress prevents
the replay. Direct child re-entry is a diagnostic entry, not an extra call
issued by the original parent's completion guard.

All four forms independently verify with unchanged limits. The native original
runs separately; only the two-function closure is extracted. Raw is
`results/proto-continuation-output-store-20261012-{01,02}/`: group-name metadata
and host report failures remain separate from the passing KVM executions.
This extends the same completed-effect replay problem to actual compiler
steps. Source input/output aliasing, typed input lifetime, source faults,
concurrent re-entry and compiled CPU/context retention remain unmeasured.
