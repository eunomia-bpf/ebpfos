# Q5: steady-state application cost

Status, November 19 16:26 UTC: the maintainer's later plan authorizes one build
and complete measurement of each remaining configuration at the frozen source,
with the complete isolation configuration last. The owners clean build scripts
first and retain each configuration's image set. The 08:28 closeout below is
historical; its nineteen closed requests stay closed. New requests are in the
[prepared final-isolation sequence](final-isolation-readers-20261119.json),
with no guessed build dependency or completed measurement implied.

The existing minimal-image diagnostic captures are complete: fork has 91,268
RIP observations and file-stat has 90,836, with their full symbol/caller/host
tables and limits recorded below. Their Native is unmatched, so these supply
no cost ratio or causal per-fork gap. The final isolation pairs and profiles
remain separate work. Benchmark definitions and paper numbers are unchanged.

## Retained paired results and 08:28 closeout, November 19

The November 19 08:28 order closes the isolation restoration and nineteen
reader requests without execution. At that time, `image`, `export`, `config`,
`native` and `boot` builds and rung switches were stopped. Read-only stat
finds the minimal compiled artifact at 4,404,224 bytes / mtime_ns
1795067538965799182 and network Native at 4,146,176 /
1795072083052130591. Their configuration mismatch prevents a same-rung
comparison. The minimal label written to tree metadata at 08:24 does not
identify the network Native build. This closeout uses completed historical
pairs; earlier descriptions of recovery as queued or pending are historical,
not an active plan. [The reader plan](frozen-readers-20261119.json) and
[profile configuration](dynamic-profile-config.json) now record that closure.

**Outcome.** The latest complete isolation process/syscall pairs are job
1460's pre-freeze, contended measurements below. The latest complete
standalone application pairs are job 1130's earlier cohort. Neither is a
clean frozen-commit confirmation. A broad close-to-Native result, a valid
Native-beating live specialization, an exclusive-host rerun and a
30,000-sample-per-arm causal profile remain unestablished. No paper number
or benchmark definition is changed.

### Which retained image each paired claim describes

The restored complete-image publication `16411f1fcf` and the later contended
job 1460 describe separate pre-freeze isolation configuration cohorts. The
intervening full-image comparison 1402 also remains usable only with its
own image and host conditions.

| Run / publication | Recorded kernel / reader source | Native bytes / mtime_ns | Compiled bytes / mtime_ns | Median paired fork / exec / key-value cost |
| --- | --- | --- | --- | --- |
| 1301 / `16411f1fcf` | `c6acd9425e` / `e0eec38e24` | 5,022,720 / 1794885071234767836 | 6,575,104 / 1794892297194251808 | 1.135946 / 1.150825 / 1.046170 |
| 1402 / restored full image | `4e83a3af00` / `67f9c82e37` | 5,018,624 / 1794919156527520609 | 6,550,528 / 1794929003245344062 | 1.129813 / 1.178533 / 1.052593 |
| 1460 / refreshed full image | `4e83a3af00` / `0a4651c72c` | 5,018,624 / 1794919156527520609 | 6,554,624 / 1794958855916906664 | 1.168875 / 1.063190 / 1.052533 |

Each row has ten alternating fork pairs and ten syscall/application cycles
with four individually pinned vCPUs. None uses frozen kernel `7538567c23`
or image 1495. Job 1301's producer starts at `b25c104fa1`; two export failures
remain Native and are not successful compiled exports. Its two initial
manifests identify the images; its per-arm receipts identify affinity.
Job 1301's fork is instrumented by the existing RIP sampler; its syscall arms are
uninstrumented. The host remains shared, with two brief read-only diagnostics.
Job 1402 retains per-arm fork contention observations and a syscall-batch
initial image receipt, rather than per-arm syscall image receipts. Job 1460
retains all forty arm image and contention records, including CONFIGS job
1466. These differences preclude pooling the cohorts or crediting one compiler
change from their numerical differences.

The earlier complete extracts remain
[1301 fork](fork-pairs-20261117-rebuilt.csv),
[1301 syscall summary](syscall-summary-20261117-rebuilt.csv),
[1402 fork](fork-pairs-20261117-restored.csv) and
[1402 syscall summary](syscall-summary-20261117-restored.csv).
Their detailed sections below retain raw roots, ranges, all outliers and
host limits. This index adds no measurement and replaces no recorded value.

Retained fork sampling was rechecked on November 19 using each original
guest's saved `kallsyms`, with no current ELF or guest involved. All 1,424
Native and 1,600 compiled RIPs reproduce the original histogram rows and
340 / 406 busy-sample totals. The original timing table and aggregate shares
also remain unchanged. That pair has no saved host-contention, caller or
image-input observations. Its short report now distinguishes an unobserved
histogram symbol from absence in a kernel and PC shares from per-call cost;
the 24.7 µs gap remains unattributed. In particular, `folio_add_file_rmap_ptes`
is sampled in both arms, so its share difference cannot place it in the
one-arm-only set. See [the clarified historical report](fork-20261112.md)
and raw `results/test-framework-cleanup-20261119/fork8-rederived/`.
Its saved guest version strings report Linux 7.1.8, Clang 18.1.3 and LLD
18.1.3; these do not identify the source commit or image configuration.
The histograms also retain unresolved raw-address labels: 33 labels /39
samples in Native and 37 /45 in the compiled arm, below the first saved
kernel symbol. The one-histogram-only aggregates include those labels;
they do not establish that these addresses belong to compiled kernel bodies.
The driver and standalone decoder now share the same existing symbol-counting
loop (`e9c818379e`). Both captures also replay through the actual driver with
guest and current-input access blocked and affinity mocked: the original
histogram bytes and timing values are unchanged. This checks the host observer
refactor with retained data and adds zero samples or guest executions;
`results/test-framework-cleanup-20261119/fork8-shared-driver/result.json`
retains that scope.

### Job 1460: fixed-work pairs on the November 18 image

Actual pipeline source is `0a4651c72c`, kernel checkout `4e83a3af00`,
with the retained isolation Native base and refreshed compiled image.
It predates the frozen `a9fb3c7c94` / `7538567c23` pair. All forty arm
`inputs.json` files were read in parallel for this closeout: all record
Native 5,018,624 bytes / mtime_ns 1794919156527520609 and compiled
6,554,624 / 1794958855916906664. The same two artifact observations are
constant across the twenty fork and twenty syscall arms. They are not the
current network/minimal artifacts, or job 1495's frozen image.

The unchanged benchmark uses ten alternating fork pairs (300,000
fork/exit/wait iterations per arm) and ten alternating syscall/application
cycles, four vCPUs individually pinned to host CPUs 0–3. These are complete
operation costs, not isolated compiled-function timings. The ratios below
are medians of within-pair costs; they are not ratios of population medians.

| Workload | Pairs | Median compiled/Native cost | Full paired range |
| --- | ---: | ---: | ---: |
| fork | 10 | 1.168875 | 0.974283–1.281089 |
| exec | 10 | 1.063190 | 0.713731–1.254835 |
| initialized 64 KiB pread | 10 | 1.016793 | 0.694356–1.069844 |
| key-value | 10 | 1.052533 | 0.650875–1.506809 |
| getpid | 10 | 1.035709 | 1.024501–1.257292 |
| mmap | 10 | 0.944030 | 0.923653–1.105683 |
| write | 10 | 1.059732 | 0.571716–2.034386 |
| pipe | 10 | 1.048700 | 0.516813–1.269864 |
| socket | 10 | 1.192717 | 1.051513–1.739767 |
| file-write | 10 | 1.137494 | 1.084864–1.211660 |
| file-stat | 10 | 1.267062 | 1.229009–1.371577 |
| file-fault | 10 | 1.035106 | 0.407613–3.012183 |

The original [fork rows](fork-pairs-20261118-full-compiler.csv),
[syscall rows](syscall-pairs-20261118-full-compiler.csv),
[syscall summary](syscall-summary-20261118-full-compiler.csv) and
[paired ratios](paired-ratios.csv) retain all reversals and outliers. Fork's
Native arm costs span 198.933333–269.600000 us and compiled costs
243.600000–298.800000 us; their arm medians are 232.883333 and
272.183333 us. These figures describe this raw cohort only. For example,
exec's median paired cost is 1.063190 while its ratio of arm medians is
0.996398; changing between those statistics would change the claim.

All forty [host records](paired-contention-20261118-full-compiler.csv)
retain zero guest steal but show scheduling contention, including visible
CONFIGS job 1466. Fork host-load maxima range 9.11–13.22 Native and
9.20–13.20 compiled; summed four-vCPU runnable-wait medians are
47.298370 and 54.278056 seconds. Syscall load maxima range 8.95–10.81
and 9.26–10.50; wait medians are 2.381551 and 2.527428 seconds. Those
waits cover their recorded readable thread spans, not one elapsed workload
interval. They cannot be subtracted to manufacture uncontended costs.
Fixed placement, alternating order and zero steal do not prove equal
host exposure; namespace visibility can hide other activity. No pair is
excluded and no compiler change is causally credited from these ratios.

Using these paired medians, an optimization beginning at the same whole
compiled path must save more than `1 - 1 / C`: 14.447641% for fork,
5.943409% for exec, 4.991104% for key-value and 1.651562% for initialized
pread. These are the observed cohort's required savings, not measured
specialization gains, confidence bounds or thresholds transferable to a
sparse live file-method deployment. The old 1.048 use-case result and
read-path headroom analysis retain their own versions and denominators.

### Job 1130: earlier standalone application pairs

This isolation cohort uses kernel `8630c440b1`, reader `037917dc40`, and
producer 1125. Each of twenty arms records Native 5,014,528 bytes /
1794811815907201255 or compiled 6,566,912 / 1794817713816019509.
The unchanged application settings below use four individually pinned
vCPUs, 2 GiB, tmpfs and ten alternating pairs. Throughput cost is
Native/compiled, so a value above one is slower on compiled.

| Application metric | Median cost | Full paired range |
| --- | ---: | ---: |
| nginx requests/s | 1.130637 | 1.116313–1.158279 |
| Redis SET requests/s | 1.099860 | 1.064337–1.199893 |
| Redis GET requests/s | 1.094718 | 0.999871–1.138269 |
| SQLite updates/s | 1.018964 | 1.012387–1.066641 |

The [application extract](applications-symbol-load-results.csv) retains all
seventy metric rows, including tail metrics. nginx reports zero request
errors, Redis parsing succeeds and four SQLite integrity checks return
“ok” per arm. Empty default Redis/SQLite error fields are not independent
per-request error counts. This cohort lacks the later per-arm host observer
and does not establish exclusive host CPUs. It is a SQLite comparison,
not PostgreSQL, and is separate from case study 4's unpaired concurrent
nginx/Redis/PostgreSQL correctness windows. The image and host conditions
differ from later cohorts, so their numerical changes cannot isolate a
compiler repair.

### Profile evidence and final limits

The planned long frozen-isolation profiles and mapping-size comparison did
not run. Jobs 1543–1545 are host-only controls. Calibration guests
1546–1549 booted the minimal compiled image (4,404,224 bytes /
1795067538965799182), despite `RUNG=04-isolation` in their requests.
They contain only 68, 68, 96 and 84 instruction observations, respectively;
these are observer qualification, not long isolation profiles or new paired
performance. Earlier short fork/read profiles retain their own image scope
and small samples. A sampled symbol/caller fraction cannot be scaled by an
unmatched scheduler-runtime window into per-call overhead, and static
instruction differences do not explain the measured wall gap.

No top-three dynamic hotspot ranking or fix is asserted without that data.
The frozen compiler/kernel remain unchanged. Original job 1495 metadata is
historical; no restoration, full-symbol equality verdict or clean-commit
ratio exists here. The current mixed images are retained in place. All raw
runs, failures and missing observations remain available for this writeup;
there is no planned rebuild to complete its missing measurements.

The question is the compiled isolation image's cost against its own Native base.
This is a supporting measurement for M5. The latest completed application
cohort, on November 16, has ten individually pinned pairs with zero reported nginx request errors, successful
Redis parsing and SQLite integrity checks. Median throughput cost is 13.06%
for nginx, 9.99% for Redis SET, 9.47% for Redis GET and 1.90% for SQLite.
A broad near-native claim remains unestablished. Its results and limits are
in "Individually pinned isolation application pairs, November 16" below.
The separately completed November 17 process/syscall cohort records costs
of 1.129813 times Native for fork, 1.178533 for exec, 1.052593 for the
key-value workload and 1.016041 for initialized 64 KiB pread. Each cohort
keeps its own input identities; subsequent compiler body reductions and
image relinks do not change those measured ratios.

## Method

The historical repaired-image cohort uses kernel pin `0c66f6c822`, built and
booted by PERF job 882. Those historical cohorts use four vCPUs with a shared
host affinity set of CPUs 0-3 and 2 GiB
guest RAM, with the same static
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

SQLite was selected explicitly after PostgreSQL guest bootstrap failures. The
last PostgreSQL guest attempt in that cohort (851) stopped at a missing
`snowball_create.sql`, before extension loading. That bundle lacked the resource
and PL/pgSQL module. Subsequent shared-bundle packaging and real PostgreSQL
startup/integrity runs are recorded in `../realtime/analysis.md`; they do not
turn this SQLite cohort into a PostgreSQL comparison. These data do not measure
PostgreSQL, YCSB, shared-database contention or durable-storage throughput.

The current performance task additionally requires individual vCPU pinning.
The existing application runner offers `--pin-vcpus`, using the same QMP
thread-affinity helper as the real-time runner. Each arm retains its actual
vCPU/thread/host-CPU mapping. Workload commands and the default shared-affinity
mode stay unchanged. New pinned cohorts must identify that placement separately
from these historical shared-affinity observations; comparisons across them
cannot isolate a compiler change.

## Latest repaired-image cohort, 2026-11-14

The next attempt, job 967 on November 15, stopped during its tenth pair when
the installed Native image changed. Its nine complete pairs and all outliers
are retained in [applications-feature-results.csv](applications-feature-results.csv).
This incomplete cohort does not replace the last complete ten-pair reference
below. The unchanged protocol ran 02:52:30–03:24:18 UTC on the images installed
by restore 959; worker source was 626c18969a, kernel checkout 6b900161b7.

| Metric | Complete pairs | Median cost | Full range | Request-error pairs |
|---|---:|---:|---:|---:|
| nginx throughput | 9 | 1.127765 | 0.298135–1.697971 | 0 |
| nginx p99 | 9 | 1.018325 | 0.297237–3.078680 | 0 |
| Redis SET throughput | 9 | 1.064088 | 0.059134–1.130419 | 0 |
| Redis GET throughput | 9 | 1.031017 | 0.620539–1.098869 | 0 |
| Redis SET p99 | 9 | 1.093159 | 0.052038–1.195420 | 0 |
| Redis GET p99 | 9 | 1.015166 | 0.119112–1.344900 | 0 |
| SQLite updates | 9 | 1.022548 | 0.961813–1.040489 | 0 |

Both clocks report TSC before and after the completed arms. Raw command,
serial, output and image receipts remain under
`raw/attribution/20261115-restored-feature-preservation-applications/`.
CORE guest 971 overlapped at 03:09:16–03:09:37. CORE configuration build 974
started at 03:17:12 and replaced Native at 03:23:11, from 5,002,240 to
5,010,432 bytes; installed AOT stayed 6,329,344 bytes at 02:49:32.
The tenth Native arm reached the existing image-change error before its
metrics entered paired results. Its already collected AOT arm is retained,
without inventing a tenth pair. A queue pause of 974's wrapper did not stop
its separate-session build; the wrapper was resumed after detecting this.
These scheduling and image transitions preclude a quiet, complete comparison
and any isolated compiler-speedup attribution. Dependent execution witness
968 never ran; its replacement follows completion of the shared build.

[All 70 paired metric rows](applications-pause-results.csv) retain raw rates,
latencies and per-arm request error counters. Job 883 collected ten alternating
pairs without interruption, 17:17:21-17:45:41 UTC. These are uninstrumented
workload measurements; the QMP diagnostic runs are separate.

| Metric | Pairs | Median cost | Full range | Pairs with request errors |
|---|---:|---:|---:|---:|
| nginx.requests | 10 | 1.163699x | 1.102912-1.227221x | 0 |
| nginx.p99 | 10 | 1.016453x | 0.989770-1.050532x | 0 |
| redis.set | 10 | 1.045395x | 0.999648-1.093395x | 0 |
| redis.set.p99 | 10 | 1.069869x | 0.988996-1.176730x | 0 |
| redis.get | 10 | 1.046613x | 0.969367-1.162113x | 0 |
| redis.get.p99 | 10 | 1.100784x | 0.907720-2.100616x | 0 |
| sqlite.updates | 10 | 1.033560x | 1.012026-1.040956x | 0 |

All twenty guests and exports completed; all eighty SQLite integrity checks
returned `ok`. Measured and warmup request checks passed, including connect,
read, write, timeout and HTTP-status counters. Every clock readback was TSC.
A fresh independent reviewer reproduced every raw metric, ratio, median and
range, checked normalized QEMU commands and all recorded artifact attributes.
nginx throughput is lower in all ten pairs. The result supports modest cost on
Redis and SQLite and close nginx tail latency on this protocol; its nginx rate
cost and the absence of a prespecified equivalence margin leave broad M5
unestablished.

Production rebuild 882 ran 16:06:27-17:17:21 UTC, on kernel `0c66f6c822`.
Its candidate boot passed with the completion marker and no failure marks;
installation followed that boot. The installed compiled image is 6,255,616 bytes
(mtime_ns 1794676637119337428); Native is 5,006,336 bytes
(mtime_ns 1794671206446750563). Both images, all application inputs and the
workload launch stayed fixed throughout collection. The launch is byte-identical
to the retained cohort. All four vCPUs share host affinity set 0-3; no exclusive
physical cores or one-host-core-per-vCPU allocation is claimed. Concurrent queue
job 887 was a sleeping UTC gate, not an application or build; other host activity
and exclusivity remain unverified.

The final x86 disassembly contains six exact `f3 90` PAUSE instructions in both
Native and compiled `queued_spin_lock_slowpath`. Their body sizes are 453 and
769 bytes. Across the standard body comparison, missing PAUSE deficits fell from
342 instructions in 282 entries (244 functions) to two instructions in two
entries. The remaining entries are `arch_freq_get_on_cpu` and
`flush_tlb_mm_range`, one each. Their source and assembly IR each retain one hint;
optimization removes it with a CPU-feature-disabled branch. Captured APERFMPERF
(feature 124) and INVLPGB (419) are both zero: the frequency query takes its
fallback, while global-ASID broadcast/transition paths are disabled. The Native
body still contains those unreachable loops. These two static deficits do not
identify further source-hint loss. The stage and disassembly evidence is retained
in `bodies/remaining-pauses.json` under this cohort. This is a generic repair,
not a replacement of the profiled function. Body counts alone do not prove
whole-kernel semantic equivalence or per-instruction timing.

Raw roots under `/workspaces/store/trees/edit-loop-native/raw/attribution/`:
`20261114-q5-pause-v1/bodies/` retains the body report and exact qspinlock
disassemblies; `20261114-q5-pause-v1-applications/` retains the twenty exports,
input records, CSV, summary and independent `result-review.md`. The boot receipt
is `raw/aot-candidate-boot/candidate-boot.json`, mtime 17:17:20.628563 UTC.
The request revision was `ab4e391acf`; the pipeline builds the recorded checkout
HEAD rather than checking out that revision. The PAUSE compiler changes were
already present before the rebuild began.

These new and retained measurements are separate cohorts. Native's kernel and
artifact changed between them, so their difference does not isolate a PAUSE-only
causal speedup. Matching post-repair QMP profile 899 now records 908/2,400 Native samples
(37.83%) and 747/2,400 compiled samples (31.13%) in the lock-wait body. Every
counted address is within its actual ELF function extent. The earlier profile
868 recorded 39.21% and 96.42%. Both use four vCPUs, host affinity 0-3,
five-second warmup, 120-second wrk workload and 600 snapshots at 100 ms.
These observations support removal of the excessive spin-wait concentration;
they remain instrumented diagnostics, separate from the ten paired timings.
Raw profile: `raw/attribution/20261114-nginx-pause-attribution/`, including
`qspin-comparison.json`.

## Retained pre-repair cohort

This cohort used kernel `23fc2d8d2d` and CORE image job 847.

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

### Retained collection and verification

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

Job 966 repeated the existing diagnostic with three upstream LLVM greedy
allocator settings on the restored source: split mode `size`, split mode
`speed`, and eviction interference cutoff 64. All 165 compilations completed.
For each variant, all 33 definitions have machine inputs identical to their
source-ABI reference before allocation. The reference has 63 frame stores and
76 loads; both split modes retain 63/76, while the wider eviction search gives
62/76. Its sole store difference is `shmem_get_folio_gfp`, 14 to 13 stores,
with 49 loads in both outputs. This is a generic allocator diagnostic;
no function-specific production setting or compiler default was changed.

[Per-definition rows](register-heuristics.csv) retain options, input equality,
completion status and frame traffic. Compile times include parallel contention
and support no compile-speed claim. Frame accesses include ordinary locals;
one fewer static store establishes neither equivalent execution nor an
application gain. The separate debug-stripped control still has only twelve
input-equal definitions and equal 2/2 traffic. Raw MIR and summaries stay at
`raw/attribution/20261115-restored-greedy-allocation/register-pressure/`.

On November 16, diagnostic 1136 adds upstream deferred spilling and local
reassignment to this same retained-input search (source ccb8482789, integrated
as 8cecd78f32). All 231 compilations complete in the 2.45-second queue trial;
each of the five allocator variants has 33 machine inputs identical to its
source-ABI reference before allocation. Deferred spilling and local
reassignment each retain all 63 stores and 76 loads. Both split modes also
retain 63/76; wider eviction remains 62/76, with the same single-definition
store difference. The debug-stripped control still has only twelve equal
inputs and equal 2/2 accesses. [All per-definition rows](register-heuristics-20261116.csv)
retain failures, exact options and the equality comparison. Raw MIR and summary:
TREE/raw/attribution/20261116-retained-allocation-search/register-pressure/.
These are retained compiler-input observations, not a fresh source call graph,
an emitted production change or guest execution. The option search supplies
no useful additional frame-traffic reduction; production defaults stay as
they are. An isolated static store change remains insufficient evidence for
a new full-image build or an application speedup.

Diagnostic 1139 then separates frame objects already present before greedy
allocation from object IDs first present after virtual-register rewriting.
Its actual parent is 0ca062ab06 (the request used symbolic REV=HEAD); all 231
compilations complete. Source-ABI's 63 stores / 76 loads comprise 29 stores /
74 loads to 26 introduced objects and 34 stores / 2 loads to original objects.
Wider eviction changes the introduced totals to 25 objects / 28 stores /
74 loads; the other allocator options retain 26 / 29 / 74. These pass-boundary
IDs provide stronger attribution than calling every frame access a spill,
without assigning a dynamic cost or asserting that every newly seen object
has one particular compiler purpose. [All rows](register-frame-objects-20261116.csv)
retain both measures; raw is
TREE/raw/attribution/20261116-allocation-object-traffic/register-pressure/.

| Source-ABI definition | All frame stores / loads | Introduced objects | Introduced-object stores / loads |
| --- | ---: | ---: | ---: |
| shmem_get_folio_gfp | 14 / 49 | 13 | 13 / 49 |
| shmem_file_read_iter | 9 / 13 | 7 | 7 / 12 |
| iov_iter_zero | 14 / 7 | 3 | 6 / 7 |
| bsearch | 2 / 2 | 2 | 2 / 2 |
| vfs_read | 14 / 5 | 1 | 1 / 4 |

These five rows account for all introduced objects in this retained selection;
the comparison remains generic across every selected definition. In particular,
vfs_read's fourteen MIR frame stores do not establish fourteen allocator spills.
The current image's x86 frame counts additionally include ABI saves and occur
after later passes. Their extra stores cannot all be assigned to register
allocation. The next compiler work should address call-live state and actual
introduced-slot traffic, preserving source locals and call/recovery contracts,
rather than applying more unchanged greedy options or folding a small return
leaf class.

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

The implemented repair retains each MC-validated PAUSE through the existing
compiler_barrier hint payload 2, preserving the compiler memory clobber. It changes
no descriptor, native-sequence lowering, runtime check or verifier rule. Fixed controls 873/874 match all 38 expected outcomes (18 verified, 20 rejected).
Control 876 preserves zero, one and two hints in generic fixtures and all six hints
in the retained slowpath source definition, using the exact existing binding in
each call. Independent review found no implementation blocker. Queued control 880 also compiles the retained definition through the full BPF
backend: `units/0_2910/result.json` records `stage: compiled` with an empty error,
and the object retains six hint-prefixed calls to the existing descriptor 71174.
Production job 882 and paired job 883 now establish final instruction preservation
and current Native-relative performance as reported above. A matching post-repair
RIP profile is complete in job 899; its bounded-address counts are reported above.

The read-only address census in job 901 scans 34,644 retained unit objects. It
finds 13,431 adjacent address/self-load pairs, including 108 whose load is a
direct branch target. The remaining 13,323 have symbolic relocations; one is weak.
This is an upper bound for a possible ordinary-symbol RIP-relative load fold,
not a count of admissible rewrites or measured speedups. Indirect/recovery targets,
weak/GOT semantics and exported instruction coordinates still require analysis.
Raw: `raw/attribution/20261114-post-pause-address/address-candidates/address-folding.json`.
No such JIT change was made for the reported performance cohort.

## Boot-feature fidelity controls completed, 2026-11-15

Job 928 completed at actual revision 805a46bd00, kernel 0c66f6c822, following
the failed auxiliary fixtures in jobs 920 and 923. Production change
593c46b0e6 preserves boot alternatives and original auxiliary feature tests
instead of choosing one captured feature vector at compile time. Fixture
follow-ups 0dea10f31c and 805a46bd00 use the production symbol-immediate
operand and a non-preemptible global with non-PIC/non-PIE host compilation.

The existing section and alternative host controls pass in 13 seconds,
including original auxiliary execution for actual feature-byte values across
all captured vectors. The actual `switch_mm_irqs_off` source unit 0_4606
compiles in 10 seconds. Its program.o contains four auxiliary NativeSequence
records retaining `boot_cpu_data` relocations and two 14-byte alternative
records each, plus two further sequences retaining the `write_ibpb`
alternative. These are real generated object records, not a host fixture
standing in for production input.

The fixed source controls finish in 280 seconds with all 38 verdicts equal
to their expectations. [feature-controls.csv](feature-controls.csv) records
the steps. Raw logs are in
`raw/steps-perf-boot-features-controls3-20261114/`, and the fixed sample's raw
receipt is `raw/verified-source-controls-20261114T200907Z/receipt.json`.

This establishes host pre-patch execution and source-to-object preservation.
It does not establish repaired AOT boot fidelity or a performance improvement.
The sole image is currently in CORE's network-configuration window (891),
followed by isolation restoration (892). A matching image boot with runtime
CPU features disabled remains necessary; no second image is produced here.
The published ten-pair ratios stay nginx throughput cost 1.163699, Redis
SET 1.045395 and GET 1.046613, and SQLite 1.033560 until a new matched cohort
runs. They cannot be attributed to this feature-preservation change.

## Source PIC address repair after an observed early boot failure

The question is whether preserving the original CPU-feature test also preserves
its addressing mode. The network candidate built by job 891 did not reach
userspace. Its current serial transcript contains only 293 bytes of firmware
output. The old packed export record in that reused directory describes the
previous 17:17 boot, not this attempt. The fresh export receipt records QEMU
exit zero and an incomplete guest. Exit status alone is not a boot result.

Jobs 957 and 958 booted that same candidate in place, with four KVM vCPUs and
2 GiB RAM. They neither rebuilt nor copied an image. Job 958 used the existing
shared guest runner and QMP client, adding `-no-shutdown` so the stopped CPUs
could be inspected before QEMU exited. It observed `running` then `shutdown`
after 0.555 s. CPU 0 stopped at physical RIP `0x03004de9`, with
`CR2=0xffffffff82cfdd32`; the other three CPUs remained halted in firmware.

The RIP maps through the early physical alias to
`0xffffffff83004de9`, `.__bpf_native___pi___startup_64_2_3`, in the candidate's
`.altinstr_aux`. Its instruction is an absolute `testb` of
`boot_cpu_data+0x72`, precisely the observed CR2 address. Native's corresponding
startup auxiliary instruction is RIP-relative. Linux compiles its startup C
with `-fPIC` because it executes before virtual kernel addresses are available.
The NativeSequence formatter had printed the symbolic `%a` operand as an
absolute address, exposing this failure once the original auxiliary test was
retained instead of folded away.

The generic repair follows the
[LLVM 18 x86 address-operand printer](https://github.com/llvm/llvm-project/blob/llvmorg-18.1.3/llvm/lib/Target/X86/X86AsmPrinter.cpp#L658):
an AT&T global address operand in a source PIC module retains RIP-relative
addressing. Numeric and non-PIC operands keep their existing form. There is
no function-name exception, verifier-driven rewrite or new call-path check.
The production change is 3cc1e65de6 (original local commit 110337ff66).

| Evidence | Result |
|---|---|
| 958, actual KVM stopped CPUs | Shutdown before userspace; fault address matches absolute auxiliary access |
| 962, existing alternative helper | PIC/non-PIC embedded relocation types and addends match Native x86; host feature-byte 0/128 behavior retained for all captured vectors |
| 962, fixed source controls | All 38 actual verdicts equal expectations, 46 s |
| 963, actual startup source unit 2_21604 | Compiled in 13 s; embedded `__pi_boot_cpu_data` relocation is PC32, offset 2, addend 109 |

The last row matches the Native object exactly: address offset 114 minus the
five-byte PC-relative correction. Source flags determine addressing; no
verification result participates. The helper was extended in place, keeping
the existing test count. Initial fixture attempts 960/961 failed respectively
at a missing BPF retargeting step and an unhandled Native local data alias;
both failures and their forward fixes remain recorded.

The observed candidate was built on kernel 0c66f6c822; the protocol commits
and later source controls used main's new pin 3c5d10e7f4. Their distinction is
retained in [feature-controls.csv](feature-controls.csv). Controls ran at
e562fb09ae, before shared history rebased the source/test commits; the repaired
source was pushed by this workstream after the fixed sample passed. Peer integration
had already published the committed chain while that sample was running.

Raw CPU/serial records and small before/Native disassemblies stay at
`raw/attribution/20261115-network-stopped-boot/boot/`; source controls stay at
`raw/verified-source-controls-20261115T012807Z/`. This finishes diagnosis and
focused source/object validation. CORE's one isolation restore, job 959, owns
the full image build and subsequent boot. Repaired boot and runtime
CPU-feature-disabled application controls completed in jobs 959, 964 and 965.
Restore 959 passed its complete boot marker
with zero failure markers and installed the single 6,329,344-byte AOT image.
The feature-disabled network controls both passed, as detailed in the
[readiness results](../driver-upgrade/analysis.md). This confirms a working
repaired image, rather than isolating the PIC repair from every other shared
change. The next paired attempt is the incomplete cohort recorded above;
the last complete ratios stay the reference.

## Source Kernel address model: focused emission result

The first address-formation change carries LLVM's source `CodeModel::Kernel`
through the existing census packager as a function BTF declaration tag. The
existing x86 AOT emitter then uses fixed-width RIP-relative LEA for ordinary
symbolic addresses in that source model. The model places code and ordinary
symbols within the negative 2 GiB; the emitted PC32 relocation binds at final
link placement. Numeric literals, explicit operand relocations and non-PIC
weak references retain their existing encoders. No verifier fact rewrites code,
no load is combined, and all BPF instruction/branch coordinates remain intact.

The compiler change is b1b6b4b2b1; the JIT change is kernel d594dde63a.
Kernel 297ba11e35 merged that change with KOPS' already published verifier
source. Job 978 passed the existing packaging test's three Small/Kernel/PIC
cases, including a second packaging pass and emitted BTF tags. Job 977 had
failed before running tests because the system Python lacked the installed
pytest package; the existing Workspace Python user base resolved that runner
error without installing anything.

Job 979 ran the unchanged fixed source sample: all 38 actual verdicts matched
expectations. Although requested with `MAKEFLAGS=--assume-old=native`, its
actual dependency chain rebuilt Native. The dry-run had printed that recipe;
treating it as suppressed was an invocation interpretation error. The control
therefore used the actual updated 5,010,432-byte Native image installed at
03:36:31, on source 297ba11e35. It is not an old-base comparison. CORE was
notified about that update while its full build continued.

Job 981 then used the shared exporter in a real KVM guest, with four source
fixtures prepared in parallel and the current installed Native kernel:

| Source property | Symbol | ELF relocation / addend | Executable text bytes |
|---|---|---|---:|
| Small, non-PIC | schedule | R_X86_64_64 / 0 | 49 |
| Kernel, non-PIC | schedule | R_X86_64_PC32 / -4 | 46 |
| Small, PIC | schedule | R_X86_64_PC32 / -4 | 46 |
| Literal integer | 0x123456789abcdef0 | none | 49 |

[Machine-readable results](address-models.csv) retain each arm. All four
normal loads were verified; the image exporter subsequently exports its
trusted execution copies, whose recorded tier is retained separately.
No exported body was called by this diagnostic. The three-byte difference
demonstrates address materialization, not fewer loads, instruction-count
reduction, whole-image shrinkage or application speedup. Weak/GOT behavior
was not exercised by this cohort.

The first fixture attempt, job 980, used `jiffies_64`; its three symbolic
objects failed the loader's BTF lookup with -2, before program load or AOT
emission. Only its literal arm exported successfully. That failed data-symbol
binding remains unresolved and recorded; switching the fixture to a resident
function symbol supplies an address-encoding control, not a fix or proof of
that data-symbol path. Raw compiler commands, logs, inputs, load tiers and ELF
objects remain under `raw/attribution/20261115-kernel-address-{current,function}/address-models/`.

The kernel push first encountered KOPS' new published 9fef5c8596. Its disjoint
verifier changes were merged in place as eb9a14fb73, preserving both histories;
the JIT and packaging paths are unchanged from the focused controls. The kernel
was then pushed before this workstream's parent update. The sample above establishes
297ba11e35, not a rerun of KOPS' later verifier change. Normal post-build
controls and another export were queued as 983 after CORE's retry 982.
974 failed in source extraction; 982 then failed compiling KOPS' new
reference to the absent `bpf_reg_state.off` member. Dependents 975/976 and
983/984 never ran. CORE owns that live verifier repair before another full
build and its post-build controls. Peer pushes
had already published the earlier parent compiler chain before sample 979;
that earlier publication must not be described as control-before-push. The
next application measurements require a stable completed Native/AOT pair.

## Native-frame probe-load baseline, November 15

The question is whether the live x86 JIT retains address-window work that
the compiled kernel's own Native body lacks. Job 1014 runs the existing
native_sequence_kvm fidelity controller against the installed isolation
Native image (kernel checkout 6768d7f827). It uses the single persistent
module build and base, with no new image or Source compilation. The prior
complete application timing ratios remain the reference; this is execution
and code-size evidence only.

| Probe mode | Width | JIT bytes | Valid inputs | Guard-page inputs | Mismatches |
| --- | --- | --- | --- | --- | --- |
| zero extension | 1 | 66 | 1024 | 1024 | 0 |
| zero extension | 2 | 66 | 1024 | 1024 | 0 |
| zero extension | 4 | 65 | 1024 | 1024 | 0 |
| zero extension | 8 | 65 | 1024 | 1024 | 0 |
| sign extension | 1 | 66 | 1024 | 1024 | 0 |
| sign extension | 2 | 66 | 1024 | 1024 | 0 |
| sign extension | 4 | 65 | 1024 | 1024 | 0 |

All seven loads are normally verified, retain one probe-load exception
entry and use extended argument register 12 as the destination. The
existing controller compares the result, callee-saved registers, memory
and IRQ state with the Native no-fault oracle. All 14,336 calls match.
The unchanged source-form fidelity comparisons and frame-budget controls
also pass. Raw is TREE/raw/kops-fidelity-perf-probe-before-20261115/run;
the probe and frame lines are retained alongside the existing source-form
extract in probe-guards.csv.

Source inspection locates the inherited VSYSCALL/TASK_SIZE range tests in
arch/x86/net/bpf_jit_comp.c's PROBE_MEM and PROBE_MEMSX lowering, including
for native_frame. The proposed generic change omits that address guard for
Native-frame compiled kernel functions, preserves the actual load and
EX_TYPE_BPF recovery entry, and keeps stock BPF guards unchanged. This
uses no verifier facts to rewrite code. The existing guard's skip-load
jump must only be patched when it was emitted; start_of_ldx must identify
the load in both paths. No JIT code change is made in this baseline.

This fixture observes high kernel addresses and an unmapped guard page; it
does not establish arbitrary user/vsyscall-address equivalence or a timing
gain. Before implementation, the shared Source/image writer 1012 must
finish and the sole kernel checkout must align with its current parent pin.
The fixed source sample, this execution fixture and focused body comparison
follow a committed change; paired workloads follow a stable image. CORE
received the file ownership and rebuild-order note in coordination.md.

## Failed-object continuation, 2026-11-16

Question: can one bad live-load object retain its own definition and errno
without stopping the rest of a batch? The motivating isolation run stopped
at `object-0_1009.o` with EINVAL and left twelve later objects unattempted.
This repair changes no measurement definition, benchmark, tier policy or
kernel load decision. CORE continues the BTF-id EINVAL and EFAULT repairs.

Setup: job 1115, actual shared HEAD `bbcc2c3779`, the installed minimal
configuration's Native base (Linux 7.1.8+, four vCPUs, 2 GiB), production
image-link rebuilt in the current shared toolchain, and the existing observer
module rebuilt against the one shared kernel SDK. One focused KVM test
loads a malformed ELF, a valid object, an unresolved external symbol, then
another valid object; a second invocation in the same guest uses only the
two bad objects. No image, base or kernel build was produced. The request's
REV accidentally names an unknown abbreviation; pipeline_run explicitly
records actual HEAD above and builds it. This is not an isolated-kernel
comparison. Job 1114 failed before any guest because the old tree-local
Ninja cache still named the removed pipeline checkout; follow-up bbcc2c3779
uses the current shared toolchain instead. Both job logs remain.

| Invocation | Failed objects | Loaded programs | Published / restored entries | Exit | Result |
| --- | ---: | ---: | ---: | ---: | --- |
| Mixed batch | 2 | 2 | 2 / 2 | 1 | Passed |
| All failed | 2 | 0 | 0 / 0 | 1 | Passed |

The failed definitions retain object names and load errors -4001 (libbpf
invalid ELF) and -2 (missing external symbol), program ID zero and no
publication claim. Healthy definitions both have program IDs and successful
publication/restoration receipts. The probe reads `308,411,1` while replaced
and `8,11,1` before and after. All-failed skips publication and its workload.
The focused test passed in 19.79 seconds; load-continuation.csv holds the
extract and raw remains under its recorded tree path, with the queue logs.

Limits: two deliberate loader failures establish continuation and real
sibling execution, not a cure for the motivating BTF-id mismatch, an
isolation-image result, whole-image coverage or a performance improvement.
The batch still exits unsuccessfully when an object failed. Per-definition
receipts preserve the successful siblings separately from that batch status.

## KOperation identity across Native and AOT BTF, November 16

Question: can the same component prepared with Native's operation ordinals
load correctly on an AOT image whose BTF assigns different ordinals? The
05:52 audit's finding 3 and CORE's 05:05 notes identify the motivating
EINVAL/EFAULT class. The earlier cross-Workspace diagnosis is retained in
coordination.md, lines 103 onward. This item fixes symbolic load relocation;
it changes no benchmark, measurement definition, verifier rule or operation
semantics, and adds no instruction to the kernel call path.

The compiler now retains its existing operation-name table as nonallocated
.BPF.koperations records, using the existing native-record emitter. When the
production --koperation-bindings preparation changes IDs, that table changes
with the actual calls. The shared image_link prepare-load callback resolves
those names against the running kernel's BTF. It changes each KOperation
call's immediate and the descriptor-declared ID portion of its preceding
sidecar payload, preserving other payload bits. The descriptor tag index is
built once per process; a clone does not relocate already translated bytes
again. The same code serves image_export through its existing shared include.

Setup: one focused guest test, four vCPUs and 2 GiB per guest, with the two
installed images booted in parallel. A compiler_barrier fixture has two calls
using the existing payload-ID codecs at bit 0 and bit 8, with non-ID bits kept
in the second payload. The object is stripped/packed through the production
image preparer before loading. A second object removes only the symbolic
section. Actual BPF test-run and clone test-run both return 17. These are
mechanism diagnostics on the currently installed images, not a performance
pair or an assertion that they share one configuration: Native has already
been restored toward isolation while the installed AOT still belongs to the
previous minimal configuration.

| Job / preparation | Running image | Prepared ID | Resolved ID | Load without names | Named load / execute / clone |
| --- | --- | ---: | ---: | ---: | --- |
| 1122, foreign-ID fixture | Native | 1 | 71262 | -22 | Pass / 17 / 17 |
| 1122, foreign-ID fixture | AOT | 1 | 36760 | -22 | Pass / 17 / 17 |
| 1124, production Native preparation | Native | 71262 | 71262 | 0 | Pass / 17 / 17 |
| 1124, production Native preparation | AOT | 71262 | 36760 | -22 | Pass / 17 / 17 |

Job 1122 passed in 6.38 seconds at parent 3d7f1fb8b5. The strengthened same
test in 1124 passes in 5.97 seconds at 639a1d2642 after obtaining the real
Native ID and payload codecs through koperation-ids and re-emitting via
--koperation-bindings. It checks both call immediates and both payloads
before execution, then exercises the clone callback. Removing names preserves
the working Native load and reproduces EINVAL on AOT. The tracked CSV records
these fixture results; all raw guest output and queue logs remain at the
listed paths. These are test fixtures, not kernel coverage numbers.

Earlier failed attempts are retained: 1121 stopped before a guest because
the fixture did not identify its raw bytes as structured BPF operations;
3d7f1fb8b5 supplies the existing operation attribute. The first strengthened
attempt, 1123, stopped before a guest on a missing csv import, supplied by
639a1d2642. No execution success is inferred from either failed attempt.

Limits and conclusion: this demonstrates real cross-image operation-ID
rebinding, both sampled payload codecs, packing retention, execution and
clone behavior. It does not establish whole-image publication, every operation
recipe or the measured live-replaceable total. Old objects that never retained
symbolic identities cannot recover names from numeric IDs alone and retain
the original load path; refresh them through the corrected existing compiler
before cross-image publication. CORE received that integration requirement.
No kernel image rebuild is required solely to add this object metadata.

The requested producer 1109 had already started at 06:43:57 with recorded
REV 0dd408a9a0, so its request was not relabelled. It failed at 06:53:47 with
status 137: the queue had reduced its declared 40 GiB to an effective 11 GiB
at startup, and recorded aggregate PSS 11,813,038,080 bytes exceeding its
11,811,160,064-byte budget during Source extraction. The failed request,
receipt, phase log and memory log remain. With 55 GiB available, one
incremental retry 1125 was submitted on the same tree, config boot targets,
JOBS=24 and current fix commit, with 40 GiB; its start record confirms the
full 40 GiB budget. No output was deleted and no second tree/image/base was
created. CORE was told not to submit a duplicate producer. The old dependent
readers have no worker logs and their dependency-failed statuses are retained;
replacement readers 1126–1130 follow 1125. Isolation performance remains
pending a successful restored image and those actual paired runs.

## Individually pinned isolation application pairs, November 16

Question: what does the restored isolation configuration's compiled image cost
against its own Native base with the generic symbolic address-load fold?
This measures the current pair; it does not isolate that fold's causal gain.

Setup: producer 1125 completed the incremental isolation build and boot at
08:29:49 UTC, kernel 8630c440b1, initial parent 639a1d2642. Reader 1130 ran
09:00:03–09:28:12, actual parent 037917dc40 and the same kernel. Its scalar
export/execution controls passed in nine seconds, the existing production
special-instruction comparison completed in 24 seconds, and the application
cohort completed in 1,655 seconds. The controls retain all fourteen original
distinct-register leaves separately from fourteen explicitly coalesced fixtures
and four address/literal controls. All 32 exported variants execute successfully
over the original 256 patterns; their receipt identifies trusted loads, not
ordinary verifier admission. The existing body comparison retains special
instruction differences; a successful comparison command does not establish
semantic equivalence or attribute elapsed time to any instruction.

All twenty application arms use four vCPUs and 2 GiB. The shared pinning helper
records vCPU 0→host CPU 0, 1→1, 2→2 and 3→3 for every arm. All clocks report TSC
before and after. All ten Native arms record 5,014,528-byte images with mtime
1794811815907201255; all ten compiled arms record 6,566,912-byte images with
mtime 1794817713816019509. The runner checks installed image and application
inputs before and after each guest. Launch commands, counts, versions and
SQLite selection remain those of the Method above. Clients and servers share
the same four vCPUs; the data remains on tmpfs.

| Metric | Pairs | Median cost ratio | Full observed range |
| --- | ---: | ---: | ---: |
| nginx throughput | 10 | 1.130637 | 1.116313–1.158279 |
| nginx p99 | 10 | 1.028986 | 1.011429–1.068966 |
| Redis SET throughput | 10 | 1.099860 | 1.064337–1.199893 |
| Redis GET throughput | 10 | 1.094718 | 0.999871–1.138269 |
| Redis SET p99 | 10 | 1.135667 | 1.012214–1.225352 |
| Redis GET p99 | 10 | 1.204196 | 1.072153–1.295974 |
| SQLite updates | 10 | 1.018964 | 1.012387–1.066641 |

Rates use Native/compiled; p99 uses compiled/Native. Each statistic is over
individual alternating pairs. All 70 metric rows, raw rates and per-arm error
fields are in [applications-symbol-load-results.csv](applications-symbol-load-results.csv).
No pair or reversal is excluded. All nginx socket/timeout/HTTP counters are zero;
Redis readiness and its existing error parser pass. Four SQLite integrity
responses are “ok” in each of the twenty arms. The summary's zero request-error
pairs for Redis/SQLite are default empty error fields, not an independent
per-request error counter for those applications.

The node's 06:07:03 UTC OOM during the external CI runner move precedes this
entire cohort; its failed guest, if identified, must be rerun unchanged.
The cluster maintainer says CI runners had left phobos-vt. This collection
does not establish exclusive host CPU access and has no application-arm host
contention observer. Individual pinning and changed host exposure distinguish
it from the November 14/15 shared-affinity cohorts. Their numerical difference
does not isolate a compiler gain. No matched prior image is retained, under
the one-image/one-base rule.

Conclusion: the current compiled image remains slower on the median of all
four throughput workloads, with nginx's 13.06% cost the largest median.
The fold's sampled encoding/execution controls pass; its isolated application
benefit remains unmeasured. These data establish neither a per-file/per-process
specialization beating Native nor a live mid-run application transaction.
The original process/syscall pairs completed separately as 1132, with
individual vCPU placement and the original counts, as recorded below. Fork
retains its existing RIP sampler and is labelled instrumented; syscall arms
are separate.

Raw roots under /workspaces/store/trees/edit-loop-native:
- raw/attribution/20261116-symbol-load-optimization/{address-loads,bodies}
- raw/attribution/20261116-symbol-load-optimization-applications
- raw/steps-usecase-symbol-load-proof-after-1125-20261116

Job receipt: /workspaces/store/queue/job-1130/trials/1794812428381887803/receipt.json.
All raw, prior failed jobs and historical results remain. The six coverage
definitions, benchmark setup, paper, design and case-study list are unchanged.

## Individually pinned process and syscall pairs, November 16

Question: what remains of the isolation image's process and syscall cost
against its own Native after the installed generic compiler/JIT repairs?

Setup: job 1132 ran 09:28:12–09:42:02 UTC, actual parent 12ab4aba6b /
kernel 8630c440b1, original perf-pairs target and iteration counts. Twenty
fork guests and twenty syscall guests each have four vCPUs and 2 GiB.
All forty pinning receipts report 0→0, 1→1, 2→2, 3→3. The shared helper requests
placement from the first serial callback during guest boot; this
exercises the placement plumbing in real KVM rather than a mocked observer.

Both cohort manifests' initial Native/AOT image sizes and nanosecond mtimes
agree with the observed final installed states: 5,014,528 /
1794811815907201255 and 6,566,912 / 1794817713816019509. These runners record
initial manifests, not the application's per-arm before/after image checks.
No image replacement is observed during this job. Unlike the application and
real-time runners, these launches do not record per-arm clocksource values.
Both remain actual Native versus compiled boots on the restored isolation pair.

Fork runs 300,000 empty subshell forks per arm. Its original QMP RIP sampler
is still active, so the resulting timings are instrumented diagnostics.
The repaired wrapper reads count/start/end from the same raw elapsed.gz that
the attribution runner uses, avoiding the stale human-text token offset.
The ten-pair median cost is 1.147336, range 1.123517–1.182540. The arm medians
are 80.866667 us Native and 92.650000 us compiled. These arm medians'
difference is not the median of paired differences.
[All fork pairs](fork-pairs-20261116.csv) retain order and per-arm values.

The syscall driver runs the same retained binaries and modes in alternating
boot order; these arms have no RIP sampler. Each key-value guest repeats
its original workload five times and uses the within-guest median, retaining
the full per-repeat raw values. The table reports medians and full ranges of
ten individual compiled/Native pair ratios.

| Mode | Native arm median, ns | Compiled arm median, ns | Paired median ratio | Full paired range |
| --- | ---: | ---: | ---: | ---: |
| getpid | 79.616750 | 82.495723 | 1.036628 | 0.628097–2.520351 |
| mmap | 184594.153475 | 202176.384700 | 1.097975 | 1.015608–1.250902 |
| exec | 313822.843750 | 246882.533500 | 1.047455 | 0.389064–2.092382 |
| 64 KiB pread | 2633.457485 | 2675.860075 | 1.018351 | 0.507196–1.115161 |
| write | 127.462608 | 119.615545 | 1.110157 | 0.557283–1.338771 |
| pipe | 373.756230 | 385.472740 | 1.031409 | 0.524449–1.049910 |
| socket | 673.953990 | 807.555350 | 1.173197 | 0.590407–1.214847 |
| key-value request | 9052.975150 | 9364.694225 | 1.041658 | 0.203749–1.888391 |
| file-write | 181.865860 | 209.615704 | 1.137943 | 0.645968–1.636833 |
| file-stat | 406.755141 | 509.347913 | 1.251662 | 1.149319–1.465362 |
| file-fault | 1255.064338 | 1570.878676 | 1.146947 | 0.047814–1.852765 |

[All 110 syscall pairs](syscall-pairs-20261116.csv) and
[the exact summary](syscall-summary-20261116.csv) keep the ratio of arm medians
separately from the median of paired ratios. Their difference matters: exec's
ratio of arm medians is 0.786694 while its median paired ratio is 1.047455.
Neither statistic can silently replace the other. No pair, reversal or
high-cost observation is discarded. The 64 KiB pread mode includes much more
copy work than the old 64-byte workload and cannot refresh its specialization
threshold or establish a 64-byte latency gain.

Host exposure limits: the static body scan on CPUs 4–23 completed at 09:34:35,
during fork collection. Fork's last arm completes by 09:38:19.938. CONFIGS
job 1133 starts config/boot at 09:38:26, overlapping syscall collection in
the separate heavy group while this job runs in the two-slot kvm group.
Its config stage lasts eleven seconds and the native-reader LLVM pass remains
active at this reader's completion; boot.log identifies that exact pass.
The 1133 receipt subsequently records Killed at 09:43:10, after this reader
finished. Installed image observations stay unchanged. The real artifact
dependency was communicated to CONFIGS and CORE; USECASE paused or killed
no process. These arms have no per-arm host scheduler
observer, and the broad ranges cannot distinguish host contention, guest
scheduling and workload-level variation. This is not a quiet-host or causal
old-versus-new compiler comparison.

Conclusion: all paired median ratios in this cohort exceed one. Fork's
instrumented median remains about 14.7% above Native and file-stat's paired
median about 25.2%; the broad exec and key-value ranges limit their precision.
The current image still needs generic body-traffic work before a broad
near-native claim. The data establish no positive per-file/per-process live
specialization and no hard real-time bound. Original workload settings,
historical figures and the six coverage definitions remain unchanged.

Raw roots: TREE/raw/attribution/20261116-isolation-pinned-process-costs-fork
and TREE/raw/attribution/20261116-isolation-pinned-process-costs-syscalls.
Step log: TREE/raw/steps-usecase-pinned-process-costs-20261116.
Receipt: /workspaces/store/queue/job-1132/trials/1794820638152472215/receipt.json.

## Declared KOperation register preservation, November 16

Question: can the shared compiler retain registers that an instruction's
declared invocation contract preserves, including mixed preserved/clobbered
arguments, without taking emission decisions from a verifier outcome?

Implementation 01c84c8d6d imports function-level
bpf_kop_preserved_regs:<integer mask> BTF tags on registered operation FUNCs.
Bit N declares preservation of BPF rN. Operation-name/mask metadata survives
numeric BTF rebinding. Multiple declarations intersect, argument-level tags
are ignored, and missing declarations retain the existing clobbers. This is
a declared native invocation contract; the compiler reads neither the
verifier-only proof_helper_preserve_mask nor admission results.

The existing emitter retains fixed inputs for preserved argument registers
and tied outputs for clobbered arguments, numbering those outputs independently
of argument position. Only declared scratch clobbers are omitted; result r0
remains an output and the memory clobber remains. The empty-source-footprint
wrapper handles either scalar or aggregate results. No function-name selection
list, runtime check or verifier change is added.

Setup: the existing binding/export/execution test is extended; no extra host
unit-test node or private pipeline is introduced. It appends synthetic tags
to a BTF fixture derived from the running Native's BTF, without modifying
the installed kernel/BTF. TZCNT's existing explicit proof retains r1/r4/r5
and uses r2/r3 as scratch; its native recipe retains those inputs. Two
function-level masks (50 and 62) intersect to 50; a parameter tag with zero
mask does not override them. A separate three-input metadata fixture retains
r2 while r1/r3 remain tied outputs, checking output numbering and LLVM IR
validity. That model is not a registered kernel operation or an execution
claim.

The real test keeps the original Native-prepared name rebinding/private import
scenario (root TZCNT and provider SFENCE have the same initial numeric ID).
The root additionally keeps a changing scalar argument live across TZCNT.
Its exported machine bytes and the matching Native C function execute in
the same KVM guest over 256 nonzero values. The Native kernel remains the
installed isolation base, kernel 8630c440b1; its proof-helper behavior is not
will's newer fa4c32bac kernel. No image or base was built.

| Job / actual parent | Focused result | Export | Native / exported execution |
| --- | --- | --- | --- |
| 1142 / 01c84c8d6d | Skipped: wrong exporter build target left an empty variable | Not run | Not run |
| 1143 / 0b089c272c | One existing test passed, 44.86 s | Trusted, rc 0 | 0 / 0, 256 inputs |
| 1144 / 22310caf12 | One existing test passed, 49.52 s, with own-body control | Trusted, rc 0 | 0 / 0, 256 inputs |

Job 1142's queue receipt says Success because pytest skipped after the
command-substitution build failed on nonexistent target image-export.
It is not validation evidence. Follow-up 0b089c272c uses the retained shared
inputs/exporter/image_export target directly, so build failure propagates
before testing and the driver variable has its concrete path. Failed raw
and the skip output remain in [register-contract-results.csv](register-contract-results.csv).
Job 1144's request used symbolic REV=HEAD; its worker records actual committed
22310caf12. This result uses the worker identity, not an immutable requested
revision claim.

The equal-source fixture comparison uses the same constructor, source and
backend before census/import/export, with only the declared contract present
or absent. Both compile in parallel through the shared codegen:

| Fixture contract | BPF slots | BPF instructions | Moves | Direct frame stores / loads |
| --- | ---: | ---: | ---: | ---: |
| Existing default | 10 | 10 | 4 | 0 / 0 |
| Declared preservation | 9 | 9 | 3 | 0 / 0 |

[Exact own-body rows](register-contract-bodies.csv) and both BPF objects remain.
This removes one move in a small controlled body, not an allocator spill.
It supplies no x86 timing ratio or production read-path gain. The default
control is a host emission diagnostic; the declared version is the one
exported and executed in the actual KVM test. Export is trusted, so this
does not establish ordinary verifier acceptance.

Conclusion and next: the compiler can use a declared register contract and
retain correct changing arguments across actual exported operation code.
Installed production images currently lack these tags; their lowering
therefore stays unchanged. KOPS has the exact generic tag interface through
the shared coordination file, including the distinction between full
invocation preservation and helper-only proof preservation. Descriptor
declarations must agree with native emission and explicit proof scratch
effects. Once provided on the same source/image input, current definition
bodies and the matched Native workloads must establish the actual gain.
No production preservation mask is inferred from native bytes alone or from
a verifier verdict; a positive live specialization remains open.

Raw: TREE/raw/koperation-register-contract/
20261116-koperation-register-contract-{shared-exporter,bodies}/compiler-operation-bindings.
The declared fixture BTF and source IR are retained alongside the export and
execution logs. Earlier raw remains. The approved workloads, paper, design,
case-study list and six coverage definitions are unchanged.

### Retained-call scratch refresh and real-definition emission diagnostic

Follow-up 36709096eb also refreshes scratch clobber fields on existing managed
calls when their image BTF supplies the declaration. It keeps the function
type, fixed output ties, raw operation bytes and memory clobber, so retained
IR can consume the new declarations before backend allocation. Fresh calls
continue using the argument-aware constructor above. This path still reads
no verifier result or helper-preserve field. Kernel a7f4337b71, published by
KOPS after the initial compiler interface, now declares the corresponding
whole-invocation masks; its new source is not the installed phobos kernel.

Job 1149 (actual parent 36709096eb / kernel checkout 8630c440b1) passes the
same existing KVM test in 33.58 seconds, including LLVM checks that late scratch
refresh leaves operation bytes and function type identical. Export is trusted;
Native and exported functions both return zero over all 256 inputs. The
unchanged native and declared fixture bodies remain 10 versus 9 BPF slots.

The next stage compiles the same 33 retained read-origin definitions in three
modes, 99 compilations in parallel, all complete. Its BTF fixture is the same
running Native's metadata with the synthetic TZCNT declaration above plus
current_task's source-declared mask 62 from kernel a7f4337b71. It does not
contain every new per-CPU descriptor declaration and does not modify any
installed image. The declaration variant deliberately changes machine inputs'
KOperation scratch defs; its totals describe a lowering experiment, not an
identical-input allocator comparison.

| Retained definition mode | Frame stores / loads | Introduced objects | Introduced-object stores / loads |
| --- | ---: | ---: | ---: |
| Source ABI reference | 63 / 76 | 26 | 29 / 74 |
| Declared scratch preservation fixture | 63 / 75 | 26 | 29 / 73 |

[All 99 per-definition rows](register-contract-traffic.csv) retain the target
BTF path, completion status and machine-input comparison separately. Only
vfs_read changes these frame-access totals: all frame loads 5→4, of which
introduced-object loads 4→3. Stores stay 14, including one introduced-object
store. Removing one static reload establishes no dynamic timing gain or
reduction in the whole-image Native gap. The other original locals and
introduced objects remain; these partial declarations have not crossed the
measured Native threshold.

This tests late scratch refresh only on retained bodies. Existing tied argument
outputs remain conservative until their calls are emitted again through the
fresh argument-aware constructor. Production evaluation needs the new source
contracts in the one Native/image pair and fresh Source compilation, with
real body and workload comparisons. The KVM control validates the fixture's
actual exported operation code; it does not execute these 33 changed kernel
definitions, establish their verifier admission or publish a live specialization.
Raw: TREE/raw/attribution/20261116-koperation-register-traffic/register-pressure
and TREE/raw/koperation-register-contract/20261116-koperation-register-traffic/.

The report push also exposed a real shared-checkout integration defect: incoming
parent gitlinks advanced while the installed-image submodule checkout stayed
old. Repair 689825a5d4 excludes unstaged submodule checkout state from the
working merge and disables recursive checkout updates; staged gitlink edits
still merge normally. The existing Git control, extended without adding a
unit-test node, passes in job 1148 (0.62 s), including two incoming pin advances,
ordinary-file refresh and preserved staged/working foreign content. Actual
publication through 77d5b268b7 preserves the foreign report bytes and kernel
checkout. No kernel source update or image build is part of that repair.

### Prepared argument contracts, November 16 11:24 UTC

Question: can prepared IR consume the native invocation's argument-preservation
declarations without replaying Source generation? Source 24dd8095e8 extends the
same shared emitter refresh. For its ordinary raw-byte calls, each declared
preserved tied output becomes a fixed input. Remaining tied outputs are
renumbered; the original result aggregate is reconstructed from new outputs
and preserved inputs for every existing user. The call clone retains operand
bundles, attributes, metadata, calling convention, flags and debug location.
Operation bytes and memory effects stay fixed. Exception continuations and
templates with semantic operand references retain their original layout.
This is lowering, with no new admission check or verifier-derived rewrite.

Job 1151 requests and actually runs parent 919c0bf0c0 / kernel checkout
8630c440b1, 11:23:22–11:24:20 UTC. The existing test passes in 27.92 seconds.
Its mixed three-argument model exercises every old output field, a whole
aggregate consumer, memory/DF metadata, a durable attribute and repeated
binding. The exported TZCNT fixture now starts with conservative calls and
adds declarations after all users exist, exercising the late aggregate-to-scalar
path. Trusted export succeeds and Native/exported execution both return zero
over 256 changing inputs. No additional test node or image build is involved.

| Comparison on this commit | Default | Declared preservation |
| --- | ---: | ---: |
| Controlled BPF slots / moves | 10 / 4 | 9 / 3 |
| 33 read-origin definitions, frame stores / loads | 63 / 76 | 63 / 75 |
| Introduced-object stores / loads | 29 / 74 | 29 / 73 |

All 99 body compilations complete. Every frame-access metric is identical to
job 1149: the partial current_task/TZCNT fixture supplies no additional
read-path saving from late argument refresh. The small execution control
validates the newly implemented path; the static one-reload read-origin gain
still falls short of establishing the measured Native threshold. The 33
definitions are compiled, not executed. Full native descriptor declarations
and matched workloads on the sole updated image remain needed for a production
gain or positive live-specialization claim. Existing paired isolation costs
remain nginx 1.130637, Redis SET/GET 1.099860/1.094718, SQLite 1.018964 and
instrumented fork 1.147336; this source change adds no application ratio.

The linked CSVs retain earlier and current rows with job/revision columns.
Raw: TREE/raw/koperation-register-contract/20261116-koperation-retained-arguments/
and TREE/raw/attribution/20261116-koperation-retained-arguments/register-pressure/.

### Build recovery without output deletion, November 16

The canonical BPF backend's CMake downloader wrote directly to an input and
removed it after a failed download. Source 7a8adbf78b replaces that path with
the shared toolchain download function: each attempt has a distinct retained
file and status; only success renames it atomically to the named input. The
existing retry error classes and six attempts stay. Tool installation likewise
retains a partial failed copy and keeps the previous installed tool intact.
No build output is deleted to recover or force a rebuild.

Job 1152, literal/actual 7a8adbf78b and installed kernel checkout 8630c440b1,
passes the existing Ninja incremental-build test in 1.51 seconds. The extended
same node exercises an interrupted copy, failed local-file CMake transport,
retained failure bytes/status, subsequent successful replacement and unchanged
failed evidence. Its original unchanged-build/header-change/batched-install
controls still pass. This is a host build/recovery control, with no KVM
execution or application/performance claim. Raw remains under
TREE/raw/steps-toolchain-recovery/ and queue job 1152 trial
1794828493149440169. Benchmark settings and the six definitions are unchanged.

### Symbolic loads before and after allocation, November 16

Question: does generic register allocation, before JIT processing, leave
single-load symbolic addresses in a different register from their result?
This could explain why the current safe overwrite fold does not engage,
without adding a JIT fold that needs new branch/liveness evidence.

The existing stack-use diagnostic now reads its retained pre/post-allocation
MIR in parallel. It reports virtual definition/use spellings and adjacent
physical address/load pairs separately. Input is the already completed 1151
cohort: 33 read-origin definitions in three modes, 99 retained records. This
scan builds and boots nothing, changes no allocator default, and selects no
production function by name. Data spellings are observations, not interference
proofs, branch-entry facts or admission filters.

| Mode | Symbolic virtual definitions | One definition / one ordinary load use | Adjacent physical pairs | Same register | Different registers |
| --- | ---: | ---: | ---: | ---: | ---: |
| Source ABI | 24 | 13 | 15 | 7 | 8 |
| Declared-register fixture | 24 | 13 | 15 | 7 | 8 |
| Debug-stripped reserved control | 24 | 13 | 15 | 9 | 6 |

Job 1159 on e9126e6535 completes in one second. All eight source-ABI distinct
pairs occur in iov_iter_zero; source/declared variants have identical pair
counts. This agrees with the earlier object scan. It does not mean all eight
virtual addresses have one use, that physical interference permits their
coalescing, or that every adjacent pair may be folded by the JIT. The debug
control changes source contracts as well as reservation, so its two fewer
distinct pairs do not isolate a register-allocation improvement.

The 64-byte read workload in runtime/measure/low_level_workload.c initializes
8192 bytes to 'u' with pwrite before timing. A static improvement confined to
the zero-fill definition therefore supplies no demonstrated gain on that
initialized-data workload. No allocation hint or distinct-register JIT fold
is implemented from these counts. Full invocation declarations and the
observed call-live/spill costs remain more relevant next inputs; any hint
experiment would still need equal-source own-body and real execution evidence.

The intermediate receipts stay: 1156's first scan missed ordinary loads with
MIR memory annotations; 247d07a156 retains the annotation while matching the
instruction. 1157 then used an incorrect tree argument and failed on its
missing pressure.csv before compilation or a guest. Its runner created an
empty repository/raw data directory, retained; no alternate build was made.
1158 repeats the corrected scan with the persistent shared tree and finds 13
one-load addresses per mode. For 1156 I submitted while its already started
dry-run was still pending; it later exited successfully. For 1157 the
submitted tree argument differed from the dry-run. Both are submission
mistakes; 1158/1159 await the matching dry-run before submission. No new
checker or action gate is added. Failed and intermediate raw remains.

symbolic-load-allocation.csv retains the final table; all 72 virtual records
and 45 physical pairs stay in raw JSON at TREE/raw/attribution/
20261116-symbolic-load-allocated/symbolic-load-lifetimes/. Queue receipts
1156–1159 and each step log identify actual revisions. No new timing ratio,
execution or positive Native specialization follows from this host analysis.

## November 16: pressure scheduling, actual hot reads and output preservation

The same 33 retained read definitions were compiled in five modes in job 1160
(913a497a8b), 165 successful compilations. Default frame stores/loads remain
63/76 and introduced stores/loads 29/74. Upstream pressure scheduling gives
65/76, top-down 65/77, bottom-up 65/76; all introduce 27 objects against the
default 26. Scheduling can change the pre-allocation input, so this is an
equal-source lowering comparison, not an isolated allocator measurement.
No scheduler default is changed. All rows remain in register-scheduling.csv.

Source 5a866e1ae9 extracts the existing host observer/counter reduction into
runtime/measure/host_contention.py, with compatibility imports in the real-time
driver. The shared instruction-pointer driver now records guest CPU counters
and host load/runqueue/visible-job observations at the actual workload markers.
Markers are outside the unchanged elapsed-time boundaries. Sampling starts
at that workload marker; guest export is outside the observation window.
Regenerable launch staging stays scratch; captured raw output remains.
The new common reducer reproduces both old 1155 contention JSON records
exactly. No benchmark commands, duration/count definitions or kernel changed.

Job 1161 (actual 66527597ac / kernel 8630c440b1) passes the existing real-time
observer pilot and two actual hot-read KVM guests. Each uses the unchanged
300 repetitions of byte-checked 64-byte reads, four individually pinned vCPUs
on CPUs 0–3, 2 GiB for the read guests, and tsc/tsc. Each retains 1600 RIP
observations. Native has 402 busy observations and 54.71 instrumented seconds;
the image has 401 and 61.35 seconds. These are one instrumented comparison,
not ten alternating paired measurements, an isolated compiler delta or a
replacement for published application/process ratios. iov_iter_zero has no
observations in either arm, supporting deferral of that static-only class.
Native/image host load maxima are 22.21/22.07 and summed vCPU runqueue waits
6854.315204/7765.99868 ms; guest steal is zero. All exposure stays recorded.
For the fuller November 18 cohort the record now carries the per-pair form of
that exposure, and it is not noise around a constant: in
`paired-contention-20261118-full-compiler.csv` the ten fork pairs each pair
one Native arm with one AOT arm, and the AOT arm's summed four-vCPU runqueue
wait exceeds the Native arm's in **nine of the ten** (median 54.278 s against
47.298 s). Ranked against the same ten pairs' `ratio` in
`fork-pairs-20261118-full-compiler.csv`, the difference correlates at
**Pearson r = 0.762**, and the single pair where the AOT arm waited *less*
(53.65 s against 57.80 s, −4.15 s) is the single pair where AOT came out
faster (ratio 0.9743; every other pair is 1.12–1.28). So the fork ratio is
partly an exposure difference between the arms, which is why a cross-cohort
compiler attribution is not supported from it — the same conclusion the scope
line states, now with the number behind it. Both computed from the two CSVs
by CORE 2026-11-18.
`exec` needs the same care read the other way round: its ten ratios in
`syscall-pairs-20261118-full-compiler.csv` are bimodal, not noisy around one
value — 1.237, 1.168, 1.216, 1.145 and 1.255 on one side, 0.714, 0.743,
0.721, 0.772 and 0.982 on the other, with no drift by cycle order (the
second mode starts at cycle 4 and reappears at 7, 8, 9). That is why the
`ratio_median` (1.0632) and `ratio_of_medians` (0.9964) disagree by 6.7 %:
each is one number drawn across two populations. Both arms drift within the
run (Native 363,840 to 879,929 ns, AOT 449,892 to 785,354), so a `exec`
figure from this cohort should be quoted as the pair range 0.714-1.255, or
per mode-state, and not as either median. `mmap` is the one mode where the
two definitions agree closely (0.9440 against 0.9435) and where AOT is
faster in seven of ten pairs; it is also the one to re-check, not to lead
with, since 7 of 10 below 1.0 against this run's spread is still not a claim
that the compiled body wins on memory mapping.
The common observer is one implementation, not a second measurement path.

The existing compare_bodies image reader now optionally annotates retained
PCs using its same disassembly and patch-table handling. Job 1162
(d3f3ed1394) finishes in 25 seconds: 3104 of 3200 observations have an exact
static instruction match; the remaining 96 correspond to the profiler's
user/unknown observations. 109 are in conservative known-patch windows.
These are static image annotations, not captured live instruction bytes,
executed instruction totals or dynamic spill counts. The two observed text
aliases containing shmem_get_folio_gfp show why function-wide static frame
counts alone cannot identify the hot cost. Every sampled PC and its original
symbol/instruction/patch ambiguity stays raw in sampled-instructions.csv.

Compiler output still used direct truncating open and removed the file on
failed emission. Source 38e16402a4 changes regular named output to an LLVM
unique pending file and atomic successful rename, preserving both the previous
object and failed output. b4dc5c4d73 preserves direct caller-owned descriptor
links/devices/pipes; the existing pressure diagnostic uses memfd. Job 1163
fails compilation because LLVM18 uses status(path, result, follow=false),
not symlink_status. 7c6cce1e48 corrects that API. Job 1164 on that literal/actual
commit passes the existing KVM node in 20.83 seconds, with an unsupported i256
return producing status 8 while preserving the valid object and pending
artifact, successful memfd ELF output, trusted export and identical native/JIT
execution over 256 inputs. All 99 subsequent body compilations complete;
frame totals remain 63/76 versus partial-contract 63/75. No host test node
was added, no output was deleted and no performance improvement is claimed.
Raw lives in the corresponding steps/attribution/koperation-register-contract
folders under TREE/raw; failed 1163 evidence remains alongside 1164.

### Priority change: M10 trusted causes

The maintainer's 12:49 audit instruction, read during this turn, pauses
single-load/store optimization and assigns variadic call, static-call
trampoline, then nullable dereference as generic classes. No further such
micro-optimization is started. Timing-resource decision for this work period:
reserve no timing CPUs and submit no new timing comparisons while repairing
M10. Do not run the optional nginx perf-stat pair now; instruction-cache/iTLB/
frontend-stall explanations remain untested. CONFIG_PERF_EVENTS=y in the
configuration does not establish guest hardware-counter availability.

The existing PERF/inbox-variadic-ksyms.md and complete audit were read.
1165 (f45cdaaa09) re-emits that retained loop.c input with the current compiler
and dumps actual BTF in two seconds, without a guest: sprintf is FUNC 178,
with three fixed pointer/pointer/u32 parameters and no ellipsis. Input LLVM
still has the source variadic declaration. This matches the existing
fixed-arity lowering, so another fixed-arity rewrite is not yet justified.
The inbox's btf_check_func_type_match explanation needs call-path validation:
that function is reached through program-extension root matching, while the
native call descriptor path separately tries btf_distill_native_func_proto
after the legacy model fails. The old scoped-compose-5 transaction really
fails before publication with the variadic message; this host re-emission
alone does not establish current kernel admission or resolve that failure.
Next is a focused normal-only load of the current prepared variadic component,
retaining the complete terminal rejection before changing the generic rule.
Then size bpf_unspec#0 in the 1068 logs and address that class, followed by
nullable dereference. CORE must retain the measured one verified/three trusted
status until actual acceptance evidence changes it. No M10 full rerun is needed.

### Current composition refusal paths, 2026-11-16

The question is which current generic cause keeps the existing composition
components trusted. This is normal-only admission on the installed isolation
configuration's Native base and eBPFOS image (kernel source 8630c440b1), using
CORE's retained fresh component packages. Both guests have four vCPUs and
2 GiB; each normal load has a one CPU-second budget. These are focused load
diagnostics, with no workload execution, publication or timing comparison.

| Input and change | Native terminal result | eBPFOS image terminal result |
| --- | --- | --- |
| Current loop_add, job 1166 | -13 at instruction 114: nullable gendisk read | Same |
| Current filemap_get_entry, job 1167 | -13 at instruction 36: unknown scalar alignment of atomic_cmpxchg | Same |
| Original source conditions retained through re-emission, job 1169 | Option B used at instruction 114; -13 at instruction 123: nullable pointer used by bit operation preparation | Same |

The first line of the loop_add log still says the legacy model cannot describe
sprintf's variadic prototype. The native model then succeeds and the verifier
enters the body. That line is not the terminal rejection. The proposed
extension-root type-match relaxation would act on a different path; it was
not implemented. The current compiler already emits a fixed three-argument
sprintf declaration in the retained offline reproduction.

The fresh version builder passed an explicit source file, so the common
proposal adapter omitted its original-source conditions. The subsequent
KOperation relocation re-emitted LLVM without those conditions again.
4eddd8c50d and 11269ad017 retain original facts per packaged unit, merge shared
copies, and transport the original scope through re-emission. This grants no
unchecked use introduced by a changed version. Existing host packaging test
1168 passes (173.62 seconds). The real loads of 1169 demonstrate the first
nullable read advancing, not whole-component admission. Their next failing
memory use belongs to a decoded KOperation, which the source-use visitor had
omitted; 39e2514cd5 extends that visitor using the existing decoded memory
footprint accessor, with its focused test and load control pending.

The requested historical class size comes from job 1068's completed 18 raw
batch logs at raw/verified-census-20261115T152737Z: 229 entries each contain one
bpf_unspec#0 diagnostic, agreeing with entries.csv. All 229 currently referenced
objects carry .bpf.native; ten also carry a __SCT__ symbol. This is not a count
of 229 static-call failures. For example, paranoid_xstate_size_valid fails at
instruction 3, its CPU-alternative native-sequence marker, before its later
__SCT__ call. cgroup_kill_sb has an indirect callback sequence, while
is_vmalloc_or_module_addr has a CPU-alternative sequence. The common diagnostic
covers different unmodeled native sequences. Referenced inputs are live store
paths, so this symbol inspection alone is not a byte-identity assertion about
the historical guest. Raw load logs remain the historical rejection evidence.

All raw outputs stay under raw/attribution/20261116-m10-* and their matching
raw/steps-m10-* folders. These results neither change coverage definitions nor
refresh application ratios. The whole composition remains one verified and
three trusted until CORE has new transaction evidence.

Job 1170 completes the decoded-memory condition repair on the retained
loop_add baseline. The existing packaging test passes in 33.76 seconds. Both
Native and the eBPFOS image accept the re-emitted component with normal
verification, no trusted retry and unchanged instructions: load_error and
verified_error are zero, processed 249 instructions, stack depth 208 bytes,
17 total/peak states. Kernel verification times are 13,516 and 13,316 us.
The load test does not execute or publish loop_add. It demonstrates a verified
baseline component; its changed version and the full composed transaction
still require their own evidence. The missing condition at instruction 123
was a decoded bit-operation memory use, now described through the same
existing source-use policy as ordinary memory operations. No kernel build,
verifier edit, runtime check or verifier-derived rewrite was needed.

Job 1171 also accepts the changed loop_add candidate normally on both images:
309 processed instructions, stack depth 208 bytes, 21 total/peak states,
15,328 / 14,987 us. Its original facts come from the baseline package, rather
than from the candidate itself. A direct comparison of executable sections
of the original baseline, source-scoped baseline and decoded-memory baseline
finds identical bytes (1,632 bytes each). Symbolic relocation namespaces and
BTF metadata can differ; the equality claim is for executable sections.

The alloc_pid baseline still starts with a nullable byte-view argument in
1172. Its unmodified source reads ns->level before a later NULL check. The
original-facts collector had erased every unchecked use of a field path when
any later guarded use of that path existed. 7728496670 removes that erasure:
a later check does not dominate the earlier read. This implements the frozen
design sentence, without changing it: "A pointer that the Linux source
dereferences without a check is non-NULL and trusted in the version too,
through stock argument annotations inferred from the source."

Job 1173 passes the extended existing host test in 32.74 seconds, including
both mixed guarded/unchecked uses and an always-guarded negative control.
Both real normal-only loads advance from the nullable read at instruction 3
to instruction 99, where a variable-offset stack write lacks a bounded
array index. Both still reject with -13; processed 100 instructions,
stack depth 336, kernel verification 4,769 / 5,975 us. This fixes the observed
nullable-entry class without claiming complete process-component admission.
The remaining stack-index and filemap atomic-alignment classes are recorded
as the current blockers. No process workload timing or live publication ran.

The static-trampoline control is now isolated from callers' native-sequence
records. Existing compiler fixed-arity preparation handles two calls to
__SCT__WARN_trap, at two and three physical arguments, in one program. Job
1174 failed in host fixture setup because runtime transaction preparation
writes files.json, not entries.json; it reached no guest load. f55b3f4775
uses that existing file map directly. Job 1175's focused guest test passes
in 4.78 seconds: both Native and the eBPFOS image verify normally, processing
nine instructions, stack zero, one state, with kernel times 606 / 569 us.
The trampoline is not executed. This establishes current direct trampoline
import preparation, not verification of the unrelated native-sequence
records behind the historical helper-zero diagnostic.

The full version producer is also tested through its actual published object.
Job 1176 successfully prepares both sides from v7.1.8, then returns one
because the selected release definition equals the current definition;
there is no distinct candidate in that control. No code was changed to turn
that result into a positive version comparison. Job 1177 instead reuses
CORE's exact retained changed definition as the existing --agent-source
input, and completes in 21 seconds. The candidate's original unit is compiled
through the canonical adapter; original facts and both emission commands
are retained. Each published unit now has its own canonical files.json,
using the objects already selected by the version producer.

Job 1178 takes that complete producer path and loads its actual published
candidate without another re-emission. Preparation takes 22 seconds, the two
normal-only guest loads eight seconds. Both verify, processing 309
instructions, stack 208, 21 states, with kernel times 13,700 / 15,460 us.
Inputs and outputs remain at raw/components/20261116-m10-driver-published-normal
and raw/attribution/20261116-m10-driver-published-normal. This demonstrates
that original-source conditions survive frontend preparation, candidate
emission, target relocation, pool publication and normal loading. It does
not execute the driver or republish the composed transaction. CORE has the
published package path and keeps the previous full-transaction status until
its planned rerun.

Job 1179 strengthens and passes the same existing host node (32.97 seconds):
for a candidate that reads original pointer p on line two and a newly added
pointer q on line three, the actual emitted and rebound BTF source-condition
tags contain only line two. This checks the transported permission, beyond
checking the input fact map. The always-guarded memory control also keeps an
empty fact set. No additional host unit-test node was added; the isolated
trampoline test is a focused KVM node. All USECASE jobs through 1179 are
complete. Application timing ratios and the specialization threshold remain
unchanged; this work supplies admission/transport evidence, not a Native
performance gain.

The next focused question is whether final Native ABI packaging loses nominal
input descriptions. The retained alloc_pid package lacks the namespace role;
the existing NativeObjectArguments classifier restores one description when
run against the installed Native type graph. Job 1180 builds and runs that
control. Job 1181 transports it through the existing version producer and
normally loads it on both installed images. Both still reject with -13 at
instruction 99: 100 processed instructions, stack 336, four states, kernel
times 6,326 / 6,491 us. The input is now a trusted pid_namespace pointer.
After target-operation relocation, its executable sections equal the 1173
control exactly, 2,544 bytes. A producer-level code_changed flag compares
different relocation namespaces and is not evidence of an instruction gain.

Job 1183 exercises fresh canonical source preparation using CORE's retained
process candidate, and loads the baseline actually published by that producer.
Fresh preparation already supplies the nominal role, so the late refresh adds
zero descriptions. Both normal loads still reject at instruction 99, with
100 processed instructions, stack 336, four states, 5,725 / 6,743 us. This is
an idempotence control, not evidence that the new refresh repairs fresh
process admission. Job 1185 adds zero descriptions to the retained filemap
package. Both normal loads retain the atomic-alignment rejection at instruction
36: 36 processed instructions, stack 56, two states, 1,381 / 917 us.

The generic repair reuses typedObjectParameters after final ABI/debug-layout
restoration in census.prepare. Its metadata-only NativeObjectArguments mode
avoids the full pass's body lowerings after original source coordinates have
been captured. The plugin is a make/input dependency. The existing version
adapter also accepts retained prepared entries, substitutes the shared tree
path into its command, and processes independent entries in parallel with
separate entry output directories. This is the existing compiler and version
pipeline; it creates no additional kernel image or base.

Three host fixture failures are retained explicitly: 1182 passed a BPF ELF to
the x86 Native-object reader; 1184 accidentally selected a raw native.btf
fallback without the Native ELF's pointer width; 1186 supplied textual LLVM
IR to an input declared as bitcode. The fixture now uses a matching x86/BTF
type graph, real bitcode and a selected-entry assertion. These setup failures
reached no guest load and supply no execution result. The existing host test
node is extended, rather than adding another host node.

The remaining process bound is not established by nominal type recovery.
create_pid_namespace checks its constructed level against 32, but a local
constructor guard alone does not prove a whole-kernel invariant for a mutable
heap field. The existing static-field range analysis applies to closed static
objects, not that namespace field. Filemap's local path excludes sentinels
and address bit zero; this alone does not establish the four-byte alignment
of its later atomic access. No bound or alignment fact is fabricated, and
no verifier/runtime/compiler admission check is added. These are the current
limits, with the existing composition transaction and performance ratios
unchanged. Final focused metadata-only controls are recorded below when done.

Job 1192 exposed one further fixture error: its source path had already been
overwritten by the earlier shorter-record negative control. e0dc236d27 writes
the original complete SOURCE into a separate fixture input. Dependent job
1193 did not execute because 1192 failed. Both receipts and failure output
are retained; neither is a guest rejection.

Final job 1195 passes the existing host node in 40.43 seconds, including the
selected renamed entry's nominal input, emitted BTF role, and LLVM instruction
diff. Job 1196 uses the metadata-only mode on the retained process package:
one description is restored, preparation takes one second and the two real
normal-only loads six seconds. Both retain the instruction-99 rejection,
100 processed instructions, stack 336, four states, with kernel verification
times 6,148 / 7,350 us. Its executable sections equal the 1173 control exactly,
2,544 bytes. These final jobs run e0dc236d27 against the installed pair with
kernel checkout 8630c440b1. All jobs in this focused sequence have completed.
No process execution, live transaction, performance gain or broader admission
claim follows from this metadata transport repair. The current substantive
work remains bounded stack indexing and atomic pointer alignment.

| Focused control | Job | Result on installed isolation Native / eBPFOS image |
| --- | --- | --- |
| Retained process input, existing full classifier | 1181 | One nominal input restored; both reject at stack write 99 |
| Fresh canonical process producer | 1183 | Refresh adds zero descriptions; both reject at stack write 99 |
| Retained filemap input | 1185 | Refresh adds zero descriptions; both reject at atomic access 36 |
| Final metadata-only packaging fixture | 1195 | Existing host node passes; selected entry and instruction diff checked |
| Final metadata-only process control | 1196 | One nominal input restored; both reject at stack write 99; executable bytes unchanged |

The setup reuses the one installed isolation Native base and eBPFOS image,
normal-only loading with four vCPUs and 2,048 MiB per guest, and the retained
canonical source packages named above. It makes no timing comparison or
whole-kernel field-invariant claim. The metadata transport repair is complete;
the remaining two admission classes are open.

Job 1198 tests stock EarlyCSE with MemorySSA on both retained inputs in
parallel, after the same nominal-description refresh. It uses the existing
version adapter, with original source conditions taken before transformation.
No production compiler pass is changed. Both executable bodies equal their
already rebound controls exactly: alloc_pid 2,544 bytes, filemap_get_entry
544 bytes. Both installed images retain the same refusals at instructions
99 and 36. Process verification takes 4,681 / 5,924 us (100 processed, stack
336, four states); file verification takes 1,448 / 1,735 us (36 processed,
stack 56, two states). This rules out this load-reuse pass as a repair of
these observed inputs. The raw code_changed flag still includes operation-ID
relocation relative to the original package; equal rebound controls supply
the comparison used here.

The source lifter already derives four-byte alignment of the filemap compare
exchange from the preceding executed volatile load on the same address.
It therefore emits ordinary LLVM cmpxchg, then BPF_ATOMIC. The verifier's
strict atomic alignment check has no such source alignment description for
the scalar void-pointer result. Its accepted address_word read/write route
does not carry a numeric residue. Transporting a type name or masking address
bits would not establish the missing fact. The process case separately needs
a closed field invariant, beyond the constructor's local guard. Neither
missing fact is repaired by another metadata-only replay. Kernel model work
belongs to the verifier owner and a subsequent shared-image proof; current
live/census readers keep the installed kernel pair. The next independent
case-study work can improve host scheduling attribution without replacing it.

A further source inspection rules out replacing these scalar compare-exchanges
with the already registered atomic32/64 KOperation as an alignment workaround.
kernel/kernel/ebpfos/koperation.c:1294 and :1434 instantiate recipe 2 as the
same BPF_ATOMIC compare-exchange, after a register move. The normal verifier
still analyzes that proof instruction before native emission. This alternate
encoding supplies no numeric residue and would retain the same obligation.
No optional pass, admission fact, kernel change or unchanged guest replay was
added for this route. Current refusals remain stack index 99 and atomic
alignment 36; the existing source-writer/provenance work remains necessary.

## Retained source writer bounds for the process component

Question: which initialization and stored-value evidence is actually present
for the namespace level used by the process component's local array index?
The existing effect-field-writes tool analyzes the two complete retained
Native source units kernel/pid and kernel/pid_namespace in parallel, against
the installed isolation Native BTF. Neither invocation uses complete-image:
these source slices cannot close an image-wide writer or alias graph. The
installed Native base, eBPFOS image and kernel checkout 8630c440b1 remain
unchanged. No component guest is rerun for this diagnostic.

Job 1223 actually runs c020e51c29, completing in 24 seconds including tool
build. It retains the static initializer level = 0. The constructor's field
write appears only as source_aggregate_layout_candidate at byte offset 176;
its value evidence is omitted because the destination provenance remains
open. This is a diagnostic omission, not a newly discovered field contract.

8e3829ee99 keeps the existing candidate destination classification and records
its independent integer-value evidence in writer-bounds.tsv. It reuses the
existing source branch bound analysis and the shared row emitter; candidate
rows never update scalarHints, field hints, access declarations, writer
closure or read permissions. The diagnostic adapter first applies stock
mem2reg to each retained source unit, so a source local's store/reload spelling
does not hide its dominating branch. This modifies only diagnostic IR; no
production compilation pass or runtime guard is added.

| Retained source evidence | Job | Maximum | Evidence / status |
| --- | --- | ---: | --- |
| Static namespace initializer | 1223, 1224 | 0 | Exact integer initializer |
| Constructor store, original diagnostic | 1223 | — | Layout candidate; destination unresolved |
| Constructor store, promoted SSA diagnostic | 1224 | 32 | Existing source branch; layout candidate; upper bound, not exact value |

1224 actually runs 8e3829ee99 and completes in 24 seconds including tool
build. The actual constructor row is instruction 76, Native BTF type 96850,
field level, offset 176, width 4, maximum 32,
source_layout_candidate_source_branch, read_promotion 0 and exact_value 0.
Focused inspection confirms that no aggregate field bound or unsigned_max
hint is emitted for this candidate and its unresolved destination remains
in writer-effects.tsv. The initializer remains maximum 0. Source inputs,
diagnostic bitcode and all tables are retained under
raw/attribution/20261116-m10-guarded-source-writers/field-writers/{0,1}; the
original diagnostic remains under 20261116-m10-source-field-writers.

Conclusion: actual source initialization and one guarded constructor store
are now separately visible, without promoting a local observation into a
whole-image invariant. Remaining work is the constructor/object provenance,
all writers and aliases, bulk/assembly effects, and publication/replacement
closure. The process rejection at stack index 99 therefore remains open.
The atomic alignment implementation boundary has been handed to CORE for
the verifier owner: an x86-specific relaxation of the already admitted
source-address route needs its own memory/fault-path proof; no alignment
fact or kernel change was made here. The last normal component controls,
the actual composed transaction and all paired workload ratios are unchanged.

## Source address and native stack relaxations, 2026-11-16

Question: can the existing component memory model retain Native x86 atomic
alignment and source stack indexing without introducing a numeric heap-field
invariant or changing executed instructions? The maintainer's 17:38 UTC
directive assigns these verifier relaxations directly to USECASE. It
supersedes the earlier ownership deferral recorded above. The six measurement
definitions, benchmark setup and frozen design are unchanged.

The x86 component route already admits SCALAR_VALUE addresses marked
address_word. Kernel commit 50f7247260 makes check_ptr_alignment keep native
unaligned word semantics for that route, including atomic accesses which
previously requested strict alignment once. Stack/spill alignment and other
pointer models retain their existing handling. The operation itself is not
rewritten and no alignment fact is fabricated.

Kernel de0d65f50a adds the source stack relaxation, refined in 38f6d6d231 and
0c3197ad88. It applies only to privileged components with a declared native
frame and to variable indices that previously failed the existing unbounded
offset test. Already bounded indices retain precise slot handling. The
relaxation assumes the original Native source obeys its array bounds; it
does not prove the heap field's range. Abstract tracking covers the declared
physical frame, with variable writes conservatively invalidating possibly
aliased slot facts through the existing write machinery. Variable reads
lose precise slot facts, and full-word scalar reads use the component's
existing source-address model. Constant offsets retain spill tracking, and
the frame is identified before a load can replace its address register.
No source pointer mask, range guard, field32 hint or verifier-directed
instruction rewrite is introduced. This is a conditional source memory
model, not a new proof of arbitrary C array safety.

Setup: the existing installed isolation Native base is used for the refusal
controls, with four vCPUs and 2 GiB guest memory. Both controls use the existing
native_call_check driver and native_call_entry fixture, normal component
loads and no trusted fallback. The positive mode requests 256 executions per
admitted fixture. Atomic fixtures allocate 32 bytes in a disposable guest,
use an unaligned offset within one cache line, and check both successful and
failed compare-exchanges, final contents and neighboring bytes. The stack
fixture writes a bounded actual index and reloads it through volatile global
storage, losing its verifier range; an otherwise identical ordinary BPF arm
omits the native frame declaration. The actual two M10 components remain
retained inputs, not copies of source or another build tree.

| Control | Job | Observed result |
| --- | --- | --- |
| 32/64-bit scalar-address atomics on installed Native | 1233 | Both normal loads reject at atomic instruction 46, error -13, misaligned sizes 4 and 8; baseline test passes |
| Initial 64-bit stack-index fixture | 1234 | Both loads reject earlier during pointer arithmetic, error -22; diagnostic retained, replaced by the source-width control |
| 32-bit source-width stack-index fixture | 1237 | Both normal loads reject at variable stack write 24, error -13; baseline test passes |
| Canonical LLVM verifier subset | 1236 / 1238 | Existing Kbuild tree compiles in 16 / 10 seconds; no image installation or kernel execution |
| Shared pair rebuild and normal verification | 1240 / 1241 | CORE rebuilds after CONFIGS reader 1222; USECASE confirms boot and runs controls after 1240; positive execution and both actual component verdicts remain pending |

The initial subset target accidentally selected host GCC and changed only
the persistent build configuration, leaving installed images and the frozen
configuration input intact. Job 1235 is retained as a noncanonical diagnostic.
The existing tools.aot.build module now supports focused Kbuild targets via
--object, using the same configuration restoration, LLVM, frontend plugins
and compiler flags as the next Native build. Job 1236 restores the canonical
Clang full-LTO configuration and compiles successfully; job 1238 confirms
the bounded-index refinement. The final frame-capture fix is committed and
pushed and will compile in the queued rebuild. Source/model control results
and raw locations are in source-model-results.csv. Requested revisions are
labeled as requested; these subset receipts do not establish an independently
captured runtime revision.

The initial USECASE producer 1239 and CORE producer 1240 both depended on
1222 and could have started together. USECASE stashed its own unstarted 1239,
retaining its request, and replaced it with 1241 dependent on 1240. This
serializes the one shared build tree without another kernel, image or base.
The latter boot target supplies the final confirmation of CORE's export/aot
producer before the two actual components and fixture controls are loaded.

Before the priority directive, the existing effect-field-writes tool gained
a bounded parallel adapter over the active Native frontend manifest. Smoke
job 1232 deliberately includes a missing input plus retained pid and
pid_namespace units. The missing optimizer returns 1, while both valid units
finish optimizer and analysis with status 0; the batch returns failure after
continuing. The diagnostic declares complete_image=0 and read_promotions=0.
The full source-writer scan was not launched after the priority change. This
does not close writers, aliases or publication, and supplies no field bound.

Conclusion: both observed refusal classes now have committed generic
relaxations and matching baseline controls. Positive admission/execution on
the rebuilt kernel remains unestablished. CORE's actual composition still
stands at one verified and three trusted components until its composed
transaction is rerun. Existing paired workload ratios and the unachieved
positive specialization threshold are unchanged.

### Dependency recovery at 18:39 UTC

The maintainer stopped 1222 to run census-only 1242 first. Both 1240 and
1241 failed their dependencies without executing. CORE's replacement 1243
started without a dependency while 1242 read the installed pair. USECASE
listed its exact process tree, then sent SIGTERM only to supervisor PID
523693 at 18:43:15. The runner reaped child session 523695; a fresh listing
was empty. Installed Native/AOT image timestamps remained 10:21:41 and
08:28:33 UTC. Partial build outputs and raw queue evidence remain.

Its observed effective memory budget was 9 GiB from a declared 20 GiB, but
exit 143 is the explicit supervisor signal above, not evidence that the
link hit a memory limit. The earlier CORE note attributing it to RLIMIT_AS
is corrected by this direct action record. The Native builder had reset
inputs/link.json to its capture request before cancellation; installed image
timestamps alone do not assert that every generated input stayed unchanged.

Own replacement 1244 was stashed when CORE queued its serialized producer
1245. Current order: census 1242, CORE producer 1245, USECASE controls 1246,
then case-four application control 1249. The focused fixtures run before
1246's boot confirmation and actual two-component normal loads. Own 1239
and 1244 stay stashed; 1240/1241 remain failed. None should be revived in
parallel with this chain. New raw action data is under
raw/attribution/20261116-m10-dependency-recovery/producer-stop.json.

### Positive Native source-model controls at 23:01 UTC

The previous dependency chain did not execute: census 1242 failed at
22:50:53, consuming producer 1245 and controls 1246/1249. Release-only job
1252 could not recover failed dependencies. The proof-first replacement
1253 runs the canonical Native build, then both focused KVM tests, in the
heavy group. Its actual starting source is 11c9dd3c35 with kernel
035a7de118, including the source-model relaxations and KOperation descriptor
lifetime repair. Native build takes 376 seconds; each focused target takes
six seconds. Existing build outputs are updated in place.

| Native control | Normal load | Executions | Result |
| --- | --- | --- | --- |
| Unaligned scalar-address u32 compare-exchange | accepted | 256 | Success/failure values, final word and neighboring bytes pass |
| Unaligned scalar-address u64 compare-exchange | accepted | 256 | Same checks pass |
| Declared Native stack with reloaded volatile u32 index | accepted | 256 | Expected result for every input |
| Same stack program without Native frame declaration | rejected, -13 | 0 | Ordinary BPF refusal retained |

These are the first positive execution results for the two generic
relaxations. They establish the fixture behaviors on the rebuilt Native
base, not arbitrary C array safety, a heap-field bound, composed replacement
or an AOT execution result. The new Native base and old installed AOT image
are temporarily different cohorts until CORE's sole export/aot producer
1256 finishes. No paired performance result uses that interval.

Normal actual-component diagnostic 1254 failed before guest startup because
its input directory held entries.json without image.tsv. No loader verdict
was produced. Job 1258 directly uses the existing complete retained
input-versions/candidate/files.json through PERF_PREPARED_FILES, avoiding
any new packaging implementation. filemap_get_entry passes the normal
verifier (load error 0; 4,239 microseconds; 126 processed instructions).
alloc_pid reaches the existing one-second load CPU limit (-62), so its
terminal verifier decision remains pending. Exporter return code zero
records completion of the diagnostic, not acceptance of both functions.
The focused target now exposes PERF_VERIFY_CPU_SECONDS with the unchanged
one-second default; the next diagnostic uses 60 seconds on the same
objects. This is a diagnostic resource relaxation, not a workload or
measurement-definition change. Neither actual component is invoked or
published by verify-only. CORE's composed transaction remains one verified
and three trusted until its actual composed confirmation.

The subsequent resource diagnostics distinguish two outcomes. Job 1259
uses a 60-second load CPU budget in the same 2 GiB guest and loses the
alloc_pid worker to signal 9. Its retained kernel log explicitly reports
guest OOM, about 502,946 unreclaimable slab pages and allocation through
bpf_copy_verifier_state / push_stack / do_check_insn. This is a real guest
OOM during verifier state growth, distinct from the explicitly cancelled
producer 1243 and the external 06:07 host OOM. Job 1261 changes only guest
RAM to 8 GiB, retaining the same 60-second CPU budget and component bytes.
It completes the diagnostic in 64 seconds: alloc_pid reaches the CPU
budget (-62), filemap_get_entry again verifies (4,804 microseconds). The
queue supervisor records roughly 4.72 GiB proportional tree peak, with
no aggregate budget exceedance. The ordinary stack refusal has moved;
actual process-component admission still has no completed decision.

No further unchanged budget replay is justified. The existing whole-source
writer diagnostic is now launched against the restored Native manifest to
find actual writer/alias evidence; its output remains diagnostic and cannot
supply a fabricated pid_namespace.level bound. Existing component protocol
loop coverage already uses stock SCC state comparisons; these timed-out
loads do not identify which invariant fails to converge. That mechanism and
the source writer/alias obligations, rather than a larger guest alone, are
the next route to process-component admission.

The source writer batch is complete as diagnostic 1263: all 1,293 active
frontend records finish optimizer and analysis with status zero in an
81-second parallel target. Its actual starting source is 332b5e2ba9, kernel
035a7de118. Matching direct integer candidates for pid_namespace.level are
init_pid_ns's zero initializer and create_pid_namespace's branch-derived
maximum 32. Neither promotes reads. The constructor unit also records
unresolved declaration memory effects and an unbound destination/extent;
syntactically matching fields do not exclude bytewise aliases or unknown
writers. Thus complete_image=0 and read_promotions=0 remain accurate after
processing the full active population. Existing raw per-unit tables and
status.tsv are retained; no additional verifier field bound was installed.

### Stock induction-form diagnostic after the source-model repairs

The next short diagnostic uses the existing two-component version adapter,
not a second compiler or pipeline. Committed input-loop-indvars.json applies
stock loop-simplify, LCSSA, indvars and simplifycfg after the existing nominal
Native object descriptions. Independent reference emission uses the existing
EarlyCSE configuration. Both prepare their KOperations against current Native
BTF and capture original source facts before transformation. Jobs 1267/1268
start at actual source 39196547c6 / kernel 035a7de118 and each target takes
one second.

Executable sections are byte-identical between the newly emitted reference
and induction-form candidate: alloc_pid 2,496 bytes, filemap_get_entry 544
bytes. Thus the loop pass supplies no code change or admission gain; no
unchanged candidate guest is run. These sizes are BPF bytes, not native/JIT
instruction counts or performance ratios.

The fresh reference differs from the old retained process load by 48 bytes:
three 64-bit immediate-load pairs disappear, with corresponding branch-offset
changes. This is a changed re-emission under the current shared compiler,
not an indvars gain or an isolated attribution to any compiler commit. That
actual input change justifies one new normal diagnostic, 1269, on Native with
8 GiB and the same 60-second CPU budget. It finishes in 67 seconds: the
process component again expires (-62), while filemap_get_entry verifies in
7,874 microseconds. No function execution or live publication is claimed
by this verify-only load. Increasing unchanged budgets or rerunning the
identical induction candidate adds no evidence. Actual loop-state convergence
and closed source writer/alias evidence remain the process component's next
work; fabricated field bounds, index masks and instruction rewrites from
verifier facts remain excluded. Official paired workload ratios are unchanged.

### New-image component loads and a partial-summary repair, November 17

After the updated image is installed, 1271 performs the normal-only two-entry
load against AOT in five seconds. filemap_get_entry verifies, error zero,
10,864 microseconds; alloc_pid reaches the unchanged one-second diagnostic
CPU budget (-62). This supports the filemap relaxation on both bases; it
establishes no process-component admission or function execution. A real
three-application process-family publication control on AOT also passes;
its sampled integrity and scope limits are in the use-case analysis.

The maintainer's retained census request exposed an independent summary
bug: completed verifier acceptances were hidden whenever another definition
had a blank verified cell. Source c09c702cb1 retains the existing normal
status mapping and unknown per-definition cells, counts observed acceptances
when actual verifier evidence exists, and leaves the total unknown when
there is no such evidence. Compiled, running and Native uncertainty rules
and all six measurement definitions stay unchanged. Existing focused nodes
in queued job 1273 pass in six seconds, including an actually absent
definition beside accepted, rejected, incomplete and transport outcomes.
No host test node was added. CONFIGS owns publication through the measurement
command and the already untracked retained measurement outputs; this workstream
does not turn these diagnostics into coverage counts.

Read-only performance job 1272 is queued after 1271 and now runs the existing
body comparison followed by ten alternating Native/AOT fork pairs and ten
syscall/application cycles, individually pinned to host CPUs 0–3. The body
comparison completes in 22 seconds. Timing results remain pending until
the established pair sets finish. Installed artifacts stay stable under
these readers; no new kernel or compiler mutation is mixed into the cohort.

### Development measurements on the incomplete November 17 image

Read-only job 1272 starts at 788656048e / kernel 035a7de118 after the
new-image application control. Body comparison takes 22 seconds; the
established fork and syscall/application pair sets finish in 841 seconds.
Each uses ten alternating Native/AOT pairs, individually pinned vCPUs on
host CPUs 0–3, the same static workload and iteration counts. The fork
receipt explicitly retains instrumented=true. No compiled image or Native
base is installed during collection.

| Workload | Median paired cost | Full paired range |
| --- | ---: | ---: |
| fork | 1.056924 | 0.883956–1.205265 |
| exec | 1.087461 | 0.139388–2.873508 |
| key-value | 1.020642 | 0.646103–3.416952 |
| file fault | 1.174796 | 0.528634–1.573864 |
| file stat | 1.153856 | 0.990366–1.157679 |
| file write | 1.064433 | 0.792568–1.073251 |
| getpid | 0.998407 | 0.834948–1.057338 |
| mmap | 1.027662 | 0.785782–1.046699 |
| pipe | 1.007975 | 0.404443–1.200647 |
| read | 1.005650 | 0.669555–1.064116 |
| socket | 1.039015 | 0.919065–1.274973 |
| write | 1.014792 | 0.379043–1.952496 |

Fork arm medians are Native 88.816667 us and AOT 94.95 us. Paired medians,
arm medians and ratios of medians remain distinct in retained CSVs. The
exec and key-value ranges are especially wide; all pairs remain present
and no outlier exclusion or causal attribution is made. CORE's composed
reader overlaps part of collection, and the host remains shared. This is
an observed cost on the retained development image, not the isolated gain of
either verifier relaxation or one compiler commit. It demonstrates no positive specialization
beating this configuration's own Native. The older application thresholds
are not recomputed from unrelated syscall modes or unpaired co-run rates.

Raw roots are attribution/20261117-isolation-pinned-{fork,syscalls};
fork-pairs-20261117.csv, syscall-pairs-20261117.csv and
syscall-summary-20261117.csv retain all measured values. These are development
results. The maintainer's updated schedule freezes kernel/compiler paths
on November 20 at 12:00 UTC, then runs the final cohorts before publication
on November 23; these results do not replace that final confirmation.

CORE's retained build investigation, read on November 17 at 01:46 UTC,
invalidates a complete-image interpretation of job 1272. The 00:25 image
came from export 1256, whose receipt reports failed/unrecorded assembly units.
The shared emitter returned a direct single-result KOperation, while several
readers assumed an ExtractValueInst; CORE repaired those readers at
5b8d821e80 and reruns the image as job 1282. All timing rows and raw outputs
above remain observations of the actually booted incomplete image. They
supply neither a complete-image M5 result nor a final specialization
threshold. A corrected, stable Native/image cohort is required before the
next comparison; workloads and historical numbers are unchanged.

### Symbolic CPU coordinates survive branch merging, November 17

Question: why does the corrected assembly export 1282 still fail before
userspace? Its dependent composed control 1283 has queue status Success but
actual scoped-rc=1, all phase cells absent, and an early kernel panic at
mem_cgroup_css_alloc+0x72. The image reads GS:(CPU-area+0) and then dereferences
that zero result at offset0x880. Native reads current_task at CPU-area+0x14020.
This is a source-coordinate bug, not evidence of a completed live transaction.

Retained unit0_33621 explains it. Two branch-local 64-bit reads name different
CPU symbols (int_active_memcg and current_task), but their not-yet-bound
instruction strings and payloads are identical. Only unknown metadata
holds their distinct source identity. Stock optimization merges those calls
and discards the differing metadata; late codegen therefore emits offset0.
Later unmerged current_task reads retain their metadata and correct offset.
The generic compiler repair retains symbol/addend as call attributes,
matching existing durable operation-ID/payload transport. Distinct sources
stay distinct, while a legitimately merged same-source call can recover its
coordinate when metadata was dropped. The existing coordinate binder and
source-type reader share that recovery. No call-path guard, verifier rule,
compiled helper dispatch or symbol-specific exclusion is added.

| Control | Result | Target seconds |
| --- | --- | ---: |
| 1295 existing host binary, same-source merge | 248 assertions pass | 6 |
| 1296 real Linux unit re-emission | branch reads at 0x245a0 / 0x14020 retained | 106 |
| 1297 first guest fixture preparation | unsupported p operand, before guest | 31 |
| 1298 expanded same-/different-source host control | 256 assertions pass | 5 |
| 1299 existing four-CPU KVM node | six normal loads, 768 exact CPU comparisons, zero failures | 10 |

The first fixture used a source operand form this MC lifter does not support;
it was corrected to two supported spellings of the same memory operand.
That failed codegen and its raw output remain. The successful control uses
kernel c6acd9425e, the sole rebuilt Native base, and the existing per-CPU
program/driver in defined and external-storage modes. Each existing,
selected and merged route executes128 times across four guest CPUs. Every
loaded JIT body contains GS access and no call instruction. This extends
one existing guest node and one existing host binary, without adding a host
test node. It proves the focused emission/load/execute behavior; another
full-image boot is still needed before performance pairs or the composed
case study can use the repaired image. Historical timing rows are unchanged.
Raw step and guest paths are retained in source-model-results.csv.

### Comparable stack instruction accounting on the restored pair

The existing stack-use diagnostic counted MOV accesses through frame/stack
bases but omitted PUSH/POP. Native vfs_read saves five registers with PUSH,
while the compiled prologue uses one PUSH plus explicit frame-slot stores.
Consequently a difference in frame_stores is not an allocator-only spill
count or the full stack-memory difference. Historical counters keep their
original meanings and values. The diagnostic now additionally records
PUSH, POP, and LEAVE's frame-pointer pop; CALL/RET effects remain separate.
No workload, six-number definition, compiler/JIT or measured image is changed.

Read-only job 1304 completes in one second; its initial output exposed the
LEAVE omission. The corrected read-only job 1305 also completes in one
second on the same installed Native/image pair. The existing fourteen-body
fork diagnostic gives:

| Static instruction forms | Native | Compiled |
| --- | ---: | ---: |
| Explicit frame-slot MOV stores | 22 | 109 |
| Explicit frame-slot MOV loads | 74 | 205 |
| PUSH | 59 | 15 |
| POP | 59 | 1 |
| LEAVE | 0 | 14 |
| Tracked stores, including PUSH | 81 | 124 |
| Tracked loads, including POP/LEAVE | 133 | 220 |

Thus this current subset's tracked store difference is 43 and load
difference 87, rather than treating the raw MOV differences 87/131 as
allocator spills. Other memory addressing forms are outside these counters.
This is static per-definition accounting over the existing bounded fork
subset, not dynamic frequency, complete call closure, a measured contribution
to latency, or a new read-chain result. Native and compiled instruction
counts are 2287/3594; that difference likewise supplies no causal timing split.
Two light diagnostics briefly overlap paired reader 1301; both finish in one
second, with no guest, build or image write. Full timing samples stay present.
The per-definition extract is stack-traffic-20261117.csv; raw final JSON is
under attribution/20261117-stack-save-leave/stack-traffic. Original initial
output remains under attribution/20261117-stack-save-accounting.

### Restored isolation image: ten alternating pairs, November 17
Question: what is the current compiled cost against its own Native after
repairing symbolic CPU source coordinates and empty object-selection
inheritance? Job 1301 runs 05:12:48–05:26:33 on kernel c6acd9425e. Its
reader source starts at e0eec38e24; the image producer starts at b25c104fa1.
Body comparison takes 25 seconds and the original paired targets 799 seconds.
Each fork arm runs 300,000 forks; syscall/application modes and iteration
counts remain unchanged. All forty individual pinning receipts report
vCPU 0→host0, 1→1, 2→2, 3→3, four vCPUs and 2 GiB per guest. Fork retains
its existing RIP sampler (instrumented=true); syscall arms are uninstrumented.

Both initial manifests agree on Native 5,022,720 bytes / mtime_ns
1794885071234767836 and AOT 6,575,104 bytes / 1794892297194251808, matching
the installed pair after collection. No image writer runs during these pairs.
The repaired image boots and its actual per-file splice/application control
passes. Its export receipt retains two -524 load failures, with the affected
definitions left Native by the existing partial collector. Neither is counted
here as a successful compiled export; coverage publication remains CONFIGS.

| Mode | Native arm median | Compiled arm median | Median paired cost | Full paired range |
| --- | ---: | ---: | ---: | ---: |
| fork, us | 83.416667 | 94.316667 | 1.135946 | 1.105901–1.160989 |
| exec, ns | 152925.747250 | 178151.794000 | 1.150825 | 0.857151–1.377760 |
| file-fault, ns | 1051.803309 | 1281.525735 | 1.238211 | 1.174320–1.698261 |
| file-stat, ns | 406.588710 | 512.247990 | 1.260100 | 1.254391–1.288841 |
| file-write, ns | 180.633417 | 206.911602 | 1.144947 | 1.103178–1.160902 |
| getpid, ns | 79.189153 | 82.365485 | 1.039380 | 1.037792–1.042249 |
| kv, ns | 8904.310050 | 9220.820050 | 1.046170 | 0.857581–1.089269 |
| mmap, ns | 183365.357625 | 200963.301300 | 1.097375 | 1.077245–1.111408 |
| pipe, ns | 362.435130 | 386.470780 | 1.067242 | 1.061101–1.068252 |
| read, ns | 2610.308915 | 2671.175325 | 1.024681 | 1.011340–1.038681 |
| socket, ns | 668.347030 | 814.300010 | 1.219527 | 1.169439–1.221894 |
| write, ns | 107.373595 | 119.631548 | 1.114175 | 1.110452–1.117159 |

Fork cost is 1.1359458081, exec 1.1508254117 and key-value 1.0461696914
Native over ten pairs each. This is a real result on the restored, booting
image; it does not isolate either fix's performance effect. The earlier
incomplete-image 1272 values are not a valid before arm for that inference.
All samples stay, including exec/key-value ratios below one; no outlier
exclusion or ratio-of-medians substitution is made. The host remains shared.
The two read-only stack diagnostics overlap briefly (one second each), and
CORE's composed reader starts only after these pairs finish.

The actual image still has material overhead: fork about 13.6%, exec 15.1%,
key-value 4.6%, file stat 26.0% and socket 22.0% at these paired medians.
This is not a universal close-to-Native result or a positive specialization
beating Native. The older large-application ratios retain their own cohorts;
these syscall shapes cannot replace their thresholds or the 64-byte pread
headroom comparison. A sparse file-method specialization still needs its
own matching generic denominator, rather than borrowing the full-image cost.

Raw roots are attribution/20261117-cpu-coordinate-isolation-pinned-{fork,syscalls}
and the corresponding bodies directory. The complete extracts are
fork-pairs-20261117-rebuilt.csv, syscall-pairs-20261117-rebuilt.csv and
syscall-summary-20261117-rebuilt.csv. All original raw and prior qualified
results remain. These are development measurements; final freeze reruns and
paper numbers are unchanged.

### Native source read effects: correct precision, no read-body reduction yet

The original decoded GS MOV can have no memory clobber, while the lowered
KOperation used a broad write-all clobber. The shared compiler now retains
that actual source distinction: the invocation stays volatile; a source read
without a memory clobber gets memory(read); a source with a memory clobber
keeps the original broad barrier. This uses the existing decoder's
memoryClobber fact, not a verifier fact or a new instruction/check. Unknown
or direct callers keep the conservative default. The existing kernel read
helper lowering already uses the same LLVM readonly effect.

Host 1306 passes 266 assertions in five seconds: an ordinary load before and
after the CPU read folds to one when the source supplies no barrier, while
an explicit source barrier retains two. The existing host binary is then
extended to check an unused volatile read still executes; 1309 passes
271 assertions in five seconds. No host test node is added. Existing KVM
node 1308 passes in 37 target seconds: defined/external storage, three routes,
four guest CPUs, six normal loads, 768 exact CPU-number comparisons, zero
failures and direct GS/no CALL in each loaded JIT body. Native stays
c6acd9425e. These controls establish source-effect preservation, not a
complete-image performance gain.

For actual body feedback, the prior compiler-derived read cohort's 33 names
are resolved against the current Source index. The canonical lower_unit
pipeline now accepts a parallel JSON cohort and calls the same existing
lower function for each unit, writing the same shared unit outputs. It is
not a second compiler pipeline or private build. Job 1307 uses 24 workers,
takes 97 seconds including shared tool rebuild, and finishes all 33 units.
Before/after direct BPF frame metrics are exactly equal: 1988 instruction
slots, 63 stores and 75 loads. All program outputs retain pre-batch mtimes
under the existing equal-byte output retention. Fresh assembly contains the
readonly CPU attributes in get_current, vfs_read and fdget, so the change
is present rather than an entirely unexercised option. Other shared compiler
changes can also reach this re-emission; the cohort is source-matched, not
an isolated compiler-binary A/B experiment.

There is therefore no demonstrated reduction in these real read bodies from
this change. Direct BPF frame accesses include locals and are not allocator-
only spills. The fixture's one-load reduction cannot be converted into a
Native speedup or credited against the specialization threshold. No new
whole-image rebuild or timing replay was queued for this neutral subset;
future justified compiler/JIT changes are batched before the next complete
confirmation. Installed-image ratios from 1301 precede this source-effect
change and remain attached to that actual image. The complete static extract
is cpu-read-effects-20261117.csv; both raw phases and all focused results stay
in their recorded paths. A valid scoped optimization beating Native remains
open after the current overhead work.

### Frame transfer descriptions and symbolic-load allocation, November 17

Question: can the ordinary LLVM spill machinery recognize BPF frame accesses,
and can an allocation preference expose more of the existing x86 JIT's
in-place symbolic-load fold without introducing a new JIT rule or run-time
check?

The compiler now supplies LLVM's stack-slot load/store callbacks for existing
zero-offset 32- and 64-bit register transfers, including their actual byte
width. Ordered memory accesses remain ordered. Allocator-generated spills
also retain their actual frame object, access width and alignment as machine
memory operands. The existing narrow-slot packing pass updates both the
instruction's frame index and its memory description, including its new
four-byte alignment. These are compiler memory facts, not verifier results,
new admission requirements or additional executed checks.

The first callback implementation treated an absent optional memory operand
as an unknown ordering barrier. Source ce4ba88440 retains recognition when
that optional annotation is absent; explicit ordered operands remain excluded
from disposable-spill recognition. Source 3b5c745c3f keeps packed-slot alignment
honest. The header landed while 1313 was building the shared compiler; its
installed compiler timestamp is later than that header. The pipeline start
still records bdc8f587a6. This subset therefore does not isolate the two
commits as separate compiler treatments.

Jobs 1310, 1311 and 1313 re-emit the same 33 derived read bodies through the
canonical Source-unit pipeline with 24 workers. Every body compiles. Before
and after each change the totals remain **1,988 BPF instruction slots,
63 direct frame stores and 75 direct frame loads**. These descriptions supply
no demonstrated static reduction on that real cohort. The per-definition
before/after rows are in
[frame-transfer-controls-20261117.csv](frame-transfer-controls-20261117.csv).
These direct frame accesses include locals; they are not allocator-only
spills or dynamic workload traffic.

A second change adds a soft register-allocation preference when a symbolic
address has one non-debug load use: prefer one physical register for the
address and the loaded result. The allocator retains its ordinary live-range
interference, register classes and reservations, including narrow aliases.
The preference does not force a tie, remove a load or alter the source's
memory operation. It uses no function-name selection or verifier facts. The
existing x86 JIT supplies the already validated in-place RIP-relative load.

The diagnostic cohort unions the previously derived 33 read definitions with
the existing fourteen-body fork diagnostic. Job 1314 emits all 47 definitions
in three modes, 141 emissions total, from retained current lowered inputs;
all 47 hint-on/off pairs have identical machine input before allocation.
The debug-stripped reserved-register comparison remains separate because its
source contracts differ. Job 1315 scans those retained machine dumps.

| Same-source allocation comparison | Hints disabled | Hints enabled |
| --- | ---: | ---: |
| All frame stores / loads, 47 bodies | 165 / 248 | 165 / 248 |
| Introduced frame objects | 59 | 59 |
| Introduced-object stores / loads | 90 / 239 | 90 / 239 |
| Adjacent symbolic-address/load pairs | 36 | 36 |
| Address and load result in the same register | 23 | 30 |
| Address and load result in different registers | 13 | 6 |

All seven changed pairs occur in iov_iter_zero. No fork-body pair improves in
this subset. These are own-body diagnostic observations, not a narrower
production optimization or an isolated improvement on the timed pread path.
[All machine-level rows](symbolic-load-hints-20261117.csv) retain both 1314's
option-on comparison and 1321's final default-on/off confirmation. The latter
again has 47 identical pre-allocation inputs and unchanged frame totals;
its 47 canonical Source-unit lowerings also all finish compiled.

The existing address-model control now records the original compiler-selected
registers and determines its expected JIT shape from that input, rather than
assuming every unedited object uses different registers. Explicit `_overwrite`
fixtures stay labelled separately. Jobs 1316 and 1322 each export all 32
existing address/load controls and execute them on 256 patterns in KVM,
including seven widths/sign extensions in both kernel and PIC address models.
All fourteen unedited scalar-load objects already use one register, and their
exported RIP-relative loads return the expected values. Job 1322 uses the
production default with no backend-option override. The existing nested-call
oracle also passes 4,096 inputs and four fields, **16,384 value comparisons
with zero errors**, on the trusted tier; neither run establishes normal
verification of that oracle. No host test node was added.

The actual improved component is re-emitted from its existing retained load
IR, with only the allocation option differing. The same target-binding,
constant-pool, frame and export modules prepare both arms. Each arm loads in
its own parallel guest of the sole Native base, kernel c6acd9425e. The diagnostic
selects every improved body from the preceding comparison; it supplies no
production function list. Job 1320 exports both actual bodies successfully:

| Actual iov_iter_zero JIT body | Hints disabled | Hints enabled |
| --- | ---: | ---: |
| Machine instructions | 578 | 571 |
| Code bytes | 2,070 | 2,038 |
| RIP-relative operands | 12 | 12 |
| Load/export status | Trusted success | Trusted success |

[The exported-body rows](symbolic-load-jit-20261117.csv) establish **seven
fewer machine instructions and 32 fewer code bytes**, approximately 1.21% and
1.55%, respectively. They establish loading and JIT emission, not invocation
of the full component. The separate scalar controls execute the affected load
encodings. The component's complete semantics still need the ordinary full
confirmation and workload comparison.

Intermediate failures remain recorded: 1317 stopped before a guest because
the preparation adapter omitted entries.json; 1318's combined plan rejected
two versions of the same publication target before attempting any load.
Independent parallel plans preserve the existing loader rule. Job 1319 then
exports both bodies, but the old disassembly counter misses short addresses
in relocatable ELF and incorrectly prints zero instructions. Source
e842370a23 fixes that counter; final 1320 records 578/571. All earlier raw
plans, logs and receipts stay; none is relabelled a compiler refusal.

Source d282ca8027 enables the validated preference by default. Raw evidence
is under TREE/raw/attribution/20261117-symbolic-hints,
20261117-symbolic-hints-scan, 20261117-symbolic-load-execution,
20261117-symbolic-real-bodies-counted and 20261117-symbolic-default-kvm.
[source-model-results.csv](source-model-results.csv) keeps every subset outcome.
Native and the installed 1300 image are unchanged. The latter predates these
compiler changes. Current ten-pair costs therefore remain fork **1.135946**,
exec **1.150825** and key-value **1.046170**, with the previously published
ranges and instrumentation limits. The initialized pread workload does not
exercise the zero-fill path shown here, so this static gain cannot be converted
into a saving against its 2.4087% whole-compiled threshold or a positive
specialization result. Batch this compiler change into the next justified
image confirmation; the paper, benchmark setup and six definitions stay as
written.

### M10 relaxation checks on the restored current image, November 17

The maintainer's audit requested a fresh normal-only check on image 1300
after earlier dependent jobs died before execution. Job 1326 is submitted
without a producer dependency and finishes all three existing targets in
78 seconds. It records parent 7580fe2b85 / kernel c6acd9425e and uses the
current Native base and installed AOT1300, both unchanged by this check.

The two retained actual components use the fresh reference candidate from
raw/attribution/20261116-m10-loop-reference/input-versions/candidate/files.json.
Native and AOT run in parallel, each with 8 GiB and the existing 60 CPU-second
load budget. The exporter is normal-only: no trusted retry supplies a success.

| Actual component | Native normal load | Current AOT normal load |
| --- | --- | --- |
| filemap_get_entry | Verified | Verified |
| alloc_pid | Budget exceeded,−62 | Budget exceeded,−62 |

The accepted filemap body processes 126 instructions, with reported verification
times 12,748 us Native and 6,346 us AOT. These are individual load diagnostics,
not a verifier-speed benchmark. Both alloc_pid attempts exhaust 60 CPU seconds
and supply no terminal rejection or admission. They do not prove that the
process component is verified. This normal-load subset does not relabel
CORE's four-component milestone or demonstrate live publication/execution of
these two actual components.

The existing source-address atomic32/64 fixtures then load normally and each
execute 256 inputs correctly. The bounded native-source stack fixture also
loads normally and executes256 inputs; its ordinary BPF control still refuses
with −13 and executes zero inputs. All 768 positive observations match the
expected result 17. No source truncation, mask, fabricated heap-field bound,
new run-time/verifier check or compiler rewrite from verifier facts was added.
The rows and remaining budget outcomes are in
[source-model-results.csv](source-model-results.csv). Raw is
TREE/raw/attribution/20261117-m10-current-image-normal, and step timings are
in raw/steps-m10-current-image-normal.

For the compiler boot-order instruction, units.mk's tools target already
calls lower_unit.tools and the shared build_all. Its PLUGINS list contains
both abi.so and subprograms.so, so no second installer is introduced. The
new affected-cohort mode in the existing boot diagnostic refreshes those
shared tools and canonical selected units before packaging/exporting them;
it refreshes the compilation index too, so stale compiled labels cannot
select an old object after a current lowering failure. It boots one subset
in the sole image path and restores the retained known-good full manifest
in place. The source/model and scalar controls above do not substitute for
that real subset boot. Case-study runs stop on November 20 at 12:00 UTC; no
full export is submitted before the affected-unit boot result.


### Affected compiler subset boots and full-component normal loads, November 17

Question: can the changed compiler boot its affected units before a full image
export, and which of the four retained real component versions load normally
on the current Native base and AOT image? These are focused correctness
checks, with the existing measurement definitions unchanged.

Jobs 1327–1329 use the single canonical source/build tree and kernel
c6acd9425e. The affected diagnostic cohort combines the prior 47 read/fork
units with the previously failing CPU-coordinate unit, mem_cgroup_css_alloc.
The shared tools refresh both abi.so and subprograms.so. All 48 units finish
current lowering; the ordinary preparation and exporter emit their subset.
No full export is run. Job 1327 stops before preparation because the script
module path is missing. After that adapter fix, 1328 completes lowering and
export, then stops before linking because capture binding looked for Source
in the report directory. Job 1329, source d340c88804, reuses that completed
export and binds against the canonical prepared Source. Every failed attempt
and its raw output remain available.

The subset replaces the sole AOT image in place. Actual Native and subset
AOT KVM boots run in parallel, with four vCPUs and 2 GiB per guest. Afterward
the retained known-good full manifest from producer 1300 is linked back into
the same image path and compared with Native again. Both links and both
functional comparisons pass in 194 seconds. The six deterministic output
modes match in each comparison: syscall, file-mask, page-fault,
context-switch, file-fault and c-paths. The 24 per-boot/mode observations are
in [compiler-subset-boot-20261117.csv](compiler-subset-boot-20261117.csv).
Boot success does not establish invocation of every selected function, a
performance gain, full-image coverage or a full export of the new compiler.
The restored full manifest retains producer 1300's old compiled objects;
the relinked image is 6,566,912 bytes (mtime_ns 1794900692552075985), while
Native remains 5,022,720 bytes (mtime_ns 1794885071234767836);
there is still one image and one Native base. Raw evidence is
TREE/raw/attribution/20261117-compiler-subset-capture/subset-boot, with the
completed subset export retained under
20261117-compiler-subset-boot-import/subset-boot.

Next, jobs 1330 and 1331 check the actual four-component original and changed
packages from raw/components/pair-four-refresh-20261116/pair.json. Each
version has its own preparation plan; Native and the restored AOT load its
four objects in parallel. The existing normal-only exporter uses two load
workers, 8 GiB per guest and the unchanged 60 CPU-second per-load budget.
The 300-second guest deadline accommodates the batch. The two jobs are
serialized because an unrelated visible opt process consumes about 32 GiB;
this avoids overlapping two 24 GiB job reservations. The target durations
are 14 and 21 seconds. No trusted retry or live publication is part of these
normal-load diagnostics.

| Actual component | Original on Native / AOT | Changed on Native / AOT |
| --- | --- | --- |
| alloc_pid | Both refused, −13, nullable entry pointer | Both refused, −13, nullable entry pointer |
| filemap_get_entry | Both verified | Both verified |
| inet_hash_connect | Both verified | Both verified |
| loop_add | Both refused, −13, nullable untrusted pointer | Both refused, −13, nullable untrusted pointer |

All 16 observations and first diagnostics are in
[m10-four-normal-20261117.csv](m10-four-normal-20261117.csv). alloc_pid stops
at instruction 3, `R6 invalid mem access 'mem_or_null'`. loop_add stops at
instruction 114 in the original and 130 in the changed version,
`R9 invalid mem access 'untrusted_ptr_or_null_'`. The driver return follows
`__blk_mq_alloc_disk` and an IS_ERR comparison; that comparison alone leaves
NULL possible in the current model. Each retained object reports
source_invariant_metadata=false. These input packages differ from job 1326's
fresh reference candidate, whose alloc_pid reaches the CPU budget. A refusal
of these retained objects is not that candidate's terminal verdict, and the
metadata difference alone does not establish which later failure a fresh
source lowering would reach. Raw plans, ordinary load logs and full verifier
traces remain under TREE/raw/attribution/20261117-m10-four-original and
20261117-m10-four-changed. The milestone still includes two trusted component
families; this result cannot be described as all four normally verified.

The required affected-unit boot and current-image normal checks are now
executed. The remaining generic work is the source entry/call pointer
contract and the fresh process candidate's state growth, preserving real
source assumptions and pointer/resource facts. No unconditional NULL
relaxation, fabricated field bound or new runtime check was added. Current
paired performance remains fork 1.135946, exec 1.150825 and key-value 1.046170;
these new correctness jobs supply no replacement timing cohort. Case-study
runs still stop November 20 at 12:00 UTC. Paper numbers remain frozen.


The next source-contract refresh is recorded separately from those retained
objects. Source 126d3eb07d extends the existing version adapter to accept
multiple retained packages and optional original-package field facts. Its
changed inputs inherit only the original functions' field paths through
original_facts; they never acquire their own newly unchecked accesses as
original permissions. It reuses the metadata-only native-object description
pass, per-unit target-operation binding, backend and packager. No kernel,
verifier, runtime check or additional compilation pipeline is introduced.

Initial job 1332 stops after 42 seconds while importing the shared ELF module:
another workstream's in-progress edit temporarily has inconsistent indentation at
line 212. It reaches no guest, load or image writer. The file parses at the
next inspection; its foreign edits are preserved and its owner is notified.
Dependent 1333 never starts. These setup outcomes remain in the CSV and raw
steps-m10-four-source-original/perf-m10-input-versions.log. They do not change
any component's normal-load verdict. Replacement checks consume committed
shared source; their actual outcomes will be recorded with their own jobs.


The committed-source replacements complete as jobs 1334 and 1336. The
former records pipeline revision 191d8a1d41, the latter a8a88ca52b, both
kernel c6acd9425e; the version adapter is the same. Preparation takes two
seconds in each; normal verification takes 65 seconds for original and five
seconds for changed inputs. All four inputs per version are re-emitted
through the metadata-only native-object description pass and backend with
only the original packages' field facts. The target binding names are
resolved against the installed AOT type graph as in the normal producer.

| Actual re-emitted component | Original, Native / AOT | Changed, Native / AOT |
| --- | --- | --- |
| alloc_pid | Both exhaust 60 CPU seconds | Both refuse nullable parent-walk pointer at instruction 90 |
| filemap_get_entry | Both verified | Both verified |
| inet_hash_connect | Both verified | Both verified |
| loop_add | Both verified | Both verified |

The 16 rows are in [m10-four-source-normal-20261117.csv](m10-four-source-normal-20261117.csv).
They demonstrate normal loading, with no trusted retry or execution. The
loop_add early refusal of the old packages therefore does not describe
these source-scoped objects. The changed process stops on the second
iteration's tmp->pid_max access: the original-fact set contains only
arg0:ns and arg1:arg_set_tid because the existing field-path encoder drops
recursive PHIs. The split loop's actual parent walk has no matching fact.
The original process's budget result remains separate. Raw is
TREE/raw/attribution/20261117-m10-four-source-{original,changed}-committed.
These new inputs do not retroactively upgrade CORE's earlier transaction.

The subsequent generic field-path repair represents recursive expressions
with finite structural back-references, retaining each original field offset
and source root rather than inventing an iteration bound. Its existing host
test includes an unchanged next-field walk, a changed other-field negative
and an always-guarded walk. Initial job 1339 fails that last negative: source
NULL tests rotated onto both PHI incoming edges were not recognized by the
old source-use collector. The failed test prevents any downstream component
load in that job. Source a849c5b15b extends the existing branch-only query to
those actual incoming checks; cycles of evidence still supply no proof.
Optimizer nonnull attributes, pointer type names and field bounds are not
inputs. The precise intended behavior is: An unchanged recursive field walk
may retain the original source-use condition; a different link field or an
always-guarded source walk acquires no unchecked permission. No executable
instruction, runtime check, kernel verifier rule or trip limit is added.
The replacement host and actual-component checks have their own pending job
and must supply the result before this is described as passing.


Replacement job 1340, parent 38ef3d01ea / kernel c6acd9425e, passes the
existing host node in 71.92 seconds (including its incremental compiler
consumers). The whole host target takes 89 seconds, input emission 42 seconds
and normal loading four seconds. Its unchanged-field, changed-field and
rotated-guard negatives all pass; the prior newly introduced unchecked q
access remains excluded too. Source permissions are not optimizer facts.

The three changed file-system, network and driver components still verify
normally on BOTH images. The changed process now advances through the
recursive parent read and reaches a terminal stack-bound refusal at
instruction 91: `invalid write to stack R1 off=0 size=4`. The verifier visits
596 instructions, stack depth 336 bytes, 13 total/peak states, in 9,027 us
Native / 7,535 us AOT. Without a closed invariant for the mutable namespace
level, the modeled array-writing pointer can reach fp0. The actual early
nullable-pointer refusal is repaired for these inputs; complete process
admission remains unestablished. The original version's separate 60-second
budget result is unchanged. No field maximum of 32, truncation, inserted
branch or arbitrary iteration cap is supplied. The eight new normal rows
are appended to m10-four-source-normal-20261117.csv. This is generic
source-contract transport, without a Native workload gain or transaction
publication claim. Its affected-unit boot is queued behind the current
image reader, before any subsequent full export.


The final affected-unit confirmation is job 1342, requested 38ef3d01ea and
actually starting a094f6f0d8 / kernel c6acd9425e. Its real dependency is the
completed ROS 2 image reader 1341. It finishes in 755 seconds: both shared
plugins refresh, all 48 affected canonical units compile, and their ordinary
subset preparation/export completes. A shared-header dependency also
rebuilds the units tool and re-extracts the same canonical Source with 24
workers; no private source tree or full-image export is introduced.

Both subset and full-restoration links return zero. Native versus subset
AOT and Native versus restored full AOT each pass the same six-mode
functional comparison, four real KVM boots total. The 24 added observations
are in compiler-subset-boot-20261117.csv; they do not establish that every
selected body was invoked or that a new full image has been exported.
The retained producer-1300 full manifest is restored into the sole image
path. Final Native is unchanged at 5,022,720 bytes / mtime_ns
1794885071234767836; relinked AOT is 6,566,912 bytes /
1794904470215996343. The changed timestamp is not a new performance cohort
or a full export of these source-contract changes. Every subset plan,
load/export result, link log and boot output remains under
TREE/raw/attribution/20261117-recursive-source-subset-boot/subset-boot.
The compiler's affected-unit boot requirement is now met; a final existing
47-definition MIR comparison follows its producer to check code-shape
stability. Paired performance numbers and their source cohorts remain as
previously published.


Job 1347 completes that existing body diagnostic in 157 seconds, including
incremental shared-tool refresh. Requested revision a56d8b539e is contained
in actual pipeline revision 59df9dfe33, kernel c6acd9425e. It waits for
1342's canonical unit production, then emits the same 47 prior read/fork
definitions in the three existing modes, all 141 attempts completing.
Against job 1321's retained default-on result, every one of the 47
source-ABI pre-allocation inputs is identical, and every normalized
post-allocation MIR body is identical too. The existing normalizer drops
debug records/locations while retaining operands, CFG and memory operands;
this is an instruction/allocation-shape comparison, not final ELF identity.

Both source-ABI cohorts retain 165 frame stores, 248 frame loads, 59
allocator-introduced frame objects, 90 stores and 239 loads to those new
objects. The hint-disabled control also retains 165/248; the debug-stripped
reserved-register control has different source contracts and is not used
as an isolated allocator improvement. Static accesses include locals and
lack dynamic-frequency weighting. The 94 before/after rows are in
[source-facts-body-effects-20261117.csv](source-facts-body-effects-20261117.csv),
with full MIR under TREE/raw/attribution/20261117-source-facts-body-effects
and retained reference 20261117-symbolic-default. Thus these actual
source-contract repairs supply no demonstrated static spill reduction or
paired timing gain. The earlier iov_iter_zero address-hint gain remains a
separate result; its initialized-pread limitation still applies.

All own checks through 1347 are complete, and the affected-unit subset and
restored-full boot proof have passed. No new full export or unchanged timing
rerun is warranted for this neutral body result. Current ten-pair costs
remain fork 1.135946, exec 1.150825 and key-value 1.046170 against Native,
with the earlier cohort's ranges and instrumentation. Positive valid
specialization still has to cross its own Native threshold. The source
contract mechanism is tested; the mutable namespace bound, original process
verification budget and real-time kernel-path attribution remain open.


### Reused symbolic addresses: controlled allocation trial, November 17

Question: can soft register preferences recover additional address/load
coalescing when a symbolic address has more than one source use? The existing
LLVM BPF register-allocation hook can express preferences for all ordinary
load users, with normal interference, register classes and reservations
still authoritative. Source 8681fa96e9 adds the opt-in diagnostic
--bpf-symbolic-load-single-use=false. The default stays single-use; no forced
tie, extra physical register, JIT/kernel change or runtime check is added.

Job 1349, actual/requested 8681fa96e9 / kernel c6acd9425e, builds the same
shared backend and emits the existing 47 read/fork definitions in four modes,
all 188 attempts completing in 29 seconds. All 47 expanded-hint inputs match
their default pre-allocation inputs, and their normalized post-allocation
MIR is identical too. Both retain 165 frame stores, 248 frame loads, 59 new
frame objects, 90 stores and 239 loads to introduced objects. Those are
static accesses, including locals, without dynamic weights. The 94 direct
comparison rows are in
[multi-use-symbolic-hints-20261117.csv](multi-use-symbolic-hints-20261117.csv).
Raw remains under TREE/raw/attribution/20261117-multi-use-symbolic-hints.

This trial supplies no demonstrated body or workload gain, so the default
is not expanded and no image/timing rerun is queued for it. The retained
physical-pair diagnostic also distinguishes the last six different-register
pairs: only the iov_iter_zero pair carries a killed-address marker; the five
fork/cgroup pairs lack that marker. That absence alone is not a liveness
proof, and the former remains outside initialized pread. They cannot all be
counted as removable address instructions. Native/image costs retain the
previous ten-pair results: fork 1.135946, exec 1.150825 and key-value
1.046170. A positive valid specialization still has to cross its own Native
threshold; this neutral allocation trial does not lower it.


### Constructor return layout evidence and default subset boots, November 17

Question: can the existing source writer inventory retain the destination
layout of returned allocation calls across error-pointer alternatives, distinct
returned call roots and known ABI alignment metadata, without granting an
object capability or a mutable-field invariant? The existing effect-field-writes
implementation is extended; there is no separate pipeline or runtime change.
The benchmark, six-number definitions, design and paper stay unchanged.

Sources 30fff3d437, 76d33d0708 and 1310ce3f14 retain distinct returned call
identities while omitting integer-address alternatives from nominal object
roots. An unreturned allocation does not inherit another call's return layout.
A return through an unknown loaded pointer still leaves the return-root result
unresolved. The layout-only source return lookup reuses the existing valid
ABI-alignment metadata handling; its ordinary capability consumers retain
their default policy. Unknown record roles remain unresolved. Every returned
layout binding still has unresolvedStorage=true: layout evidence supplies no
allocation identity, non-nullness, lifetime, publication phase or read bound.
Source instructions are unchanged.

The existing host test node now exercises six constructor cases: error-pointer
and NULL alternatives, two distinct returned calls, an additional unreturned
call, a loaded-pointer alternative and integer-only returns. Its Native type
fixture deliberately omits constructor FUNC records, matching the actual
private-constructor situation. Valid ABI alignment is retained; a separate
unknown-role variant receives no returned layout binding. All writer graphs
remain open, read promotions remain zero, and the source bitcode stays byte
identical. The prior 21 source-pointer-word cases run in the same node; no host
test node or verifier check is added.

| Job | Actual source | Focused result | Actual namespace level destination |
| --- | --- | --- | --- |
| 1352 | 5e18285cc8 | Two current Native frontend diagnostics, 24 s | Source layout candidate |
| 1354 | 30fff3d437 | Host fixture invocation failed, 26 s; actual-input stage unstarted | Unobserved |
| 1355 | 2dda62d43e | 21 pointer and 5 constructor cases pass, then actual inputs, 3 s | Source layout candidate |
| 1357 | 76d33d0708 | 21 pointer and 6 constructor cases pass, then actual inputs, 27 s | Source layout candidate |
| 1359 | 1310ce3f14 | Same cases plus unknown-role negative pass, then actual inputs, 27 s | Source layout candidate |
| 1360 | 69826e5eb6 | Default affected-unit subset and restored-full KVM comparisons pass, 571 s | No new field invariant claimed |

Job 1354 omitted required pointer-table/nullability fixture arguments. The
failure preceded any actual-input diagnostic or guest; 2dda62d43e repairs the
invocation. The failed log is retained, rather than counted as a production
compiler failure or a passing test. All runs use kernel c6acd9425e and the
canonical isolation configuration. The actual diagnostic inputs are current
kernel/pid.preopt.bc and kernel/pid_namespace.preopt.bc from the shared Native
frontend store, with always-inline,function(mem2reg) for source inspection.
These diagnostic passes do not change production lowering.

The actual create_pid_namespace store remains instruction 76, Native BTF
pid_namespace 96950, level at byte 176, width four, local guarded maximum 32,
source_layout_candidate_source_branch, read_promotion=0. Its top-level source
and Native declarations have equal 576-byte size and 16 fields, and the
Native FUNC record is absent. Neither the distinct-root recovery nor the
known-alignment change converts this actual destination to a returned-object
binding. Further diagnosis of the complete structural match and root walk is
needed; a nested-layout mismatch is a possibility, not an established cause.
The four actual observations are in
[constructor-local-evidence-20261117.csv](constructor-local-evidence-20261117.csv).
Raw directories are TREE/raw/attribution/20261117-constructor-return-baseline,
constructor-return-outputs, constructor-return-roots and
constructor-layout-alignment, each latter name with the same 20261117- prefix.
The failed fixture remains in TREE/raw/steps-constructor-return-layout.

Even a successful nominal binding would leave all writers, aliases, bulk and
assembly effects, construction, lifetime and replacement closure to establish.
This work does not justify a heap-field <=32 contract. The changed alloc_pid
still has its prior normal-verifier refusal at instruction 91, invalid stack
write at fp0; its original version's separate 60-second budget result remains
distinct. The other three component families' prior normal verification
results do not establish process-component verification or live publication.

Before any full export, job 1360 refreshes both shared compiler plugins/tools,
lowers the same affected 48 units with 24 workers, performs the ordinary subset
export, then boots Native and that subset image. It restores the retained full
producer-1300 manifest into the sole image and boots Native and the restored
image. Both six-mode functional output comparisons are equal; subset_link
and restore_link return zero. These are four real KVM boots, not assertions
that every body in the subset was dynamically invoked. The 24 functional
observations append to
[compiler-subset-boot-20261117.csv](compiler-subset-boot-20261117.csv), with raw
TREE/raw/attribution/20261117-constructor-default-subset-boot/subset-boot.
The final sole compiled image is 6,566,912 bytes, mtime_ns
1794907987164738174; Native remains 5,022,720 bytes, mtime_ns
1794885071234767836. No new full export or base is created.

Conclusion: the generic layout evidence has focused positive and negative
controls and the default compiler has passed its affected-unit boot proof.
The actual process bound stays open. No new performance cohort is inferred;
current ten-pair costs remain fork 1.135946, exec 1.150825 and key-value
1.046170 versus Native. The reused-address allocation trial also stays
neutral. Its CSV now explicitly names each pre-allocation reference
(reserved-control for source-abi, source-abi for the opt-in trial) and the
post-allocation source-abi reference, preventing those two comparisons from
being confused. A positive valid specialization still has to exceed its own
Native threshold.


### Actual returned layout matches; joined writer inventory, November 17

The optional --return-layouts report in the existing effect-field-writes tool
answers the unresolved matching question above without changing any decision.
Job 1361 (source 89e360aa2a) fails in ten seconds while building this diagnostic:
LLVM DITypeRefArray has size(), not empty(). No host fixture or actual input
runs. Source 9461035620 fixes the interface spelling. Job 1362, actual
9461035620 / kernel c6acd9425e, then passes the same 21 source-pointer-word
and six constructor cases, plus valid/unknown-role report assertions, in 25
seconds, followed by both current actual frontend inputs in two seconds.

The actual create_pid_namespace report resolves sourceReturnStorage to Native
BTF 96950 and objectParameterLayout=true. All 16 immediate members have equal
names, offsets, widths and matching member type layouts; declaration tags do
not obstruct the result. This rules out the hypothesized nested-layout
mismatch in this input. The earlier candidate-only writer row was not evidence
that its complete source return type failed to match.

Inspection instead identifies the existing loadingBindingsImpl distinction:
PHI/select destinations are expanded only in its non-bounded mode. The scalar
all-writer inventory uses bounded mode, so a write through the two allocation
results' PHI remains a layout candidate despite independently matching roots.
Source ee4346bcb4, integrated 5e830449ee, applies the SAME alternative walk to
both modes, preserving each mode on recursion. Every alternative must resolve;
unknown/cyclic alternatives remain unresolved. All returned alternatives retain
unresolvedStorage=true. The union supplies no direct pointer capability,
non-nullness, allocation/alias identity, lifetime or publication fact.

The existing constructor node gains one joined-destination case with two
independent allocator calls, one guarded store and a returned PHI. Job 1363
fails its fixture in 25 seconds before actual inputs: the test incorrectly
expects the direct-pointer report to resolve that PHI. The all-writer bound
rows already record the guarded store. The direct report intentionally uses
pointerBinding, whereas the writer inventory uses loadingBindings. Source
36527de799 corrects this distinction in the expectation and documentation;
it still requires the joined store's source_branch evidence and open writer
graph. Separately, source f402bcafd9 counts this one scalar store once per
declaring field when both alternatives name that field, using the existing
per-store field set. Its added assertion requires one joined bound row. These
fixes change inventory accounting, not any of the six coverage definitions.
Failed build and fixture evidence is retained; neither is a passing guest run.


Final job 1365 / 1794908637310994056, actual/requested 36527de799 /
c6acd9425e, passes all 21 pointer and seven constructor cases, including
unknown-role negatives and exactly one joined scalar-store observation, in
25 seconds. Both actual frontend diagnostics finish in one further second.
The actual level row is now instruction 76, BTF 96950, byte 176, four bytes,
maximum 32, source_branch, read_promotion=0. Its declaring-field summary has
one write, one source-guarded write, 144 unknown writers, one unknown scalar
span, writer_graph_closed=0 and read_promotion=0. Thus the local constructor
write is tied to the declared destination, while the mutable-field invariant
remains open. The direct pointer report still leaves the PHI unresolved.

[constructor-local-evidence-20261117.csv](constructor-local-evidence-20261117.csv)
adds before/after actual rows from 1362 and 1365. Optional full return-layout
reports and field summaries remain under
TREE/raw/attribution/20261117-constructor-return-match-size and
20261117-constructor-joined-inventory; the failed attempts remain in
steps-constructor-return-match-diagnostic and
attribution/20261117-constructor-joined-writers. All job outcomes append to
source-model-results.csv. These later changes affect diagnostic writer
inventory and reporting; they add no production lowering, runtime check,
field contract, BTF rewrite, guest, image writer or full export. The prior
1360 subset/restore boot proof remains scoped to its recorded source.

Conclusion: the actual record match succeeds and the joined destination
inventory now retains its guarded writer once per field. Establishing all
writers and alias, lifetime and replacement closure still precedes any
mutable-field read permission. No new normal-verifier outcome, live
publication or performance gain follows. Isolation configuration costs stay
fork 1.135946, exec 1.150825 and key-value 1.046170 times Native from the
prior ten-pair cohort. The valid specialization threshold remains open.


### Explicit initializer padding and retained unresolved spans, November 17

Question: are explicit padding bytes in matched global objects incorrectly
polluting scalar-field initialization obligations? The same writer inventory
recurses through LLVM global initializers, including explicit [N x i8] padding.
Its prior storedField lookup treated a byte in padding as an unresolved scalar
field, even when the complete original object layout was already matched.

Source 35a02e7c72 extends the existing host node's stored record to physical
alignment eight and adds a seed initializer with value seven and four explicit
padding bytes. Baseline job 1368 fails as expected in 26 seconds: all four bytes
are counted as partial_or_unbound_scalar_initializer. Requested 12efda5dfc
predates rebase; the pipeline explicitly records actual 35a02e7c72. No actual
frontend stage or guest runs in this baseline. Actual source identities stay
separate from requested identities.

Source 29f6df3729 reuses writtenObjectFields, the SAME complete object-write
partition used for bulk writes. When storedField fails and the partition
succeeds with an empty field set, the initializer span names only padding.
It is retained as padding_initializer in writer-effects.tsv, supplies no
scalar value, and no longer adds an unresolved scalar-field entry. Partial
fields still overlap a field; union/bitfield or unknown extents still leave
unresolved obligations. No new compiler admission, verifier or runtime check,
source instruction change, field permission, BTF rewrite or duplicate layout
walker is introduced.

Job 1369 fails its negative fixture expectation in 26 seconds, before actual
inputs: the union global already has unbound_initializer_type, earlier than
the expected partial-scalar stage. That unresolved result remains unchanged.
Source e87c1ee796 makes the test assert that actual earlier result; bitfields
still assert partial_or_unbound_scalar_initializer. The positive record keeps
its exact seven initializer and four padding-byte effects. Final job 1370
passes the existing 21 pointer and seven constructor cases plus padding and
union/bitfield negatives in two seconds, then both actual frontend diagnostics
in one second. All graphs remain open and read promotions remain zero.

The actual inputs are the same shared Native frontend captures as job 1365,
kernel/pid.preopt.bc and kernel/pid_namespace.preopt.bc, analyzed using
always-inline,function(mem2reg) against the same Native BTF. The checkout's
kernel is now CORE's 3f43929d1d; these host diagnostics perform no kernel/base
build or guest boot, and do not relabel retained Native inputs as new builds.
The actual kernel/pid unit's unknown scalar spans fall from 151 to 15, with
136 explicit padding bytes retained as 136 effect rows. Its unknown writer
count stays 242. The other unit stays at 144 unknown writers and one unknown
scalar span. The level initializer stays zero and its constructor's guarded
maximum stays 32. Both writer_graph_closed and read_promotion remain zero.
These are diagnostic obligation categories, not the six coverage numbers.

Source d4b2e8a7e4 additionally retains the object BTF ID, byte offset and width
of each remaining unresolved scalar initializer in the existing effects table,
without changing its unresolved result. Job 1375 passes the same controls and
the coordinate/phase assertion in 25 seconds, then actual inputs in two seconds.
All 15 remaining process-unit entries have coordinates: ten in init_pid_ns,
four in pid_table_root and one in pidmap_lock. Their unresolved and phase
obligations remain explicit. No unknown category is dropped merely because
it seems unrelated to namespace.level.

[initializer-padding-20261117.csv](initializer-padding-20261117.csv) records the
six before/after field summaries. Raw is under TREE/raw/attribution with
20261117-padding-baseline, padding-partition, padding-negative-results and
padding-coordinates (each with its 20261117- prefix). Failed attempts and
queue receipts remain. No new host test node, image writer, guest or full
export is used. Prior KVM proofs retain their recorded source scope.

Conclusion: explicit padding no longer invents scalar-field uncertainty;
ambiguous initializer and all writer/alias/lifetime obligations remain open.
This does not establish the mutable namespace invariant or repair changed
alloc_pid's prior fp0 stack refusal. No new normal-verifier, transaction or
performance result follows. Isolation configuration costs stay fork 1.135946,
exec 1.150825 and key-value 1.046170 times Native from the prior ten-pair
cohort. Positive valid specialization still has to exceed its own Native
threshold. Paper, story, design, benchmark and coverage definitions are fixed.


### Current image fault-recovery records, November 17

The performance brief's remaining 397 probe loads describes an earlier image.
The earlier body-growth analysis already predicted that independent trusted
export could change that figure. Before changing another JIT path, job 1378
uses the existing compare_bodies.py on the current Native and restored full
producer-1300 AOT images, including the retained CPU feature-bit input and
bound manifest. It completes in 25 seconds. Raw special-mnemonic differences
include int3 padding and alternative-instruction effects; those differences
are diagnostic candidates, not proof that thousands of functions execute
incorrectly. This run boots nothing and changes no image.

Source 38006d94c6 extends the SAME Image table reader and body comparison to
retain BPF-specific fault-recovery records separately from other exception
entries. Stock x86 extable_fixup_types.h defines EX_DATA_TYPE_MASK=0xff and
EX_TYPE_BPF=7; current x86 bpf_jit_comp.c emits that type for probe/arena
recovery. The existing parsed relative instruction address assigns each
record to the same function owner used for other patch tables. The new raw
bpf-exception-records.csv lists Native and AOT records per existing replacement
entry; it changes neither emitted code nor any admission or coverage definition.
No new test node is added for this output-only extension.

Job 1380, requested/actual 38006d94c6 / checkout kernel 3f43929d1d, completes
the same actual-image diagnostic with the new record output in 36 seconds.
Every reported entry has zero BPF fault-recovery records. A separate short
read-only inspection through the existing ELF reader counts type 7 over the
ENTIRE __ex_table in Native and AOT, including entries without a function
owner: both totals are zero. This avoids inferring table-wide absence from
only the replacement rows. The two full-table observations and ELF sizes and
mtimes are in [body-fault-records-20261117.csv](body-fault-records-20261117.csv).
Raw full comparison output remains under
TREE/raw/attribution/20261117-current-image-fault-records/bodies, with its
prior diagnostic under 20261117-current-image-body-review/bodies. All raw
special-instruction candidates are retained rather than silently filtered.

A zero BPF recovery-record count is not an instruction count, proof that every
address-range prelude disappeared, a code-fidelity proof or a timing gain.
NativeSequence exception records have other types. The actual inputs remain
the prior boot-proven full image, not a new image built from the current
checkout's CORE kernel change. The old 397-load figure cannot serve as a
current-image optimization measurement. Any future JIT change must start
from actual current bodies and source semantics, without deriving executable
rewrites from verifier labels. This result adds no kernel build, guest,
private tree, second base or second image.

Current isolation configuration costs retain their prior ten-pair values:
fork 1.135946, exec 1.150825 and key-value 1.046170 times Native. Required
whole-compiled savings still exceed 11.9676%, 13.1058% and 4.4132%; initialized
64 KiB pread requires more than 2.4087%. Positive valid specialization remains
short of Native after the demonstrated overhead work. No current speedup is
claimed from the padding inventory or these fault-record observations.


### Upstream allocation algorithms on the retained bodies, November 17

Question: can another upstream allocator reduce the read/fork bodies' frame
traffic before another compiler default, image export or expensive paired run?
The existing stackuse.py pressure-cohort implementation now accepts
--allocation-algorithms for upstream Basic and PBQP alongside current Greedy
(source-abi) and the existing debug-stripped reserved-register control. The
same perf-register-pressure target refreshes BOTH shared compiler plugins/tools
through units.mk tools and consumes the prior automatically derived 47-unit
cohort. No second compiler, private Source/build, new algorithm implementation,
function-name admission rule or production default is added.

Final job 1387 / 1794911415786254937, actual/requested 905e8cbf98 / checkout
kernel 3f43929d1d, completes all 188 emissions in 13 seconds. Same canonical
unit IR, current shared bpf-codegen and retained Native BTF inputs; 24 workers,
40 GiB hard job budget, free memory checked and exact make dry-run passed.
No guest, installed image, base rebuild or full export is involved.

| Allocation mode | Static frame stores | Static frame loads | Introduced objects | Introduced stores / loads | Immediate input comparison |
| --- | ---: | ---: | ---: | ---: | --- |
| Current Greedy, source ABI | 165 | 248 | 59 | 90 / 239 | Reference |
| Basic, source ABI | 204 | 585 | 62 | 129 / 576 | All 47 inputs equal Greedy |
| PBQP, source ABI | 223 | 374 | Unavailable | Unavailable | Allocator-before callback unavailable |
| Greedy, reserved-register control | 174 | 253 | 63 | 99 / 244 | Debug-derived contracts differ; not an isolated allocator control |

Static accesses include source locals and have no dynamic weights. Basic's
comparison retains all normalized operands, CFG, memory operands and liveness
annotations before allocation; it is an isolated algorithm comparison on
this cohort. PBQP's output is an equal-source emission diagnostic, not an
identical-machine-input or introduced-spill comparison. Neither alternative
reduces total static accesses for any definition in this selection. There are
component tradeoffs: copy_process changes from Greedy 49 stores / 138 loads
to Basic 39 / 322, or PBQP 60 / 135. A smaller count of stores alone would
hide Basic's additional 184 loads. These observations do not prove a dynamic
slowdown, but supply no demonstrated overall gain supporting a default change.

[allocator-algorithms-20261117.csv](allocator-algorithms-20261117.csv) retains
all 188 final rows, explicit input_phase, input reference, compile outcomes
and unavailable PBQP attribution fields as empty CSV values (JSON null in
raw summary). Default source-abi pre_ra_equal still compares the existing
reserved-control, whereas Basic compares source-abi. Raw final MIR and
pre-input JSON remain under
TREE/raw/attribution/20261117-allocation-observed-output/register-pressure.

Intermediate capture mistakes stay explicit. Job 1382 (76 seconds including
tools) successfully emits all 188 objects but captures only 141 expected
before/after pairs: the guessed PBQP pass name has no before callback. Job
1383 (12 seconds) tries another named callback with the same limitation.
Neither failure is a compiler rejection or evidence of zero PBQP spills.
Job 1384 (15 seconds) retains full pass instrumentation for the actual cohort
functions and still has no PBQP allocator-before callback. Source function
names here only select debug output; all cohort compilations remain parallel
and no executable function admission or source transform is selected by name.

Job 1386 (13 seconds, requested 92518d0104, actual e950d2d398) captures the
Debug Variable Analysis boundary. That required analysis can already see
PBQP-created frame objects, so its apparent zero introduced objects is NOT
valid evidence of spill elimination. Those raw files remain for diagnosis.
Source 905e8cbf98 fixes the collector: PBQP allocator input is explicitly
unavailable, its actual post-rewriter body is still counted, and introduced
object/store/load fields stay null. It no longer calls a later analysis
snapshot the allocator input. The successful final 1387 verifies this output.
All earlier raw prefixes are allocation-algorithms, allocation-algorithms-captured,
allocation-algorithms-instrumented and allocation-algorithms-final, each with
20261117- prefix under TREE/raw/attribution. Outcomes append to the existing
source-model-results.csv. No host unit-test node or new full test is added
for this diagnostic driver extension.

Conclusion: keep Greedy and its current single-use symbolic-load preference.
No default compiler/JIT change or image/timing rerun follows these negative
static results. The next productive compiler route needs actual call-live
state or introduced-slot evidence; more unchanged global allocation-policy
sweeps or another small return-leaf fold do not address the dominant cost.
Current isolation configuration ten-pair costs remain fork 1.135946, exec
1.150825 and key-value 1.046170 times Native. Positive valid specialization
remains short of Native after the demonstrated overhead work; its saving
thresholds and the mutable-field/normal-verifier limitations remain as stated
above. Paper, benchmark, story, design and coverage definitions stay fixed.


A further short read-only check resolves another historical premise before
future call-live work: the current retained Native BTF already contains 95
function-level bpf_kop_preserved_regs declarations. Its corresponding current
unit metadata has the preserved-register table as well. This uses libbpf's
public type/name APIs, not synthetic fixture tags or a verifier result.
Earlier statements that the then-installed image lacked these declarations
belong to that earlier cohort. Availability alone establishes neither that
every call consumes them nor a spill/timing gain; existing Source-ABI MIR
already shows the read-only per-CPU invocation without the old full scratch
def set. Future lowering work must inspect the actual operation and its full
native invocation contract, not infer preservation from a helper-only proof
or rerun the old missing-declaration fixture as a production improvement.


### Existing CPU pointer producer and invocation-effect annotations, November 17

Question: did the declared register effects accidentally block an already
supported typed CPU pointer producer? bindCpuPointerProducer matched the
actual symbol and identical Native return type but rejected every additional
function annotation beyond registration and the existing payload-ID codec.
The current Native's function-level bpf_kop_preserved_regs declaration was
therefore treated as an unsupported return-type contract. Invocation register
effects do not change that return type.

The existing test_percpu_effects host node now includes four small Native BTF
controls: existing registration/payload metadata, an added function-level
preserved-register declaration, an unknown return role, and a parameter-level
declaration. Its temporary BTF fixtures use libbpf APIs; no second kernel,
Native build or image is created. Baseline 1391 fails assertion seven in ten
seconds: the added function-level register-effect tag blocks the producer.
Source 8c85dd0c70 relaxes that one annotation filter. Original symbol and
return matching, unknown roles, parameter-level annotations and tag flags
retain their existing behavior. No name list, new ABI, descriptor, source
permission, verifier/runtime/compiler admission check or Native instruction
inference is added. Final 1393 passes all 287 assertions in the SAME host
node in eight seconds. Producer metadata still grants no storage or writes.

To inspect bodies before another image run, the existing lower_unit --batch
and --collect interfaces are composed into perf-compiler-subset-lower. It
refreshes both shared plugins/tools, updates the same 48 canonical unit paths
and index, and records its lowering JSON. It does not prepare or export
objects or write an image. CORE's concurrent export1392 reads sealed bound.o
inputs under inputs/prepared, separately from these unit paths. This separates
real data dependencies without another lowerer, Source copy, build tree or lock.

Job 1394, actual/requested b786dd150b / checkout kernel 3f43929d1d, completes
48-unit lowering in 83 seconds, then all 96 pressure emissions over those
units in 12 seconds, 24 workers. On the intersection with the prior 47-body
Greedy cohort, frame stores change 165 to 164 and loads remain 248. The
representative get_current MIR previously materialized __percpu_area into r1
and passed that address to the per-CPU read operation. It now emits the
EXISTING zero-argument current_task KOperation and returns its result, removing
one LD_imm64 machine instruction and that r1 input. copy_process has one fewer
static frame store. Fourteen normalized post-allocation bodies differ.

[The 94 before/after rows](cpu-producer-body-effects-20261117.csv) retain the
same-function intersection, frame metrics and raw MIR paths. The additional
48th unit remains in raw, not silently included in the 47-body total. These
are static accesses, including locals, not dynamically weighted spill costs.
Crucially, CORE also rebuilt the Native base between these cohorts. Current
Native bzImage is 5,018,624 bytes / mtime_ns 1794912306261190810; its vmlinux
is 153,392,680 bytes / mtime_ns 1794912299654207712. The earlier cohort's
Native was 5,022,720 bytes. These are DIFFERENT base cohorts; the aggregate
body changes cannot be attributed solely to this annotation fix or promoted
to timing improvement. The direct producer filter regression has its own
host reproduction above.

Focused KVM and paired measurements are pending, not claimed passing:
1396 /1794913821917635776 uses the standard 48-unit subset link/smoke and
full-manifest restore/smoke after CORE's canonical rebuild1395. CORE found
that re-export1392 still used stale prepared Native slices, so1395 first
regenerates the canonical preparation/export/link chain. Our Source-only
work could proceed while that export ran; image writes must follow the
real current producer. That full export was already ahead of our subset
KVM proof; this actual order is recorded, not described as a pre-export
proof. No further full export is requested for this compiler fix before
consuming the subset result. The restore will use the CURRENT regenerated
full manifest, not claim the old producer1300 remains installed.

Reader1397 /1794913906398693529 follows1396: existing body comparison,
ten alternating fork pairs and ten syscall/application cycles, four vCPUs
individually pinned to host0-3, same workloads and parameters. The existing
plain contention records remain enabled; no host tracing or benchmark
change. Both image and Native base changed, so new same-base ratios are
necessary. Previous fork1.135946/exec1.150825/key-value1.046170 results remain
historical to producer1300 and its Native base, not measurements of the new
pair. A failed dependency means new proof/ratios are unobserved. Raw starts
under attribution/20261117-cpu-producer-subset-boot and
20261117-owner-producer-isolation-pairs-{fork,syscalls}. Readers/writers are
coordinated through actual queue IDs and workstream inboxes. No second image/base,
private source copy, paper/design/story/benchmark or coverage change.

### November 17: subset passes; full restoration exposes a stale manifest

The question is whether the restored CPU producer survives the real affected
unit path, and whether a full-image restore leaves a usable comparison pair.
Job 1396 /1794913821917635776 requested b786dd150b and actually ran
ca0362423e with kernel source 4e83a3af00. It completed in 465 seconds.
Its subset links and boots Native and the AOT image through the existing
six-mode low-level functional workload. All deterministic fields agree.
`compiler-subset-boot-20261117.csv` records the twelve image/mode observations.
These are two actual KVM boots; they establish affected-subset functional
agreement, with neither performance nor whole-image coverage inferred.

| Phase | Observed result |
| --- | --- |
| Affected subset link | Return code 0 |
| Native/AOT subset smoke | Two boots, six modes equal |
| Full manifest restore link | Return code 1; definition/object mismatch |
| Full restored-image smoke | Unstarted |
| Dependent paired reader 1397 | Unstarted, dependency failure |

The earliest restore error is `Additional object must define its original
function: idt_setup_from_table__batch_000_entry_1976`. The retained manifest
expects that name in `inputs/export/batch-000/objects/entry-1976-1.o`.
The existing ELF parser instead finds its sole root is
`__wk_btf_5f7072696e746b2e656270666f732e76612e30__batch_000_entry_1976`, at
offset zero, size 109. That object is 1,344 bytes, mtime_ns
1794912933809868937. Native defines `idt_setup_from_table`, rather than this
generated helper. This is direct evidence that the retained full manifest
and its numbered object disagree. It does not identify an executed compiler
fault in the subset. Job 1396 ends at 12:31:09 UTC; CORE's next canonical
repair 1399 starts later. Their timing alone cannot establish overlapping
builds as the cause. CORE is repairing the canonical preparation/export;
the actual full image remains unproven until that succeeds and boots.

Raw proof and failed restoration stay under
`raw/attribution/20261117-cpu-producer-subset-boot/subset-boot`.
Reader 1397 /1794913906398693529 has a dependency-failure receipt and no
worker log. There are no new same-base paired ratios. Historical producer
1300 costs remain fork 1.135946, exec 1.150825 and key-value 1.046170 times
its Native base; the rebuilt base is a different comparison cohort.

### November 17: shared Source staging writers

A separate real failure in CORE's canonical repair 1395 is
`FileNotFoundError: src.staging/0/10768.bc` from `filecmp.cmp` during Source
publication. CORE ran its preparation 1398 concurrently. Each extractor
shares the same staging names and moves changed bitcode to stable unit
paths, so a second publisher can move a file before the first compares it.
The queue receipt for 1395 says success, while its own log says
`chain_rc=2`; its trailing reporting commands masked the real failure.

The existing extractor now takes the existing common file-lock helper on
`src.staging/.extract.lock` around generation, stable IDs and index
publication. Its independent unit workers remain parallel. This lock is
limited to that shared writer resource; unrelated tree readers, guests and
host tests do not acquire it. Equal scratch outputs are retained, replacing
the old unlink; canonical equal bytes and timestamps stay unchanged.
No source copy, new build tree, runtime/compiler/verifier admission check or
tree/job-wide lock is added.

The existing extraction/incremental-input host node is extended to run two
simultaneous real extractors on changed tiny LLVM fixture input. It also
forces legacy equal staging output and checks retained output plus unchanged
canonical bytes/times. The host node count is unchanged. Focused job 1401
/1794919308432658985 runs this node through the canonical queue and passes
at 04a303f45c, kernel source 4e83a3af00: pytest reports 25.85 seconds,
while the profiled stage spans 119 seconds. This is a host fixture,
not a KVM execution claim. No competing canonical Source or prepared writer is started
while CORE's repair 1399 owns those inputs.

Continuation 1402 /1794919599628075424 is queued after 1399, at requested
2870278cfb, with a 40 GiB hard budget. It runs the existing retained-base
canonical AOT target first, so a masked failure of 1399 is not accepted as a
finished full image. It then reuses the same six-mode smoke through the new
smoke-only CLI, without installing another subset; body comparison and the
original ten-pair pinned fork/syscall/application reader follow only on
success. The Native base is retained rather than rebuilt by this continuation.
Every actual image/base and source identity must come from that job's outputs,
not its requested commit alone. The dry-run completes before submission;
51 GiB is available at the memory check. No result is claimed yet.

Case-study readers follow the same restored pair: 1403
/1794919663074157526 runs the original cyclictest ten pairs; 1406
/1794919821117427380 then runs ros2_control ten pairs. Each has a 12 GiB
hard budget, unchanged workload settings and per-arm plain host contention
capture. Their run directories are respectively
`raw/realtime/20261117-restored-full-control-loops` and its `-ros2` sibling.
The initial queued 1403 command included both phases; before either started,
the ROS2 target was moved to its own queued job and directory, since the
two existing collectors both use `00-native`/`00-aot` arm names. No raw run
is overwritten. All exact commands are dry-run. The image/base writer
dependency through 1406 protects the comparison inputs; unrelated host work
continues. These are pending new-base observations, not replacements for
historical results or changes to frozen benchmark definitions.

### November 17: repaired full image, new-base paired costs

Question: after refreshing canonical preparation, export and full link, does
the full image boot correctly, and what are its costs against its own Native
base? Job 1402 /1794919599628075424 actually runs 67f9c82e37 with kernel
source 4e83a3af00 (requested 2870278cfb). It finishes successfully at
15:37:33 UTC: retained-base canonical AOT continuation 1,292 seconds,
full smoke 22 seconds, body comparison 25 seconds, paired workloads 802
seconds. CORE's earlier 1399 also reports actual `chain_rc=0`; its
disassembly confirms the lock/unlock pair around the operations owner in
both images, and its regenerated manifest/object binding repairs the
definition mismatch seen by 1396. These facts supersede that failed
restoration's installed-image status while preserving its failure evidence.

The full smoke boots Native and AOT through the existing six deterministic
modes; all fields agree. Twelve image/mode rows are appended to the existing
boot CSV. This is functional smoke evidence, not a per-function execution
proof or an official coverage publication.

The comparison retains the same Native base throughout: bzImage 5,018,624
bytes / mtime_ns 1794919156527520609, vmlinux 153,392,656 bytes /
1794919144981543389. AOT bzImage is 6,550,528 bytes / 1794929003245344062;
vmlinux is 177,506,968 / 1794928991510214080. Input observations are in
`paired-inputs-20261117-restored.csv`. All twenty fork arm receipts agree on
these image identities. The syscall batch's initial receipt matches this
pair; its per-arm records contain pinning, rather than separate image
identity receipts. Both paths use four vCPUs individually pinned to host
CPUs 0–3; all forty arm pinning records match. Ten fork pairs alternate image
order. Ten syscall/application cycles also alternate order, with the original
iteration counts and five key-value repetitions per boot.

| Mode | Native arm median | AOT arm median | Median paired cost | Full paired range |
| --- | ---: | ---: | ---: | ---: |
| fork, us | 83.050000 | 93.550000 | 1.129813 | 1.036518–1.164706 |
| exec, ns | 172966.632000 | 203610.351500 | 1.178533 | 1.013479–1.437104 |
| file-fault, ns | 1159.974265 | 1421.698529 | 1.275733 | 0.209467–1.488490 |
| file-stat, ns | 405.515425 | 512.953884 | 1.264901 | 1.242651–1.266389 |
| file-write, ns | 180.293359 | 207.862597 | 1.152651 | 1.141643–1.198357 |
| getpid, ns | 79.467878 | 82.113537 | 1.033060 | 0.587726–1.038845 |
| kv, ns | 8869.795800 | 9518.201425 | 1.052593 | 0.989875–1.124990 |
| mmap, ns | 183980.958150 | 202047.198325 | 1.100112 | 0.994386–1.112864 |
| pipe, ns | 363.736190 | 384.293960 | 1.057153 | 1.054030–3.150156 |
| initialized 64 KiB pread, ns | 2614.834390 | 2656.347020 | 1.016041 | 1.001096–1.028358 |
| socket, ns | 666.425410 | 791.782990 | 1.187890 | 1.150654–1.344160 |
| write, ns | 107.189755 | 119.921210 | 1.118682 | 1.091761–1.124675 |

All ratios are computed within pairs before taking the median. Every sample
stays, including the low file-fault/getpid observations and large pipe tail;
arm-median ratios are retained separately in the CSV and not substituted.
Fork median cost is 1.12981324397, exec 1.17853340088 and key-value
1.05259279129 times Native. These are development measurements of the
repaired full image, not the older producer-1300 cohort or isolated CPU
producer optimization effects. Both base and compiled bodies changed between
those cohorts, so their differences cannot establish the effect of one fix.

Fork records plain host contention in every arm: maximum one-minute load
per arm ranges 3.70–5.71; summed vCPU runnable wait ranges
878.863565–2373.883880 ms per observation window; all guest steal fractions
are zero. Visible queue observations include 1402 and CONFIGS's 1424 memory
probe. Process names and guest/process exposure stay in raw JSONL. These
aggregate counters neither isolate a workload interval's kernel time nor
prove exclusive host CPUs; the visible namespace can omit other guests.
`fork-contention-20261117-restored.csv` retains each arm.

The syscall driver has no per-arm host observer or guest steal capture in
this completed cohort. Its twenty pinning records do not supply those
missing observations. Earlier descriptions of the reader's plain contention
coverage must therefore be limited to fork. We do not borrow fork windows
to explain the syscall tails or exclude those tails. This is a material
limit on attributing exec and key-value changes to kernel paths. The case-3
collector independently captures contention for every control-loop arm.

At these paired medians, a matching specialization must save more than
11.489797% of compiled fork time, 15.148777% of exec, 4.996499% of key-value,
or 1.578750% of this initialized 64 KiB pread time to cross Native
(`1 - 1 / ratio`). A 64-byte read or a different application needs its own
denominator. This threshold calculation supplies no observed specialization
gain; a valid version covering every file the process touches still needs
its matching transaction-published paired comparison. Material overhead
remains, particularly exec, stat and socket; this is not a universal
close-to-Native or positive-specialization result.

Raw roots are `attribution/20261117-restored-full-isolation-pairs` and its
`-fork`/`-syscalls` siblings, with `steps-restored-full-isolation-pairs`.
Complete extracts are `fork-pairs-20261117-restored.csv`,
`syscall-pairs-20261117-restored.csv` and
`syscall-summary-20261117-restored.csv`; the existing `paired-ratios.csv`
also gains this cohort. The mnemonic/body report stays diagnostic: static
differences and unreachable padding are not an executed-divergence proof.
No new image, verifier/compiler check, benchmark definition, paper number
or design change is made while consuming these results. Case-3 readers
1403 and 1406 follow this stable repaired pair with their own raw paths.

### Syscall-batch host observation: focused KVM qualification

The completed 1402 syscall cohort lacks host/steal capture, as recorded
above. Source 20bb594b4e connects the existing shared host observer to each
syscall guest's serial markers, records guest CPU counters around the batch
and retains per-arm inputs. The existing metrics reader accepts the captured
`native`/`aot` output label in place of its default `run`. No collector,
trace mechanism, benchmark command/count or admission check is duplicated
or added. These observations bracket the batch; they do not align individual
syscall modes with a particular host scheduling event.

Focused job 1425 /1794930336734044147 actually runs 92990b8872 with kernel
4e83a3af00, finishes in 19 target seconds, and boots Native and AOT once
each. Both retain start/end guest counters, host JSONL, per-arm inputs,
four correct vCPU affinity records and four readable scheduler deltas.

| Capture | Native | AOT |
| --- | ---: | ---: |
| Host samples | 7 | 8 |
| Host sample window, seconds | 6.007374 | 7.010114 |
| Maximum host one-minute load | 5.77 | 5.74 |
| Summed vCPU runnable wait, ms | 262.804494 | 550.390163 |
| Guest steal fraction | 0 | 0 |

This establishes real two-guest capture behavior through both output labels,
not a ten-pair performance result or causal decomposition. It neither adds
missing records to 1402 nor replaces its measured ratios. The future freeze
collection uses these observations with its original paired parameters;
an unchanged ten-pair cohort is not repeated merely to qualify the observer.
The two rows are retained in `syscall-contention-control-20261117.csv`.
Raw stays in attribution/20261117-syscall-contention-control-syscalls and
steps-syscall-contention-control. Native/AOT remain the same repaired pair
recorded for 1402; no image/base was built by this control.

### Pure zero-count source operations: correct binding, neutral frame trial

Question: does preserving a pure LLVM zero-count intrinsic's source effects
through the existing tzcnt64 operation remove body overhead? The shared
lower_cttz pass already selects that registered operation for scalar i64
cttz. Its emitter nevertheless adds a memory clobber and marks every such
invocation side-effecting. Hardware memory-free behavior alone cannot remove
ordering: STAC/CLAC and fences are counterexamples. This trial carries
purity only from the original pure LLVM arithmetic intrinsic. Other
memory-free machine-state operations retain the default barrier.

Source e94d7c758b extends the existing emitter's effect argument and uses it
at this intrinsic lowering. It preserves the operation's encoded bytes,
payload and native register contracts, omits the unnecessary memory clobber
and retains LLVM memory(none) for this source operation. No verifier fact,
new descriptor, runtime/verifier/compiler admission check or function-name
selection is used. The source property's optimization opportunities are
ordinary compiler behavior, independent of the verifier verdict.

The existing operation-control host/KVM node exercises both effect forms,
including equal operation encoding/result type, the default barrier and
prepared-call register rebinding. Initial job 1436 passes its host fixture
assertions but its real export fails ENOENT before machine execution.
The old-barrier control is then exposed through the SAME node and source
ABI, not a second implementation: 1439 succeeds on the same Native base.
This establishes an actual defect in the pure-operation path, rather than
a base/fixture excuse for that failure.

The shared koperationFunction discovery routine required inline-asm
hasSideEffects, so it returned no identity for every pure invocation. Those
calls consequently missed register refresh and operation-ID relocation;
the old fixture ID 32000 could reach the loader. Source cf91402285 removes
that stale discovery predicate and retains the same explicit compiler
function/payload identity. The existing host fixture now explicitly asserts
that pure calls are discovered; the final bound calls retain both their
pure attributes and correct register constraints. No new check is added to
production admission. Protected ordinary calls keep their own side-effect
requirements.

| Attempt | Result | Actual scope |
| --- | --- | --- |
| 1435 | Baseline pressure capture, 27 s | 48 definitions, same Native, no guest |
| 1436 | Export ENOENT, 33 s | Native BTF capture and failed export; execution unstarted |
| 1437 | Lowering/pressure, 110 + 13 s | Static capture, before discovery fix |
| 1438 | Dependency failure | No worker, guest or image write |
| 1439 | Old-barrier control passes, 21 s | Three KVM boots, Native/JIT outputs agree |
| 1440 | Pure rebound control passes, 105 s | Same three-boot path; pytest reports 88.72 s |
| 1441 | Rebound lowering/pressure, 126 + 13 s | Final static capture, no guest |

Baseline 1435 actually runs cdb4fc0e5f, initial lowering e94d7c758b, and
final controls/capture ace8ba4d97, all with kernel source 4e83a3af00 and
the same retained Native base. Both shared plugins refresh through units.mk
tools. The KVM control captures the running BTF, exports the model and then
executes Native and the exported JIT body in one comparison guest over
256 input patterns. The fixture's existing declared-register versus
conservative comparison is 9 versus 10 BPF slots; that is not a new
source-purity speedup. These fixture tests are not a full-image boot or
coverage publication. All failed outputs remain.

The final same-48-definition source-ABI frame trial is neutral:

| Static metric | Before | After |
| --- | ---: | ---: |
| Frame stores | 167 | 167 |
| Frame loads | 255 | 255 |
| Allocation-introduced frame objects | 62 | 62 |
| Stores into introduced objects | 92 | 92 |
| Loads from introduced objects | 246 | 246 |

Only two normalized post-allocation bodies differ, and their differences
are the INLINEASM sideeffect/mayload/maystore flags. No instruction/spill
saving or elapsed-time gain is established. This input cohort contains
the affected intrinsic in cgroup_can_fork and mem_cgroup_css_alloc; the
production rule remains generic across all such intrinsics, with no list
of kernel functions. The complete 96-row before/after extract is
`pure-zero-count-body-effects-20261117.csv`. Job 1441's tree argument is
lexically `/workspaces/repository/../store/trees/edit-loop-native`, which
resolves to the sole canonical tree; its actual request is retained rather
than edited after execution. No second tree/build is created. The subsequent
subset job uses the canonical spelling.

Affected-unit proof 1442 /1794934219580967793 follows the completed CORE
image reader 1434 and both final controls/capture. It uses the existing
subset export/link/smoke and restores/boots the current full manifest; its
execution result is pending here. No full export or unchanged paired timing
run is requested for this neutral static trial before that proof. The
published 1402 ratios retain the currently measured full-image cohort;
they do not become ratios for this compiler change. A valid specialization
beating Native remains unestablished after this overhead trial.

Raw pressure roots are attribution/20261117-pure-zero-count-baseline,
20261117-pure-zero-count-fixed and 20261117-pure-zero-count-rebound-bodies.
Operation controls remain under raw/koperation-register-contract with
20261117-pure-zero-count-control, 20261117-zero-count-barrier-control and
20261117-pure-zero-count-rebound. source-model-results.csv retains every
attempt. No frozen design, paper number, workload setting or six-number
definition changes.

Final affected-unit proof 1442 completes successfully in 537 seconds at
17:01:06 UTC, actual ace8ba4d97 / kernel 4e83a3af00. The subset and full
restoration links both return zero. Each installed image is compared against
Native in two real KVM boots with six deterministic workload modes; all
outputs agree in both phases. This adds twenty-four image/mode rows to the
existing boot CSV, not a claim that every changed function was individually
engaged. One preceding export guest gives five guests in the proof job.
The provider-import make first refreshes the shared Source extraction after
the extractor tool rebuild, explaining the longer preparation. It remains
parallel in the one persistent tree; no extra Source/build/base is created.

The restored full manifest retains its existing compiled objects. This is
not a full export of every definition with the new compiler, and the relink's
new installation time does not relabel the earlier measured 1402 pair.
The same Native base remains installed. No full-image timing replay is
justified by the neutral static result; final clean-commit confirmation
remains the freeze run. The pending status above is superseded by this
actual completed proof. All intermediate failed/neutral attempts stay raw.
After restoration Native bzImage remains 5,018,624 bytes /
mtime_ns 1794919156527520609. Relinked AOT bzImage is 6,554,624 bytes /
1794934863017505248; vmlinux remains 177,506,968 bytes with new mtime_ns
1794934851955534164. The compressed image is 4,096 bytes larger than the
1402 input; exact binary equality and new timing ratios are not claimed.
The full bound manifest and Native object retain their earlier timestamps,
and its constant-pool paths name the retained full export objects rather
than the subset's prepared directory.

### Matched image call boundaries and retained source tail flags

Question: does an excess of ordinary calls or lost sibling-call lowering
explain the remaining read/fork body overhead? Jobs 1445 and 1447 inspect
exactly the existing automatically derived forty-eight-definition subset,
with no function-selection change, image write, new build or guest. Both
requests were dry-run first and used a hard 12 GiB queue budget. Job 1445
ran at 101a92112a / kernel 4e83a3af00 in two target seconds; job 1447 ran at
9a184fcbf9 / the same kernel in six target seconds (7.29 seconds of
queue wall time). These are host
machine-code/IR diagnostics, not KVM execution or timing evidence.

The Native base is vmlinux 153,392,656 bytes / mtime_ns
1794919144981543389; the compiled image is vmlinux 177,506,968 bytes /
1794934851955534164. The compressed pair remains 5,018,624 / 6,554,624
bytes, with the exact identities retained in each job's inputs.json.
No timing from the earlier 1402 image is assigned to this relink.

| Static forms across matched definitions | Native | Compiled image |
| --- | ---: | ---: |
| CALL instructions | 290 | 286 |
| Unconditional jumps outside the symbol extent | 13 | 0 |
| Instructions | 4,409 | 7,083 |
| Tracked frame/stack stores, including pushes | 182 | 293 |
| Tracked frame/stack loads, including pops and leave | 247 | 402 |

Twelve Native outgoing jumps are direct sibling transfers. They occur in
__folio_lock, __x64_sys_pread64, folio_unlock, from_kgid, from_kuid,
make_vfsgid, make_vfsuid, map_id_down, map_id_up, rw_verify_area,
shmem_get_folio and xas_next_entry. Their corresponding compiled bodies
perform an ordinary call and return through their own epilogue. The other
Native outgoing jump is iov_iter_zero's indexed dispatch table: it is not
classified as a sibling call. Native also contains sixteen memset/memcpy
calls absent from the compiled counterparts; twelve added ordinary calls
and sixteen removed memory-helper calls explain the net four-call decrease.
This does not establish an improvement from replacing those memory helpers
or show how often any instruction executes.

The source and current lowered LLVM units retain explicit tail call
spelling at all twelve corresponding direct sites. The shared upstream BPF
backend's LowerCall unconditionally sets CLI.IsTailCall to false. The
existing call lowering is therefore a concrete optimization opportunity;
it does not justify another blind allocator sweep or an inlining claim.
The current unit inputs were refreshed after the full image's retained
object export, so they are retained separately from the machine-code
cohort. They identify the current source property, not an exact replay of
the historical full-image producer. Merely marking a call tail in LLVM
also does not prove that every such call is in return position or that its
physical ABI permits a sibling transfer.

In vfs_read, Native and compiled images both have five CALL instructions.
Their instruction counts are 158 and 238, with tracked stores 13 and 24
and tracked loads 6 and 13. Extra call sites do not explain that frame
traffic. The retained current source-ABI MIR has two original local objects
of 48 and 40 bytes and one allocator-introduced eight-byte object; it must
not be described as fourteen new spill objects (that larger result belongs
to the reserved-register control). These MIR objects are not a count of
all emitted loads/stores or the older full image's allocator activity.

A JIT-only CALL followed by EXIT fold would lose the source compiler's tail
conditions and can destroy a frame still referenced by a callee. Generic
sibling lowering must retain source/compiler eligibility, physical
argument and result assignments, stack-argument ownership, callee saves,
exception continuation and unwind/relocation semantics. No such fold,
ABI change or new admission/runtime check is added here. This investigation
establishes a concrete call-boundary gap and keeps the separate frame
cause open; it establishes no performance gain.

The two result CSVs retain every matched body and actual transfer target:
call-boundary-body-metrics-20261117.csv and
call-boundary-transfers-20261117.csv. Raw machine-code summaries and
source/lowered call/return instruction lines stay in
raw/attribution/20261117-source-call-boundaries/call-boundaries; the first
machine-code-only run stays in 20261117-current-call-boundaries. Source
projections are diagnostic text, not a complete LLVM parser or liveness
proof. Symbol extents, indirect dispatch, return thunks and boot-patched
tracing calls require interpretation before a static difference becomes
an executed-call claim. Existing benchmark settings, six measurement
definitions, frozen results and design remain unchanged.

A subsequent instruction-level review makes the vfs_read counting boundary
concrete. At Native addresses ffffffff8147b594 and ffffffff8147b59c, LEA
and MOV create stack aliases in RSI and RDI. The six stores at
ffffffff8147b599, ffffffff8147b59f, ffffffff8147b5a3,
ffffffff8147b5a7, ffffffff8147b5ab and ffffffff8147b5af use those
aliases and are outside the direct RBP/RSP metric. Native therefore has
thirteen local stores here, matching the thirteen compiled local stores;
the direct-frame metric alone cannot establish local-store growth.
For this reviewed body, adding those six alias stores to the recorded
tracked counts gives Native nineteen stores and six loads versus compiled
twenty-four and thirteen. The compiled direct-frame stores decompose into
thirteen local stores, one spill store, four callee saves and one outgoing
stack argument. Its separate pushes consist of one frame-pointer save and
four RAX/RDX saves around two immediate DIV-by-5 sites. Their four matching
pops, together with three reloads from the single introduced object,
account for the seven extra loads. This is a reviewed static-body
attribution, not a new general alias analysis or a claim that both DIV
sites execute on every call. It motivates the generic i32 constant-division
cost correction and avoids attributing all memory operations to allocation.

### Constant 32-bit division: shared cost policy and focused execution

Question: can a generic compiler correction remove the two expensive
DIV-by-5 expansions identified in vfs_read, without another allocator
policy or source-function selection? The pinned BPF backend declares every
integer division cheap, whereas its x86 JIT saves RAX/RDX and executes
hardware DIV. The existing LLVM reciprocal expansion can represent a
32-bit quotient with legal 64-bit multiply/shift operations. Commit
d58de7df53 corrects this cost policy for i32; i64 retains its prior policy.
The diagnostic option --bpf-expand-constant-div32=false reproduces the old
policy through the same compiler, with the same retained input. This adds
no verifier, compiler-admission or runtime check and changes no physical
register set, kernel ABI, JIT or Native base.

The pre-existing forty-eight-definition cohort is unchanged. Both shared
plugins are refreshed through units.mk tools before job 1448 lowers those
units in 34 seconds. Job 1449 completes all 144 source-ABI, reserved-register
and old-cost-policy emissions in 17 seconds. The old-policy versus corrected
source-ABI comparison has identical pre-allocation MIR in 47 definitions;
vfs_read is the one changed definition. Its frame traffic stays fourteen
stores/four loads, with one introduced object, one store and three loads.
All-cohort source-ABI frame totals remain 167/255, with 62 introduced objects
and 92/246 introduced-object accesses. This is not an allocator improvement.

| Same input vfs_read emission | Old cost policy | Corrected cost policy |
| --- | ---: | ---: |
| BPF slots | 172 | 178 |
| BPF divisions | 2 | 0 |
| BPF multiplications | 0 | 2 |
| Exported x86 instructions | 226 | 214 |
| Exported x86 bytes | 902 | 881 |
| x86 pushes / pops | 5 / 4 | 1 / 0 |
| x86 divisions / multiplications | 2 / 0 | 0 / 2 |

Job 1454 exports both real component versions in two parallel guests of
the sole Native base, actual 08411f01b1 / kernel 4e83a3af00, seven target
seconds. Both use exactly inputs/prepared/0_14961/load.bc; only the backend
option differs. Both trusted loads succeed and their ordinary JIT emits
the shown objects. The two divisions disappear together with four fixed
register saves and restores, despite six more BPF slots. These are exported
function-body forms: the 226-instruction value excludes the linked image's
entry/prefix accounting used by the earlier 238-instruction row. Neither
version invokes the full real kernel function in this export control, and
these static reductions are not a workload speedup. Selection derives
from the changed emission rows, with no production function-name list.
The first attempt 1452 failed before any guest with a missing CSV import;
08411f01b1 fixes it, retaining that failed attempt's output.

The existing bit-count KVM node gains six ordinary scalar oracle cases:
unsigned division by 5, 7 and 0x80000001, signed division by 5 and -7,
and unsigned remainder by 5. It retains the ten existing bit-count fields
and all existing source-splitting checks, adding no host test node. Job
1450 passes in 32.79 pytest seconds / 51 target seconds. A single real
guest loads v3 and v4 programs through ordinary verification; each compares
4,096 boundary/bit-pattern/random inputs and sixteen fields against Native
C, with zero errors and zero static fallbacks. The CSV's comparisons value
counts input records; it is not sixteen independent program executions.
This bounded oracle is not a proof over every 32-bit input.

Job 1451 then passes the affected-unit subset export/link/boot and retained
full-image restoration in 201 seconds, ending 17:46:16 UTC. Both links
return zero. Four actual smoke guests compare six deterministic modes
per image/phase, all equal; the preceding export guest gives five guests
in the proof. This satisfies the affected-subset boot requirement before
a full export uses the compiler, without claiming engagement of every
changed body or new whole-image timings. Its queued tree argument was
corrected to the canonical shared tree before its dependencies completed
and before the job started. The actual running pipeline uses that tree.

Full restoration reuses the retained full manifest's older objects. Native
bzImage remains 5,018,624 bytes / mtime_ns 1794919156527520609. Restored AOT
bzImage remains 6,554,624 bytes with new installation mtime_ns
1794937572386201810; AOT vmlinux remains 177,506,968 bytes with new
mtime_ns 1794937560608233819. These installation times neither identify a
full export with the new compiler nor relabel 1402's performance ratios.
The clean-commit full-image export and paired workload confirmation remain
necessary before a performance claim.

Inspection also found an older, separate unsigned-i32 reciprocal rewrite
in the runtime ELF preparer (constant_word_division.h). Commit e20f504b68
removes that duplicate helper and call: runtime and image compilation now
use the one shared backend policy. The same existing KVM node now runs
its input through the actual ebpfos-component-elf preparer before emission,
covering both supported instruction sets and all sixteen oracle fields.
The first submission 1455 had a misspelled MAKEFILES path and ran no
compiler or guest; replacement 1456 uses the corrected, dry-run invocation.
The corrected invocation completes in job 1456 as recorded below. This
submission error is separate from the earlier host import error and from
compiler/JIT failures.

Raw data remains in attribution/20261117-constant-div32 and
20261117-constant-div32-runtime. The body-effect CSV retains all 144
emissions; the JIT-body CSV retains both actual component exports. The
existing source-model results and subset-boot CSVs retain every attempted
job and completed mode. Benchmark settings, measurement definitions,
frozen paper/results/story and design remain unchanged.

The final runtime-preparation execution 1456 passes at e20f504b68 /
kernel 4e83a3af00: 64 target seconds, 17.74 pytest seconds, ending
17:55:45 UTC. One actual KVM guest loads both ordinary v3/v4 programs;
each completes 4,096 inputs over all sixteen fields with zero errors and
zero static fallbacks. The actual ELF preparer runs before those emissions.
This verifies the shared backend path after removal of the duplicate IR
helper. It adds no full-image
installation or performance measurement. Every own job in this item is
now terminal, including the two failed host/submission attempts retained
separately. Next is the single batched full-image export and clean paired
workload confirmation, rather than treating the static body reduction as
a reduction in the recorded Native ratios.

### Native capture retains compiler products: focused fixture correction

The earlier Native-capture cleanup removal in 14221d8a03 intentionally
retains preprocessed/assembly products. Its existing source-extraction
fixture still asserted that those products were deleted, causing a real
host-test failure reported by CONFIGS. Commit 44a0e30d1b updates that same
node to retain a byte snapshot of the .i/.s files the actual compiler
produces and require unchanged contents after capture. A full-LTO object
need not produce assembly, so the fixture does not fabricate that file.
It retains the existing frontend/LTO input, optimizer-record and linking
assertions, adding no test node or production check.

Job 1457 /1794938627772088327 passes the focused node at actual
44a0e30d1b / kernel checkout 4e83a3af00: 55.39 pytest seconds, 80 target
seconds. Its small compiler/link fixtures are host controls, not a real
kernel build, KVM execution or a changed Native/image result. Raw output
stays in steps-20261117-native-products-retained. This closes the observed
fixture regression while preserving the maintainer's retained-output rule;
it establishes no compiler performance improvement.

### Preserve signed i32 constants before the shared backend

Question: does the Source pass's signed-magnitude rewrite hide additional
work from the now-corrected 32-bit division cost policy? A parallel scan of
the same forty-eight Native Source definitions finds two signed operations,
both sdiv i32 by 5 in vfs_read. The existing p-x86 pass converts all signed
quotients/remainders into unsigned magnitudes plus sign restoration before
instruction selection. The supported backend can handle signed constants
through its own reciprocal expansion, including on v3 where variable signed
hardware division remains unsupported. Removing that source property early
therefore discards another optimization opportunity.

The preliminary host attempt to emit an extracted Native-target module
fails the existing target/data-layout requirement on both v3 and v4; this
is not evidence of unsupported signed arithmetic. Compiling the same
unmodified scalar fixture for the BPF target retains the original signed
IR and emits successfully on both targets under the default cost policy.
The existing KVM node then compares its original signed IR with the Source
magnitude path, keeping the same Native C oracle and input patterns. Job
1461 /1794939372828842370 passes at actual 00c0bec844 / kernel 4e83a3af00,
requested 840da68b35: 135 target / 21.06 pytest seconds, ending
19:22:34 UTC. One real guest loads four ordinary programs: v3, v4,
direct-v3 and direct-v4. Each completes 4,096 inputs and sixteen result
fields with zero errors and zero static fallbacks. This establishes bounded
target-arithmetic execution; it is not an integrated Source optimization
or full-image performance result.

Commit 22dc002281 lets nonzero constant i32 signed division and remainder
reach the shared backend. Variable divisors and all other widths retain
the prior Source magnitude lowering. There is no function-name selection,
new arithmetic implementation, register/ABI/JIT/kernel change, verifier-fact
rewrite or admission/runtime check. Commit 6281ccf319 adds signed remainder
by 5 to the same fixture, seventeen fields with no additional host test
node. Job 1464 passes at actual dcb546eb5b / kernel 4e83a3af00: affected-unit
lowering 61 seconds, pressure/emission 14 seconds and the oracle 34 seconds
(20.52 pytest seconds), 109 target seconds total. The four ordinary
programs each compare 4,096 inputs over seventeen fields in one real guest,
with zero errors and zero static fallbacks.

| Matched vfs_read emission | Magnitude Source / reciprocal backend | Preserved signed Source / reciprocal backend |
| --- | ---: | ---: |
| BPF slots | 178 | 168 |
| BPF division / multiplication instructions | 0 / 2 | 0 / 2 |
| MIR frame stores / loads | 14 / 4 | 14 / 4 |
| Introduced objects / their stores / loads | 1 / 1 / 3 | 1 / 1 / 3 |

Across all forty-eight matching rows, vfs_read's slot count is the only
changed recorded emission metric. Total source-ABI frame traffic remains
167 stores / 255 loads, with 62 introduced objects and 92/246 accesses.
The earlier magnitude-path CSV and new Source CSV remain separate. The new
cheap-division-control uses the current signed IR with the old target-cost
policy (158 slots, two BPF signed-divide instructions); it is not a replay of
the old magnitude Source path. No spill reduction or speedup is inferred
from instruction slots, and the debug-stripped reserved-register control
remains a different contract rather than an isolated allocator change.

An additional host control exposes a real feature boundary. Direct signed
constant functions emit on v3/v4 with -O2 and -Os. With -Oz/minsize, v3 can
retain an unsupported signed hardware operation and returns codegen error
8, while v4 emits it. This incomplete host emission is not a successful
execution or a field-contract failure. Minimum-size policy can bypass the
reciprocal expansion, so 04ae0aaf96 preserves the existing Source magnitude
fallback for MinSize functions as well. This narrows the optimization and
keeps prior target support; it does not reject a function or add a runtime
condition. A diagnostic override disabling the reciprocal policy still
changes the target's available lowering; it is not a new supported-variable
signed-division claim for v3.

The same scalar node now also compiles the signed cases with their actual
minsize attributes through the production Source and ELF-preparation
passes. Job 1465 /1794944636974364801 passes at actual 04ae0aaf96 / kernel
4e83a3af00: 60-second lower, 14-second emission control and 34-second
oracle (20.64 pytest seconds), 108 target seconds total, ending
19:45:46 UTC. One actual guest loads six ordinary programs: Source and
direct-IR v3/v4 plus minsize-fallback v3/v4. Each completes 4,096 inputs
and seventeen fields with zero errors/static fallbacks. This is 24,576
program test runs and 417,792 compared values, not that many independent
kernel boots or a proof over every integer. Final vfs_read emission stays
168 slots and 14/4 frame accesses. The seventeen-field fixture extends
seven quotient/remainder cases and retains all ten original bit-count
cases and the existing source-splitting checks.

The completed canonical unit-refresh job 1458, actual 7c1c04aa63 / kernel
4e83a3af00, takes 4,331 target seconds and ends 19:20:19 UTC. It finishes
the configured shared unit pipeline without replacing Native or AOT;
it is neither the full image nor the six measurement numbers. The Source
constant refinement above follows that result and will be refreshed through
make in the same canonical tree, not a private Source build. Both completed
unit-update and new scoped emission results retain their actual revisions;
they are not relabelled as one frozen producer.

The retained-Native full-image job 1459 /1794938896804949202 completes
successfully, actual f6e6b21e48 / kernel checkout 4e83a3af00, at
23:40:57 UTC. Its existing affected-subset export/link/boot/restoration
takes 732 target seconds, followed by 4,192 seconds for the incremental
full preparation/export/link. The subset and restored-full images each
pass all six deterministic modes against Native, four smoke boots in total
plus the preceding export guest. This does not establish execution of
every changed body or the six measurement numbers. The completed subset
rows are appended to compiler-subset-boot-20261117.csv.

While that sole subset image is installed, the existing special-instruction
and frame/call diagnostics are retained before restoration replaces it.
They contain differences without an admission threshold. Comparing the
same forty-eight exact root names with the earlier linked-body rows gives:

| Matched linked bodies | Earlier full objects | Refreshed subset |
| --- | ---: | ---: |
| vfs_read instructions / bytes | 238 / 902 | 218 / 859 |
| vfs_read frame stores / loads | 19 / 8 | 19 / 8 |
| vfs_read pushes / pops | 5 / 4 | 1 / 0 |
| vfs_read tracked stack stores / loads | 24 / 13 | 20 / 9 |
| Forty-eight AOT roots, instructions / bytes | 7,083 / 27,889 | 7,062 / 27,844 |
| Forty-eight AOT roots, tracked stores / loads | 293 / 402 | 289 / 398 |
| Forty-eight AOT roots, calls | 286 | 286 |

Native rows match all recorded metrics. The only other changed root is
copy_process, smaller by one instruction/two bytes with unchanged recorded
stack/call metrics; no isolated compiler-cause or timing claim is assigned
to that small difference. The exported subset also carries six additional
subprogram copies, retained in full-compiler-subset-body-metrics-20261117.csv
but excluded from this exact-root comparison. Summing its automatic
54-body AOT report against the old 48-root totals would mix cohorts. The
four removed push/pop pairs in vfs_read reflect eliminated hardware-DIV
register preservation, rather than lower MIR spill traffic. These linked
figures include prefix accounting and are distinct from the earlier
same-IR exported-body 226-to-214 instruction comparison. Several compiler
changes are now batched; the linked comparison is not a single-change
runtime attribution.

The sole new full AOT image is 6,554,624 bytes / mtime_ns
1794958855916906664; its vmlinux is 177,506,872 bytes /
1794958842933920810. Native remains 5,018,624 bytes /
1794919156527520609, vmlinux 153,392,656 / 1794919144981543389.
Full-image inputs are recorded in full-compiler-image-inputs-20261117.csv;
the full export/bound manifest is refreshed. Job 1460, actual 0a4651c72c /
kernel 4e83a3af00, passes its two-guest, six-mode full-image smoke in
29 seconds. Its completed ten alternating pinned process/syscall pairs
are reported below. Native's same-filesystem control 1462 completes
independently; the compiled-image counterpart 1463 follows those readers. The
foreign parent gitlink and retained Native mean this is not the final
official clean-commit freeze rerun. That confirmation remains separate.

Raw: attribution/20261117-direct-signed-control,
20261117-signed-constant-source and 20261117-signed-constant-minsize.
signed-constant-source-controls-20261117.csv retains all four/four/six
program results. The Source and final minimum-size body-effect CSVs each
retain all 144 matched emission rows. No benchmark setting, frozen paper
number/story, design or measurement definition changes. A positive live
specialization correct for every accessed file and faster than its own
Native remains unestablished; these static savings are a compiler result,
not a substitute for that claim.

### Full compiler image: paired costs and host exposure, November 18

Question: how close does the complete compiler batch bring the isolation
image to its own retained Native, under the unchanged fixed-work workloads?
Job 1460 /1794938924753954004 completes at 00:12:24 UTC, actual
0a4651c72c / kernel 4e83a3af00. After the 29-second functional smoke and
28-second body report, the paired target takes 1,829 seconds. It runs ten
alternating fork pairs (300,000 forks per arm), followed by ten alternating
syscall/application cycles, with every vCPU individually pinned to host
CPUs 0–3. All forty per-arm input records retain the same Native and new
AOT image identity recorded above. No arm or outlier is excluded.

| Workload | Median paired AOT/Native cost | Full paired range |
| --- | ---: | ---: |
| fork | 1.168875 | 0.974283–1.281089 |
| exec | 1.063190 | 0.713731–1.254835 |
| initialized 64 KiB pread | 1.016793 | 0.694356–1.069844 |
| key-value | 1.052533 | 0.650875–1.506809 |
| getpid | 1.035709 | 1.024501–1.257292 |
| mmap | 0.944030 | 0.923653–1.105683 |
| write | 1.059732 | 0.571716–2.034386 |
| pipe | 1.048700 | 0.516813–1.269864 |
| socket | 1.192717 | 1.051513–1.739767 |
| file-write | 1.137494 | 1.084864–1.211660 |
| file-stat | 1.267062 | 1.229009–1.371577 |
| file-fault | 1.035106 | 0.407613–3.012183 |

Fork arm medians are Native 232.883333 and AOT 272.183333 microseconds.
The syscall table retains arm medians and their ratio separately from the
median of within-cycle ratios. For example, exec has paired median
1.063190 and ratio of arm medians 0.996398; the former is used for the
required-saving calculation. All exact values and observations remain in
paired-ratios.csv, fork-pairs-20261118-full-compiler.csv,
syscall-pairs-20261118-full-compiler.csv and
syscall-summary-20261118-full-compiler.csv.

The shared observer's retained-arm export, job 1467, takes one second and
boots no guest. Its forty rows retain actual pins, all guest CPU counters,
per-vCPU scheduler deltas and their covered spans, input artifacts, and
the visible queue observations in paired-contention-20261118-full-compiler.csv.
Both Native and AOT see CONFIGS 1466, the parallel live transaction, in
their captured queue snapshots. The visible process samples remain in
each arm's raw host-contention.jsonl; the process namespace can hide peers.

| Captured host exposure | Native | AOT |
| --- | ---: | ---: |
| Fork one-minute load maximum, arm range | 9.11–13.22 | 9.20–13.20 |
| Fork summed vCPU runqueue wait, median | 47.298370 s | 54.278056 s |
| Syscall one-minute load maximum, arm range | 8.95–10.81 | 9.26–10.50 |
| Syscall summed vCPU runqueue wait, median | 2.381551 s | 2.527428 s |
| Guest aggregate and individual-CPU steal delta | Zero in all ten arms | Zero in all ten arms |

Runqueue waits sum across four vCPUs and cover their retained readable
samples; they are not elapsed workload time and are never subtracted from
it. Host observation spans are 59.608618–89.644776 seconds for fork and
7.512239–8.525351 seconds for syscall cycles. The final host-window sample
can arrive after QEMU threads exit: 45 of 80 fork thread records and 8 of
80 syscall records have that last sample readable. Each record preserves
its actual covered span. Zero guest steal does not establish exclusive
host execution or eliminate the recorded scheduling contention.

Conclusion: this batch supplies a booting image and the recorded paired
costs, including persistent file-stat/socket overhead and broad ranges for
several workloads. The different host exposure and multiple batched
compiler changes prevent assigning the change from reader 1402 to the
constant-division optimization. Static body savings and this cohort do
not establish a positive live specialization or a uniform close-to-Native
claim. Matching required whole-compiled savings are greater than
14.447641% for fork, 5.943409% for exec, 4.991104% for key-value and
1.651562% for initialized 64 KiB pread, using 1 - 1/C on paired medians.
Other application/file-method denominators remain separate. Raw stays at
attribution/20261117-full-compiler-refresh{-fork,-syscalls} and the shared
refresh root. Frozen benchmarks, six definitions and paper numbers remain
unchanged; this retained-Native/foreign-gitlink batch also remains separate
from the final clean-commit confirmation.

### Select existing mask-test branches, November 18

Question: can the backend avoid materializing an AND result that only feeds
a nonzero branch? The installed image's read bodies retain sequences such
as copy/AND/test/branch, while LLVM's BPF instruction definitions already
contain JSET but give it no selection pattern. The generic change adds four
ordinary TableGen patterns for `(x & mask) != 0`: 32/64-bit values and
immediate/register masks. Existing JSET preserves both inputs. Immediate
selection uses the existing signed-32 encoding predicate. Zero-equality
branches retain their ordinary lowering. No opcode, ABI, JIT behavior,
runtime condition, verifier fact or production name list is added.

The existing scalar node gains four branches whose conditional volatile
load prevents conversion to a straight arithmetic expression. It retains
the ten bit-count and seven quotient/remainder fields, adds four branch
results, and compares all twenty-one fields with Native C over 4,096
zero/boundary/bit/random inputs. Source/direct-IR/minsize v3/v4 remain six
ordinary programs in one guest, with the existing source-splitting and
actual runtime-ELF-preparation checks. No host test node is added.

Baseline 1468 /1794961509950834426 passes in 63 target seconds,
actual 173d47f8fd / kernel 4e83a3af00, 7.64 pytest seconds. Its contiguous
64-bit immediate mask becomes an unsigned comparison, so c01dfe1052
changes that test input to noncontiguous sign-extended 0xffffffff80000005.
Corrected baseline 1469 /1794961634179915244 passes in 34 target seconds,
actual c01dfe1052 / kernel 4e83a3af00, 8.06 pytest seconds. Both run all
six programs with zero errors/static fallbacks; only the latter supplies
the four matched bit-mask emission baselines.

The first compiler attempt 1470 /1794961759744944898 fails in one second
before compilation or a guest. My shortened patch context fuzz-matches
the final brace at offset +873, then conflicts with native-sequences.patch.
The failure is retained. Commit bb8199df78 anchors the adjacent JSLE/JSET
and ALU definitions; the existing patch-context lesson records this
recurrence. The corrected job 1471 /1794961850454578377 passes at actual
bb8199df78 / kernel 4e83a3af00: 82-second affected-unit lowering,
15-second emission cohort and 55-second scalar control (8.41 pytest
seconds), 152 target seconds total, ending 00:33:23 UTC.

| Matched fixture body, each of six programs | Old slots / AND / JSET | New slots / AND / JSET |
| --- | ---: | ---: |
| 32-bit immediate mask | 10 / 1 / 0 | 8 / 0 / 1 |
| 32-bit register mask | 9 / 1 / 0 | 8 / 0 / 1 |
| 64-bit sign-extended immediate | 8 / 1 / 0 | 7 / 0 / 1 |
| 64-bit register mask | 8 / 1 / 0 | 7 / 0 / 1 |

The new control again executes all six ordinary programs over 4,096 inputs
and twenty-one fields with zero errors/fallbacks: 24,576 program test runs
and 516,096 scalar comparisons in one guest. This is bounded semantic
evidence, not a proof over all integer inputs. The baseline and candidate
fixture JSONs retain all twenty-four body rows each; the scalar CSVs
retain all six program outcomes.

The automatic existing cohort covers forty-eight real read/fork roots,
using unchanged Source passes and kernel 4e83a3af00. Relative to the final
signed-constant cohort, source-ABI emission drops from 5,183 to 5,145 BPF
slots. Twelve roots shrink, with all recorded frame metrics unchanged:
167 stores / 255 loads, 62 introduced objects, their 92 stores / 246 loads.
Examples are copy_process 1036→1028, cgroup_can_fork 347→338,
atime_needs_update 76→71 and pidfd_prepare 48→44. vfs_read remains
168 slots. The instruction selection changes pre-allocation machine
input, so this is an emission reduction rather than isolated allocator
improvement. The debug-stripped reserved control stays separate. All
ninety-six current emission rows remain in bit-test-body-effects-20261118.csv;
the older signed-constant table retains its own baseline.

Conclusion: the existing instruction can replace mask materialization
generically, with this cohort's slot savings and the bounded scalar oracle.
Affected-image subset export/link/smoke/restoration is queued as job 1472
after successful 1471 and actual CONFIGS 1466 input reads. It has not run
yet. The installed full image and completed 1460 ratios remain unchanged;
this result establishes no kernel workload speedup, six-number increase
or Native-beating specialization. No new full export or repeated full
timing is queued for this step. Raw remains in attribution/20261118-bit-test-
{baseline,noncontiguous,anchored}, with failed steps-bit-test-selected
retained separately. Benchmark, paper and design definitions stay unchanged.

### Frozen-image dynamic profiling preparation, November 19

Question: can the existing sampling path resolve symbols and ordinary callers
over longer fork/file-stat diagnostics, and vary mapped memory without another
kernel build? The maintainer stopped static-count work on November 18 and
ordered exclusive ten-pair measurements followed by at least 30,000 samples
on the frozen isolation image. Kernel/compiler remain frozen at a9fb3c7c94 /
kernel 7538567c23; this work changes runtime and measurement tools only.

There is an actual input constraint on execution of that order. USECASE
returns at 05:38 on November 19, after the sole Native has changed to minimal
(3,314,688 bytes / mtime_ns 1795064111906389663). The AOT still holds the
isolation image then, so the pair is not a same-configuration comparison.
Job 1532 subsequently installs the minimal AOT at 05:52:18 (4,404,224 bytes /
1795067538965799182), with vmlinux 110,579,552 /
1795067531538804813. The exclusive isolation pairs, long profile and final
case-study runs remain outstanding. CORE and CONFIGS receive this missed
window. No image copy, kernel rebuild, compiler change or restoration is
performed, and old contended 1460 ratios are not relabelled as freeze results.

The common QMP sampler retains each vCPU identity and register state. Optional
caller sampling stops a round, reads one saved return address using the same
image's ordinary x86 ORC CALL metadata, and resumes in a finally block. Runtime
`_stext` is observed before sampling and supplies the image slide. Immediate
SP/BP bases, indirect SP/BP bases and original live registers are supported;
interrupt/register frames, missing information, dynamically registered text
and addresses outside that image stay unresolved. This is a partial observer,
not a full Linux unwind or return-hook recovery. Each memory read names its
sampled CPU through QMP's cpu-index. There is no stack-word scan or inferred
caller substituted when an ORC read fails. Raw records, all resolution
statuses and total observation duration stay alongside the RIP histogram.

The existing profiler repeats the original BusyBox fork batch or unchanged
file-stat workload in a separate longer diagnostic. The standard paired
benchmark modes/counts and affinity remain unchanged. A separate fork-map
mode holds a requested anonymous mapping, touches it at 4 KiB strides and
forks/exits/waits without exec. It preserves the hugepage-advice errno and
available smaps page geometry, rather than assuming the advice succeeded on
small kernels. This C process is a different shape from the official BusyBox
fork and supplies a mapping-size diagnostic, not its replacement denominator.
All scripts and probes use the shared runtime path; no kernel or Source unit
is rebuilt by the profiling targets.

| Focused execution | Result | Scope |
| --- | --- | --- |
| Host 1542 | Pass, 1.93 pytest seconds | Existing node: ORC direct bases, unknown frames and resume after read failure |
| Host 1543 | Pass, 2.14 pytest seconds | Host-only userspace fork controls; no kernel image boot |
| Host 1544 | Pass, 2.10 pytest seconds | Host-only advice/geometry control; no kernel image boot |
| Host 1545 | Pass, 2.10 pytest seconds | Host-only indirect/relocated ORC and input controls; no kernel image boot |
| KVM 1546, initial file-stat calibration | 68 samples / 61 resolved CALL frames | One minimal AOT guest; 3 non-CALL, 4 outside-image |
| KVM 1547, direct cpu-index reads | 68 / 62 | One minimal AOT guest; 1 non-CALL, 5 outside-image |
| KVM 1548, fractional-duration repair | 96 / 86 | One minimal AOT guest, 2.02 s; 4 non-CALL, 6 outside-image |
| KVM 1549, mapped-fork calibration | 84 / 81 | One minimal AOT guest, 2.02 s; 1 non-CALL, 2 outside-image |

Configuration correction for requests 1543–1549: their RUNG=04-isolation
invocation labels do not describe a guest booted by the first three jobs.
1543–1545 are host-only tests and boot no kernel. The canonical Native had
already changed to the minimal configuration while AOT was still isolation;
neither image is an execution result of those host tests. Actual guest jobs
1546–1549 all boot the minimal AOT image, not the isolation configuration:
4,404,224-byte bzImage, mtime_ns 1795067538965799182, and 110,579,552-byte
vmlinux, mtime_ns 1795067531538804813. Each guest's retained inputs.json
and completed-inputs/inputs.json agree. No isolation result follows from
1543–1549. Original request files and raw observations are retained unchanged.

Each host target takes four pipeline seconds and adds no host test node.
The first two KVM calibrations take seven target seconds each; 1548/1549
take seven/eight seconds. All four guest input/completion records agree, and
all four vCPUs are individually pinned to host CPUs 0–3. They run alongside
the minimal live measurement, so none claims host exclusivity or a paired
ratio. The first calibration records 1.604520192 seconds in QMP observation
over 17 rounds. Direct CPU-index reads remove one monitor command per
decoded frame; the second records 0.628736956 seconds over 17 rounds, but
the different sample contents/windows are not an isolated timing comparison.
That second pilot also exposes integer-rounded uptime shortening a nominal
two-second window to 1.57 seconds. The controller now retains centiseconds,
including leading-zero fractions; both final real guests run for 2.02 seconds.
All intermediate raw is kept.

The mapped guest completes 832 diagnostic forks with a 16 MiB touched mapping.
It reports nohuge advice errno 38 and unavailable smaps errno 2 on this minimal
kernel. These observations do not establish physical 4 KiB page geometry or
its absence of hugepages, and do not demonstrate a mapped-page cost slope.
The full 0/256/4096-page comparison is still to execute on a matching pair.

The long-profile recipe is recorded in dynamic-profile-config.json: a
2,400-second diagnostic window, up to 30,000 QMP rounds, 0.1-second interval
and an actual instruction-sample goal of at least 30,000. Requested rounds
are not achieved samples; sampler.json reports the real count. Caller pauses
can dominate short probes, so the long profile is explicitly instrumented.
Resolved caller tables retain unresolved coverage separately. Paired caller
reduction reports observed sample shares and their difference only. QMP samples
each CPU equally, including halted CPUs, while retained scheduler runtime spans
can differ in duration and CPU weighting. Scaling one by the other cannot
estimate per-fork execution time. Commit f416823413 removes that unsupported
conversion before any long-profile comparison uses it. A symbol absent from a finite histogram does not establish that its code
is absent from the other kernel. New long-profile hotspot rankings and their
top three fixes require actual data and cannot be inferred from these pilots.

Conclusion: runtime preparation and bounded observer qualification are
complete. The frozen isolation exclusive pair, long symbol/caller profiles,
mapped-size comparison and case studies 3/4 remain unexecuted on that frozen
pair because its input window has departed. This report supplies no new
close-to-Native, real-time, specialization or verification claim. The focused
result CSV retains actual requested/start revisions and configuration scope;
raw stays under steps-20261119-profile-* and attribution/20261119-caller-pilot-*.
Frozen benchmarks, paper numbers, story, design and six definitions remain
unchanged.

Retained-sample replay is also checked as job 1550, actual c2dc638b9f /
kernel 7538567c23, one target second and no guest. The mapped-fork driver
now decides replay before preparing its userspace executable, so reanalysis
does not overwrite that captured input. It reproduces the 84 RIP / 81
resolved-frame observations while preserving the executable's 937,968-byte
size and mtime_ns 1795067920602303757. This reanalysis is not another
execution or an additional sample cohort. Old image-proof job 1472 is
terminal DependencyFailed since November 18 at 14:53, with no worker log;
its historical queued subset proof was never executed and is not a current
wait dependency.

Host-only job 1553 passes the existing node in 2.33 pytest seconds (29 target
seconds including make startup), actual f416823413 / kernel 7538567c23. Its
focused control gives two arms deliberately different sample denominators and
arbitrarily different scheduler runtimes: caller shares stay 0.10 and 0.05,
difference -0.05, with no per-call time estimate. It starts no guest and changes
no benchmark definition. The retained raw is steps-20261119-caller-share-controls.

Recovery decision c69db6667c supersedes the earlier no-restoration wording:
the configuration owner restores the same frozen source incrementally into the
one shared image/base pair after its chain. The unchanged ten paired runs,
long symbol/caller profiles and final case readers remain pending, rather than
being replaced by the minimal pilots. The separate mapping diagnostic uses
300-second instrumented windows; only the baseline fork/file-stat profiles
target at least 30,000 actual samples per arm. Case-study-4 preparation must
use the restored units and current image, not the pre-freeze compiled closure.
Source-pin equality alone does not transfer the original image's measurements.

The empty-profile reduction defect is also fixed before long execution:
zero busy samples remain zero, undefined busy shares/differences are null,
and empty tables retain their headers rather than raising an index error.
Caller fractions with an unobserved denominator likewise remain undefined.
Focused host job 1554 (actual 1e96309c3f / kernel 7538567c23) passes the same
existing node in 2.12 pytest seconds, 29 target seconds including startup.
It exercises empty and idle-only captures plus a nonempty opposite arm, and
starts no guest. Definitions and benchmark settings are unchanged.

Recovery is now an actual queued task, CONFIGS 1555 after file-systems live
1541, same frozen sources and canonical slots. USECASE's 19 readers are
submitted as tasks 1556 through 1574, each dependent on the preceding task.
Exact request paths and arguments are in frozen-readers-20261119.json. First
1556 is the unchanged ten-pair benchmark; 1557–1568 are diagnostic profiles
and reductions; 1569–1571 are real-time cases and separate sampled attribution;
1572–1574 prepare and run the large-application lifetime controls. All exact
invocations pass the current-revision MAKEFLAGS=n preflight, with 53 GiB
available before submission and a 12 GiB hard budget per serial reader.
Queue command paths, dependencies, workstream and budgets match all 19 retained
requests. This is execution scheduling evidence, not completed measurements.

The maintainer's 06:39 recovery-identity instruction requires image size and
the vmlinux symbol table to match the original frozen build before treating
the two builds as one frozen image. Original job 1495 ran pipeline 7a0b9ce85b
with kernel 7538567c23. Its retained case2-v-uninit-byte-20261119/images.json
records a 6,562,816-byte AOT image with mtime 2026-11-18T17:15:35+00:00.
The original measurement raw also retains a runtime kallsyms table with
142,837 rows, _stext ffffffff81000000 and _end ffffffff83600000. This is useful
original symbol evidence but does not substitute for the complete ELF
.symtab, including its size/binding/visibility/section fields. A complete
original ELF symbol-table reference has not yet been located.

First reader 1556 now prepends the untimed perf-image-symbols target, using
revision 0e2ca61009, before the unchanged timed pair commands. It records
input sizes/timestamps and full unfiltered llvm-readelf-18 --symbols --wide
output for both installed vmlinux files, in parallel. The queued request was
updated while still Queued after 1555; its dependency and memory budget stay
the same. This captures metadata and makes no admission decision. Focused
host job 1575 passes in one target second on the current minimal images,
retaining both tables and their input observations; it boots no kernel,
builds no unit or image, and proves no match with original 1495. Actual
restored-image equality remains pending 1555 and the original reference.


November 19 current-image execution supersedes the earlier recovery schedule.
The operator keeps the one existing image and explicitly permits verification,
live replacement and supported case-study parts on it. The frozen isolation
image was replaced; jobs 1555–1574 do not supply restored-image results. The
current compiled image is the minimal configuration, 4,404,224 bytes at
mtime_ns 1795067538965799182; its ELF is 110,579,552 bytes at
1795067531538804813. The network Native is a different configuration and
supplies no paired denominator. No image, Native, kernel, unit or config build
is scheduled by the profile targets below.

Current-image fork pilot 1578 (trial 1795099887863077810, observer checkout
555aa69141, kernel checkout 7538567c23) boots that minimal compiled image,
uses four vCPUs pinned to host CPUs 0–3 and the existing syscall executable.
The two-second instrumented guest completes 17,760 units and the controller
returns zero. The sampler retains 124 RIP observations, 26 busy observations
and four user/unknown labels. It completes 32 of 80 requested QMP rounds,
then records `[Errno 32] Broken pipe` as the guest exits: this is a partial
sampler, not an error-free complete capture. Mechanical caller statuses are
118 `orc_call`, four outside-image and two non-call-frame observations;
these classifications do not establish complete stacks or causal costs.

The pilot's three host observations report maximum one-minute load 1.89 and
84.455616 ms summed vCPU runqueue wait over the available scheduler snapshots.
Guest steal counters are zero. End-window scheduler snapshots are unreadable,
so their sampled span (1.469 seconds) covers less than the 2.003-second guest
marker window. The process namespace is limited; these observations do not
establish host exclusivity. Raw inputs/serial/QMP/callers/contention remain in
`raw/attribution/20261119-minimal-compiled-fork-pilot/aot` under the shared tree.
The input receipt records paths, sizes and timestamps, not a recovered image
producer commit. Its network Native and build/.config entries describe other
current tree products, not the minimal image configuration. The maintainer
identifies the image producer as frozen a9fb3c7c94; that is separate from this
observer checkout and from the receipt's file observations.

Long compiled-only profiles are queued on the same existing image:
1579 / trial 1795100191265243526 (`20261119-minimal-compiled-fork-long`) and
1580 / trial 1795100303365657122 (`20261119-minimal-compiled-stat-long`, after
1579). Each uses the existing `perf-dynamic-profile` target: 2,400 instrumented
guest seconds, 30,000 requested QMP rounds, 0.1-second interval, four vCPUs
pinned to 0–3, caller observations and host/guest contention records. Requested
rounds are not actual sample counts. The second waits for the first to avoid
these two diagnostics interfering on the same pinned CPUs; no general queue
restriction is introduced. Both exact targets passed separate make dry-runs;
54–55 GiB was available and each has a 12 GiB hard allocation. The current
workload does not add a mapped-page sweep or rebuild its executable. Pending
long captures establish no new ratio, per-fork gap attribution or hot-spot fix.


### Existing minimal image: long fork capture, November 19

Job 1579 completes on the original minimal compiled image: reader 555aa69141,
kernel checkout 7538567c23, 14:56:31–15:36:56 UTC. The recorded image and ELF
sizes/timestamps match at start/end; the complete input observations compare
equal. The guest completes 23,100,000 instrumented work units in 2,416.51 seconds.
Its 104.61 us/unit text is QMP-instrumented diagnostic output, not an ordinary
fork benchmark or Native ratio. Profile batches check duration only between
whole batches; the requested window is 2,400 seconds. The setup is in
minimal-compiled-profiles-20261119.json.

There are 91,268 actual RIP observations (22,817 on each of four vCPUs), above
the 30,000-observation goal. The sampler completes 22,818 of 30,000 requested
rounds, recording Broken pipe at guest exit. Its 132.309 seconds of observation
work are instrumentation, not workload cost to subtract. Guest/controller rc 0
and this partial sampler condition are separate observations, both retained.
The existing reducer's unchanged idle definition yields 22,295 non-idle samples;
2,441 are user/unknown-address samples and remain in that denominator. Ordinary
ORC call frames resolve 86,239 observations including idle; 2,441 are outside
image text and 2,588 are non-call frames. No complete stack or statistical
independence is established.

| Leading non-idle symbol | Samples | Non-idle share | Observed ordinary caller |
| --- | ---: | ---: | --- |
| asm_exc_page_fault |2,307|10.3476%|Unavailable: all 2,307 are non-call frames |
| next_uptodate_folio |1,296|5.8130%|filemap_map_pages: 1,296 |
| _raw_spin_lock |1,272|5.7053%|pte_offset_map_lock 478; pmd_install 296; __pmd_alloc 153; __pud_alloc 110 |
| .__bpf_native___default_send_IPI_dest_field_1_1 |886|3.9740%|default_send_IPI_single_phys: 886 |
| .__bpf_native___zap_vma_range_2_4 |775|3.4761%|unmap_vmas: 775 |

This observes page-fault entry, file-backed fault-around and page-table locking
on the selected image. next_uptodate_folio is reached by filemap_map_pages in
mm/filemap.c; that path also calls pte_offset_map_lock. The capture carries no
VMA/file identity, so it does not identify which mappings faulted. The ordinary
caller mechanism intentionally leaves exception frames unresolved. These are
hot spots on the compiled boot image, which contains staged Native boundaries;
the histogram does not claim every sampled body is a JIT program. All symbol
and resolved caller rows are retained in minimal-fork-profile-20261119.csv and
minimal-fork-callers-20261119.csv, including unknown addresses and idle callers.

Host exposure is substantial: 2,204 host observations, maximum load1=13.34,
128,065.312506 ms summed recorded vCPU runqueue wait over a 2,416.375737579-second
marker window, guest steal deltas zero. Discovery/component preparation and
file guests 1586–1588 overlap. Zero reported steal does not establish host
exclusivity. Scheduler runtime and equal-vCPU QMP sample shares have different
weights; neither their multiplication nor host-wait subtraction decomposes a
per-fork gap. No samples or outliers are removed from these distributions.

The existing compare.py now offers --profile for this single captured image,
keeping all-vCPU and non-idle denominators separate and retaining original
sampler/caller/contention diagnostics. It constructs no Native arm. Host proof
initially failed because my first reader used a gzip helper on plain metadata;
job 1589 likewise failed. c2258098da fixes that format mistake without changing
raw data. Focused existing host node passes 1 in 3.64 seconds after its dry-run;
logs/JUnit single-profile-controls-fixed* are retained beside the initial
failure. Report 1591 replays the capture successfully; no new samples or guest
belong to that reduction. The focused control also checks the empty/idle case,
0.1 all-vCPU versus 1.0 busy fraction and unchanged full-workload network setup.
No public test node or six-number definition is added.

The network Native is unmatched and there is no mapped-page sweep in this
capture. Thus the historical isolation fork gap, its growth with mapped pages
and the effect of changing these hot spots remain unestablished here. Kernel
and compiler stay frozen; this result changes no body, image, benchmark setting
or paper number. File-stat job 1580 runs next on the same compiled image. Existing
cyclictest/stress-ng tools-only pilot 1590 is queued after 1580, preserving its
existing 1,000 us interval and bounded diagnostic work counts while omitting
unused loopback setup. It supplies no PostgreSQL load or paired real-time claim.


The host-exposure follow-up1592 uses the existing cohort_table reducer rather
than another parser. It exports the full captured queue observations, 2,204
host rows and 442 process snapshots, preserving missing fields and all records.
The 14,265-byte row is retained in minimal-fork-host-exposure-20261119.csv;
its eight distinct queue-observation payloads remain readable in that field.
No new guest, sample, outlier exclusion or performance ratio belongs to it.
36bf2c08ba adds process state to future safe ps snapshots, so a visible QEMU
command record need not be mistaken for an executing guest. This adds no argv
or environment capture. The current stat process already loaded the prior
observer; its old process format will remain unmodified. Existing host controls
for this and staged-controller interfaces pass two nodes in 4.14 seconds.

The maintainer's new final-build sequence supersedes the earlier no-further-image
interpretation: the configuration owners clean build scripts, build and fully
measure each remaining configuration once at the frozen source, and keep the
complete isolation configuration last. The maintainer owns retaining the
configuration image sets. USECASE creates no source/tree copy and does not
start a configuration build. Current minimal stat 1580 finishes before replacing
its image; report 1593 is queued after it and reads only captured raw. The
minimal tools-only pilot 1590 was removed while Queued, with its request, dry
run and withdrawn.json retained. It never boots or yields a latency result.
The earlier queued-pilot sentence records that previous scheduling decision,
not an executed case. Final real-time and application cases belong on isolation.

final-isolation-readers-20261119.json prepares 24 rows, without submitting them
or guessing a build dependency. It preserves the earlier benchmark settings,
includes the ten paired ratios, baseline/mapped diagnostic profiles, real-time
pairs and continuing application controls. Source/observer preparation is
explicit; separate Native/AOT operation packages use their own ELF/BTF. App
consumers accept a staged compatible observer (27cebc0c8b); 55394553ab also
exposes the existing full observer through its prepared-SDK producer, avoiding
modules_prepare in that stage. The helper products must be available before
consumers. All 24 exact make targets/variables pass parallel make dry-runs;
these are syntax/dependency previews, not completed measurements. Dependency
and reader identity will be recorded against actual final-isolation jobs.
The configuration owners' build-script cleanup may change the entry wrapper,
so affected final invocations will be previewed again when that source lands.

b8a68fffbb consolidates paired userspace helpers under TREE/inputs/workloads.
Incremental parallel make stages syscall-bench, kv-server and the original
zero-exit exec body; body.c now contains the exact former generated one-line
source. Guest program names, commands/counts, C bodies and clang18/static/O2/
pthread choices stay the same. Stage1594, reader 193130b1c3, passes in one target
second. All three produced executables are byte-identical to retained inputs:
937,968-byte syscall-bench matches the November 19 mapped-fork pilot; 1,037,432-
byte kv-server and 793,592-byte exec body match the November 17 restored syscall
cohort. This is bytewise evidence, with no own digest or identity gate. Original
inputs remain. The post-stage make dry-run reports nothing to rebuild. Existing
host controls pass 28 nodes in 4.08 seconds. Raw build, byte comparison and
incremental logs are in results/minimal-current-profiles-20261119/.

The paired syscall consumer can use --prepared-tools without invoking a build.
Mapped-profile migration is deliberately deferred until stat 1580 finishes so
this active capture's recorded driver file is not changed halfway through.
This stage is not a new kernel/image build, benchmark execution or proof of
performance. The shared helper class is complete only when that second
consumer and its final job arguments are migrated; older per-run executables
remain historical inputs, not products deleted to force a rebuild.


### Existing minimal image: long file-stat capture, November 19

Job 1580 completes at 16:17:40 UTC, reader fc8c4f41fb and kernel checkout
7538567c23, followed by retained-only report 1593 (reader 09a7b6a492). There
are 90,836 actual RIP observations and 22,771 non-idle observations under the
same existing reducer. The latter include 1,699 user/unknown observations.
The sampler records 22,709 rounds, stops with the guest window and records no
error; it does not claim all 30,000 requested rounds. ORC statuses are 86,414
ordinary calls, 1,699 outside-image and 2,723 non-call frames. This is one
ordinary caller observation per eligible sample, not a verified complete stack.

| Leading non-idle symbol | Samples | Non-idle share | Observed caller |
| --- | ---: | ---: | --- |
| entry_SYSCALL_64 | 2,105 | 9.2442% | No ordinary caller row |
| __d_lookup_rcu | 2,011 | 8.8314% | lookup_fast: 2,011 |
| _raw_spin_lock_irqsave | 1,283 | 5.6344% | ___slab_alloc__batch_000_entry_1551: 681; free_to_partial_list__batch_006_entry_864: 601 |
| link_path_walk | 1,065 | 4.6770% | path_lookupat: 1,065 |

The observed paths are syscall entry, cached pathname lookup and allocator
locking. These are hot paths on this minimal boot image, with staged Native
boundaries, not identified excess costs relative to Native. The guest reports
7,119,831,040 diagnostic work units in 2,400.01 seconds; its 0.34 us/unit text
is instrumented output and supplies no ordinary benchmark cost ratio.
All start/end input observations compare equal, including the selected minimal
image/ELF stamps. The driver was kept unchanged until both capture and report
finished. Original sample/status/timing/input records remain in
TREE/raw/attribution/20261119-minimal-compiled-stat-long/aot; the three full
profile/caller/host CSVs are committed as minimal-stat-*-20261119.csv.

Host observations total 2,213, maximum load1 15.25, summed vCPU runqueue wait
53,602.178862 ms over a 2,399.732161732-second host marker window. Guest steal
deltas are zero. Other workstream host work and shared helper preparation are part
of this exposure; queue/process snapshots are retained in the host CSV/raw,
with no exclusions or missing-value-to-zero substitution. It is not a clean-host
claim, an isolation-configuration result or a Native gap decomposition.
The current minimal image is now released for the owners' next configuration
work; USECASE has no remaining guest task on it. Report 1593 reads captured
raw only and requires neither that image nor a rebuild.

After completion, 7fd6e003c8 migrates the mapped-page profile consumer to the
same staged userspace producer as syscall pairs. Final reader requests opt
into PERF_PREPARED_TOOLS=1; existing callers still prepare incrementally on
demand. The existing host control executes both CLI dispatchers up to a mocked
guest boundary with compiler/make calls rejected, and confirms the shared
syscall helper is the supplied input. It passes one existing node in 4.87 s,
without a new public test or guest. The eleven affected final pair/profile
previews pass again after the forwarding change. This is preparation and
framework behavior, not another kernel measurement. Staging and guest work
stay explicit; old per-run executables remain retained historical inputs.
The helper target's small recursive parallel make can flatten into ordinary
prerequisites when the cleaned central job entry propagates -j JOBS. No CORE
pipeline/toolchain source was changed here.

### Aggregate sample-share rounding correction, November 19

The paired profile reader summed percentages after rounding each symbol to
two decimals. That loses small contributions and accumulates rounding error.
`3510f644bb` adds a regression inside the existing host profile node: each arm
has 100,000 busy samples, including twenty exclusive one-sample symbols, plus
4,000 idle observations. The correct aggregate is 0.02 percent even though
each individual row displays zero. Queue 1602 reproduces the old output of
0.0, failing the new assertion in 1.65 seconds. Its original failure remains.

`f472dadf07` sums raw integer samples before dividing by the existing busy
denominator and rounding the aggregate once. This fixes both histogram-only
aggregate fields. Per-symbol rows, existing idle exclusions, caller shares,
sampling, six measurement definitions and benchmark settings stay unchanged.
The same existing node passes in queue 1603 in 4.81 seconds, using 24 workers
and 4 GiB after its independent make dry-run. No new public test is added.
This node also runs its pre-existing installed-clang memfd userspace build
and parallel mapped-page fork controls after the regression passes. Those
are host diagnostics, not another kernel/compiler product or KVM guest.

Queue 1604 runs the existing comparison CLI on retained historical fork8
histograms and writes a separate corrected report. Its dry command uses
`--help` for argument discovery only. Independent integer arithmetic agrees:

| Observation in this finite histogram pair | Samples / busy total | Earlier rounded-row sum | Correct aggregate |
| --- | ---: | ---: | ---: |
| Symbol observed only in compiled histogram | 170 / 406 | 42.18% | 41.87% |
| Symbol observed only in Native histogram | 136 / 340 | 39.73% | 40.00% |

All paired row values agree by symbol, the count of 120 symbols observed only
in the compiled histogram stays, and both arm summaries/timing strings agree.
The original report is retained. Existing set iteration can reorder tied
display rows, so this is keyed-value equality rather than a byte-order claim.
These histograms retain 1,424 Native and 1,600 compiled RIP observations;
their exact kernel/image configuration, host exposure and caller/image-input
records remain unrecorded. The correction identifies neither missing kernel
functions nor isolated compiler overhead, and supplies no new timing ratio
or final-isolation result. No current image, kernel or guest is accessed.

The config `profile-share-rounding-20261119.json`, existing results ledger
and `results/test-framework-cleanup-20261119/profile-share-rounding-*` retain
the failed/passing proof and independent control. Corrected output is under
`fork8-share-rounding-corrected`, separate from the original input/report.
Direct host jobs record source references here; a complete runner checkout
HEAD was not captured or reconstructed. Paper, story, design, old measured
timings and all original raw stay unchanged. This report arithmetic fix is
complete; final paired/profile measurements still require the actual complete
isolation image and its own Native.

### Cleaned-entry readiness and paired-report writers, November 19

All 24 rows of the unchanged final-isolation reader plan expand successfully
through the single-make entry at `19103844c9`, using eight parallel host
previews. Exact commands, return codes and logs are retained in
`raw/final-isolation-entry-preview-20261119/preview.json`. Existing generated
index/stage includes are frozen only during these previews. Pair counts,
durations, CPU binding and workload settings stay. The helper submake reports
its three products up to date; this preview builds none of them. No guest,
producer, current-image comparison or dependency binding occurs. These are
prepared requests, not completed final-isolation observations. Real producer
and six-number job identifiers remain to be recorded when announced.

`2d34d8af49` removes two remaining private CSV writer constructions in the
paired profile report by calling the existing shared stream writer. Both
paired/caller tables explicitly retain CRLF, while single-profile tables keep
their existing LF. Field selection/order, extra-field exceptions, row sorting,
all arithmetic, reader schemas and sampling/settings stay. Production source
changes from 163 to 161 lines, with no new helper, test support or public item.
This bounded reduction does not establish the global framework reduction.

Queue 1609 / trial 1795112547112372864 passes the existing profile/lifecycle
host node in 3.74 seconds, eight workers and 4 GiB after its make dry-run. It
covers empty/busy/caller report behavior and also executes its existing
installed-clang memfd userspace helper and parallel mapped-page fork controls.
No project compiler/kernel product or KVM guest runs. Source references
identify the change; the direct host job did not record its full runner HEAD.

An independent serialization inspection invokes the historical and current
reader in the same Python process on retained fork8 data, preserving existing
tied-row iteration order. All 10,082 paired CSV bytes, summary JSON bytes and
stdout agree. A separate synthetic fixture with commas, quotes and Unicode
caller names gives byte-equal paired/caller CSVs and summary, including CRLF.
Historical Python source is inspected in memory through Git; no source tree
copy exists. Original raw/reports remain. These controls establish report
compatibility only, with zero new timing/RIP samples, ratio, kernel-symbol
claim or causal attribution. Config/evidence are in
`paired-profile-csv-cleanup-20261119.json` and
`raw/paired-profile-csv-control-20261119/`. The frozen kernel/compiler,
measurement definitions, benchmark settings, paper, story and design stay.


## Relinked isolation performance scheduling, 2026-11-21

Job1860 retained four completed alternating fork pairs, each300,000 forks,
then was cancelled when CORE1861–1863 overlapped its CPU0–3 window. These
rows are preserved in pairs-20261121-contended.csv with kernel c6426300d8,
matched 04-isolation column/census1802 and each arm's actual image size/mtime.
They are a contended diagnostic, not the requested ten idle-host pairs.
Pueue kill left step_profile2991630 alive; only its proven descendant tree
was terminated and recorded in the run's cancelled-processes.json. The
case2 guest was preserved. No source, image or raw output was deleted.

Independent job1877/trial1795274753512451222 now runs the original ten-pair
fork/syscall cohort after other guests ended, with individual vCPU pinning,
PERF_PREPARED_TOOLS=1 and image/host records. Dry-run returns0. No aggregate
performance result is yet published for1877. Source/live record identities
are distinct: maintainer reports1832's relinked-image live succeeded, while
its report-only1859 returned1. No published live-column number is inferred.
Malformed/duplicate maintainer jobs1864–1876 are stashed; proper fork and
file-stat profiles have four successful make previews in the existing reader
manifest and will be independently submitted after1877's idle window ends.


## Relink1804 idle-host cohort, job1877 (2026-11-21)

Ten alternating fork pairs and ten alternating cycles of eleven fixed syscall/
KV/low-level modes completed15:25:54–15:39:14 at kernel c6426300d8, with vCPUs
individually pinned to0/1/2/3. Native5006336B/mtime1795211259818360614ns;
AOT6685696B/mtime1795245295036380412ns. Pair CSVs record both actual arm inputs,
job and kernel. No image or workload helper was rebuilt. No other KVM guest
ran during this cohort; host exposure remains part of the observation.

Median within-pair AOT/Native costs: fork1.1256316718 (range1.10589–1.15593),
exec1.1707261292, KV1.0441563975, file-stat1.2225633159,
socket1.1683400595. Every pair and outlier is retained; the separate
ratio-of-arm-medians is not substituted for the paired statistic.

Record-only source8985f27923 and host reader1882 add matched to saved syscall
pairs: compare emitted non-time result/count fields (first3 CSV fields for
low-level cases, first2 for ordinary modes and all five KV repetitions), with
both launch return codes0. Fork compares the emitted operation count and both
launch codes. All10 fork pairs and110 syscall-mode pairs match those observed
fields. This is bounded output parity, not a proof of every operation or
unrecorded side effect; mismatches would remain rows, with no admission gate.
The old meaning of matched-column as only an image/rung label was insufficient;
these files now include actual workload-result parity beside every timing.

pairs-20261121-idle-fork.csv, pairs-20261121-idle-syscalls.csv and
paired-summary-20261121-idle.csv contain the complete cohort;
host-exposure-20261121-idle.csv retains all40 arm exposures and references the
full raw input/pinning/scheduler observations. Raw root is TREE/raw/attribution/
20261121-relinked-isolation-idle[-fork,-syscalls]. The earlier cancelled1860
rows remain a separate contended diagnostic. Neither cohort measures a
per-process configuration improvement, case5 exploit isolation or view-switch
cost. Fork/file-stat profiles now use corrected independent1865/1866/1868/1869
requests; paired comparisons follow both arms, with no dependency chains.


## Relink1804 fork profile, jobs1865/1866 and comparison1889

Both2400-second diagnostic arms complete on kernel c6426300d8; Native image
5006336B/mtime1795211259818360614ns, AOT6685696B/1795245295036380412ns.
The retained Native arm records17100000 work units/2407.96s and89708 samples
across22427 rounds (17200 non-idle); AOT15900000/2460.00s and91600 samples
across22901 rounds (18899 non-idle). AOT records terminal Broken pipe in the
sampler; all reported counts are actual retained observations, not30000
completed requested rounds. Paused sampling observes162.953s Native and
168.101s AOT. Host summed vCPU runqueue wait is805029.757/792090.977ms,
load1 maximum9.28 in both arms. The arms overlap each other and the end of
case4, so these elapsed/unit values are instrumented diagnostics, not another
paired throughput ratio or an exclusive-host estimate.

Comparison1889 is a host-only read with --callers. Native
__default_send_IPI_dest_field receives11.21% of busy samples; the AOT
.__bpf_native___default_send_IPI_dest_field_1_1 name receives11.31%.
Native queued_spin_lock_slowpath2.63% and its AOT native-sequence name4.26%
are raw separately named observations. The571 symbols seen only in one
histogram (37.56% AOT busy samples) are not571 added functions or isolated
compiler overhead. Caller resolution reports86143/88232 ordinary ORC CALL
frames,1883/1776 not-call frames and1682/1592 outside-image observations.
Equal-per-CPU QMP shares include halted CPUs and are not scheduler runtime
weights; no per-call time or decomposition of the benchmark gap follows.

fork-profile-arms-20261121.csv retains job/kernel/image/exposure/sampler
status; fork-profile-paired-20261121.csv and fork-profile-callers-20261121.csv
retain every comparison row. Original RIPs, registers and full source input
observations remain under raw/attribution/20261121-relinked-isolation-fork.
File-stat and mapped-page profiles remain separate pending experiments.


## Relink1804 file-stat profile, jobs1868/1869 and comparison1890

Both2400-second diagnostic arms complete at kernel c6426300d8, Native
5006336B/mtime1795211259818360614ns and AOT6685696B/1795245295036380412ns.
Native1869 retains89400 all-CPU samples/22351 rounds,22412 busy; AOT1868
89448/22362,22520 busy. Native records terminal Broken pipe. Actual sampler
observations are163.242s Native and162.264s AOT; requested30000 rounds are
an upper bound, not an observed completed count. Native reports3754950656
work units/2400.33s (0.64us instrumented), AOT3073376256/2400.17s (0.78us).
These arms overlap; their instrumented units are not a new paired benchmark.

Comparison1890 reads retained observations only. Native cp_new_stat has8.78%
of busy samples; its separately named AOT native-sequence symbol has1.59%.
Native new_slab4.74% and AOT native-sequence new_slab4.72% are raw symbol
occupancies, not per-call time. get_page_from_freelist1.82/3.38% is another
observed location difference.87 AOT-only observed names/30.58% busy samples
mean histogram-name absence only, not added functions or compiler overhead.
Ordinary ORC CALL frames85858/86572, not-call2188/1768, outside-image1354/1108
are retained separately. Equal-per-CPU QMP sampling includes halted CPUs,
so no scheduler-runtime weighting or decomposition of the latency gap follows.

file-stat-profile-arms-20261121.csv records jobs/kernel/images/sampler/host
state; file-stat-profile-paired-20261121.csv and
file-stat-profile-callers-20261121.csv retain every comparison row. Raw is
TREE/raw/attribution/20261121-relinked-isolation-file-stat. The idle ten-pair
file-stat cost1.22256332 remains the performance estimate from1877; this
long profile supplies a diagnostic, including terminal error and host exposure.


## Mapped-page fork diagnostics on relink1804, 2026-11-21

Zero-page Native1871/AOT1872/comparison1891 and256-page
Native1874/AOT1873/comparison1892 and4096-page
Native1875/AOT1876/comparison1893 complete. All three controls are published. Kernelc6426300d8, Native5006336B/
mtime1795211259818360614ns, AOT6685696B/1795245295036380412ns. Each arm
requests300s and uses the existing mapped-page helper, distinct from the
long BusyBox-shell fork profile. Native retains11344 samples/2837 rounds,
AOT12080/3020. Native terminal sampler Broken pipe remains in the arm table.
Native4200000 units/303.90s (72.36us instrumented), AOT3900000/322.01s
(82.57us); pause observations19.754/19.587s. Host load1 max5.81 in both,
summed vCPU runqueue wait110423.056/105761.968ms. These overlapping single
arms are diagnostics, not ten-pair throughput estimates or a causal CoW
attribution. Page counts are the requested helper input, not a measurement
of physical page residency.

mapped-page-profile-arms-20261121.csv records the completed arms and each
actual image/job/exposure/error; paired/callers CSVs with the same prefix
retain every raw-name comparison row with requested_pages and comparison job.
Missing cells are not synthesized as zeros. The full RIP, caller, sampler,
workload and input records remain in raw/attribution/
20261121-relinked-isolation-map-{0,256,4096}. Equal-per-CPU paused sampling
and unresolved-call limitations remain as in the long profiles.


The256-page helper input retains Native11296 samples/2825 rounds and
AOT11568/2893, with1948/2406 busy samples. Native ends with Broken pipe,
AOT with Connection reset by peer; both errors are retained. Native3300000
units/301.85s (91.47us instrumented), AOT3000000/308.55s (102.85us).
Pause observations18.924/19.189s, host maxload1=6.05/5.95 and summed vCPU
runqueue wait98089.630/95333.220ms. These are overlapping diagnostic arms,
with the same sampling and page-residency limitations stated above.


The4096-page input retains Native14112 samples/3528 rounds and
AOT11512/2878, with3011/2485 busy samples and no recorded sampler error.
Native1200000 units/377.25s (314.38us instrumented), AOT900000/307.20s
(341.33us). The Native observation exceeds the requested300s; its actual
elapsed value is retained. Pause observations23.844/19.277s, host maxload1
7.16 in both and summed vCPU runqueue wait106045.963/89081.570ms. With
all0/256/4096 controls complete, the six arms describe this helper under
paused sampling and overlapping host exposure. They establish neither
physical residency nor a causal fork/CoW or ordinary uninstrumented cost.
