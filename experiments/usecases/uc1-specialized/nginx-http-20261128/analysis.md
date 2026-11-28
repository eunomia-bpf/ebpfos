# nginx receive-side hot static GET

## Question and outcome

Can a component in the selected nginx cgroup answer the retained hot static GET on the TCP receive path, avoiding the worker notification for that request? The completed original cohort plus its one named-defect control continuation is **KEEP** under the prewritten median rule: median candidate-minus-stock throughput **+60099.85 requests/s**, median paired increase **+473.2273%**. Median p99 difference is **-5.542ms** (-19.7871% median paired percentage); pair2 p99 increases49.9ms. The throughput rule determines retention; p99 is descriptive.

## Setup and source

Frozen Native/image/toolchain, existing guest2048MiB/four vCPUs pinned host0-3. Retained nginx1.27.0 config: four workers, sendfile on, access log off,127.0.0.1:8080,4096-byte all-zero index.html. Retained wrk4.2.0: --latency -t4 -c32,5s warmup and30s measurement. Alternating five pairs, no quiet-host condition, threshold or outlier exclusion. Rule was committed42b637894e before timing.

One component6f65082f8a, existing producer2154/package raw/nginx-http-component-20261128/package, roots inet_accept/tcp_close and support rc_ready. Trusted nginx cgroup publication uses the existing loader. The immutable response is captured afresh from that arm's nginx; its29-byte Date is built from current kernel time for each reply. Exact40-byte GET / with the selected Host/endpoint is eligible; another form/state delegates bytes unchanged and permanently restores the stock callback for that connection. No image or kernel build.

## All pairs

| Pair | Stock req/s | Candidate req/s | Difference req/s | Stock p99 ms | Candidate p99 ms | Difference ms |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 11261.100 | 65451.610 | 54190.510 | 63.880 | 51.240 | -12.640 |
| 1 | 11285.880 | 62828.280 | 51542.400 | 64.610 | 55.470 | -9.140 |
| 2 | 39919.390 | 100019.240 | 60099.850 | 2.490 | 52.390 | 49.900 |
| 3 | 31725.210 | 181857.570 | 150132.360 | 7.490 | 3.730 | -3.760 |
| 4 | 38382.060 | 241545.830 | 203163.770 | 5.710 | 0.168 | -5.542 |

2159 ran all ten original timed arms. Pair02-stock then raised ProcessLookupError/ESRCH while reading a disappearing /proc/PID/stat during shutdown, before writing final JSON. Its original12118.16req/s/p9947.44ms and matching byte oracles remain archived, and its original cohort verdict stays incomplete. Repair6016cfcd86 handles ENOENT and ESRCH as exited tasks. Continuation2162 reused exactly nine valid arms, including all five candidates; only pair02-stock was run again as pair-02-control-closure1. No candidate or whole-cohort rerun. See drain-observer-bug.md and both job receipts.

## Host observations

| Pair | Stock max load1 | Candidate max load1 | Stock summed vCPU runqueue wait ms | Candidate wait ms |
|---:|---:|---:|---:|---:|
| 0 | 10.290 | 11.120 | 75014.628 | 74297.208 |
| 1 | 10.540 | 10.970 | 72368.435 | 75497.871 |
| 2 | 6.340 | 20.540 | 16.883 | 60760.890 |
| 3 | 11.760 | 17.240 | 17147.888 | 22271.033 |
| 4 | 12.000 | 9.780 | 3397.497 | 16.214 |

Load varies substantially. Pair02's retained candidate and repaired control are separated by the remaining original arms and observer repair; their measured wait is60760.890ms versus16.883ms. All observations remain in the result. The median is this cohort's decision statistic, with no significance or stable cross-host speedup claim.

## Execution, integrity and counter boundary

All ten retained arms are valid. Actual five candidate loads are trusted2/verified0; each publishes/restores2/2 with errors0. All ten before/after file hashes match; twenty final HTTP byte comparisons match nginx's forced-native oracle without Date normalization. These finite comparisons do not individually inspect every timed wrk response. All ten normal shutdowns return0 and end with0 running nginx processes/0 tracked sockets. Existing dmesg files contain0 warning/BUG/Oops/panic headers. Raw wrk throughput/p99 independently matches every recorded row.

Candidate kernel queued replies total19607040; wrk completed19611907 requests. Per-arm queued-reply/completed-request ratios are99.899595%,99.948756%,99.967352%,100.000585%,99.986645%. The fourth arm queues5471544 replies against5471512 completions (32 extra). The counters have different stopping boundaries: queued replies include unread final replies. Keep both raw counts; these ratios are an approximate engagement measure, not an exact completed-request fast-path share. No clamp or counter-driven rerun. The finite preflight2156 independently observed two established fast GETs/8672 bytes and0 worker sched_wakeup events; it is not a wakeup trace of the timed cohort. Seven fallback forms and fragmented input matched nginx.

## Reports and limits

Ordinary2157: both stock roots verified; new accept-13, new close verified. Site2160: accept rejected3/pending362, close rejected2/pending19; all level15 logs untruncated. They remain reports beside actual trusted execution, with no checker/policy/grant change or complete safety-proof claim. Earlier2158 report-order failure is separate.

Scope: one immutable hot file, exact HTTP request/endpoint, bounded normal lifecycle. No file invalidation, arbitrary mutable files, general HTTP/TLS/HTTP2 or arbitrary-kill callback lifetime claim. Redis's separate kept2144 result is read-only DB0/fixed16-byte key/256-byte value/36-byte GET; its limitations remain in redis-tcp-20261127/scope.md. Redis2134 remains withheld.

## Artifacts

cohort-2159/final-raw.tar.gz holds the complete final raw directory, including the original failed arm and replacement. Original arms/verdict snapshots and both selected job requests/receipts/ownership/resource logs are retained beside it. arms.csv and pairs.csv include per-arm host/counter/tier/drain data. cohort-result.json records the final rule application and nine-arm reuse. protocol-2152,producer-2154,preflight-2156,sites-2157 and review-failed-2158 retain prior steps. No raw data removed; no paper/design/story/settings edit.
