# Q5: steady-state application cost

The question is the compiled isolation image's cost against its own Native base.
This is a supporting measurement for M5. The ten-pair collection is complete;
nginx's request-error criterion failed, and M5 remains unestablished.

## Method

Kernel pin `23fc2d8d2d`, image built and booted by CORE job 847. Native and compiled
images used four vCPUs pinned to host CPUs 0-3 and 2 GiB guest RAM, with the same static
application bundle from successful CORE 846. Clients and servers share those vCPUs.
Data is on tmpfs. Rates use Native/compiled; latencies use compiled/Native, so a
cost ratio above 1 means a slowdown. The table reports medians of individual paired
ratios and full observed ranges, without dropping reversals or outliers.

- nginx 1.27.0, four workers; wrk 4.2.0, four threads, 32 connections, 4 KiB body,
  five-second warmup and 30-second timed closed-loop load.
- Redis 7.2.5, four server I/O and four benchmark threads, seed 42, 100k keys,
  256-byte values; 100k warmup and 1M measured requests for SET and GET separately.
- SQLite 3.46.0, four independent databases/clients; each repeats 4,000 transactions in WAL mode with synchronous=FULL;
  each has 25 updates, repeated 100 times: 40M UPDATE statements total. Four
  `PRAGMA integrity_check` calls follow timing. SQL parsing and user code are included.

SQLite was selected explicitly because the PostgreSQL guest bundle could not
complete initdb (missing snowball_create.sql). These data do not measure PostgreSQL,
YCSB, shared-database contention or durable-storage throughput.

## Results

[All 70 metric rows](applications-results.csv) include per-arm connect/read/write,
timeout and HTTP-status error counts. Counts on both nginx metric rows describe
the same events; they must not be summed across metrics.

| Metric | Pairs | Median cost | Full range | Pairs with request errors |
|---|---:|---:|---:|---:|
| nginx.p99 | 10 | 20.901375x | 1.073107-184.262467x | 1 |
| nginx.requests | 10 | 1.195037x | 0.628530-243.952513x | 1 |
| redis.get | 10 | 1.102154x | 0.077682-3.374196x | 0 |
| redis.get.p99 | 10 | 1.088851x | 0.087314-13.171240x | 0 |
| redis.set | 10 | 1.075067x | 0.028021-35.952984x | 0 |
| redis.set.p99 | 10 | 1.078696x | 0.043775-22.703817x | 0 |
| sqlite.updates | 10 | 1.020908x | 0.552058-1.041070x | 0 |

The only reported request errors are 27 compiled-image wrk timeouts in pair 8.
Connect/read/write and HTTP-status error counters are zero. All 20 guests reached
the completion marker, and all 80 SQLite integrity checks returned `ok`. Guest
completion does not imply request correctness. nginx p99 is worse in every pair;
its throughput is worse in nine. The reported ratios include the error-bearing
observation and are descriptive, rather than error-free service estimates.

Both images exhibit large abnormalities: Native Redis slows in pairs 0 and 7,
Native SQLite slows in pair 7, and compiled nginx reaches only 612.38 requests/s
in pair 2 and 3,679.60 in pair 9. No observations were discarded. Shared-host
scheduling and the colocated closed-loop clients remain competing explanations;
the data do not isolate a register-allocation contribution. No numerical
near-native equivalence margin was prespecified. M5 is unestablished on this cohort.

## Collection and verification

The process family was restricted to host CPUs 0-3; this is a shared affinity set,
not exclusive physical cores. The original collector stopped after eight accepted
pairs when pair 8 reported timeouts. Its 18 complete guest exports were retained.
The collector was then changed to retain numeric error counts, collect the fixed
sample count, and return nonzero after writing results if requests failed. Only
missing pair 9 was run, in its original compiled-to-Native order. Image, binary,
Lua-resource, SQL and launch file attributes were unchanged; the frozen launch
matched exactly. The interruption between the two collection periods remains
part of the experiment, rather than an uninterrupted ten-pair run.

A fresh reviewer independently reproduced the original 56 metric rows and the
14 additional rows, including all error counters. The original rows are unchanged.
The review classifies the completed cohort as descriptive Q5 evidence with a failed
nginx correctness criterion, with near-native equivalence inconclusive.

Raw root: `/workspaces/store/trees/edit-loop-native/raw/attribution/20261114-q5-sqlite-v2-applications/`.
`prefix-eight/` preserves the original checkpoint and review; `cycle0` through
`cycle9` retain official outputs. Initial job 854 used driver `2c6db6bc90`,
12:32-13:11 UTC on 2026-11-14. Resume job 859 used collector `4e2b5fe694`,
13:28-13:36 UTC. Its nonzero return records the retained request failure after all
70 rows were written. The original Native image was 5,002,240 bytes; the compiled
image was 6,259,712 bytes. CORE's subsequent job 860 rebuilt the shared Native
path after collection; current files must not be presented as the unchanged
artifacts of this cohort. Recorded inputs, per-boot image records and job revisions
identify the observations.

The existing `perf-applications` target runs the protocol through the Workspace
queue, with `RUNG=04-isolation`, `MAKEFILES=$PWD/experiments/perf/attribution/perf.mk`,
`PERF_APPLICATIONS=/workspaces/store/apps/static`, `PERF_DATABASE=sqlite`, and a fresh
`PERF_RUN`. It requests ten alternating pairs. `PERF_RESUME=1` resumes complete
exports of a retained cohort and refuses changed workload/input attributes.

## Register-allocation control

[Static per-definition measurements](register-pressure.csv) come from queued
job 858 and the owner-agreed strict pre-allocation control. All 66 compilations
completed for 33 definitions; 12 definitions have identical machine inputs before
allocation. On that subset, source ABI and reserved control both have two frame
stores and two frame loads. Thus this control shows no isolated frame-traffic
reduction on its comparable subset. The other 21 input-different definitions do
not isolate register allocation. Frame accesses include ordinary locals; explicit
R12 operands can include fixed ABI uses. The 10 versus 4 definitions with explicit
R12 operands are not a count of allocator improvements. Earlier debug-stripped
aggregate traffic differences must retain their confounding caveat.

Raw diagnostic: `raw/attribution/20261114-r12-strict/register-pressure/pressure-summary.json`
on the same persistent tree. Its 12-input control is a static diagnostic, not a
workload speedup or a proof of whole-image allocation benefit.

## Nginx lock-wait attribution and hardware hints

Queued profile 868 retained Native's samples from interrupted job 862 and collected
the missing compiled arm. Sampling starts at the timed wrk marker after warmup:
600 QMP snapshots at 0.1-second intervals across four vCPUs, 2,400 RIPs per arm.
`queued_spin_lock_slowpath` accounts for 941 Native samples (39.21%) and 2,314
compiled samples (96.42%). ELF start and size, rather than nearest-symbol lookup
alone, confirm these samples are inside the function. Of the compiled samples,
2,097 occur at offset 0x1ee and 197 at 0x1f2, inside the polling loop.

Native's corresponding loop executes `pause` between polls; the compiled loop
contains only loads, tests and branches. `asm_lifter::liftPause` explicitly erased
the hardware hint, replacing it with an empty compiler memory barrier. The generic
body comparison now includes PAUSE. Baseline job 875 finds 342 missing instructions
across 282 compiled entries (244 source functions), including six in this slowpath.
Its raw report is `raw/attribution/20261114-pause-baseline/bodies/entries.csv`.
This is evidence for a generic lowering defect and a candidate explanation for
lock-wait overhead; it does not establish its contribution to Q5 latency.

The instrumented diagnostic observed 148,579.78 Native requests/s versus 2,200.81
compiled requests/s, p99 3.92 versus 126 ms, and 30 compiled timeouts. QMP interrupts
and shared host scheduling affect those runs, so these values do not replace the
ten-pair Q5 results. The sampled images are the post-860 kernel 0c66f6c822 candidate,
with Native 5,006,336 bytes and compiled 6,259,712 bytes; this differs from Q5's
original Native artifact.

The proposed repair retains each MC-validated PAUSE through the existing
compiler_barrier hint payload 2, preserving the compiler memory clobber. It changes
no descriptor, native-sequence lowering, runtime check or verifier rule. Fixed controls 873/874 match all 38 expected outcomes (18 verified, 20 rejected).
Control 876 preserves zero, one and two hints in generic fixtures and all six hints
in the retained slowpath source definition, using the exact existing binding in
each call. Independent review found no implementation blocker. Queued control 880 also compiles the retained definition through the full BPF
backend: `units/0_2910/result.json` records `stage: compiled` with an empty error,
and the object retains six hint-prefixed calls to the existing descriptor 71174.
A rebuilt-image body comparison and ten alternating application pairs remain
necessary to establish final native-code preservation and its performance effect.
