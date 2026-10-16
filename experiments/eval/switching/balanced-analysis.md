# Separate live changes, unchanged selections and controlled measurements

Twelve compiled guests first publish slot 1, then make 144 loaded requests
during the million-update stream. Twelve first requests select the already
active slot; 132 retarget to the other copy. All 144 requests overlap the
recorded stream interval. After the stream completes, 384 balanced selections
contain 232 retargets and 152 unchanged selections. The paired warm/measured
batches start after their selection; they do not measure switching disruption.
[Classification](balanced-summary.csv), [every request](balanced-requests.csv),
[stream overlap](balanced-stream-overlap.csv).

Ordinary loaded true-retarget medians range 1.584–15.993 ms across the eight
compiled ordinary guests, with maximum 44.026 ms. Balanced true-retarget
medians range 1.611–8.855 ms, maximum 57.664 ms. Their unchanged-selection
medians are 4.720–14.206 microseconds, maximum 60.461 microseconds. No-op requests
do not supply minima for real changes. Counted-run maxima remain in the CSVs:
31.954 ms for loaded retargets and 39.105 ms for balanced retargets. These include
transport, publication and grace waits, not stopped-CPU time alone.
[Verification/load times](balanced-loads.csv).

The same process and allocation remain alive through all selections and
refused replacements. Two application batches after each active faulty-body
refusal finish before the next publication; counter snapshots identify active
and inactive slots. Their timestamped windows have no intervening publication.
The refusal record precedes the batch commands in this serialized controller;
the exact admission interval is not timestamped separately.
[Work ordering](balanced-refusal-work-order.csv),
[batch calls](../coverage/balanced-calls.csv), [events](../usefulness/balanced-events.csv).

Native restoration is followed by work on that same allocation, then free.
This establishes bounded application continuation, not whole-call epochs,
general state migration, arbitrary effect reversal or physical old-code
reclamation. Stream instrumentation and finite intervals do not establish a
causal per-update disruption bound. Earlier packet-latency and filesystem
lifetime studies remain separate, with their native/outside-switch tails.

Raw: `results/ev-eval-20261016-29/`, 16 successful real KVM guests.
[Setup, source and timing method](../overhead/balanced-analysis.md).
