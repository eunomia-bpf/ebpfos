# Scoped application experiments

These experiments select kernel implementation versions for individual workloads while services continue running. The records cover process configuration, receive-path specialization, compilation and continuous updates. Each result retains its actual execution tier and the neighbouring workload observations.

| Recorded workload | Job | Result | Record |
|---|---:|---|---|
| Apache receive specialization |3088|55,699.48 requests/s; p99 14.91 ms; 1 verified / 1 trusted program|[results](uc1-specialized/nginx-http-20261128/apache-20261130/results.csv) ([setup](uc1-specialized/nginx-http-20261128/apache-20261130/config.json))|
| Memcached immutable-key GET |3089|64,157.31 GET/s; p99 9.343 ms; 1 verified / 1 trusted program|[results](uc1-specialized/memcached-tcp-20261130/results.csv) ([setup](uc1-specialized/memcached-tcp-20261130/config.json))|
| Process-bound allocation configuration, AOT |2030|Median 1,669.156579 PostgreSQL TPS across three boots|[configuration comparison](summary-20261128.md)|

The receive graphs have a verified tcp_close and trusted inet_accept. Trusted components provide isolation; these measurements do not establish verification of the whole reply graph. The service windows have different host contention and support descriptive comparisons.

Reproduce one Apache candidate with the retained image, application binaries and prepared package:

```sh
python3 tools/eval/workloads/nginx.py --tree /workspaces/store/trees/edit-loop-native --package /workspaces/store/trees/edit-loop-native/raw/headline-normal-verifier-20261130/http-package --out results/apache-normal-example --server apache --arm candidate
```

Add `--prepare-only` to prepare and parse the launch without starting a guest. The run uses four vCPUs, 2 GiB and the original 30-second client workload plus nginx peer. The original job3088 output is under `/workspaces/store/trees/edit-loop-native/raw/headline-normal-verifier-20261130/apache-service`; job3089 uses the adjacent `memcached-service` directory. Raw archives and generated packages are outside Git; the linked CSVs and analyses retain the published observations.
