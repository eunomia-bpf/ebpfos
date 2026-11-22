# Application pairs: postgres, job1951

Producer1951/trial1795335716576483591 and host reader1965/trial1795348500972343949 both return0; their worker CC/LD/AR counts are0/0/0. Raw input/output is `/workspaces/store/trees/edit-loop-native/raw/attribution/20261122-final-real-database`. The configuration is the restored04-isolation image at c6426300d8. No image, Native, kernel, tool or application was compiled.

The existing producer ran10 alternating Native/AOT pairs,4 pinned vCPUs on host CPUs0-3,5-second warmup and30-second wrk/pgbench intervals. Every pair is retained. This cohort overlapped other queued real-application work; per-arm host observations are in [host-load.csv](host-load.csv), rather than a claim of an idle host.

| Metric | Pairs | Median cost ratio | Min | Max | Request-error pairs |
|---|---:|---:|---:|---:|---:|
|postgres.latency|10|1.058199667212978|0.8845243729294842|1.2327913279132792|0|
|postgres.p99|10|1.0162960165952888|0.8547137578959915|1.1287423585349288|0|
|postgres.transactions|10|1.0582012058017904|0.8845357123746033|1.232845905314566|0|

Cost ratios keep the producer definition: Native/AOT for throughput, AOT/Native for latency. These are medians of paired ratios, not ratios of independently pooled values. [Original pair rows](pairs.csv) and [small summary](results.csv) preserve every observation; the wide latency range remains visible.

Guest meminfo medians across10 arms per image, in KiB:

| Image | Phase | MemTotal | MemAvailable | Slab |
|---|---|---:|---:|---:|
|native|before|2039836.0|1906774.0|6834.0|
|native|after|2039836.0|1764374.0|8716.0|
|aot|before|2024708.0|1890374.0|6856.0|
|aot|after|2024708.0|1750266.0|8760.0|

All40 endpoint snapshots are in [meminfo.csv](meminfo.csv). Host per-arm maximum1-minute load spans8.99–10.09; sampled cumulative vCPU runqueue wait spans32456.790–43693.099ms across four vCPUs. These are sampled scheduling observations, not a full exact window total. The raw contention.json retains individual sampled spans and last-sample availability. Guest steal counters and host scheduling delay describe different observations; this cohort has measured host contention.

All20 arms record bpf_stats_enabled writes returning0 and counter collectors completing. [Counter observations](executed-counts.csv) retain positive named registered-program observations and errors. The collected static-AOT total remains unknown: the registered BPF program counter interface does not count all statically linked AOT bodies or direct calls. A zero positive-name observation is not a claim that zero kernel definitions executed.

Limits: these are observed workload performance and functional exit outcomes on a shared host. No outlier is excluded and no workload parameter changes. Request errors are those reported by the existing client/driver; zero such errors does not establish all kernel behavior, every response byte or arbitrary scope/epoch properties. The remaining component replacement and case-study tasks retain their own evidence and priorities. No paper or six-number row changes.
