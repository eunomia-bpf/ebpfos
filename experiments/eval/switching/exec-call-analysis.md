# Concurrent request durations and heartbeat gaps remain separate measures

The eight primary guests include four compiled guests with 48 loaded requests:
four initial publications and 44 retargets. Only 14 requests intersect measured
worker loops; nine intersect excluded warm-ups, with 21 in either category.
Twenty-seven intersect neither. The four initial observer diagnostics add
24 requests but do not strengthen the corrected call-timing result.
[Requests](exec-call-requests.csv), [intersections](exec-call-overlap.csv),
[verification/linking loads](exec-call-loads.csv).

| Primary compiled guest | Retarget median | Maximum |
|---|---:|---:|
| Ordinary repeat-00 | 4.364 ms | 8.028 ms |
| Ordinary repeat-01 | 1.603 ms | 15.288 ms |
| Corrected observed repeat-00 | 2.507 ms | 7.976 ms |
| Corrected observed repeat-01 | 2.952 ms | 8.079 ms |

Heartbeat intervals intersecting ordinary retargets have maxima
9.565/9.732 ms, from only 17/18 intervals; corrected observed maxima are
21.466/8.070 ms, from 15/17 intervals. A larger ordinary compiled whole-run
gap is 43.915 ms outside loaded requests. All counts, empirical nearest-rank
percentiles and sampled interval endpoints remain in
[the heartbeat extract](exec-call-heartbeat.csv). These finite intervals are
not causal interruption bounds; `other` covers unmatched execution phases.
The function-span observer also excludes context-switched calls, so its p99
cannot replace this application-level evidence.

Primary groups preserve 40 entry-byte checks, stale-update refusal and fresh
work after code restoration. Twenty-four active faulty-body refusals are
followed by complete application commands without intervening publication.
[Work ordering](exec-call-refusal-work-order.csv).
Fresh restoration groups complete 655,360 measured and 163,840 warm-up updates.
These use new allocations; the earlier same-allocation restoration is separate.
SIGTERM kills a sleeping workload, not a faulty replacement executing. No
whole-call draining, state inverse or physical reclamation is established;
old graphs remain retained.
Raw: `results/ev-eval-20261016-32/`. [Setup](../overhead/exec-call-analysis.md).
