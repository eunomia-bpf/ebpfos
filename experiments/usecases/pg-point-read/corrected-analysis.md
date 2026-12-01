# Per-service and concurrent runs with clients in the root cgroup

The earlier records stay as they are ([per-service-table.md](per-service-table.md),
[services-analysis.md](services-analysis.md), [analysis.md](analysis.md),
[concurrent-analysis.md](concurrent-analysis.md)). This note repeats each
measurement once with the harness fault fixed and puts old and new numbers
side by side. Every number carries its job.

## The fault and the fix

`image-link --cgroup PATH` forks its command and moves the child into PATH
before exec (runtime/link/image_link.c, the "join canary cgroup" block). The
component window of every earlier per-service job ran the whole client script
(pgbench, wrk, redis-benchmark) through that command, so in the component
window the clients sat in the selected service cgroup, while in the Native
windows they sat in the root cgroup. Publication selects by the waker's
cgroup, so only in the component window were the clients' own wakeups of the
server (and the servers' wakeups of the clients) inside the scope. The
statements "clients remain in the root cgroup" in the earlier notes rest on a
cgroup snapshot taken at setup, before the windows; no per-window client
cgroup was recorded. Affected: 3155, 3161, 3184, 3185, 3186, 3201, 3202,
3234, 3235, 3236, and the concurrent run 3250 (clients in the service
cgroups in all four of its windows).

Fix (experiments/usecases/pg-point-read/run.py, together.py): every phase
script first moves itself to the root cgroup (`echo 0 >
/sys/fs/cgroup/cgroup.procs`), so only the server processes are in the
selected cgroup. At 8 s and 20 s into every window each phase also writes
the cgroup of every pgbench, wrk and redis-benchmark process and the number
of processes in the server cgroup (client-cgroups). In every window of
every new job below the sampled clients are all in `0::/` (see the detail
table), and the server cgroup holds the server processes (22 PostgreSQL
processes in postgres-point-read; the setup snapshots keep the nginx and
Redis counts). Host dry runs before the guest jobs passed (735 files for
PostgreSQL, 12 for Redis and nginx, 749 for the concurrent run, shell rc 0).

New per-service protocol: one boot per service and version, three windows
Native, component, Native after (the component is published for the middle
window only and restored when its `image-link` exits). Workloads, sizes,
warmups, request counts and the producer packages are the earlier ones:
direct queueing is producer 3160's package, placement producer 3151's,
restricted wake_affine producer 3232's. The concurrent run keeps the
looping Redis protocol of 3250 (40 s windows, rounds of 10000 SET and 10000
GET) with the clients in the root cgroup.

## Per-service: old and new

Old rows are Native then component of the earlier job (clients in the root
cgroup in Native, in the service cgroup in the component window). New rows
are Native, component, Native after of the new job (clients in the root
cgroup in all three). Changes: component against Native, and component
against Native after. Percent of requests/s; for p50 and p99 the same
formula (negative is lower latency).

| Service / request | Version | Metric | Old: Native -> component (change) | New: Native -> component -> Native after (change vs Native / vs Native after) |
|---|---|---|---|---|
| PostgreSQL SELECT | direct queueing | requests/s | 3161: 69906.08 -> 80782.93 (+15.56%) | 3254: 30554.63 -> 20872.64 -> 20628.83 (-31.69% / +1.18%) |
| PostgreSQL SELECT | direct queueing | p50 ms | 3161: 0.137 -> 0.126 (-8.03%) | 3254: 0.055 -> 0.060 -> 0.058 (+9.09% / +3.45%) |
| PostgreSQL SELECT | direct queueing | p99 ms | 3161: 0.739 -> 0.581 (-21.38%) | 3254: 9.355 -> 11.787 -> 11.072 (+26.00% / +6.46%) |
| PostgreSQL SELECT | placement | requests/s | 3155: 43285.87 -> 43282.42 (-0.01%) | 3255: 26878.55 -> 22540.99 -> 21466.63 (-16.14% / +5.00%) |
| PostgreSQL SELECT | placement | p50 ms | 3155: 0.089 -> 0.122 (+37.08%) | 3255: 0.054 -> 0.063 -> 0.061 (+16.67% / +3.28%) |
| PostgreSQL SELECT | placement | p99 ms | 3155: 4.039 -> 3.266 (-19.14%) | 3255: 9.497 -> 11.267 -> 10.794 (+18.64% / +4.38%) |
| Redis SET | placement | requests/s | 3202: 5358.54 -> 30969.34 (+477.94%) | 3259: 4913.91 -> 2105.93 -> 1847.46 (-57.14% / +13.99%) |
| Redis SET | placement | p50 ms | 3202: 5.167 -> 0.887 (-82.83%) | 3259: 4.863 -> 11.735 -> 12.023 (+141.31% / -2.40%) |
| Redis SET | placement | p99 ms | 3202: 21.023 -> 2.767 (-86.84%) | 3259: 28.559 -> 71.103 -> 90.943 (+148.97% / -21.82%) |
| Redis GET | placement | requests/s | 3202: 17693.79 -> 33847.82 (+91.30%) | 3259: 2991.10 -> 1715.78 -> 3194.62 (-42.64% / -46.29%) |
| Redis GET | placement | p50 ms | 3202: 0.799 -> 0.759 (-5.01%) | 3259: 8.415 -> 12.695 -> 9.887 (+50.86% / +28.40%) |
| Redis GET | placement | p99 ms | 3202: 13.311 -> 2.783 (-79.09%) | 3259: 44.959 -> 94.719 -> 25.391 (+110.68% / +273.04%) |
| Redis SET | direct queueing | requests/s | 3184: 7710.58 -> 6622.78 (-14.11%) | 3260: 2760.69 -> 1682.53 -> 4592.00 (-39.05% / -63.36%) |
| Redis SET | direct queueing | p50 ms | 3184: 1.783 -> 3.463 (+94.22%) | 3260: 9.711 -> 12.927 -> 6.087 (+33.12% / +112.37%) |
| Redis SET | direct queueing | p99 ms | 3184: 21.007 -> 23.679 (+12.72%) | 3260: 49.823 -> 99.199 -> 23.983 (+99.10% / +313.62%) |
| Redis GET | direct queueing | requests/s | 3184: 11775.79 -> 6706.46 (-43.05%) | 3260: 2058.93 -> 1984.44 -> 26427.06 (-3.62% / -92.49%) |
| Redis GET | direct queueing | p50 ms | 3184: 0.927 -> 3.039 (+227.83%) | 3260: 11.831 -> 11.879 -> 0.807 (+0.41% / +1372.00%) |
| Redis GET | direct queueing | p99 ms | 3184: 17.695 -> 24.031 (+35.81%) | 3260: 72.511 -> 87.807 -> 6.751 (+21.09% / +1200.65%) |
| nginx HTTP | placement | requests/s | 3201: 19406.84 -> 15209.62 (-21.63%) | 3257: 9727.45 -> 9812.13 -> 10633.83 (+0.87% / -7.73%) |
| nginx HTTP | placement | p50 ms | 3201: 0.990 -> 1.140 (+15.15%) | 3257: 2.290 -> 2.380 -> 2.120 (+3.93% / +12.26%) |
| nginx HTTP | placement | p99 ms | 3201: 100.950 -> 130.140 (+28.92%) | 3257: 132.120 -> 127.920 -> 214.270 (-3.18% / -40.30%) |
| nginx HTTP | direct queueing | requests/s | 3185: 18935.14 -> 16005.11 (-15.47%) | 3258: 6924.88 -> 7428.57 -> 8270.73 (+7.27% / -10.18%) |
| nginx HTTP | direct queueing | p50 ms | 3185: 1.010 -> 1.220 (+20.79%) | 3258: 3.790 -> 3.600 -> 3.380 (-5.01% / +6.51%) |
| nginx HTTP | direct queueing | p99 ms | 3185: 55.850 -> 60.830 (+8.92%) | 3258: 176.210 -> 153.910 -> 187.320 (-12.66% / -17.84%) |
| nginx HTTP | restricted wake_affine | requests/s | 3235: 13653.47 -> 18764.30 (+37.43%) | 3256: 9845.58 -> 9656.64 -> 8895.12 (-1.92% / +8.56%) |
| nginx HTTP | restricted wake_affine | p50 ms | 3235: 1.400 -> 1.060 (-24.29%) | 3256: 2.290 -> 2.390 -> 2.640 (+4.37% / -9.47%) |
| nginx HTTP | restricted wake_affine | p99 ms | 3235: 98.110 -> 42.060 (-57.13%) | 3256: 199.920 -> 250.680 -> 155.090 (+25.39% / +61.64%) |

Detail for the same rows: completed requests, errors, CAL and RES per
request (all guest CPUs during the operation, so not service-origin counts),
host load1 max and aggregate vCPU runqueue wait over the window (new jobs,
from the host sampler between the window's guest start and end; old rows
only have whole-job values), and the sampled client cgroups.

| Service / request | Version | Job | Window | Completed | Errors | CAL/request | RES/request | Host load1 max | vCPU wait ms | Client cgroups sampled |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---|
| PostgreSQL SELECT | direct queueing | 3254 | Native | 916462 | 0 | 0.130654 | 0.000057 | 9.39 | 59045.6 | pgbench 0::/ |
| PostgreSQL SELECT | direct queueing | 3254 | component | 625386 | 0 | 0.086385 | 0.000038 | 18.78 | 67659.9 | pgbench 0::/ |
| PostgreSQL SELECT | direct queueing | 3254 | Native after | 617316 | 0 | 0.111534 | 0.000081 | 24.09 | 67976.9 | pgbench 0::/ |
| PostgreSQL SELECT | direct queueing | 3161 (old) | Native | 2096781 | 0 | 0.112233 | 0.000013 | 4.76 (whole job) | 50.2 (whole job) | not recorded |
| PostgreSQL SELECT | direct queueing | 3161 (old) | component | 2419274 | 0 | 0.033593 | 0.000013 | 4.76 (whole job) | 50.2 (whole job) | not recorded |
| PostgreSQL SELECT | placement | 3255 | Native | 806362 | 0 | 0.146099 | 0.000064 | 9.39 | 60745.9 | pgbench 0::/ |
| PostgreSQL SELECT | placement | 3255 | component | 675118 | 0 | 0.106119 | 0.000050 | 18.78 | 63668.9 | pgbench 0::/ |
| PostgreSQL SELECT | placement | 3255 | Native after | 642814 | 0 | 0.108450 | 0.000053 | 24.09 | 66659.8 | pgbench 0::/ |
| PostgreSQL SELECT | placement | 3155 (old) | Native | 1299336 | 0 | 0.082291 | 0.000016 | 14.21 (whole job) | 80145.6 (whole job) | not recorded |
| PostgreSQL SELECT | placement | 3155 (old) | component | 1368489 | 0 | 0.032526 | 0.000020 | 14.21 (whole job) | 80145.6 (whole job) | not recorded |
| Redis SET | placement | 3259 | Native | 1000000 | 0 | 0.300481 | 0.000007 | 36.18 | 1154757.0 | redis-benchmark 0::/ |
| Redis SET | placement | 3259 | component | 1000000 | 0 | 0.307791 | 0.000005 | 77.39 | 2741958.2 | redis-benchmark 0::/ |
| Redis SET | placement | 3259 | Native after | 1000000 | 0 | 0.308930 | 0.000007 | 71.18 | 2068581.5 | redis-benchmark 0::/ |
| Redis SET | placement | 3202 (old) | Native | 1000000 | 0 | 0.308938 | 0.000005 | 25.25 (whole job) | 401674.9 (whole job) | not recorded |
| Redis SET | placement | 3202 (old) | component | 1000000 | 0 | 0.324806 | 0.000006 | 25.25 (whole job) | 401674.9 (whole job) | not recorded |
| Redis GET | placement | 3259 | Native | 1000000 | 0 | 0.290853 | 0.000007 | 36.18 | 1154757.0 | redis-benchmark 0::/ |
| Redis GET | placement | 3259 | component | 1000000 | 0 | 0.307070 | 0.000005 | 77.39 | 2741958.2 | redis-benchmark 0::/ |
| Redis GET | placement | 3259 | Native after | 1000000 | 0 | 0.291363 | 0.000005 | 71.18 | 2068581.5 | redis-benchmark 0::/ |
| Redis GET | placement | 3202 (old) | Native | 1000000 | 0 | 0.254969 | 0.000006 | 25.25 (whole job) | 401674.9 (whole job) | not recorded |
| Redis GET | placement | 3202 (old) | component | 1000000 | 0 | 0.252644 | 0.000006 | 25.25 (whole job) | 401674.9 (whole job) | not recorded |
| Redis SET | direct queueing | 3260 | Native | 1000000 | 0 | 0.304359 | 0.000005 | 54.52 | 2086667.1 | redis-benchmark 0::/ |
| Redis SET | direct queueing | 3260 | component | 1000000 | 0 | 0.261243 | 0.049576 | 77.39 | 2887124.2 | redis-benchmark 0::/ |
| Redis SET | direct queueing | 3260 | Native after | 1000000 | 0 | 0.312650 | 0.000005 | 46.4 | 429808.5 | redis-benchmark 0::/ |
| Redis SET | direct queueing | 3184 (old) | Native | 1000000 | 0 | 0.320238 | 0.000005 | 33.29 (whole job) | 759704.4 (whole job) | not recorded |
| Redis SET | direct queueing | 3184 (old) | component | 1000000 | 0 | 0.167067 | 0.140673 | 33.29 (whole job) | 759704.4 (whole job) | not recorded |
| Redis GET | direct queueing | 3260 | Native | 1000000 | 0 | 0.296772 | 0.000005 | 54.52 | 2086667.1 | redis-benchmark 0::/ |
| Redis GET | direct queueing | 3260 | component | 1000000 | 0 | 0.278919 | 0.037474 | 77.39 | 2887124.2 | redis-benchmark 0::/ |
| Redis GET | direct queueing | 3260 | Native after | 1000000 | 0 | 0.258279 | 0.000006 | 46.4 | 429808.5 | redis-benchmark 0::/ |
| Redis GET | direct queueing | 3184 (old) | Native | 1000000 | 0 | 0.255646 | 0.000005 | 33.29 (whole job) | 759704.4 (whole job) | not recorded |
| Redis GET | direct queueing | 3184 (old) | component | 1000000 | 0 | 0.173180 | 0.066377 | 33.29 (whole job) | 759704.4 (whole job) | not recorded |
| nginx HTTP | placement | 3257 | Native | 292366 | 0 | 0.202267 | 0.000212 | 26.74 | 69898.5 | wrk 0::/ |
| nginx HTTP | placement | 3257 | component | 295316 | 0 | 0.214096 | 0.000068 | 28.8 | 68847.1 | wrk 0::/ |
| nginx HTTP | placement | 3257 | Native after | 320048 | 0 | 0.207659 | 0.000078 | 31.97 | 72076.7 | wrk 0::/ |
| nginx HTTP | placement | 3201 (old) | Native | 583614 | 0 | 0.250311 | 0.000009 | 28.14 (whole job) | 118558.5 (whole job) | not recorded |
| nginx HTTP | placement | 3201 (old) | component | 457751 | 0 | 0.242486 | 0.000013 | 28.14 (whole job) | 118558.5 (whole job) | not recorded |
| nginx HTTP | direct queueing | 3258 | Native | 208474 | 0 | 0.172175 | 0.000149 | 30.52 | 81593.7 | wrk 0::/ |
| nginx HTTP | direct queueing | 3258 | component | 223372 | 0 | 0.173827 | 0.000143 | 31.37 | 83139.1 | wrk 0::/ |
| nginx HTTP | direct queueing | 3258 | Native after | 248750 | 0 | 0.172933 | 0.000237 | 32.43 | 83120.8 | wrk 0::/ |
| nginx HTTP | direct queueing | 3185 (old) | Native | 569433 | 0 | 0.257203 | 0.000007 | 26.81 (whole job) | 116238.6 (whole job) | not recorded |
| nginx HTTP | direct queueing | 3185 (old) | component | 481298 | 0 | 0.235320 | 0.000083 | 26.81 (whole job) | 116238.6 (whole job) | not recorded |
| nginx HTTP | restricted wake_affine | 3256 | Native | 297336 | 0 | 0.206046 | 0.000114 | 25.93 | 69100.6 | wrk 0::/ |
| nginx HTTP | restricted wake_affine | 3256 | component | 290651 | 0 | 0.217212 | 0.000096 | 28.52 | 70468.4 | wrk 0::/ |
| nginx HTTP | restricted wake_affine | 3256 | Native after | 267604 | 0 | 0.201548 | 0.000097 | 31.62 | 74920.5 | wrk 0::/ |
| nginx HTTP | restricted wake_affine | 3235 (old) | Native | 410775 | 0 | 0.238474 | 0.000012 | 26.28 (whole job) | 141185.0 (whole job) | not recorded |
| nginx HTTP | restricted wake_affine | 3235 (old) | component | 563497 | 0 | 0.291079 | 0.000014 | 26.28 (whole job) | 141185.0 (whole job) | not recorded |

Every new job: all commands and guest launches rc 0, errors 0 everywhere,
publication linked 1 and restored 1, publication, restoration and load
errors 0, 0 verified / 1 trusted program (execution tier trusted, proof
skipped; trusted compat is isolation, not verification), no WARNING, BUG,
Oops or panic in the serial logs. Whole-job host values: 3254 load1 max
24.09, vCPU wait 244211.193412 ms over 109.659191731 s; 3255 24.09,
241208.354931 over 109.625421046; 3256 31.62, 267646.422398 over
107.004402513; 3257 31.97, 264262.903687 over 106.485848689; 3258 32.43,
299318.692965 over 106.452972231; 3259 77.39, 6394391.680042 over
2642.231047874; 3260 77.39, 5935511.11885 over 2433.819674352.

Job timing on the shared host (queue start to end): 3254 07:37:04-07:39:36 and
3255 07:37:05-07:39:39 ran together; 3256 07:39:36-07:45:24 and 3257
07:39:39-07:45:29 together; 3258 07:45:24-07:50:45 with 3259
07:45:30-08:30:46; 3260 07:50:45-08:31:42 with 3259; 3261
08:30:47-08:37:21, alone except the last minute of 3260. All of them pin
guest vCPUs to host CPUs 0-3, and other lanes' work was on the host
(load1 reached 77.39 during the Redis jobs). 3257's first report step
failed on a host sample without vCPU scheduler counters (a KeyError in the
window summary, after a clean guest run); the host window now skips such
samples (commit 0b24bcb3dd) and 3257 was summarized again from
its own raw output, no guest rerun.

## Concurrent run: old 3250 and new 3261

Same four windows as 3250 (a Native; b each service's own version in its own
cgroup: direct queueing for PostgreSQL, placement for Redis, restricted
wake_affine for nginx; c direct queueing machine-wide; d placement
machine-wide); 3261 has the clients in the root cgroup. Percent is against
the window a of the same run. Redis windows are rounds of 10000 requests per
operation for 40 s, so the completed counts differ by window (3 or 5
rounds).

| Service / request | Metric | Run | a Native | b own version per cgroup | c direct queueing machine-wide | d placement machine-wide |
|---|---|---|---:|---:|---:|---:|
| PostgreSQL SELECT | requests/s | 3250 (old) | 12699.86 | 13438.74 (+5.82%) | 23450.58 (+84.65%) | 14370.86 (+13.16%) |
| PostgreSQL SELECT | requests/s | 3261 (new) | 20846.67 | 14432.48 (-30.77%) | 32136.03 (+54.15%) | 24305.62 (+16.59%) |
| PostgreSQL SELECT | p50 ms | 3250 (old) | 0.282 | 0.215 (-23.76%) | 0.174 (-38.30%) | 0.222 (-21.28%) |
| PostgreSQL SELECT | p50 ms | 3261 (new) | 0.261 | 0.280 (+7.28%) | 0.168 (-35.63%) | 0.313 (+19.92%) |
| PostgreSQL SELECT | p99 ms | 3250 (old) | 14.510 | 14.229 (-1.94%) | 7.623 (-47.46%) | 12.861 (-11.36%) |
| PostgreSQL SELECT | p99 ms | 3261 (new) | 4.547 | 11.320 (+148.96%) | 4.007 (-11.88%) | 3.961 (-12.89%) |
| PostgreSQL SELECT | completed | 3250 (old) | 507956 | 536902 | 941366 | 573574 |
| PostgreSQL SELECT | completed | 3261 (new) | 800114 | 576943 | 1285754 | 971367 |
| PostgreSQL SELECT | errors | 3250 (old) | 0 | 0 | 0 | 0 |
| PostgreSQL SELECT | errors | 3261 (new) | 0 | 0 | 0 | 0 |
| PostgreSQL SELECT | CAL/request | 3250 (old) | 0.611862 | 0.481563 | 0.000960 | 0.521567 |
| PostgreSQL SELECT | CAL/request | 3261 (new) | 0.552316 | 0.575677 | 0.000590 | 0.460782 |
| PostgreSQL SELECT | RES/request | 3250 (old) | 0.000035 | 0.000035 | 0.000335 | 0.000028 |
| PostgreSQL SELECT | RES/request | 3261 (new) | 0.000022 | 0.000040 | 0.000051 | 0.000022 |
| Redis SET | requests/s | 3250 (old) | 1482.51 | 1359.00 (-8.33%) | 1267.81 (-14.48%) | 1357.65 (-8.42%) |
| Redis SET | requests/s | 3261 (new) | 2608.38 | 1790.51 (-31.36%) | 1468.86 (-43.69%) | 2256.93 (-13.47%) |
| Redis SET | p50 ms | 3250 (old) | 17.706 | 16.738 (-5.47%) | 17.756 (+0.29%) | 16.983 (-4.08%) |
| Redis SET | p50 ms | 3261 (new) | 8.823 | 12.423 (+40.80%) | 18.314 (+107.57%) | 12.420 (+40.77%) |
| Redis SET | p99 ms | 3250 (old) | 65.759 | 101.119 (+53.77%) | 117.236 (+78.28%) | 119.103 (+81.12%) |
| Redis SET | p99 ms | 3261 (new) | 43.292 | 89.386 (+106.47%) | 72.159 (+66.68%) | 35.989 (-16.87%) |
| Redis SET | completed | 3250 (old) | 30000 | 30000 | 30000 | 30000 |
| Redis SET | completed | 3261 (new) | 50000 | 30000 | 30000 | 50000 |
| Redis SET | errors | 3250 (old) | 0 | 0 | 0 | 0 |
| Redis SET | errors | 3261 (new) | 0 | 0 | 0 | 0 |
| Redis SET | CAL/request | 3250 (old) | 10.399833 | 8.773400 | 0.071000 | 10.108300 |
| Redis SET | CAL/request | 3261 (new) | 8.938940 | 11.081467 | 0.031833 | 8.993400 |
| Redis SET | RES/request | 3250 (old) | 0.000700 | 0.000833 | 0.069267 | 0.000767 |
| Redis SET | RES/request | 3261 (new) | 0.000500 | 0.000833 | 0.008367 | 0.000480 |
| Redis GET | requests/s | 3250 (old) | 1465.84 | 1485.45 (+1.34%) | 1571.91 (+7.24%) | 1426.33 (-2.70%) |
| Redis GET | requests/s | 3261 (new) | 2315.03 | 1313.43 (-43.27%) | 1541.31 (-33.42%) | 2795.95 (+20.77%) |
| Redis GET | p50 ms | 3250 (old) | 14.986 | 16.015 (+6.87%) | 14.698 (-1.92%) | 18.124 (+20.94%) |
| Redis GET | p50 ms | 3261 (new) | 11.562 | 14.255 (+23.29%) | 15.516 (+34.20%) | 8.868 (-23.30%) |
| Redis GET | p99 ms | 3250 (old) | 95.930 | 83.615 (-12.84%) | 112.148 (+16.91%) | 79.615 (-17.01%) |
| Redis GET | p99 ms | 3261 (new) | 47.309 | 162.495 (+243.47%) | 113.514 (+139.94%) | 45.964 (-2.84%) |
| Redis GET | completed | 3250 (old) | 30000 | 30000 | 30000 | 30000 |
| Redis GET | completed | 3261 (new) | 50000 | 30000 | 30000 | 50000 |
| Redis GET | errors | 3250 (old) | 0 | 0 | 0 | 0 |
| Redis GET | errors | 3261 (new) | 0 | 0 | 0 | 0 |
| Redis GET | CAL/request | 3250 (old) | 10.399833 | 8.773400 | 0.071000 | 10.108300 |
| Redis GET | CAL/request | 3261 (new) | 8.938940 | 11.081467 | 0.031833 | 8.993400 |
| Redis GET | RES/request | 3250 (old) | 0.000700 | 0.000833 | 0.069267 | 0.000767 |
| Redis GET | RES/request | 3261 (new) | 0.000500 | 0.000833 | 0.008367 | 0.000480 |
| nginx HTTP | requests/s | 3250 (old) | 9136.21 | 8897.24 (-2.62%) | 11925.88 (+30.53%) | 9027.93 (-1.19%) |
| nginx HTTP | requests/s | 3261 (new) | 11483.82 | 7981.39 (-30.50%) | 15392.75 (+34.04%) | 12003.12 (+4.52%) |
| nginx HTTP | p50 ms | 3250 (old) | 3.010 | 3.010 (+0.00%) | 2.260 (-24.92%) | 3.140 (+4.32%) |
| nginx HTTP | p50 ms | 3261 (new) | 2.600 | 3.440 (+32.31%) | 1.870 (-28.08%) | 2.640 (+1.54%) |
| nginx HTTP | p99 ms | 3250 (old) | 79.410 | 506.450 (+537.77%) | 337.470 (+324.97%) | 76.260 (-3.97%) |
| nginx HTTP | p99 ms | 3261 (new) | 511.950 | 92.490 (-81.93%) | 69.980 (-86.33%) | 21.460 (-95.81%) |
| nginx HTTP | completed | 3250 (old) | 366385 | 356686 | 478746 | 361973 |
| nginx HTTP | completed | 3261 (new) | 460249 | 319903 | 617604 | 481307 |
| nginx HTTP | errors | 3250 (old) | 0 | 0 | 0 | 0 |
| nginx HTTP | errors | 3261 (new) | 0 | 0 | 0 | 0 |
| nginx HTTP | CAL/request | 3250 (old) | 0.848695 | 0.725543 | 0.001867 | 0.827382 |
| nginx HTTP | CAL/request | 3261 (new) | 0.960958 | 1.039062 | 0.001279 | 0.930643 |
| nginx HTTP | RES/request | 3250 (old) | 0.000052 | 0.000056 | 0.000658 | 0.000044 |
| nginx HTTP | RES/request | 3261 (new) | 0.000041 | 0.000072 | 0.000117 | 0.000046 |

Per window: joint interrupts, host and publications.

| Run | Window | Joint CAL | Joint RES | Requests (all services) | (CAL+RES)/request | Host load1 max | vCPU wait ms | Redis rounds | Client cgroups sampled | Publications linked/restored (errors) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| 3250 (old) | a | 311995 | 21 | 934341 | 0.333942 | 13.74 | 44087.2 | 3 | 0::/nginx-wakeup/0::/postgres-point-read/0::/redis-wakeup (recorded per service, in the service cgroups) | none |
| 3250 (old) | b | 263202 | 25 | 953588 | 0.276038 | 21.1 | 49584.3 | 3 | 0::/nginx-wakeup/0::/postgres-point-read/0::/redis-wakeup (recorded per service, in the service cgroups) | dq 1/1 (0,0), pl 1/1 (0,0), af 1/1 (0,0) |
| 3250 (old) | c | 2130 | 2078 | 1480112 | 0.002843 | 22.07 | 49075.9 | 3 | 0::/nginx-wakeup/0::/postgres-point-read/0::/redis-wakeup (recorded per service, in the service cgroups) | dq 1/1 (0,0) |
| 3250 (old) | d | 303249 | 23 | 995547 | 0.304629 | 22.26 | 47490.0 | 3 | 0::/nginx-wakeup/0::/postgres-point-read/0::/redis-wakeup (recorded per service, in the service cgroups) | pl 1/1 (0,0) |
| 3261 (new) | a | 446947 | 25 | 1360363 | 0.328568 | 47.93 | 10460.0 | 5 | wrk 0::/; pgbench 0::/; redis-benchmark 0::/ | none |
| 3261 (new) | b | 332444 | 25 | 956846 | 0.347463 | 51.8 | 35974.2 | 3 | pgbench 0::/; wrk 0::/; redis-benchmark 0::/ | dq 1/1 (0,0), pl 1/1 (0,0), af 1/1 (0,0) |
| 3261 (new) | c | 955 | 251 | 1963358 | 0.000614 | 52.72 | 21444.8 | 3 | wrk 0::/; pgbench 0::/; redis-benchmark 0::/ | dq 1/1 (0,0) |
| 3261 (new) | d | 449670 | 24 | 1552674 | 0.289626 | 44.88 | 3479.1 | 5 | pgbench 0::/; wrk 0::/; redis-benchmark 0::/ | pl 1/1 (0,0) |

3261: rc 0, publications linked 1 and restored 1 with errors 0 (0 verified /
1 trusted each), errors 0 for every service, no serial-log fault. Whole-job
host load1 max 52.72, vCPU wait 99353.553168 ms over 218.760501624 s (3250:
22.26, 377024.952221 ms over 306.439783111 s).

## What the fault changed

- Per-service, old against new. None of the old component gains appears
  with clients in the root cgroup: PostgreSQL direct queueing 3161 +15.56%
  becomes 3254 -31.69% against the first Native and +1.18% against the
  second; PostgreSQL placement 3155 -0.01% becomes 3255 -16.14% / +5.00%;
  Redis placement 3202 SET +477.94% and GET +91.30% become 3259 -57.14% /
  +13.99% and -42.64% / -46.29%; Redis direct queueing 3184 SET -14.11% and
  GET -43.05% become 3260 -39.05% / -63.36% and -3.62% / -92.49%; nginx
  placement 3201 -21.63% becomes 3257 +0.87% / -7.73%; nginx direct queueing
  3185 -15.47% becomes 3258 +7.27% / -10.18%; nginx restricted wake_affine
  3235 +37.43% becomes 3256 -1.92% / +8.56%.
- The new sandwich measures how far Native moves by itself. The two Native
  windows of one boot differ by -32.5% and -20.1% (3254, 3255, PostgreSQL), -62.4%
  (3259 SET), +6.8% (3259 GET), +66.3% and +1183.4% (3260 SET, GET), +9.3%,
  +19.4% and -9.7% (3257, 3258, 3256), in requests/s from first to second. Host
  load1 went from 9.39 to 24.09 across the 3254/3255 windows and from 36.18
  to 71.18 across 3259's. Against that spread the component window lies
  between its two Native windows in 6 of 9 rows (both PostgreSQL rows,
  Redis SET placement, all three nginx rows), and below both in 3 of 9
  (Redis GET placement, Redis SET and GET direct queueing). No row lies
  above both. So with the fix the data show no gain from any of the seven
  versions in its own service, and a slowdown only for Redis (p50 and p99
  also higher in the component window of 3259 and 3260 against the first
  Native); for PostgreSQL and nginx the component window is
  indistinguishable from host drift.
- The fault therefore explains the old positive per-service results only in
  the sense that they are not reproduced without it: the old component
  windows differed from Native by the version, by the clients' membership in
  the scope, by fixed order and by host drift, and the new runs, which remove
  the membership difference and add a second Native, give no gain. The new
  numbers cannot say how much of the old gain came from the clients' wakeups
  being in scope, because host load differs from the old runs (old whole-job
  load1 max 4.76 to 33.29, new 24.09 to 77.39) and absolute rates are 2 to 6
  times lower in several rows (for example PostgreSQL Native 30554.63 in
  3254 against 69906.08 in 3161).
- Concurrent, old against new. The ordering of machine-wide direct queueing
  holds: c gives PostgreSQL +54.15% (3261) against +84.65% (3250), nginx
  +34.04% against +30.53%, and the joint interrupts per request fall from
  0.328568 to 0.000614 (3261) as from 0.333942 to 0.002843 (3250); Redis SET
  is -43.69% (3261) against -14.48% (3250) and Redis GET -33.42% against
  +7.24%. Window b, each service with its own version, still does not show
  the three gaining together: in 3261 every service is lower than in window a
  (PostgreSQL -30.77%, Redis SET -31.36%, GET -43.27%, nginx -30.50%), and in
  3250 PostgreSQL +5.82%, SET -8.33%, GET +1.34%, nginx -2.62%. The 3261
  window b also has 35974.242205 ms of vCPU wait against 10459.961799 ms in
  its window a, so its drop cannot be separated from the host.
- Limits. One run per job, no pooled baseline, no significance, no cause.
  Several new jobs overlapped on the same host CPUs, and the Redis jobs ran
  for 40 minutes under host load1 36 to 77; the Native windows already move
  by tens of percent between themselves. The new per-service windows are
  therefore a check that the old gains do not survive the fix, not a measure
  of each version's effect.

## Record

- New jobs: 3254 PostgreSQL direct queueing, 3255 PostgreSQL placement,
  3256 nginx restricted wake_affine, 3257 nginx placement, 3258 nginx direct
  queueing, 3259 Redis placement, 3260 Redis direct queueing, 3261 concurrent;
  all guest launches rc 0; 3257's queue status is Failed because of the
  report step described above, after a clean guest run. Raw output under
  /workspaces/store/trees/edit-loop-native/raw/pg-point-read/root-clients/
  (one folder per job: pg-direct, pg-placement, nginx-affine,
  nginx-placement, nginx-direct, redis-placement, redis-direct, concurrent);
  the per-window metrics of each are copied to root-clients/ here.
- Tables above are produced by corrected_tables.py from services.csv,
  cohort.csv, concurrent-result.json (3250) and the new raw folders.
