# Performance experiments

These studies record application throughput, latency, process costs and host scheduling conditions on retained images. Each subfamily keeps its workload protocol, actual image identity and complete per-window observations.

| Study | Recorded result | Evidence |
|---|---|---|
| Real nginx application, job1950 |10 pairs; median throughput cost ratio1.1424121275 and p99 ratio0.8765810209|[application report](../final-real-applications/nginx-1950/analysis.md)|
| Queue-off scheduling, job3085 |PostgreSQL60,946.60/78,708.95/84,943.90TPS across three phases|[real-time family](realtime/README.md)|
| CUBIC callback update, job3035 |6trusted callbacks plus1table;12metric rows,4WAIT errors retained|[congestion-control family](tcp-congestion-20261130/README.md)|
| Device-traffic readiness, job908 |HTTP3,103.33/3,122.07ops/s;Redis3,946.80SET/s|[device baseline](driver-upgrade/README.md)|

Ratios retain each producer's definition and cohort. Host scheduling variation and workload failures remain beside the performance numbers. Trusted components provide isolation, not normal-verifier proof.

Run one existing configured image-workload comparison:

```sh
python3 -m tools.eval image-workloads --config experiments/perf/2026-11-02-rung1/config.json --out results/perf-image-example
```

The historical configuration requires its recorded matching image pair and files. Raw outputs are named in each report; the rung-1/rung-2 configurations, [attribution](attribution/README.md), [real-time](realtime/README.md), [TCP](tcp-congestion-20261130/README.md) and [device baseline](driver-upgrade/README.md) describe distinct experiments and should be interpreted separately.
