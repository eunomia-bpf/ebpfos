# One migration claimant did not ensure one copy

[Migration copy replay](../../experiments/proto/migration-copy-replay/README.md)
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

[Migration prefix re-entry](../../experiments/proto/migration-prefix-reentry/README.md)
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
