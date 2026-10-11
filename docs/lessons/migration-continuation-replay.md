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
