# Live requests during concurrent guarded-memory work

Three compiled KVM guests complete 36 loaded requests: three initial
native-to-compiled publications and 33 retargets between loaded bodies.
Thirty-five requests intersect at least one timed worker loop. Repeat-01
`loaded-switch-3` intersects none; it remains in the extract.
[Requests](concurrency-requests.csv), [worker-loop intersections](concurrency-overlap.csv),
[verification/linking loads](concurrency-loads.csv).

| Guest | Retarget median | Retarget maximum |
|---|---:|---:|
| Ordinary repeat-00 | 1.516 ms | 8.040 ms |
| Ordinary repeat-01 | 3.888 ms | 14.835 ms |
| Counted | 1.498 ms | 4.046 ms |

These are controller request durations, not isolated publication-instruction
costs or interruption bounds. Interval intersection does not establish that
an in-flight call straddled publication, or that the entire request occurred
inside a worker loop. Counters perturb execution. Finite successful work and
variable total throughput do not establish a tail-latency or lost-work bound.
Stale publication is refused and rollback succeeds; all six native-entry byte
checks match. The forced failure terminates a sleeping workload, not an
executing replacement function.

After native restoration, three fresh commands pass 983,040 updates. These
allocate new buffers and do not establish restoration of old application state.
The earlier [same-allocation restoration](balanced-analysis.md) is separate.
Graphs remain retained; no full frame-drain or physical-reclamation result.
Raw: `results/ev-eval-20261016-30/`.
[Setup](../overhead/concurrency-analysis.md), [all completions](../safety/concurrency-completions.csv).
