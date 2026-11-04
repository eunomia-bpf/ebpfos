# Remove and reactivate the real filesystem entry group

Compiled C now owns the complete inverse of the three-entry filesystem group.
It removes entries in reverse registration order, retains a cursor between
synchronous inverses, and advances its epoch only after all links are removed
and closed. Reactivation binds a prepared compatible group; a failed prefix
is unregistered before the set returns to ABSENT.

Separate native and compiled KVM guests match512 file cases and24 BusyBox
outputs across the preceding switches and the new lifecycle. Eight old calls
remain in flight when their entry disappears; nine complete group removals,
eight reactivations and eight failed-activation reversals pass. Existing open
files preserve writes completed while the group is absent. The final pair
passes119 extracted checks; the earlier130 rseq checks are rechecked from
retained output on the same image.

[Analysis](lifecycle-analysis.md), [71 lifecycle checks](../../../archive/experiments/rt-component-runtime/native-entry/lifecycle-data/lifecycle-checks.csv),
[48 fresh preceding-group checks](../../../archive/experiments/rt-component-runtime/native-entry/lifecycle-data/prior-checks.csv),
[trials](../../../archive/experiments/rt-component-runtime/native-entry/lifecycle-data/lifecycles.csv), [timings](../../../archive/experiments/rt-component-runtime/native-entry/lifecycle-data/lifecycle-timings.csv).
The source performs no timer/work registrations; this step owns actual runtime
entry registrations. Shared layouts stay unchanged.

```sh
python3 experiments/rt-component-runtime/native-entry/run.py --lifecycle \
  --out results/rt-native-entry-lifecycle-replay
python3 experiments/rt-component-runtime/native-entry/extract_lifecycle.py \
  --run results/rt-native-entry-lifecycle-replay \
  --out /tmp/rt-native-entry-lifecycle-tables
```

The retained image and frozen compiler prerequisites are those in the
[preceding README](README.md). No image rebuild or whole-image batch is needed.
