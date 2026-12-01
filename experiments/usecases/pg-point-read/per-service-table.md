# Wakeup version by request-response service

Question: which measured wakeup version suits each service's throughput and
latency, with its own Native comparator? The observed choices are direct
queueing for PostgreSQL, placement for Redis, and Native for nginx. Redis's
large single-cohort gain is provisional: fixed arm order and substantial host
contention prevent attributing the whole change to placement. No universal
wakeup policy or cross-cohort causal ranking follows.

Each job boots the frozen Native Linux 7.1.8 image, kernel c6426300d8,
with 4 vCPUs, 2048 MiB, host CPUs 0–3, then runs Native followed by Native
plus one service-scoped component. Placement is select_task_rq_fair from
producer3151; direct queueing is ttwu_queue_wakelist from producer3160.
Publication selects current/waker cgroup context; clients remain in the root
cgroup. No image, kernel, compiler, workload or benchmark definition changed.

PostgreSQL uses TCP loopback, scale1, seed42, prepared select-only point reads,
16 clients/4 threads, 5s warmup and 30s measurement per arm. Redis retains
3184's 4 threads, seed42, 32 clients, 100000-key range, 256B values, synchronous
per-arm flush, 100000 warmup requests per operation and 1000000 timed requests
per operation. nginx retains 3185's 4KB payload, 4 workers, wrk -t4 -c32,
5s warmup and 30s measurement. Host preparation of both placement payloads
passed with 11 files and shell rc0, as recorded in plan-review.md.

Rates are the official client rates, not completions divided by rounded
interrupt brackets. A PostgreSQL request is one completed transaction. CAL
and RES cover all guest CPUs during that operation, including background
work; they are not service-origin counters. Full precision and interrupt
endpoints are retained in [cohort.csv](cohort.csv) and [services.csv](services.csv).
Each Native row belongs only to the component row with the same job.

| Service / request | Job | Version | Completed | Requests/s | p50 ms | p99 ms | Errors | CAL/request | RES/request | CAL+RES/request |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| PostgreSQL SELECT |3155|Native|1299336|43285.866225|0.089|4.039|0|0.082291263|0.000016162|0.082307425|
| PostgreSQL SELECT |3155|Placement|1368489|43282.422337|0.122|3.266|0|0.032526385|0.000019730|0.032546115|
| PostgreSQL SELECT |3161|Native|2096781|69906.080024|0.137|0.739|0|0.112232990|0.000012877|0.112245866|
| PostgreSQL SELECT |3161|Direct queueing|2419274|80782.934726|0.126|0.581|0|0.033593136|0.000012814|0.033605950|
| Redis SET |3202|Native|1000000|5358.54|5.167|21.023|0|0.308938|0.000005|0.308943|
| Redis SET |3202|Placement|1000000|30969.34|0.887|2.767|0|0.324806|0.000006|0.324812|
| Redis SET |3184|Native|1000000|7710.58|1.783|21.007|0|0.320238|0.000005|0.320243|
| Redis SET |3184|Direct queueing|1000000|6622.78|3.463|23.679|0|0.167067|0.140673|0.307740|
| Redis GET |3202|Native|1000000|17693.79|0.799|13.311|0|0.254969|0.000006|0.254975|
| Redis GET |3202|Placement|1000000|33847.82|0.759|2.783|0|0.252644|0.000006|0.252650|
| Redis GET |3184|Native|1000000|11775.79|0.927|17.695|0|0.255646|0.000005|0.255651|
| Redis GET |3184|Direct queueing|1000000|6706.46|3.039|24.031|0|0.173180|0.066377|0.239557|
| nginx HTTP |3201|Native|583614|19406.84|0.99|100.95|0|0.250310993|0.000008567|0.250319561|
| nginx HTTP |3201|Placement|457751|15209.62|1.14|130.14|0|0.242485543|0.000013108|0.242498651|
| nginx HTTP |3185|Native|569433|18935.14|1.01|55.85|0|0.257203218|0.000007025|0.257210242|
| nginx HTTP |3185|Direct queueing|481298|16005.11|1.22|60.83|0|0.235319906|0.000083109|0.235403014|

PostgreSQL: direct queueing3161 gives throughput +15.559240%, p50 −8.029197%,
p99 −21.380244%, IPI/transaction −70.060412%. Placement3155 is mixed:
throughput −0.007956%, p50 +37.078652%, p99 −19.138401%, IPI/transaction
−60.457863%. Direct queueing is the throughput-oriented observed choice;
separate host conditions do not prove it superior to placement in a common
controlled run.

Redis: placement3202 gives SET throughput +477.943619%, p50 −82.833366%,
p99 −86.838225%, IPI/request +5.136546%; GET throughput +91.297738%,
p50 −5.006258%, p99 −79.092480%, IPI/request −0.911854%.
Direct queueing3184 gives SET throughput −14.107888%, GET −43.048747%,
with both p50 and p99 worse (individual values above). Placement is the
observed application-oriented choice for both measured operations, not an
IPI-minimizing choice for SET. There is no invented SET/GET mixture or SLO.
The unusually slow Native SET window in3202 and the fixed order make the
gain magnitude particularly sensitive to host/time effects; it is descriptive,
not a stable expected production speedup.

nginx: placement3201 gives throughput −21.627529%, p50 +15.151515%,
p99 +28.915305%, IPI/request −3.124370%. Direct queueing3185 gives
throughput −15.474034%, p50 +20.792079%, p99 +8.916741%.
Native is the observed choice: both component cohorts lose throughput and
worsen latency against their own controls. Fewer IPIs alone are insufficient.

Both new cohorts3201/3202 completed rc0. Every application command and guest
launch returned0; Redis failed/rejected command counts and client error flags
are0, and nginx connect/read/write/timeout/HTTP errors are0. Re-reading the
raw four-CPU CAL/RES endpoints reproduces every recorded delta. Actual load
is 0 verified/1 trusted per cohort, entry publication/restoration1/1, load,
target-binding, publication and restoration errors0. Both published
select_task_rq_fair with 10391 JIT bytes. Source accounting's label `verified`
does not describe execution: the load receipt says `execution_tier=trusted`,
safety proof skipped and processed0 instructions. No per-call engagement
counter or post-rollback performance window was captured. Rollback here is
entry selection restoration, not proof of pristine private scheduler state.

Publish/detach times: nginx3201 37.101001/0.097182ms; Redis3202
25.008484/0.444670ms. Scope snapshots show five nginx processes in
/nginx-wakeup and one Redis process in /redis-wakeup; both clients show0::/.
Retained serial output has no WARNING/BUG/Oops/panic header. Original source,
publication and prior result details remain in [analysis.md](analysis.md) and
[services-analysis.md](services-analysis.md).

All cohorts run once, with Native first. Host load1 max/aggregate vCPU
runqueue wait/window were nginx3201 28.14/118558.547004ms/69.639319662s and
Redis3202 25.25/401674.909731ms/364.210484883s. Prior values differ:
3155 14.21/80145.639379ms/78.189722933s;3161
4.76/50.248650ms/73.150061460s;3184
33.29/759704.370444ms/558.998844458s;3185
26.81/116238.631441ms/70.978255028s. These aggregate observations cannot
remove within-cohort drift. Redis3202's Native SET/GET brackets are
186.65/56.53s, component32.30/29.55s; nginx3201 brackets30.10/30.12s.
No outlier exclusion, pooled baseline, repeated cohort, statistical
significance or causal host isolation is claimed.

The unselected-neighbour evidence stays separate: in joint job3186,
PostgreSQL-selected direct queueing changes PG TPS18025.247682→19778.202742,
p50 0.207→0.226ms and p99 10.483→9.039ms; unselected nginx changes
10688.28→11834.93requests/s, p50 2.43→2.11ms, p99 64.2→82.27ms, errors0/0
for both services. Shared-window IPI normalization is recorded in services.csv;
it cannot attribute IPIs to either service or establish no interference.

Raw root: /workspaces/store/trees/edit-loop-native/raw/pg-point-read/;
new directories nginx-placement and redis-placement retain compressed guest
outputs, serial logs, original inputs.json, contention.json, service-result.json
and service-metrics.csv. Original requests/results are in
/workspaces/store/queue/job-3201/trials/1796095443529421412/ and
job-3202/trials/1796095455471807330/ (both receipt returncode0).
The original worker JSON agrees with the saved service results. Prior
3155/3161/3184/3185/3186 rows remain unchanged.

Operational note: later submissions3204/trial1796096060027252693 and
3205/trial1796096061010888728 returned1 at existing inputs.json before guest
startup. They add zero cohorts and zero measurements. Their preparation
refreshed generated host launch/configuration diagnostics, not the original
inputs.json, compressed guest output, serial logs or saved service results.
Both failed queue logs/receipts are retained; no rerun is scheduled.
