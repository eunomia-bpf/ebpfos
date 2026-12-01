# PostgreSQL, Redis and nginx at the same time, four wakeup windows

Question: with the three services running together in one guest, does each
service gain from its own scoped version of the wakeup decision, over the
shared scheduler state? Every number below is from job 3250 (one boot, one
run, fixed window order a, b, c, d). Producer packages are the earlier
ones: direct queueing (ttwu_queue_wakelist, producer 3160) for PostgreSQL,
placement (select_task_rq_fair, producer 3151) for Redis, restricted
wake_affine (select_task_rq_fair, producer 3232) for nginx.

## Setup

Frozen Native image (kernel c6426300d8), 4 vCPUs, 2048 MiB, host CPUs 0-3,
loopback and tmpfs, as in 3184-3186 and 3234-3236. PostgreSQL 16.4 (scale 1,
seed 42, `pgbench -S -M prepared`, 16 clients, 4 threads), Redis (4 io
threads, `redis-benchmark` seed 42, 32 clients, 100000-key range, 256 B
values) and nginx (4 workers, 4 KB payload, `wrk -t4 -c32`) each run in
their own cgroup (/postgres-point-read, /redis-wakeup, /nginx-wakeup). In
each window the three clients start together after one common 5 s warmup
(Redis flushed with FLUSHDB SYNC, exact OK, before each window) and run
40 s: pgbench -T40, wrk -d40s, and Redis as rounds of 10000 SET then 10000
GET until 40 s have passed (3 rounds, 30000 requests per operation in every
window), so the three overlap for the whole window. Redis rate is
requests / summed round time; its p50 and p99 are means of the three
per-round values (per-round maxima of p99 are in concurrent.csv).

Windows: a all Native; b direct queueing published to /postgres-point-read,
placement to /redis-wakeup, restricted wake_affine to /nginx-wakeup, three
`image-link --cgroup` publications nested around the window; c direct
queueing published machine-wide (`image-link` without scope); d placement
published machine-wide. Each publication is restored when its `image-link`
exits, so every window starts from Native again.

Clients in every window sit in their own service's cgroup (recorded per
window: 0::/postgres-point-read, 0::/nginx-wakeup, 0::/redis-wakeup).
Correction to the earlier per-service notes: `image-link --cgroup` moves its
command (the whole client script) into the selected cgroup before exec
(runtime/link/image_link.c), so in 3155, 3161, 3184-3186, 3201, 3202 and
3234-3236 the component windows ran their clients inside the selected
cgroup, while the Native windows ran them in the root cgroup; the
"clients remain in root" statements there rest on a cgroup snapshot taken at
setup, before the windows. This run puts the clients in the same cgroups in
all four windows.

## Result

CAL and RES are all-guest counts from the common window start to the end of
that service's own run, divided by that service's completed requests; the
three services share one counter, so they are not service-origin counts (the
joint figure per window follows the table). Percent is against window a.

| Service / request | metric | a Native | b own version per cgroup | c direct queueing machine-wide | d placement machine-wide |
|---|---|---:|---:|---:|---:|
| PostgreSQL SELECT | requests/s | 12699.86 | 13438.74 (+5.82%) | 23450.58 (+84.65%) | 14370.86 (+13.16%) |
| PostgreSQL SELECT | p50 ms | 0.282 | 0.215 (-23.76%) | 0.174 (-38.30%) | 0.222 (-21.28%) |
| PostgreSQL SELECT | p99 ms | 14.510 | 14.229 (-1.94%) | 7.623 (-47.46%) | 12.861 (-11.36%) |
| PostgreSQL SELECT | completed | 507956 | 536902 | 941366 | 573574 |
| PostgreSQL SELECT | errors | 0 | 0 | 0 | 0 |
| PostgreSQL SELECT | CAL/request | 0.611862 | 0.481563 | 0.000960 | 0.521567 |
| PostgreSQL SELECT | RES/request | 0.000035 | 0.000035 | 0.000335 | 0.000028 |
| Redis SET | requests/s | 1482.51 | 1359.00 (-8.33%) | 1267.81 (-14.48%) | 1357.65 (-8.42%) |
| Redis SET | p50 ms | 17.706 | 16.738 (-5.47%) | 17.756 (+0.29%) | 16.983 (-4.08%) |
| Redis SET | p99 ms | 65.759 | 101.119 (+53.77%) | 117.236 (+78.28%) | 119.103 (+81.12%) |
| Redis SET | completed | 30000 | 30000 | 30000 | 30000 |
| Redis SET | errors | 0 | 0 | 0 | 0 |
| Redis SET | CAL/request | 10.399833 | 8.773400 | 0.071000 | 10.108300 |
| Redis SET | RES/request | 0.000700 | 0.000833 | 0.069267 | 0.000767 |
| Redis GET | requests/s | 1465.84 | 1485.45 (+1.34%) | 1571.91 (+7.24%) | 1426.33 (-2.70%) |
| Redis GET | p50 ms | 14.986 | 16.015 (+6.87%) | 14.698 (-1.92%) | 18.124 (+20.94%) |
| Redis GET | p99 ms | 95.930 | 83.615 (-12.84%) | 112.148 (+16.91%) | 79.615 (-17.01%) |
| Redis GET | completed | 30000 | 30000 | 30000 | 30000 |
| Redis GET | errors | 0 | 0 | 0 | 0 |
| Redis GET | CAL/request | 10.399833 | 8.773400 | 0.071000 | 10.108300 |
| Redis GET | RES/request | 0.000700 | 0.000833 | 0.069267 | 0.000767 |
| nginx HTTP | requests/s | 9136.21 | 8897.24 (-2.62%) | 11925.88 (+30.53%) | 9027.93 (-1.19%) |
| nginx HTTP | p50 ms | 3.010 | 3.010 (+0.00%) | 2.260 (-24.92%) | 3.140 (+4.32%) |
| nginx HTTP | p99 ms | 79.410 | 506.450 (+537.77%) | 337.470 (+324.97%) | 76.260 (-3.97%) |
| nginx HTTP | completed | 366385 | 356686 | 478746 | 361973 |
| nginx HTTP | errors | 0 | 0 | 0 | 0 |
| nginx HTTP | CAL/request | 0.848695 | 0.725543 | 0.001867 | 0.827382 |
| nginx HTTP | RES/request | 0.000052 | 0.000056 | 0.000658 | 0.000044 |

Joint interrupts per window (all guest CPUs, start to the end of the
Redis loop, divided by all completed requests of the three services):

| Window | CAL | RES | Requests (all services) | (CAL+RES)/request |
|---|---:|---:|---:|---:|
| a Native | 311995 | 21 | 934341 | 0.333942 |
| b own versions | 263202 | 25 | 953588 | 0.276038 |
| c direct queueing, machine-wide | 2130 | 2078 | 1480112 | 0.002843 |
| d placement, machine-wide | 303249 | 23 | 995547 | 0.304629 |

## Publication, restoration, host

Every command and launch returned 0 and every request count was reached with
errors 0 (PostgreSQL failed transactions and malformed log rows 0; wrk
socket and HTTP errors 0; Redis failed and rejected calls 0, no client
error text). Publications: window b three (direct queueing, placement,
restricted wake_affine), c one, d one; each linked 1 and restored 1, with
publication, restoration and load errors 0, 0 verified and 1 trusted
program each (execution tier trusted, proof skipped; trusted compat is
isolation, not verification). No per-publication millisecond timing and no
per-call engagement counter was captured, and no performance window after
restoration other than the next window. Redis flush returned OK in all four
windows. Guest steal ticks 0 in every window. The serial log has no
WARNING, BUG, Oops or panic.

| Window | Guest seconds (start to last service) | Host load1 max | Aggregate vCPU runqueue wait ms |
|---|---:|---:|---:|
| a | 13.92 - 54.81 | 13.74 | 44087.202049 |
| b | 105.20 - 147.85 | 21.10 | 49584.268878 |
| c | 183.79 - 226.83 | 22.07 | 49075.862212 |
| d | 265.93 - 309.28 | 22.26 | 47489.970904 |

Whole job: host load1 max 22.26, aggregate vCPU runqueue wait
377024.952221 ms over 306.439783111 s. Host samples are about 1 s apart;
the window values use the samples inside each window.

## Reading

- The three per-service versions together (b) do not show all three
  benefiting. PostgreSQL gains (+5.82% requests/s, p50 -23.76%); Redis SET
  loses (-8.33% requests/s, p99 +53.77%) and Redis GET is flat (+1.34%);
  nginx loses a little throughput (-2.62%) with p99 79.410 -> 506.450 ms.
  The single-service gains measured earlier (PostgreSQL +15.56%, Redis GET
  +91.30% and SET +477.94%, nginx +37.43%) do not appear for Redis and nginx
  under this concurrent load. CAL per request falls for all three services in
  b (-21.3%, -15.6%, -14.5% for PostgreSQL, Redis, nginx), which did not turn
  into throughput for Redis and nginx.
- Machine-wide direct queueing (c) removes almost all CAL interrupts of the
  guest (311995 -> 2130; RES 21 -> 2078) and gives the largest changes:
  PostgreSQL +84.65% with p99 -47.46%, nginx +30.53% with p50 -24.92% but
  p99 +324.97%, Redis GET +7.24% and SET -14.48%. Machine-wide placement (d)
  gives PostgreSQL +13.16% and leaves nginx and Redis within about 3% on
  throughput, with Redis p99 and p50 mixed.
- Redis is the service that does not gain in any version here; its p99 is
  worse in b, c and d for SET. Its windows hold three rounds of 10000
  requests, and SET rates vary between rounds (the first round of window a
  is 2843.33 requests/s against a window mean of 1482.51), so Redis
  differences of this size are within what rounds already show.
- Limits. One run, fixed order, Native first. Host load1 max was 13.74
  during Native and 21.10-22.26 during the later windows, so part of any
  difference against a can be host drift; the three later windows are
  similar to each other on load and wait, which is why they compare more
  closely with each other than with a. Window c is one measurement of an
  84.65% change in PostgreSQL; its size relative to the earlier
  single-service +15.56% is not explained here. No pooled baseline,
  significance or cause is claimed. The three services share interrupt
  counters, so interrupt changes are not attributable to one service.

## Record

- Job 3250, trial 1796109027567040279, receipt returncode 0. Producer and
  component packages: producer-direct-queue-entry, producer,
  producer-nginx-affine under
  /workspaces/store/trees/edit-loop-native/raw/pg-point-read/. Raw output
  in the same folder under `concurrent`; per-window guest files in
  `concurrent/run/{a,b,c,d}`; `concurrent-result.json` and
  `concurrent-metrics.csv` (copied here as concurrent.csv).
- Runner: together.py (host dry run before the guest job: 749 files, shell
  rc 0). A first submission, job 3249, passed `--jit-metadata` before
  `--result` to `image-link`, which prints usage and exits 2 in windows b,
  c and d; only its window a ran. Its output is kept in
  `concurrent-3249-argument-order-fault` and is not used; the cohort was
  rerun once after that fault (with the Redis round size changed from 20000
  to 10000 requests per operation, so each window holds 30000 requests per
  operation instead of 60000), as job 3250.
