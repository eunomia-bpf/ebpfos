# Application pairs: nginx, job1950

Producer1950/trial1795335715809015311 and host reader1964/trial1795348203531291737 both return0; their worker CC/LD/AR counts are0/0/0. Raw input/output is `/workspaces/store/trees/edit-loop-native/raw/attribution/20261122-final-real-nginx`. The configuration is the restored04-isolation image at c6426300d8. No image, Native, kernel, tool or application was compiled.

The existing producer ran10 alternating Native/AOT pairs,4 pinned vCPUs on host CPUs0-3,5-second warmup and30-second wrk/pgbench intervals. Every pair is retained. This cohort overlapped other queued real-application work; per-arm host observations are in [host-load.csv](host-load.csv), rather than a claim of an idle host.

| Metric | Pairs | Median cost ratio | Min | Max | Request-error pairs |
|---|---:|---:|---:|---:|---:|
|nginx.p99|10|0.8765810209226238|0.4361932227829849|2.443742824339839|0|
|nginx.requests|10|1.1424121275458832|1.0311718608045297|1.2113442039077569|0|

Cost ratios keep the producer definition: Native/AOT for throughput, AOT/Native for latency. These are medians of paired ratios, not ratios of independently pooled values. [Original pair rows](pairs.csv) and [small summary](results.csv) preserve every observation; the wide latency range remains visible.

Guest meminfo medians across10 arms per image, in KiB:

| Image | Phase | MemTotal | MemAvailable | Slab |
|---|---|---:|---:|---:|
|native|before|2039836.0|1928278.0|6122.0|
|native|after|2039836.0|1944076.0|7388.0|
|aot|before|2024708.0|1911230.0|6142.0|
|aot|after|2024708.0|1926620.0|7310.0|

All40 endpoint snapshots are in [meminfo.csv](meminfo.csv). Host per-arm maximum1-minute load spans6.69–10.09; sampled cumulative vCPU runqueue wait spans38562.089–52073.254ms across four vCPUs. These are sampled scheduling observations, not a full exact window total. The raw contention.json retains individual sampled spans and last-sample availability. Guest steal counters and host scheduling delay describe different observations; this cohort has measured host contention.

All20 arms record bpf_stats_enabled writes returning0 and counter collectors completing. [Counter observations](executed-counts.csv) retain positive named registered-program observations and errors. The collected static-AOT total remains unknown: the registered BPF program counter interface does not count all statically linked AOT bodies or direct calls. A zero positive-name observation is not a claim that zero kernel definitions executed.

Limits: these are observed workload performance and functional exit outcomes on a shared host. No outlier is excluded and no workload parameter changes. Request errors are those reported by the existing client/driver; zero such errors does not establish all kernel behavior, every response byte or arbitrary scope/epoch properties. The remaining component replacement and case-study tasks retain their own evidence and priorities. No paper or six-number row changes.
