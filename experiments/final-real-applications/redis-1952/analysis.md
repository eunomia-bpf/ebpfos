# Redis pairs: job1952

Question: what does the frozen isolation AOT image cost on the retained real Redis workload against its own Native build?

Producer1952/trial1795335717327249645 and host reader1966/trial1795348812223207530 return0; both worker CC/LD/AR counts are0/0/0. Raw: `/workspaces/store/trees/edit-loop-native/raw/attribution/20261122-final-real-redis`. Setup: kernel c6426300d8, restored04 image, existing Redis binary,10 alternating pairs,4 vCPUs pinned to host CPUs0-3 and1,000,000 client requests, frozen plan parameters. No image, tool or application compiled.

|Metric|Pairs|Median paired cost|Min|Max|Request-error pairs|
|---|---:|---:|---:|---:|---:|
|redis.get|10|1.013542691843634|0.49203311121344945|1.1114440878592677|0|
|redis.get.p99|10|0.9498481190936282|0.4816808114262057|1.1306789178152117|0|
|redis.set|10|1.0671458283451352|0.7208609622075894|1.2244422478045827|0|
|redis.set.p99|10|1.219431662564575|0.8049067136770971|2.5499495459132193|0|

Throughput cost is Native/AOT; latency cost is AOT/Native. Every pair is retained in [pairs.csv](pairs.csv); [results.csv](results.csv) contains the producer summary.

Guest meminfo medians (KiB),10 arms per image:

|Image|Phase|MemTotal|MemAvailable|Slab|
|---|---|---:|---:|---:|
|native|before|2039836.0|1922702.0|6140.0|
|native|after|2039836.0|1934596.0|6492.0|
|aot|before|2024708.0|1905946.0|6182.0|
|aot|after|2024708.0|1919300.0|6438.0|

All40 snapshots are in [meminfo.csv](meminfo.csv). [Host observations](host-load.csv) give per-arm maximum1-minute load8.11–13.35 and sampled cumulative runqueue wait1,498.584–65,927.143ms summed over4 vCPUs. The sample covers finite scheduling spans; other queued work overlapped this cohort. All20 stats-enable writes return0; counter observations report0 collection errors. The registered-program interface leaves total executed static-AOT definitions unknown, preserved blank in [executed-counts.csv](executed-counts.csv).

Conclusion: these are ten-pair application outcomes under measured host contention, with broad pair ranges retained. Zero reported request errors is the client's finite functional observation. Causal compiler attribution, whole-kernel semantic equivalence and exact executed-definition totals remain beyond this cohort.
