# Switching and disruption in the 224-entry cohort

Raw: `results/ev-eval-20261016-06/`. The ordinary compiled guest switches
224 resident entries twelve times while BusyBox and a periodic task run.
Median request-to-readback time is **12.42 ms**, range **3.96–43.95 ms**.
[Requests](union-requests.csv). Counter/observer arms and one-binding memory
arms are labeled separately; they do not extend the ordinary sample count.

The interval includes request-map update, publication and response readback,
and excludes prior component admission and subsequent byte inspection.
[Cold loads](union-loads.csv) separately retain every libbpf/load/verifier/JIT
and diagnostic-output interval; they are not pure verifier CPU time. Nothing
here isolates patch-store time or establishes general sleeping-frame quiescence.

The periodic task requests 1-ms spacing but has a roughly 4-ms median gap in
both native and compiled guests. Among 46 intervals overlapping publication,
the compiled p99/max gap is 16.13 ms; outside publication its p99 is 8.06 ms
and maximum 77.83 ms. Native p99 is 11.99 ms, maximum 28.02 ms.
[Heartbeat gaps](union-disruption.csv). These windows are observational;
shared-host scheduling prevents causal attribution or a hard disruption bound.
Concurrent BusyBox exits successfully; fixed workload output checks pass.

All native entry prefixes restore. The experiment does not prove arbitrary
in-flight stack retirement, sleeping-frame restart, layout migration, inverse
source effects or physical old-code reclamation. This reuses the same partial
Linux 7.1.8 #6 KVM image with the inherited 2,048-subprogram cap and changes no
kernel, verifier, JIT or budget. No whole-image batch runs.
