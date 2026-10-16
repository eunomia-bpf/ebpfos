# Loaded switching and real resource-triggered rollback

Two ordinary 254-entry compiled guests complete twelve loaded switches each.
Request medians are **8.01 and 12.72 ms**, with ranges 2.55–19.93 and
6.42–32.01 ms. Raw: `results/ev-eval-20261016-08/`.
[Requests](ready254-requests.csv), [loads](ready254-loads.csv),
[heartbeat windows](ready254-disruption.csv).
Request time includes userspace publication, kernel operation and readback;
load time includes libbpf, verification/JIT and diagnostic output.

Heartbeat intervals overlapping ordinary switches number 35/53, with
p99/max 8.03/6.81 ms. Outside-switch compiled maxima are 26.79/174.66 ms;
native maxima are 20.04/40.04 ms. Requested 1-ms heartbeats usually arrive
around 4 ms. Small overlap samples and shared-host load prevent a causal
latency bound; a large tail also occurs outside switches. No lost fixed-work
output or failed concurrent-workload check is observed.

The separate one-entry memory test triggers rollback on a real allocation
failure rather than a killed placeholder workload. Two rollback requests take
33.43 and 32.41 ms and restore the original entry bytes. The same surviving
process still receives ENOMEM until ordinary protection calls merge its VMAs.
[Persistent-state result](../usefulness/lifecycle-analysis.md). Thus measured
code rollback is distinct from application-state recovery; neither stack
draining, effect undo, migration nor physical code retirement is established.
All ordinary guests stay at 2 GiB on the inherited-cap image; 4-GiB runs are
counting diagnostics, not ordinary timing evidence.

For rollback operation4, the raw request's `from`/`to` fields retain earlier
values and are unused by that operation. The response `state` and the worker's
`active_version` record the measured transition from revised code2 to native0.
