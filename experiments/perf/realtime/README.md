# Scoped scheduling and real-time workloads

This family measures scheduling versions beside live services, retaining service throughput, latency, publication scope and host scheduling delay. The studies include a real control loop, tick preemption, wakeup features and global versus per-workload selection.

[The scheduler records](scheduler-scopes-20261130/ttwu-results.csv) retain both the earlier trusted graph (job3056) and its normal-verified execution (job3085). Each global-off and PostgreSQL-scoped publication changes from 0 verified / 1 trusted to 1 verified / 0 trusted, with publication/restoration 1/1 and errors 0.

| Job3085 phase | nginx requests/s | nginx p99 ms | PostgreSQL TPS | PG average ms |
|---|---:|---:|---:|---:|
| image, queue on |14,924.67|106.35|60,946.603862|4.102|
| queue off globally |15,800.00|609.07|78,708.952529|3.176|
| queue off for PostgreSQL |14,260.85|36.67|84,943.903391|2.943|

All six timed commands return 0. The [analysis](scheduler-scopes-20261130/analysis.md) retains first warmup 0 transactions, host load1 max 10.28 and four missing final vCPU samples. Fixed-order windows support these observations; they do not isolate a verification-layer throughput effect.

Reproduce one three-phase run with the retained package and original workload:

```sh
python3 -m tools.eval.workloads.realtime --tree /workspaces/store/trees/edit-loop-native --applications /workspaces/store/apps/static --run scheduler-ttwu-example --loop-package /workspaces/store/trees/edit-loop-native/raw/headline-normal-verifier-20261130/ttwu-package --scheduler-config experiments/perf/realtime/scheduler-scopes-20261130/ttwu-config.json scheduler-scopes
```

Add `--dry-run` for host preparation. The existing configuration uses four vCPUs and 8 GiB. Job3085 raw output is under `/workspaces/store/trees/edit-loop-native/raw/realtime/scheduler-ttwu-normal-20261130`, including run-output.tar.gz, per-phase publication receipts and contention.json. The [normal-load table](scheduler-scopes-20261130/normal-verifier-results.csv) keeps all 15 diagnostic records across 11 program identities: latest answers 3 verified and 8 rejected.
