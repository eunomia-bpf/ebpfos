# Global retargeting under independent address-space work

Five compiled KVM guests complete 60 loaded requests: five initial
native-to-compiled publications and 55 retargets. The unchanged-copy controls
also retarget distinct loaded copies. Only 22 requests intersect measured
worker loops; 19 intersect excluded warm-ups, with three in both categories
(38 in either). Twenty-two intersect neither. Fixed work starts after selection;
these timings cannot be presented as 60 measured-loop switches.
[Every request](exec-requests.csv), [measured/warm intersections](exec-overlap.csv),
[verification/linking times](exec-loads.csv).

| Guest | Retarget median | Maximum |
|---|---:|---:|
| Ordinary policy repeat-00 | 1.608 ms | 3.991 ms |
| Ordinary policy repeat-01 | 1.615 ms | 6.594 ms |
| Ordinary unchanged copies repeat-00 | 3.990 ms | 18.890 ms |
| Ordinary unchanged copies repeat-01 | 2.870 ms | 8.223 ms |
| Counted policy | 7.993 ms | 17.466 ms |

Request durations are not interruption bounds. The heartbeat requests a 1 ms
sleep but observed median gaps are approximately 4 ms, including native.
Ordinary intervals intersecting retarget requests have maxima 7.101–17.581 ms
with only 13–24 intervals per guest; the counted maximum is 19.418 ms from 29.
Larger gaps also occur outside loaded requests: 317.214 ms in an ordinary
native guest and 547.232 ms in the counted compiled guest. Keep these outliers.
[Heartbeat counts, empirical nearest-rank percentiles and worst intervals](exec-heartbeat.csv).
The `other` group includes unmatched execution phases, so neither it nor
native whole-run gaps provide a causal subtraction or disruption bound.

Fifty entry-byte checks match, stale publication fails and code rollback
succeeds. Thirty active faulty-body refusals are followed by work before any
next successful publication. [Work ordering](exec-refusal-work-order.csv).
After restoration five fresh commands pass 819,200 measured updates plus
204,800 warm-up updates. They use new buffers, not pre-rollback state. Forced
SIGTERM terminates a sleeping workload, not an executing replacement fault.
No full frame-drain or reclamation result; graphs remain retained.
Raw: `results/ev-eval-20261016-31/`. [Setup](../overhead/exec-analysis.md).
