# Real-time workload preparation and feasibility

The current maintainer order is network, complete isolation, then file systems,
with each configuration measured and retained before the next build. The
unchanged cyclictest and ROS 2 controls are prepared for isolation and its own
Native, before isolation retention and the file systems switch. The
[reader specification](../attribution/final-isolation-readers-20261119.json)
holds the prepared jobs and actual dependency bindings. These are not new
completed results. Minimal-image tools pilot 1590 was withdrawn while
queued and yields no latency observation. The 08:28 closeout below records the
earlier order; those closed readers remain closed. Existing measured values,
benchmark settings, figures, paper, story and design stay unchanged.

## Retained evidence closeout at 08:28, November 19

The November 19 08:28 maintainer instruction then stopped image rebuilding
and configuration switches. The installed compiled image at that time was the minimal
configuration (4,404,224 bytes, November 19 05:52); the sole Native is the
network configuration (4,146,176 bytes, 07:08). They do not form an isolation
pair. The nineteen planned isolation readers 1556–1574 failed by dependency
and are closed without execution. This closeout uses completed raw runs only;
older sections' “queued”, “restore” and “pending” descriptions record their
historical state, not current work to schedule. No benchmark setting, paper,
story, design or raw observation is changed.

**Outcome.** The approved workload runs on earlier isolation images, with
complete alternating comparisons and host exposure. It does not establish
sustained 1 kHz deadlines, a hard bound, a causal maximum-latency kernel path,
or a scoped real-time improvement. The latest complete cyclictest and ROS 2
cohorts are jobs 1403 and 1406 on the same November 17 image/base. They are
pre-freeze results, not results on the departed November 18 frozen image.

### Retained plots, November 19

The existing `report` command can optionally render `--report-plot FIGURE`
with Matplotlib. It uses the same saved arm rows as its CSV export. The
default report still runs on the base Python without Matplotlib and exports
byte-identical CSV and summary files. Rendering starts no guest and reads
no current boot image. The plotting setup and source cohorts are recorded in
[retained-plots.json](retained-plots.json); the render-only results are in
[retained-plot-results.csv](retained-plot-results.csv).
The source CSV fields name the published repository reference tables with
absolute paths. They are distinct from each `raw` directory's original
per-arm metrics, configuration and pinning, which the report reads to render.
Within the JSON record, figure, derived-report, comparison and runtime paths use the same explicit
absolute-path scope. A one-time review resolves all 22 referenced filesystem
paths and confirms all four PNGs remain byte-identical to their preceding
commit; the correction changes metadata only.

The renderer template now includes the required `--tree` and `--run`, the
shared plotting runtime and an explicit derived-output directory. Its
placeholders map to each cohort's retained raw name, derived output and
figure. Expanding all four templates with `--help` exits zero in parallel;
`renderer-template-help.json` retains the commands and help output. This
checks argument discovery only: no figure was re-rendered, no report or
observation was rewritten, and no guest was launched by this correction.

| Original cohort | Retained figure | Host-observation scope |
| --- | --- | --- |
| 1102, November 16 first cohort | [Paired maxima and gaps](retained-initial.png) | Host fields unrecorded; empty panels are labelled explicitly |
| 1129, November 16 contention cohort | [Paired maxima and host observations](retained-contention.png) | All twenty arms retain their host observations |
| 1323, November 17 first cohort | [Paired maxima and host observations](retained-current-image.png) | All twenty arms retain their host observations |
| 1403, November 17 restored full cohort | [Paired maxima and host observations](retained-restored-full.png) | All twenty arms retain their host observations |

Each figure retains all ten pairs and gives each arm's image size and mtime.
The first panel shows arm maxima on a logarithmic scale; the second shows
the existing within-pair difference. Host load and summed vCPU runnable
waits appear in separate panels. Those waits are sums over their captured
windows, not elapsed latency, and are not subtracted. The plots neither
pool image cohorts nor establish identical host exposure or a causal kernel
path. Missing observations remain missing.

All eighty original arm rows agree on every previously exported field, and
all four paired CSVs remain byte-identical. The oldest arm export gains only
three empty host columns; no observation was recovered from today's host.
The comparison and first layout version remain under
`results/realtime-retained-plots-20261119/`. The render used Python 3.12.3 and
Matplotlib 3.11.2 in the shared host plotting environment. This is retained
data presentation, with zero new workload samples and no performance gain
or frozen-image execution claim.

### Images and complete paired cohorts

Sizes below identify the actual boot artifacts recorded per arm; same-size
artifacts from different producers are separate cohorts. Each cyclictest row
has ten alternating 60-second pairs, four individually pinned vCPUs on host
CPUs 0–3, four priority-80 threads at a 1,000 us requested period, stress-ng,
PostgreSQL and 4 GiB guest memory. These four cohorts record high-resolution
timers and HZ=1000. The source/kernel observations are documented in their
detailed sections; they do not replace the per-arm artifact receipts.

| Job | Booted configuration / recorded kernel | Native bytes / mtime_ns | Compiled bytes / mtime_ns | Native / compiled cohort maxima, us | Median paired maximum ratio |
| --- | --- | --- | --- | ---: | ---: |
| 1102 | Isolation / `8630c440b1` | 5,014,528 / 1794790014243022135 | 6,566,912 / 1794796534837515477 | 1,928,896 / 3,068,138 | 2.259116 |
| 1129 | Isolation / `8630c440b1` | 5,014,528 / 1794811815907201255 | 6,566,912 / 1794817713816019509 | 6,525 / 6,131 | 1.117464 |
| 1323 | Isolation / `c6acd9425e` | 5,022,720 / 1794885071234767836 | 6,575,104 / 1794892297194251808 | 650,619 / 309,199 | 1.085777 |
| 1403 | Isolation / `4e83a3af00` | 5,018,624 / 1794919156527520609 | 6,550,528 / 1794929003245344062 | 258,467 / 295,602 | 0.967612 |

The four raw `summary.json` files and all eighty arm `metrics.json` files
were read in parallel for this closeout. Their maxima and summaries agree
with the retained extracts: [1102](pairs-20261116.csv),
[1129](pairs-contention-20261116.csv),
[1323](pairs-current-image-20261117.csv) and
[1403](pairs-restored-full-20261117.csv). No new guest ran. Earlier job 1060
is a separate 250 Hz kernel-timer cohort with the same 1 ms userspace request;
it remains in the historical section and is not pooled with these rows.
Mixed-configuration startup pilots and traced/early-stopped diagnostics
remain in [results.csv](results.csv), with their failure and instrumented
scope intact.

For job 1403 the difference of population maxima is +37,135 us, with the
maxima in different pairs. The largest actual within-pair difference is
+157,396 us (163,065 versus 5,669 us); the median gap is −1,829 us and the
full range is −176,792 to +157,396 us. All arms and tails remain. Per-arm
host load maxima span 5.72–8.42 and summed four-vCPU runnable waits span
4,028.427377–4,211.433039 ms over their captured windows. Queue observations
include configuration probes as well as this reader. Zero guest steal,
alternating order and fixed affinity do not establish identical host
scheduling. Wait sums are not elapsed latency and are not subtracted.

### ROS 2 results are dataflow and logged-loop observations

| Job | Booted isolation artifacts, Native / compiled bytes | Ten-pair result | Median paired logged maximum-loop ratio / gap |
| --- | --- | --- | ---: |
| 1341, kernel `c6acd9425e` | 5,022,720 / 6,566,912 | Twenty zero-status arms; all first positions 1.0; delivery intervals available for nine pairs | 1.218807 / +0.503734 ms |
| 1406, kernel `4e83a3af00` | 5,018,624 / 6,550,528, same mtimes as 1403 | Twenty zero-status arms; seventeen first positions 1.0, three 0.0; delivery intervals available for seven pairs | 0.943435 / −0.174992 ms |

The first row's compiled mtime is 1794900692552075985; its Native mtime is
1794885071234767836. This is distinct from cyclictest job 1323's compiled
artifact. Both ROS 2 cohorts use the original simulated hardware, requested
1,000 Hz and priority 50, PostgreSQL/stress interference, ten-second load
window and four-second state-rate observer. Thresholded logged loops,
state-delivery gaps and cyclictest wake-up latency are different quantities.
The latest corrected retained report records eight Native and nine compiled
first positions at 1.0; all twenty arms report one lost state message. A
successful command status does not establish completed command application
or loss-free delivery. The interrupted eight-arm job 1337 retains its
three complete pairs separately. See [1341](ros2-pairs-20261117.csv) and
[1406](ros2-pairs-restored-full-20261117.csv) with their arm CSVs and raw paths
below; missing rate/gap observations stay missing.

### Kernel paths and final limits

The concrete path evidence comes from separate diagnostics. For example,
job 1155 is an early-stopped, traced two-arm run on isolation kernel
`8630c440b1`, reader `eb5b63a099`. It uses Native 5,014,528 bytes /
mtime_ns 1794824501581954769 and compiled 6,566,912 /
1794817713816019509. Those artifacts differ from the later plain ten-pair
cohorts. Its existing extracts distinguish the marked cycle from the final
maximum:

| Job 1155 observation | Native | Compiled image |
| --- | ---: | ---: |
| Marked cycle latency, us | 16,305 | 31,577 |
| Timer deadline to expiry callback at that marker, us | 16,293.044 | 31,534.171 |
| Wakeup to scheduling at that marker, us | 6 | 18 |
| Final maximum, us | 16,305, same marked cycle | 70,293, a different unmarked cycle |

The marked wakeup stacks traverse `hrtimer_interrupt` →
`__hrtimer_run_queues` → `hrtimer_wakeup` → `try_to_wake_up` →
`ttwu_do_activate`. The compiled arm retains literal frames such as
`.__bpf_native_hrtimer_interrupt_0_1` and
`.__bpf_native_try_to_wake_up_0_1`. Native interrupts PostgreSQL's page-fault
context; the compiled arm interrupts stress-ng-vm's allocation/fault context,
including `prep_new_page`, `get_page_from_freelist` and
`.__bpf_native_handle_mm_fault_17_1`. The enclosing interrupted stack does
not explain the delay before expiry callback entry. The unmarked compiled
maximum has no stack association from this capture.

[Marker, loss and host records](streamed-trace-20261116.csv) and
[arm/image records](arms-streamed-trace-20261116.csv) retain the distinct
observations and raw directories. The exact stack anchors are trace lines
3333 and 6357 in the diagnostic's Native and compiled captures, described
in the continuous-capture section below. Both arms report zero captured
ring loss and substantial, unequal host runnable waits. Loss accounting
does not extend the recording past its stop or align this diagnostic with
job 1403's plain maximum. These are observed wakeup paths, with no causal
assignment of the later paired worst-case gap.

Earlier separate instruction samples and event captures identify observed
syscall, scheduler, timer, interrupt and compiled-body activity. They are
not aligned causal traces of the maxima in these plain paired windows.
The second-scale 1102 tails, the much smaller 1129 observations and the
large 1323/1403 spread remain under their own image and host conditions;
none is reassigned to a kernel function or credited to a compiler fix.
The stopped host-trace route stays stopped. PREEMPT_RT remains the published
context cited below; no PREEMPT_RT build was made. Existing evidence supports
the feasibility and host-exposure observations above, while the approved
real-time improvement and path attribution remain unestablished. The missing
frozen-isolation confirmation is recorded as unexecuted and is not replaced
by a comparison of the current minimal and network images.

## Question

Can the one installed eBPFOS image sustain a requested 1 kHz control loop
under stress-ng and PostgreSQL, and what is its observed latency gap against
its own Native base? The latest completed cyclictest checkpoint is job
1403's ten alternating pairs on the repaired full November 17 image, with
host-contention records, high-resolution timers and HZ=1000. The largest
observations are 258467/295602 microseconds on Native and compiled in
different pairs; the largest within-pair compiled-minus-Native gap is
157396 microseconds. Job 1406 also completes ten loaded ROS 2 pairs, with
three first returned states still at zero despite successful commands.
Earlier cohorts remain below with their own host exposure. These results
establish neither the approved real-time objective nor a causal kernel-path
explanation; the final two sections retain the complete results and limits.

## Setup

The shared tree is `edit-loop-native`, Linux 7.1.8, four guest vCPUs and
4 GiB guest memory. Each vCPU is individually pinned through QMP to its
corresponding host CPU 0–3; `pinning.json` retains the actual thread IDs and
affinity. The host is an ordinary shared KVM host. Earlier cohorts overlap
shared compilation; the latest cohort follows the CI departure recorded below.
The tests provide feasibility feedback, not a hard real-time bound.

`config.json` records the prepared baseline: cyclictest 2.11 requests four
SCHED_FIFO priority-80 threads at 1000 microseconds, with equal periods;
stress-ng 0.17.06 supplies four CPU workers and two 128 MiB VM workers.
PostgreSQL 16.4 uses the existing shared pgbench setup, warmup and workload.
The full runner is prepared for ten alternating 60-second Native/AOT pairs.
Short pilots use two seconds and do not replace those measurements.

Both timer tools build statically through the existing application builder.
The former static-only PostgreSQL assembly stopped at missing bootstrap SQL
and omitted its standard extension libraries. The same extracted PostgreSQL
source/build now runs its normal install, including snowball and PL/pgSQL.
The existing application-file mapper stages the program, extension libraries,
ELF interpreter and shared-library closure into the one guest userspace base.
No second kernel, image, worktree or source copy was created. Incremental
application builds retain their old and new logs under the shared base's
`raw/` directory.

Jobs 1031/1032 used the isolation per-object AOT image from job 985,
dated 05:23:02, 6,554,624 bytes, while Native was network. CORE subsequently
installed the network AOT image (09:27:43, 5,444,608 bytes), used by ROS jobs
1036/1039, then restored ordinary isolation Native (09:34:37, 5,014,528
bytes), used by jobs 1041/1043/1044/1046. These historical artifacts cannot
form a same-configuration pair. `inputs.json` and `configuration.json`
retain the selected boot path, size and timestamp separately from the
requested configuration. New builds replace the one installed artifact.

## Results

### High-resolution isolation cohort, November 16

Producer 1101 completed `config boot` at 02:37:01 UTC. Its pipeline start
records parent `33cc36ff39` and kernel `8630c440b1`. Consumer 1102 ran
02:37:02–03:05:58 and records parent `7e5e9edd43` and the same kernel pin.
The recorded configuration has `HIGH_RES_TIMERS=y`, `HZ_1000=y`, `HZ=1000`,
`PREEMPT_LAZY=y` and `EBPFOS_AUTOBIND=y`. All twenty arms retain the same
configuration and actual vCPU-to-host-CPU mappings `[0], [1], [2], [3]`.
Native is 5,014,528 bytes, modified at 00:46:54.243022 UTC; compiled is
6,566,912 bytes, modified at 02:35:34.837516. These attributes are constant
within each arm population. Every before/after clock observation is TSC.

The shared checkout advanced during the producer, including a temporary
backward parent gitlink later corrected by the maintainer. The pipeline
start pin is retained evidence; this cohort does not isolate the JIT fold's
effect against a matched earlier compiler on one unchanged configuration.
No new scoped real-time specialization was published.

| Pair | Native maximum, ms | Compiled maximum, ms | Compiled minus Native, ms | Compiled/Native maximum ratio |
| --- | ---: | ---: | ---: | ---: |
| 0 | 46.218 | 779.955 | 733.737 | 16.875568 |
| 1 | 1913.513 | 1149.376 | -764.137 | 0.600663 |
| 2 | 432.984 | 956.606 | 523.622 | 2.209333 |
| 3 | 1921.271 | 544.452 | -1376.819 | 0.283381 |
| 4 | 684.379 | 1580.162 | 895.783 | 2.308899 |
| 5 | 1928.896 | 1881.676 | -47.220 | 0.975520 |
| 6 | 14.287 | 413.224 | 398.937 | 28.923077 |
| 7 | 75.629 | 1121.937 | 1046.308 | 14.834746 |
| 8 | 218.088 | 93.451 | -124.637 | 0.428501 |
| 9 | 423.578 | 3068.138 | 2644.560 | 7.243384 |

The median paired maximum ratio is **2.259116**, and median paired gap is
**+461.2795 ms**. The worst observations across all windows are **1928.896 ms
Native and 3068.138 ms compiled**, a difference of **+1139.242 ms**. These
are observed maxima, not worst-case bounds. Individual paired gaps range
from -1376.819 to +2644.560 ms; maximum ratios range from 0.283381 to 28.923077.
Every outlier is retained, including the last compiled arm.

PostgreSQL's median paired throughput cost is **1.233886**, with range
0.798140–13.075219. The last compiled arm has 422.785148 TPS and p99
641.987 ms, alongside the largest cyclictest delay and only 13,214 cycles
in its least-progressing control thread. Minimum completed thread cycles
over the ten windows range from 38,627 to 59,942 Native and 13,214 to
59,572 compiled. Dividing these finite-window minima by the requested
60 seconds gives 643.8–999.0 and 220.2–992.9 cycles/s respectively. These
values do not establish a sustained deadline guarantee.

All twenty collected cyclic/stress statuses are zero and the driver parsed
each PostgreSQL workload successfully. The derived arm maxima match every
original cyclictest JSON; raw dmesg contains no BUG/WARNING/lockup report
in these runs. Successful completion and the absence of such diagnostics
do not explain the tails. The host remains shared; vCPU affinity supplies
placement, not exclusive host CPU time. CONFIGS started its next build
only after this job ended. No PREEMPT_RT build or additional base was used.

The extract is [pairs-20261116.csv](pairs-20261116.csv) and
[arms-20261116.csv](arms-20261116.csv). Raw JSON, histograms, launch commands,
PostgreSQL logs, image attributes and pinning receipts remain under
`raw/realtime/20261116-isolation-1khz-pairs/`. The existing driver's `report`
phase exports these records without another guest. The older 250 Hz cohort
below is retained in its own conditions and supplies no direction for this
new configuration.

The cause of the second-scale delay is still open. Old periodic-tick traces
below cannot be substituted for this cohort. Separate high-resolution-timer
trace job 1111 and Native/compiled ROS 2 load diagnostics 1112/1113 are queued
after isolation restore 1109, ahead of USECASE's lower-priority compiler
performance cohort. They reuse the existing launch/configuration, build no
second image, and do not repeat the completed ten-pair timing measurement.

### Earlier preparation and pilots

All latencies below are observed maxima in short diagnostics, in microseconds.

| Job | Configuration and scope | Minimum cycles per thread | Maximum latency | PostgreSQL TPS | PostgreSQL p99, ms |
| --- | --- | ---: | ---: | ---: | ---: |
| 1029 | Network Native, timer/stress-only diagnostic, stopped early | 1796 | 156784 | — | — |
| 1031 | Isolation per-object AOT, full two-second workload pilot | 379 | 125069 | 2143.564714 | 90.359 |
| 1032 | Isolation per-object AOT, separately sampled pilot | 373 | 80605 | 1855.485289 | 91.795 |
| 1043 | Isolation Native, full two-second workload pilot | 459 | 88708 | 1914.448487 | 57.793 |
| 1059 | Repaired isolation AOT, full two-second workload pilot | 499 | 10389 | 4778.558693 | 21.286 |

Job 1029 requested 2000 cycles per thread, then received the diagnostic
termination signal after eight seconds. Its four cycle counts are 1972,
1946, 1840 and 1796. Export and status collection work, but the requested
cycle count did not complete. The runner now records requested duration,
completed-cycle status and diagnostic termination explicitly.

Job 1031 completes PostgreSQL initialization, warmup, timed transactions and
shutdown while the control and stress processes run. All four control
threads produce results; their cycles are 432, 379, 401 and 433. This
establishes real application execution and guest export, without establishing
the requested 1 kHz behavior or a comparative latency benefit.

The earlier failures remain in `results.csv`: job 1022's incomplete SQL
bundle, job 1023's shared-library link failure, job 1025's static-client
dependency handling, job 1026's missing Native signalfd and jobs 1027/1028's
timer-tool timeouts. Their raw output is retained. Successful shared tool
builds are jobs 1021/1030; the complete PostgreSQL build is job 1024.

## Historical 250 Hz pairs on the repaired isolation image

Job 1060 completed at 13:05:28 UTC. Every arm retains its own inputs and
per-vCPU affinity receipt. All ten Native arms use the same 5,014,528-byte
image and timestamp; all ten compiled arms use the same 6,558,720-byte image
and timestamp. Each arm requests 60 seconds. Native-first and compiled-first
orders alternate; the full paired rows are in [pairs-20261115.csv](pairs-20261115.csv).

| Pair | Native maximum, ms | Compiled maximum, ms | Compiled minus Native, ms | Compiled/Native maximum ratio |
| --- | ---: | ---: | ---: | ---: |
| 0 | 139.996 | 6.057 | -133.939 | 0.043266 |
| 1 | 78.054 | 589.187 | 511.133 | 7.548454 |
| 2 | 4.351 | 16.851 | 12.500 | 3.872903 |
| 3 | 6.354 | 21.755 | 15.401 | 3.423828 |
| 4 | 317.358 | 5.803 | -311.555 | 0.018285 |
| 5 | 49.900 | 4.128 | -45.772 | 0.082725 |
| 6 | 7.409 | 4.080 | -3.329 | 0.550682 |
| 7 | 582.502 | 4.392 | -578.110 | 0.007540 |
| 8 | 4.791 | 4.068 | -0.723 | 0.849092 |
| 9 | 4.311 | 4.028 | -0.283 | 0.934354 |

The median of the ten paired maximum ratios is **0.699887**, and the median
paired gap is **-2.026 ms**. The observed worst values across all windows are
**582.502 ms Native and 589.187 ms compiled**, a difference of +6.685 ms.
The individual paired gaps range from -578.110 to +511.133 ms; ratios range
from 0.007540 to 7.548454. That spread does not establish a repeatable kernel
improvement or a worst-case bound. No new real-time specialization was
published in this cohort. Host scheduling and guest activity remain to be
separated by the independent diagnostic trace.

PostgreSQL's median paired throughput cost, Native TPS divided by compiled
TPS, is **1.063465** (range 0.984854–1.157930). The separate median rates are
5043.046647 Native and 4751.556562 compiled TPS; their ratio is not the paired
statistic. Minimum completed thread cycles per 60-second window range from
14843 to 15001 Native and 14854 to 15001 compiled, approximately 247–250
cycles/s. Neither arm achieves the requested 1000 cycles/s.

Raw: `raw/realtime/20261115-isolation-pool-pairs/`; each arm keeps cyclictest
JSON, per-thread histograms, PostgreSQL logs, process return codes, pinned
vCPU receipts and the selected-image size/time. Sampled and event-traced
diagnostics remain separate from these uninstrumented timing observations.

## Kernel paths and limits

Job 1032 reuses the existing all-vCPU QMP RIP sampler, separately from the
timing pilot. Of 800 observations, the leading named kernel symbols are
`.__bpf_native_kernel_init_pages_0_1` (34),
`.__bpf_native_queued_spin_lock_slowpath_0_1` (20), and
`.__bpf_native___default_send_IPI_dest_field_1_1` (19).
The raw symbol table also includes shmem allocation and cross-CPU calls.
These observations point to memory initialization, locking and IPIs in the
mixed workload. They do not identify which task held a resource or prove
the cause of the maximum control-loop delay. QMP observation perturbs timing;
neither the sampled latency nor its TPS is substituted for job 1031.

The repaired ordinary isolation cohort has its own separate sampled run,
job 1062. Its Native/compiled observed maxima are 4275/4686 us and its
PostgreSQL cost ratio is 1.046226, for this single instrumented pair only.
The leading named kernel paths include `__default_send_IPI_dest_field`
(473 Native observations, 413 compiled) and `queued_spin_lock_slowpath`
(284 Native, 279 compiled). The compiled names carry the emitted
`.__bpf_native_` prefix. Many other addresses are userspace and remain
unsymbolized. These mixed all-vCPU samples locate activity in IPI sending
and locking; they do not identify the cause of the large maxima in job 1060.
The event-traced diagnostic follows separately for that reason.

Job 1073 also completed the existing `compare_bodies.py` inspection of this
same Native/compiled image pair. Its `entries.csv`, `uneven-records.csv`
and summary stay under `raw/attribution/20261115-isolation-pool-current/bodies/`.
These static instruction/table differences require interpretation and are
neither an executed-path profile nor a compiler speedup measurement.
In particular, `functions_differing` counts functions with a difference in
the selected special-instruction counters, not every function with different
body bytes or ordinary instructions. The complement does not establish
identical bodies, and these ELF-name populations are not the framework's
C-definition coverage denominator.

Job 1074 then ran a separate Native/compiled event-trace diagnostic on the
same images, using the kernel's existing scheduler, hrtimer and IRQ events.
Cyclictest's standard 10 ms breaktrace/tracemark trigger would freeze the
trace on the first crossing. Neither arm crossed it: observed cyclictest
maxima were 4143 us Native and 3923 us compiled. This diagnostic did not
reproduce the half-second tails in the ten-pair cohort.

Trace events identify FIFO-80 control threads by scheduler priority 19;
cyclictest's ordinary-priority controller thread shares their name and is
excluded from this derived analysis. Read-only `trace-report` reprocesses
the original trace without replaying a guest. At the largest retained
ready-to-run gap for a control thread, the same-thread timer and scheduler
records show:

| Image | Retained ready-to-run gap, us | Associated timer deadline delay, us | Matched retained control wakeups |
| --- | ---: | ---: | ---: |
| Native | 10 | 3214.595 | 2059 |
| Compiled | 17 | 3172.865 | 2259 |

The callback's own recorded `now` and that timer's `softexpires` give the
deadline delay; their clock domain is kept separate from the trace's monotonic
timestamps. The captured wakeup stacks contain the periodic APIC timer path:
`sysvec_apic_timer_interrupt`, `tick_handle_periodic`, `update_process_times`,
`hrtimer_run_queues`, `__hrtimer_run_queues`, `hrtimer_wakeup`,
`try_to_wake_up` and `ttwu_do_activate`. Compiled stacks include emitted
`.__bpf_native_` bodies and the trace event machinery itself.

The finite per-CPU buffers retained 162387 of 5849383 written Native events
and 136160 of 5380812 compiled events. Per-CPU statistics record overwrites;
the retained window does not cover every wakeup in the 60-second run.
Stack/event recording perturbs execution. These samples locate ordinary
millisecond-scale timer delay and microsecond-scale ready-to-run delay in
the retained windows, while the exceptional job 1060 tails remain unexplained.
[latency-trace-20261115.csv](latency-trace-20261115.csv) retains the selected
source lines and context; original traces, buffer statistics and read-only
FIFO reports are under `raw/realtime/20261115-isolation-latency-events/`.

The earlier network config disables SIGNALFD and POSIX_TIMERS, and disables
HIGH_RES_TIMERS with HZ=250. PostgreSQL's Native bootstrap explicitly fails
at signalfd. A duration-based timer diagnostic also failed to terminate;
work-count and explicit diagnostic termination were used to recover evidence.
The isolation fragment enables SIGNALFD and POSIX_TIMERS, while the current
base fragments provide no high-resolution-timer setting. The requested
1 ms period must therefore remain distinct from achieved wakeup behavior.
No kernel configuration, source policy or benchmark setting was changed to
hide these limitations.

The restored isolation Native pilot's own `cyclic.stderr.gz` explicitly says
`WARN: High resolution timers not available`. In this kernel source,
`include/linux/hrtimer.h` defines `hrtimer_resolution` as `LOW_RES_NSEC`
when high-resolution timers are disabled; `kernel/time/posix-timers.c`
returns that resolution, and `include/vdso/jiffies.h` derives it from the
tick. At the recorded HZ=250 this is 4 ms. The approximately 250 Hz ROS
state rate is consistent with that timer granularity, even though the
manager successfully selects FIFO priority 50 and requests 1000 Hz. This
does not explain the larger observed tails or identify their kernel cause.
The fixed configuration and requested period stay in place; the requested
1 kHz objective remains unachieved on the observed timer path.

The complete ten-pair result above uses the owner-restored matching isolation
base and image; separate attribution remains necessary to explain its tails.
Job 1045 did not start: its dependency, CORE's isolation build/boot job 1035,
failed during final AOT linking at 11:07:02 UTC. The undefined symbol is
`__aot_pool_0_32859_7`, referenced by the exported `__aa_lookupn_ns` body.
The current prepared sidecar defines that symbol, while the retained export
sidecar defines `__aot_pool_0_32855_7`. Both sidecars are 704 bytes, and the
stale export's timestamp is newer than the current producer's. Thus the
collector's size/time reuse shortcut selected different allocation bindings.
The repair uses the existing complete-byte comparison and atomic output
publisher once per source pool. The existing collector/linker regression now
exercises an older, equally sized current pool with a retained program label;
the fixed source controls run before the shared-tool change is pushed.
Job 1054 stopped before tests because the host lacked pytest; the declared
test dependencies were installed. Job 1055 passed the focused collector/linker
regression, then hit the failed AOT object again while satisfying the Native
prerequisite. Job 1056 repeated that preparation failure: the environment's
make old-target flag did not propagate. The explicit retained-base make
wrapper then ran the unchanged `verified-source-controls` target in job 1057;
all 38 expected outcomes matched in the actual Native guest. Its receipt is
`raw/verified-source-controls-20261115T111652Z/receipt.json`. This control
reuses the installed Native base; it does not rebuild it or establish a
successful AOT boot. The shared repair was pushed after those controls.
Job 1058 completed the sole AOT image link at 12:39:14 UTC, reusing the
5,014,528-byte isolation Native base. The replacement AOT image is
6,558,720 bytes. Job 1059 then booted it and completed the short workload;
its maximum observed latency was 10389 us. The 499 minimum cycles in two
seconds remain below the requested 1 kHz behavior. These separate pilots
run in different host-load windows and supply no paired improvement estimate.
Job 1060 started ten alternating matched pairs at 12:39:35 UTC. ROS load
and separate sampled attribution follow in jobs 1061/1062, with CORE's next
writer queued after the final reader. These preparation failures establish
no new paired ratio.
The new PostgreSQL cost ratio belongs to this concurrent real-time workload.
The prior complete standalone application ratios stay unchanged; no new
use-case specialization gain is established.

## ROS 2 runtime and dataflow

The shared ELF dependency mapper now handles both PostgreSQL and ROS 2:
installed library, share and vendor assets retain their guest prefixes;
collected multiarch library directories feed the runtime search path.
Standard Python 3.12 and the packaged ROS command tools use the same closure.
This fixes observed loader failures without a second runtime implementation.

The actual standard `ros2_control_node`, `robot_state_publisher`, spawner and
CLI run in the guest. The packaged [GenericSystem mock component](https://control.ros.org/kilted/doc/ros2_control/hardware_interface/doc/mock_components_userdoc.html)
provides one continuous joint. Both joint-state and forward-command
controllers activate; publishing a position command produces position 1.0
in `/joint_states`. This is simulated hardware, with no physical robot claim.

| Job | Configuration and diagnostic | Position | Reported state rates, Hz | Maximum reported delivery gap, ms | Maximum logged overrun period, ms |
| --- | --- | --- | --- | ---: | ---: |
| 1044 | Controller startup and dataflow | 1.0 | 250.029, 248.054, 248.312 | 26 | 3.975525 |
| 1046 | Ten-second PostgreSQL and stress-ng interference | 1.0 | 220.392, 220.616 | 42 | 5.107765 |
| 1061 | Repaired isolation compiled image, ten-second interference | 1.0 | 238.018, 241.049 | 11 | 3.069463 |

All collected process and command statuses are zero in the successful
diagnostics. Job 1046 reports PostgreSQL 2600.233256 TPS and p99 58.843 ms.
Job 1061 completes the same standard simulated-hardware dataflow on the
compiled image, with both controllers active and all eight statuses zero;
PostgreSQL reports 4365.011277 TPS and p99 26.066 ms. Its reported loss
count is one. This is a later diagnostic window, not a paired comparison
against job 1046. Jobs 1044/1046 are Native; job 1061 is the compiled arm.
The manager requests 1000 Hz and confirms FIFO priority 50; the observed
state delivery rate remains below that request. Each run reports one lost
state message. Delivery gaps include middleware and observer effects;
overrun warnings are throttled and include startup. Neither metric establishes
the worst control-loop latency or sustained 1 kHz operation.

Earlier ROS failures remain raw: job 1036 lacked loader dependencies;
1039 reached epoll/flock ENOSYS on the network AOT configuration; 1041
started the Native manager but lacked a vendor DSO for the description
process. The generic runtime closure fixes the loader failures. Job 1042
had a Makefile path typo and started no guest; job 1043 corrected it.

## PostgreSQL integrity preparation for the application case

The existing PostgreSQL builder now stages its standard `pg_amcheck` client
and builds/installs `contrib/amcheck` in the same existing source/build.
The shared ELF mapper accepts those optional PostgreSQL tools, and the
shared database launch can run the integrity tool after pgbench and before
shutdown. The normal timing launches retain their original commands.
The separate `integrity-pilot` uses four connections with `--install-missing`,
`--heapallindexed` and `--parent-check`; these stronger index checks run
after the transaction clients finish.

Job 1063 staged the client, and job 1064 reached the guest but reported the
missing extension control file. Job 1065 installed the standard extension;
the retry, job 1066, completed **279/279 relations and 2701/2701 pages** with
exit status zero, then shut down PostgreSQL successfully on isolation Native.
Raw output is `raw/realtime/20261115-native-postgres-amcheck/pilot-native/`.
Its two-second workload ran while the host rebuilt Source: maximum observed
cyclic latency was 122962 us, PostgreSQL 873.035029 TPS and p99 364.449 ms.
These diagnostic timings supply no paired comparison.

The [PostgreSQL 16 tool documentation](https://www.postgresql.org/docs/16/app-pgamcheck.html)
defines its supported relation types and parallel connection option. A
successful run establishes the tool's structural checks for this database;
application-level correctness across live replacement still requires the
case study's actual switch run. That run can reuse this prepared client,
extension and launch path.

## Published PREEMPT_RT context and ROS 2 preparation

No PREEMPT_RT kernel was built. Dewit, Paolillo and Goossens' Raspberry Pi 5
study in [OSPERT 2024, Table I and Section IV](https://archives.ecrts.org/fileadmin/WebsitesArchiv/ecrts2025/wp-content/uploads/2024/07/ospert24-proceedings.pdf#page=10)
reports stock/RT maxima of 36,802/124 microseconds; the adjacent prose says
125 microseconds for RT. It uses four 100-microsecond tasks for one hour
with stress-ng and iperf3. Those hardware, period and load differences make
it published context, not an additional arm or a numerical ratio to these
KVM pilots. The source's table/prose discrepancy is retained.

The paper's [Section III, printed page 8](https://archives.ecrts.org/fileadmin/WebsitesArchiv/ecrts2025/wp-content/uploads/2024/07/ospert24-proceedings.pdf#page=9)
also specifies Linux 6.6.21 for both kernels, Debian 12 and priority 99.
The authors deliberately omit `--smp` to retain task migration. These are
further differences from the retained priority-80, pinned-vCPU comparisons:

| Setting | Published Raspberry Pi 5 study | Retained cyclictest pairs here |
| --- | --- | --- |
| Platform | Quad-core Arm Cortex-A76, 2.4 GHz | Four-vCPU KVM guest, 4 GiB; host CPUs 0–3 individually pinned |
| Kernel identity | Linux 6.6.21, with and without its compatible RT patch | Each earlier isolation kernel/image cohort is identified above |
| Requested period / priority | 100 us / 99 | 1,000 us / 80 |
| Duration per measured run | One hour | Sixty seconds per arm, ten alternating pairs |
| Interfering work | All stress-ng stressors concurrently, plus remote iperf3 | Four CPU and two VM stress-ng workers, plus PostgreSQL |

The published maxima remain finite observations under that study's settings.
They supply neither a hard deadline bound nor an RT estimate for this KVM
host. No RT/eBPFOS cost ratio is formed, and the literature comparison
changes none of the recorded workload commands or measured values here.

`ros2-control.yaml` prepares the approved 1000 Hz controller-manager rate
with the upstream priority-50 default. The [official controller-manager
documentation](https://control.ros.org/kilted/doc/ros2_control/controller_manager/doc/userdoc.html#determinism)
describes its FIFO priority and memory-lock requirements. Jobs 1033/1034 use APT's signed repository handling in download-only mode,
then extract the payloads into the existing application base. Controller
manager and the mock-component library supply the guest execution above.
The candidate package versions and raw catalog are recorded in
`ros2-packages.json`. The RRBot example package is absent from that catalog,
and the documented kilted source branch lookup returns no match. Hardware
description uses the packaged GenericSystem interface in a tracked URDF.
Cyclictest measurements and ROS application diagnostics remain separate steps.

## Conclusion

The standard control/stress tools, complete PostgreSQL runtime, per-vCPU
pinning, raw export, paired runner and separate attribution are prepared.
Two high-resolution-timer ten-pair cohorts on the isolation configuration are
complete. The latest, after CI departure, records millisecond-scale maxima
and a median paired maximum ratio of 1.117464. Host conditions differ from
the earlier second-scale cohort. The approved real-time objective and causal
attribution remain open. ROS 2 dataflow under interference completes on both
current images; short delivery-rate observations do not establish control-loop
deadlines. Historical 250 Hz diagnostics remain separate.

## Host-contention evidence, November 16

Question: do the second-scale tails belong to guest kernel execution, or to
a guest that cannot obtain host CPU time? The completed ten-pair cohort did
not record guest steal counters or the pinned vCPU threads' host runqueue
wait. Its Native tails alone prevent assigning the difference to compiled
kernel paths. Those missing observations cannot be reconstructed as zeros.

The existing execute path now records guest /proc/stat at the same timed
start/end markers in cyclictest and ROS 2 runs. Host observations every second
retain wall/monotonic times, load averages, CPU pressure, per-CPU counters,
actual thread affinity and each pinned vCPU's schedstat. Every fifth sample
and the final one retain process IDs/names/CPU use and running queue job IDs.
No process arguments, environments or credentials are read. The visible
process namespace may omit other host workloads, including Kata/CI guests;
these observations do not certify exclusive host CPUs. The observer's own
cost is part of both arms and is kept separate from the older cohort.

Setup: job 1116 booted the installed minimal configuration's Native base,
four vCPUs individually pinned to CPUs 0–3, 4 GiB, for a two-second sleep
between the same markers. This is a collector diagnostic, not a control-loop
or application benchmark. No new image/base/kernel was built. Actual source
was 6d6f3e8e6c. Read-only contention-report at 71f8ba81ed derives the preserved
host thread intervals after a fast guest exit made its last sample unreadable.
The original summary and all raw observations remain.

| Guest marker interval | Host samples | Highest 1-minute load | Guest steal | Readable scheduling span | Sum of four vCPU runqueue waits |
| --- | ---: | ---: | ---: | ---: | ---: |
| Two-second sleep | 3 | 11.41 | 0 ticks | 1.373077 seconds | 13.532437 ms |

Four other QEMU process IDs are visible with the pilot, and queue job 1104
is running its minimal-configuration census. All four vCPU threads retain
readable counter deltas over the stated partial span. The final sample
reports the vanished threads explicitly; the summary uses the last readable
sample for each and states its offset and covered span. Summed thread waits
are neither a single control-loop delay nor a value to subtract from a
maximum. Zero guest steal alongside positive host runqueue waits illustrates
why either counter alone is insufficient. contention-results.csv holds this
finished collector proof. Raw stays at its recorded tree path.

Comparison decision: retain the approved ten alternating 60-second pairs,
identical CPU mappings 0–3 and unchanged cyclictest/stress-ng/PostgreSQL
settings. Queue them behind the isolation restore in the heavy group so a
configuration producer cannot replace either denominator during the cohort.
Attach each arm's observed load, guest steal and vCPU scheduling span to each
pair, and retain all tails. Compare host scheduling evidence alongside each
pair before interpreting its gap; no automatic rejection threshold, trimming,
or latency subtraction is added. A pair whose host exposure differs remains
an observed shared-host comparison with that limitation. Aggregate counters
cannot identify which cyclictest maximum was delayed on the host. The
separate event trace and its host timeline are needed for any specific
kernel-path attribution; a frozen trace may still have stopped after an
already delayed guest resumed. Existing queued trace and ROS 2 diagnostics
consume this same recorder. Their results and the fresh ten pairs remain
pending the isolation output, so the earlier ratio 2.259116 is unchanged.

## Restored isolation image: trace and ROS 2 diagnostics, November 16

Question: after the one isolation image is restored, what timing and kernel
path evidence survives an event-traced control-loop run, and does the standard
ROS 2 control application complete its real dataflow under the existing load?
The producer 1125 succeeds at 08:29:49 UTC after 5424 seconds in boot. Its
recorded pipeline starts at parent639a1d2642/kernel8630c440b1; the shared
checkout advances before its final workload comparison. The raw boot comparison
at raw/measure-20261116T082849Z/boot/comparison.csv matches the declared outputs.
This report claims no coverage total and no isolated compiler delta.

The retained requested configuration has HZ1000, HIGH_RES_TIMERS=y,
PREEMPT_LAZY=y and EBPFOS_AUTOBIND=y. Native is5,014,528 bytes, modified at
1794811815907201255 ns; AOT is6,566,912 bytes, modified at1794817713816019509 ns.
Trace arms retain those exact selected attributes and individual vCPU mappings
0–3. Both clock readbacks are TSC. All use the existing four-vCPU,4GiB guest,
control periods, FIFO priorities and load settings. The installed image now
matches the isolation configuration; the preceding minimal image is replaced.

Job1126 runs 08:29:49–08:32:50 as one separate event-traced pair, at recorded
parent9f43319168/kernel8630c440b1. Its cyclictest/stress statuses are zero and
PostgreSQL parses. Neither arm reaches the existing10,000us trace-stop threshold.

| Instrumented arm | Observed cyclic maximum, us | Minimum thread cycles | Largest retained wakeup-to-run, us | Largest retained timer deadline delay, us | Host load1 maximum | Sum of vCPU runqueue waits, ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Native | 5934 | 59049 | 9 | 182.599 | 5.41 | 3657.760642 |
| Compiled | 4719 | 59029 | 12 | 21.077 | 5.93 | 3672.483309 |

The observed maximum gap is-1215us and ratio0.7952477; PostgreSQL's diagnostic
throughput cost ratio is1.0914999. This one instrumented pair is neither the
new ten-pair result nor evidence that an optimization lowered worst-case
latency. Summed host waits cover about65.13 seconds across four threads and
cannot be subtracted from one cyclic maximum. Guest steal is zero in both
arms; host waits are nevertheless positive. Visible process/queue snapshots,
CPU pressure and per-CPU counters remain with every arm. Host exclusivity is
unestablished, including workloads hidden by the process namespace.

The finite rings retain236,483 of15,866,464 written Native events and209,058
of15,162,863 compiled events. The respective per-CPU ring-overrun sums are
15,629,981 and14,953,805; dropped-event fields are zero, which does not undo
ring overwrite. Oldest retained events are around65.38–66.30 seconds for
Native and65.66–66.37 for compiled, leaving only a short tail of the run.
Consequently the full5934/4719us maxima lack causal trace records.

The largest retained wakeup-to-run and largest retained timer deadline delay
are different samples. b4c1fddfe0 extends the existing streaming parser to
retain both separately; postprocessing job1131 reprocesses the original raw
traces in parallel on host CPUs4–23, without another guest, in three seconds.
Original latency-context.json files remain; added latency-context-deadline.json
files retain the separate samples. No workload or trace setting changed.

At the largest retained Native deadline delay (182.599us), the interrupted
context is pgbench on CPU2; expiry is hrtimer_wakeup, followed by a6us
wakeup-to-run interval. Its stack includes hrtimer_interrupt,
__hrtimer_run_queues, hrtimer_wakeup, try_to_wake_up and ttwu_do_activate.
The compiled sample (21.077us, then10us to run) interrupts stress-ng-cpu on
CPU1 and follows the same named timer/wakeup path, with retained
.__bpf_native_hrtimer_interrupt_0_1 and
.__bpf_native_try_to_wake_up_0_1 aliases. These are literal observed stack
samples in the retained window, not attribution of the full-run maxima.
Trace-event/stack collection itself adds work. latency-trace-20261116.csv
and arms-trace-20261116.csv retain the extracts and image attributes.

Jobs1127/1128 then run the unchanged ROS 2 simulated-hardware diagnostic with
ten-second stress-ng/PostgreSQL interference. Both activate joint-state and
forward-position controllers, accept the command and observe position1.0;
all eight collected process/command statuses are zero. Both report one lost
state message. The completed dataflow remains distinct from a1kHz deadline
claim or physical robot execution.

| ROS 2 arm | Reported delivery rates, Hz | Maximum reported delivery gap, ms | Maximum logged loop period, ms | PostgreSQL TPS / p99 ms |
| --- | --- | ---: | ---: | --- |
| Native | Unobserved in four-second observer window | Unobserved | 22.765544 | 6013.892342 / 14.117 |
| Compiled | 968.323, 964.762 | 18 | 8.582475 | 4374.362172 / 18.018 |

Native frequency.txt contains only a discovery warning that the topic does
not yet appear published; its missing rate stays missing, despite successful
earlier position output. It is not zero Hz or a measured deadline failure.
ROS delivery rates include middleware/observer effects; throttled loop logs
include startup. Their maxima are not worst control-loop bounds or a paired
improvement. ROS host steal is zero; summed vCPU waits are924.209652ms over a
15.031317s Native span and913.200705ms over a14.934700s readable compiled span
whose final sample is unavailable. ros2-load-20261116.csv retains these limits.

Conclusion: restoration, an instrumented timer/wakeup path sample and real
ROS control dataflow are observed on the isolation configuration. The trace
lost older events, and the Native delivery-rate observation is incomplete.
The uninstrumented ten-pair host-contention cohort1129 and application
cohort1130 are already queued/running on this same installed image; their
completed results, not these short diagnostics, supply the next ratios.

## Ten pairs with host exposure recorded, November 16

Question: what is the Native/compiled latency gap when the approved workload
and CPU placement stay fixed and each arm retains its host scheduling evidence?
Job 1129 runs 08:34:06–09:00:03 after successful producer 1125, at recorded parent
9f43319168/kernel 8630c440b1. All twenty arms retain the same isolation timer
configuration, TSC before/after, vCPU-to-host mappings 0–3, image sizes and mtimes
reported above. Cyclictest and stress-ng statuses are zero for every arm;
PostgreSQL parses. Four vCPUs / 4 GiB, priority 80, 1 ms period and ten alternating
60-second pairs are unchanged. All ten pairs and every tail are included.

| Pair | Native maximum, us | Compiled maximum, us | Compiled minus Native, us | Paired maximum ratio |
| --- | ---: | ---: | ---: | ---: |
| 0 | 5283 | 4202 | -1081 | 0.795381 |
| 1 | 4900 | 4862 | -38 | 0.992245 |
| 2 | 4784 | 5945 | 1161 | 1.242684 |
| 3 | 6525 | 4408 | -2117 | 0.675556 |
| 4 | 4581 | 6131 | 1550 | 1.338354 |
| 5 | 4353 | 5876 | 1523 | 1.349874 |
| 6 | 6073 | 4648 | -1425 | 0.765355 |
| 7 | 5223 | 5179 | -44 | 0.991576 |
| 8 | 4220 | 5470 | 1250 | 1.296209 |
| 9 | 4778 | 5955 | 1177 | 1.246337 |

The median paired maximum ratio is 1.1174644222, median paired gap +561.5 us.
Paired gaps range -2117 to +1550 us and ratios 0.675556–1.349874. The cohort maxima
are 6525 us Native and 6131 us compiled, differing by -394 us; these maxima occur
in different pairs, so this is distinct from the median or largest paired
gap. Both exceed the requested 1 ms period. None is a hard upper bound.
PostgreSQL's paired throughput cost median is 1.0530051991, range
0.996852–1.110243, for this co-running control workload rather than standalone
application claim M5. Minimum-thread cycle ranges are 58852–59401 Native and
59208–59406 compiled. The requested workload duration is not a proof of a
fixed number of completed deadlines.

Every arm records zero guest steal ticks but positive host vCPU runqueue wait.
Summed waits over each marker window range 3633.165518–3735.121226 ms Native
and 3655.288823–3701.285384 ms compiled. All four thread spans retain their final
sample. Host load1 maxima range 5.59–11.11 Native and 5.49–23.51 compiled;
pair 4/5 compiled windows retain 22.96/23.51. Those global load values do not
identify interference on a particular pinned CPU or explain a specific
maximum. All values stay in the paired extract, with no trimming or threshold.
No host observer errors are recorded.

Five-second queue snapshots show only heavy job 1129 and one visible QEMU
process per arm. They do not certify host exclusivity or observe every short
job. Queue receipts independently show postprocessing 1131 at 08:40:00.663–
08:40:04.918 overlapping pair 2's Native marker window. Its two trace parsers
run on CPUs 4–23, outside vCPU CPUs 0–3; this overlap is retained rather than
excluded. The raw process snapshots and scheduler/CPU-pressure timeline remain
available. Aggregated waits cannot be subtracted from a cyclic maximum, and
the separate lossy trace pair 1126 cannot identify this cohort's maximum paths.

Infrastructure context is supplied by the cluster maintainer's November 16
notice: at 06:07:03 UTC phobos-vt exhausted memory during the move of eunomia-x64
CI runner VMs off the node. The node OOM killer killed a Workspace QEMU guest
with about 8.4 GB resident. The maintainer attributes this to the external CI
move, not this project, and reports that CI runners no longer run here
(spark-manage 258e95cd). A matching guest-death run should be rerun unchanged;
this notice calls for no project-code fix. The USECASE queue scan finds no
receipt ending 05:57–06:17; this workstream's completed cohort is much later. The
06:53:47 producer 1109 admitted-budget kill has its own distinct recorded cause.

The earlier 03:00 cohort's 1928.896/3068.138 ms tails remain raw and published.
This later post-departure cohort has different host exposure as well as a
fresh producer; the reduction does not isolate a compiler optimization, kernel
path repair or scoped real-time version. The latest protocol is unchanged,
and its paired gap is the result for its own observed conditions.

arms-contention-20261116.csv and pairs-contention-20261116.csv are exported
by the existing report phase from the completed raw cohort. results.csv adds
the finished job row. Raw remains at TREE/raw/realtime/
20261116-isolation-1khz-contention-pairs, with the queue and producer logs.
Conclusion: the requested alternating baseline comparison and host record are
complete. The compiled arm has the higher median paired maximum, while the
largest cohort observation is on Native. Hard real-time behavior, causal
maximum-path attribution and a scoped specialization gain remain unestablished.

## Continuous trace capture and early-stop attribution, November 16

Question: can the separate event-traced diagnostic retain its threshold event
and kernel path instead of only the last few seconds of an overwritten ring?
This repairs capture; the published ten alternating uninstrumented pairs and
their 1.117464 paired maximum ratio / +561.5 us median gap stay unchanged.

Source 123c4675e5 extends the existing shared tracefs helper with optional
continuous gzip from trace_pipe. When tracing stops, the existing kernel's
tracing_wait_pipe returns EOF after draining records; the reader is waited,
with its status and per-CPU overrun/commit-overrun/dropped/read counts retained.
There is no process kill or raw deletion. Guest collection adds its ordinary
outer gzip, so the shared lazy parser handles both snapshot and nested-stream
files. IRQ events remain raw; wakeup correlation skips their parsing work.

The setup stays four vCPUs individually pinned to host CPUs 0–3, 4 GiB guest,
priority 80, 1000 us period, the same stress-ng/PostgreSQL load and requested
60 seconds. The pre-existing separate diagnostic's 10000 us breaktrace and
tracemark settings also stay. Compression is an additional guest process in
this instrumented diagnostic; its observations are not uninstrumented results.
No kernel, base or image was built by this change.

Two failed attempts remain visible in results.csv and raw:

- 1153 / 123c4675e5 captures Native successfully, reader rc 0 and zero loss,
  but rt-tests 2.11 writes unquoted -nan averages when two threads stop before
  any sample. The JSON consumer fails. Raw cycles are 9/29/0/0; maximum
  35345 us differs from the captured 13129 us marker. AOT never starts.
- a581ac6639 preserves quoted strings while representing unquoted non-finite
  averages as null, never zero. A direct control on 1153's real output yields
  the two missing averages and preserves a quoted '-nan' string. 1154 captures
  Native, then fails because Python 3.12 infers an integer mode from the outer
  GzipFile. Its raw maximum is 178627 us, marker 14207 us; AOT never starts.
  eb5b63a099 specifies rb explicitly. The shared checkout's later traceback
  source-line rendering can show the edited line; 1154 actually loaded the
  earlier a581ac6639 code. Both failed captures are recoverable through the
  existing trace-report phase, with separately named recovered JSON outputs.

Job 1155 requests and runs eb5b63a099 / kernel checkout 8630c440b1,
11:38:58–11:41:36 UTC, and completes both real KVM arms. Reader rc, cyclictest
rc and stress-ng rc are zero in both; PostgreSQL parses. Both clock receipts
are tsc/tsc, and every vCPU has its own requested singleton host CPU.

| Observation | Native | Compiled image |
| --- | ---: | ---: |
| Final cyclictest maximum, us | 16305 | 70293 |
| Captured stop marker, us | 16305 | 31577 |
| Timer deadline to expiry callback at marker, us | 16293.044 | 31534.171 |
| Wakeup to scheduling at marker, us | 6 | 18 |
| Thread cycle counts | 4 / 26 / 28 / 1 | 21 / 22 / 15 / 42 |
| Matched wakeup/reschedule records | 55 | 97 |
| Read trace events | 1072 | 1962 |
| Overrun / commit overrun / dropped events | 0 / 0 / 0 | 0 / 0 / 0 |
| Host load1 maximum | 25.31 | 24.99 |
| Summed vCPU host runqueue wait, ms | 12496.712953 | 7276.702348 |
| Guest steal fraction | 0 | 0 |

Native's marked cycle is also its reported maximum. The adjacent wakeup
stack at trace line 3333 is hrtimer_interrupt → __hrtimer_run_queues →
hrtimer_wakeup → try_to_wake_up → ttwu_do_activate, reached from the APIC
timer interrupt while PostgreSQL's interrupted context includes
do_user_addr_fault. The image's marked cycle at line 6357 has the same
wakeup chain; literal symbols include .__bpf_native_hrtimer_interrupt_0_1
and .__bpf_native_try_to_wake_up_0_1. Its interrupted stress-ng-vm context
includes .__bpf_native_kernel_init_pages_0_1, prep_new_page,
get_page_from_freelist, .__bpf_native___alloc_frozen_pages_noprof_0_1 and
.__bpf_native_handle_mm_fault_17_1. These are observed symbols, not a
classification of every frame's compilation or verifier status.

The largest part of each marked delay precedes expiry callback entry. The
stack identifies where the wakeup occurred; it does not prove that the
interrupted fault/allocation path caused that pre-callback delay. Deadline
subtraction uses the timer's own now/softexpires clock fields; it does not
subtract that absolute timer epoch from the mono trace timestamp. The image's
70293 us final maximum is a different, unmarked cycle, so its kernel path
remains unbound by this capture. Zero ring loss certifies neither continuous
recording after the fixed stop nor coverage of other threads' final maxima.

Host samples retain running jobs 1141 (configuration live), 1147 (composition)
and 1155; process snapshots show two visible QEMU processes when sampled.
Those snapshots are from this process namespace, not a node-wide exclusivity
claim. Both arms record zero steal despite substantial, different host
runqueue waits. Aggregate waits cannot be subtracted from individual maxima.
They do not isolate a host scheduling interval from guest interrupt latency.
The comparison continues on the same host and pinned CPUs with alternating
arms and recorded contention; every tail stays. No idle-host assumption,
post-hoc exclusion or revised benchmark definition is introduced.

Both arm launch records agree on Native 5014528 bytes / mtime_ns
1794824501581954769 and AOT 6566912 / 1794817713816019509. The Native install
mtime advanced during CONFIGS's earlier work relative to job 1129; equal size
and source revision are not a byte-identity claim across those jobs. This
installed image predates the new register-contract lowering, so these timings
supply no compiler-change speedup. The early-stopped diagnostic ratio 4.311132
and gap +53988 us describe only these two final maxima. They replace neither
the full-duration ten-pair result nor a production specialization result.

Conclusion: continuous capture is validated with loss accounting and real
threshold-cycle paths, including the Native diagnostic maximum. The compiled
final maximum and the earlier ten-pair maxima still lack causal path binding;
that limitation stays explicit. No hard real-time bound or scoped gain follows.
The existing report phase produced the two arm rows and pair row in
arms-streamed-trace-20261116.csv / pairs-streamed-trace-20261116.csv;
streamed-trace-20261116.csv keeps marker/delay/loss/host observations separately.
Raw remains under TREE/raw/realtime/20261116-isolation-1khz-streamed-trace*,
with queue trials 1153–1155 and their failed/successful receipts preserved.

## Host scheduling intervals and the limits of a full event capture

Question: can a host descheduling interval be observed individually, rather
than inferred by subtracting aggregate schedstat counters from a guest maximum?
The optional host observer now uses an independent tracefs instance, recording
scheduler events on the four pinned CPUs and launch ancestry on all CPUs.
Boot KVM entry records identify the global host TID for each vCPU in this
guest's flat four-CPU topology. The root host tracer, guest workloads, priority,
period, vCPU placement, installed isolation Native base and eBPFOS image stay
unchanged. KVM entry tracing stops before the workload; scheduler capture stays
on. The diagnostic includes observer overhead and reserves no host CPU.

Job 1200 exposed an identity error: all four local QEMU threads are named
qemu-system-x86, so names matched the main thread and cannot identify a vCPU.
Its original events and derived JSON remain. The corrected read-only replay,
host-scheduler-recovered.json, leaves all four identities unresolved. Its old
interval numbers are invalid and are not published in the results table.
Job 1201 instead joins observed fork ancestry with KVM vcpu_id records. It
maps four distinct local TIDs to four distinct global host TIDs. Its two-second
sleep pilot records 95,206 events with no reported overrun, commit overrun or
drop, and 7,914 complete switch-out/in intervals within host receipt markers.
The largest runnable-to-running wait is 3,155 us. Sleeping time and runnable
waiting time stay separate. Final incomplete intervals remain explicit.

| Job / arm | Control | Cyclic maximum, us | Largest host runnable wait, us | Host lost events | Guest overruns |
| --- | --- | ---: | ---: | ---: | ---: |
| 1200 / Native | Sleep pilot, identity unresolved | — | — | 0 | — |
| 1201 / Native | Sleep pilot, four KVM identities | — | 3,155 | 0 | — |
| 1202 / Native | 60-second event diagnostic | 3,749 | 4,001 | 0 | 9,178,438 |
| 1202 / eBPFOS image | 60-second event diagnostic | 5,312 | 5,997 | 0 | 9,980,415 |

Job 1202 finishes both original 60-second diagnostic workloads: minimum thread
cycles are 59,205 / 59,207 and neither crosses the fixed 10 ms trace-stop
threshold. Their maximum ratio is 1.416911 and gap +1,563 us; PostgreSQL cost
ratio is 1.001215. These are instrumented diagnostic values, not a replacement
for the ten alternating timing pairs. Host capture reads 1,289,674 / 1,203,589
events, reports zero loss and identifies all four vCPUs on both arms. Guest
event capture overruns heavily. Old partial-event association produced timer
and wakeup durations incompatible with cyclictest's maxima; those cannot
serve as kernel-path attribution.

51722d9ecb consumes each observed timer start at its expiry, matches callback
identity, retires a task's pending/resumed episode when it switches out, and
marks missing/lost event evidence explicitly. Candidate correlations remain
in the diagnostic JSON, while established duration fields stay unknown when
loss statistics are missing or nonzero. Read-only replay of both 1202 arms
now reports retained_events_lossless=false and leaves those duration fields
empty. The two earlier zero-loss 1155 controls retain the exact marked-cycle
deadline delays, 16,293.044 / 31,534.171 us. The new outputs are named
latency-context-loss-aware.json; original raw and earlier JSON are preserved.

Limits: host markers are serial receipt times, polled by the existing guest
controller, rather than an exact guest/host clock bridge. In particular they
can omit an initial guest interval. Complete host descheduling intervals do
not include time spent running inside KVM or interrupt handlers; a runnable
wall-time interval also differs from a schedstat counter increment. Neither
the largest host interval nor its sum is subtracted from a guest maximum.
This captures a missing host observation, without attributing a particular
guest cycle or claiming exclusive/equal host exposure. Precise clock bridging
and full-duration lossless guest capture remain separate obligations.

The next capture repair uses independent per-CPU trace pipes and parallel
compression, preserving stack continuations and per-CPU order when merging
their printed timestamps. Cross-CPU timestamp ties retain only that printed
precision. It changes diagnostic collection, not workload settings or the
10 ms stop. Its focused pilot and final confirmation are recorded below.

The first parallel pilot, job 1205, reaches workload startup but never exports
a completed guest result. The source tracing_on path wakes the global pipe's
waiters when tracing stops, leaving a blocked per-CPU pipe reader asleep.
The controller times out; collected host events and serial output remain,
while guest workload/result files were not exported. This failure supplies
no cyclic maximum or admission result.

ee1c5b6593 uses a small canonical trace-drain program with nonblocking reads,
polling the tracing state, one process per CPU, feeding parallel compression.
Each reader has a retained status file, and quiet CPUs can finish without a
signal or a fabricated event. Job 1206 passes the real short Native pilot in
29 seconds including tool build and guest setup: all four drain statuses and
the aggregate reader status are zero, guest read events 377,343, no reported
overrun/commit-overrun/drop, 7,771 matched deadlines, and cyclic thread counts
1,977 / 1,807 / 1,997 / 1,990. Its maximum is 4,086 us; the largest retained
timer deadline delay is 4,076.239 us and largest wake-to-run delay 11 us.
Those two maxima can belong to different cycles and are not added. Host
capture also reports zero loss and maps all four vCPUs. This qualifies the
parallel capture path on the short pilot, not its full-duration capacity.

The merged text decoder exposed a host processing bottleneck on the long
confirmation. 1f97b89e73 instead filters each CPU's event headers before
timestamp merging, retaining a direct trace_part and source line for each
record. Raw stack continuations remain in their original compressed parts;
the full merged text view remains available. No event or workload is removed
from capture. Job 1207 is the one final long diagnostic confirmation, using
the same workloads and fixed stop. Its worker starts at b219ed8fda, with
kernel checkout 8630c440b1; its decoder was loaded before this host-only
processing improvement. It completes at 15:47:45 UTC: Native maximum 5,645 us,
image maximum 31,855 us, diagnostic ratio 5.643047 and gap +26,210 us.
Native completes 59,790 / 59,161 / 59,354 / 59,452 cycles and reads 11,545,068
guest events, with 7,613 overruns. The image crosses the unchanged threshold
early, completes 31 / 28 / 0 / 0 cycles, and reads 20,741 guest events without
reported loss. All four reader statuses on each arm are zero. Host capture
reports zero loss on both arms. This confirms correct reader completion,
while full-duration zero-loss guest capacity remains unachieved.

The image's marked 31,366 us cycle has a retained timer deadline delay of
31,304.744 us and wake-to-run delay of 12 us. Its final 31,855 us maximum is
another cycle. Native's lossy event correlations stay unestablished. Neither
this unequal-duration diagnostic nor host maxima 6,001 / 11,366 us replace
the ten-pair timing result or identify a host cause for one guest cycle.

The fast decoder reproduces the short pilot's 7,771 wakeups, reschedules and
deadline matches and exact 11 / 4,076.239 us maxima in 4.543 seconds. Its
long Native replay still takes 105.366 seconds on one core. This remains a
processing defect under the parallel-work requirement; parallel per-CPU
decoding and merging is the next implementation task, using these retained
inputs rather than another unchanged guest run. All collected raw survives.

## Parallel decoding of retained CPU streams

Question: can the retained long trace be decoded without another minute on
one core, while keeping global timer and scheduling associations unchanged?
fd8d857a43 uses one process per independent compressed CPU stream. Workers
decode headers and fields into bounded batches of 512 records; pipe
backpressure bounds queued data. One consumer merges timestamps and runs
the existing global correlation, including cross-CPU timer and wakeup edges.
No per-CPU assumption replaces that global state. The raw traces stay intact.

Jobs 1213 and 1214 use the existing trace-report target, with distinct output
names and no guest run, image rebuild or workload change. Both actually run
3faf218a57 with the installed kernel checkout still 8630c440b1. Reports retain
wall time and parent/worker CPU time separately from result serialization.

| Retained input | Job | Prior observed decode, s | Parallel decode, s | Comparison |
| --- | --- | ---: | ---: | --- |
| Native short pilot | 1213 | 4.543 | 1.348882 | Entire context JSON equal |
| Native long diagnostic | 1214 | 105.366 | 39.889377 | Entire context JSON equal |
| Early-stopped image | 1214 | — | 0.232862 | All semantics equal; direct part/line anchors replace merged-text lines |

The long replay uses 26.005165 parent CPU seconds and 116.662995 worker CPU
seconds. It preserves all counts, loss status, extrema, markers and retained
candidate associations, rather than merely matching a maximum. The image
comparison has exactly 32 differences, all at line or trace_part fields;
that source-anchor change predates process decoding. Original references and
new latency-context-workers.json plus .timing.json files are all retained.

Conclusion: this retained long-input decode now finishes below one minute
with parallel CPU work, removing the observed sequential processing defect.
Prior and current host exposure differ, so the elapsed-time comparison is
tool feedback, not a controlled application speedup. Guest trace loss,
cross-epoch clock binding, the two component admission refusals, and the
original paired workload costs are unchanged. No new host test node or
expensive guest confirmation was needed for this host-only decoder change.

## Filtered stack triggers and local UART clock observations

Question: why does continuous per-CPU capture still overrun, and can a
host/guest clock observation avoid the controller's serial polling delay?
The installed isolation Native base and eBPFOS image remain unchanged,
kernel checkout 8630c440b1, a 4,096 MiB guest and four vCPUs pinned to host
CPUs 0–3. The approved 1 kHz / priority 80 loop, stress workers, PostgreSQL and
10 ms diagnostic stop remain unchanged. These controls qualify observation;
they do not rerun or replace the original ten timing pairs.

The retained long Native trace contains 4,240,881 stack records across its
four CPU streams. Tracefs tests an event-output filter separately from a
trigger's own filter. The old unconditional stacktrace trigger therefore
recorded unrelated wakeup stacks even when their events were filtered out.
a340f69077 applies the existing event expression to its stack trigger too,
and retains the actual installed filters and triggers in latency.trace-setup.
The qualified guest receipt reads `stacktrace:unlimited if comm == "cyclictest"`.
Timer, IRQ, scheduling and target wakeup events remain enabled as before.

| Job / control | Native maximum, us | Image maximum, us | Guest events / loss | Result |
| --- | ---: | ---: | --- | --- |
| 1216, short filtered-stack pilot | 53,626 | — | 1,875 / 0 | Reader completion and installed filter pass; stops early |
| 1217, threshold diagnostic | 25,671 | 27,516 | 2,896 / 0; 3,328 / 0 | Both readers and loss accounting pass; both stop early |
| 1218, first UART pilot | 50,414 | — | 4,954 / 0 | Workload passes; initial clock reduction leaves both offsets unestablished |
| 1219, UART handoff pilot | 21,117 | — | 3,357 / 0 | Both local clock brackets established; stops early |

1216 runs a340f69077; 1217 actually runs c48ac60b7f; 1218 runs b18a3c2bc9;
1219 runs ccabef88d0. Every host trace reports zero loss and four identified
vCPUs. In 1217, Native/image host events are 1,118,922 / 1,138,199; maximum
host runnable waits are 15,434 / 8,999 us. Both guest steal counters are zero,
while maximum sampled host load is 11.75 / 13.13. Zero guest steal therefore
does not establish exclusive CPU service. Visible jobs and process samples
remain with each arm. The diagnostic maximum ratio is 1.071871 and gap
+1,845 us, from unequal early-stopped loops; it is not a new paired result.

The marked 1217 cycles are 15,807 us Native and 14,527 us image, with retained
deadline delays 15,754.415 / 14,470.026 us and wake-to-run delays 26 / 28 us.
Their target wakeup stacks pass through hrtimer_interrupt,
__hrtimer_run_queues, hrtimer_wakeup, try_to_wake_up and ttwu_do_activate.
Both interrupt page-fault allocation paths containing kernel_init_pages,
prep_new_page, get_page_from_freelist and handle_mm_fault. Native interrupts
PostgreSQL; the image interrupts stress-ng-vm and retains its actual
.__bpf_native_* frames. Exact anchors are Native latency.cpu0.trace.gz.gz
line 1469 and image line 1719 under raw/realtime/20261116-filtered-stack-host-guest.
These are observed enclosing paths for the marked cycles, not established
causes of their pre-expiry delay. Final maxima 25,671 / 27,516 us belong to
other cycles and have no claimed stack association.

The optional shared trace-clock tool takes guest CLOCK_MONOTONIC samples
around a UART write and tcdrain. The host's independent tracefs instance
records actual port 0x3f8 writes and joins only the observed launch family.
Guest trace-marker annotations remain separate optional diagnostics.
The first pilot exposes two real boundaries: START transmission finishes on
another vCPU, and breaktrace makes END annotations fail. ccabef88d0 merges
the launch family's UART bytes in timestamp order and uses successful clock,
write and drain receipts independently of those annotations. Original failed
reduction and raw output remain intact; no existing receipt is overwritten.

| 1219 observation | Host minus guest lower bound, ns | Upper bound, ns | Width, us | Annotation status |
| --- | ---: | ---: | ---: | --- |
| START | 1,129,398,533,407,587 | 1,129,398,533,895,223 | 487.636 | Both succeed |
| END | 1,129,398,533,429,599 | 1,129,398,533,613,195 | 183.596 | Both unavailable after breaktrace; UART/clock succeed |

Each bound applies only at the first UART byte and includes 1 us for the
host trace's printed timestamp precision. No intersection across bytes,
constant-offset assumption, drift interpolation or subtraction from guest
latency is made. The local epoch observation is now qualified; associating
an arbitrary earlier guest cycle with a host interval still needs a justified
clock model. Both 1217 arms stop early, so full-duration zero-loss capacity
is still unestablished. Further unchanged guests are not justified by these
controls. The existing timing and measurement definitions remain unchanged.

880fdf28ca also retains a separate host UART window enclosing the control
loop: START finishes transmitting before cyclictest is launched, and END
begins after wait(cyclictest) returns. These directly observed host events
bound that whole execution with launch/retirement margins, independently of
any cross-clock interpolation. The original polled receipt window and every
one of its intervals remain in the output. The added cyclic_window carries
its own bounds, intervals, incomplete episodes and scope.

Read-only jobs 1220 and 1221, both actually deb268f2c4, replay captures 1218
and 1219 respectively into host-scheduler-uart-window.json. Their target
times are 11 / 9 seconds; every original non-clock field is preserved exactly. 1220
recovers START across two vCPU TIDs and establishes both local offsets from
the successful clock/write/drain receipts; its END annotation failures and
original helper status 1 remain explicit. The original unestablished JSON
is retained alongside this corrected reduction.

| Replay / original capture | UART-enclosed span, s | Complete host intervals | Maximum runnable wait, us | Incomplete at end |
| --- | ---: | ---: | ---: | ---: |
| 1220 / 1218 | 2.011093 | 410 | 5,052 | 0 |
| 1221 / 1219 | 2.013634 | 331 | 5,015 | 0 |

This fixes omission of the control loop's initial host intervals caused by
serial polling. It establishes host exposure over the whole loop, including
startup/shutdown work whose duration is not bounded here, while individual guest-cycle causal attribution
and full-duration zero-loss capacity remain open. No additional guest run,
base, image or kernel build was needed for this reduction.

## Window boundary episodes and host VM-exit phases

The UART window encloses the cyclictest process lifetime. It includes startup,
shutdown and any wait after a threshold stops worker threads; those margins
are not assumed small. Scheduler episodes that begin before the window also
need explicit treatment. 963a8395c2 retains the pre-window scheduling state,
reports its unknown starting identities, and adds separately clipped boundary
episodes. Existing complete and incomplete interval populations stay intact.

Read-only jobs 1225 / 1226 actually run d3a2402689 and finish in 6 / 7 target
seconds on retained captures 1218 / 1219. Every previous field is exactly
equal. Their UART windows gain two / one crossing-start episodes, with maximum
clipped off-CPU duration 1,357 / 946 us and runnable portions 656 / 81 us.
All four starting identities have observed state. Receipt-window boundaries
are separate: two / one cross the start and three / four cross the end.
No boundary record is added to the old complete-interval population.

Scheduling traces still miss a different kind of host phase: a vCPU host
thread can remain running while handling a VM exit. f8465e48ff keeps KVM exit
and entry events throughout the optional host diagnostic, matched by the
observed launch family and vCPU TID. It retains exit-to-next-entry phases
with their actual exit reasons and window intersections. These phases can
include scheduler wait and guest-requested idle; they are not a separate
quantity to add to off-CPU time or an attribution to a guest kernel function.

The first changed-capture control, real KVM job 1227, completes with Native
maximum 5,125 us and zero guest trace loss. The host's single compressed
stream, however, reads 2,163,116 events with 249,725 overruns. Its KVM phases
and local clock associations remain unqualified. The raw capture and original
candidate reduction are retained; a successful workload is not successful
host observation.

c6dae6a464 uses one nonblocking host pipe and compression thread per CPU,
with 16,384 KiB buffers per CPU. Direct host gzip paths and the existing
double-compressed guest export wrappers share the same manifest resolver,
process decoding and global timestamp merge. No alternate parser, intermediate
raw copy, second image or kernel build is introduced. Per-reader errors and
buffer capacity are retained with each capture. The larger host buffers and
parallel compression change this diagnostic's observation cost.

| Short KVM control | Native base, job 1228 | eBPFOS image, job 1229 |
| --- | ---: | ---: |
| Cyclic maximum, us | 6,670 | 7,114 |
| Completed thread cycles, total | 7,624 | 7,613 |
| Retained deadline associations | 7,623 | 7,611 |
| Guest events / loss | 245,874 / 0 | 224,089 / 0 |
| Host events / loss | 2,331,057 / 0 | 2,285,003 / 0 |
| UART process-lifetime window, s | 2.065993 | 2.066820 |
| Retained window exit-to-entry phases | 127,903 | 138,047 |
| Longest window phase, us | 7,006 | 8,009 |
| Same-phase off-CPU overlap, us | 6,996 | 8,001 |

Both actually run c6dae6a464 on the same installed pair and finish in 37 / 33
target seconds including collection and reduction. All compression readers
succeed. Host exit/entry counts are 1,076,151 / 1,076,151 on Native and
1,047,947 / 1,047,947 on the image. Each has four initial unmatched entries
and four terminal pending exits, with zero overwritten unmatched exits.
Both local clock observations are established; START/END widths are
188.798 / 225.841 us Native and 192.885 / 303.421 us image. Guest steal is
zero on both; sampled host load maxima are 4.27 / 4.36.

The longest phases both follow EXTERNAL_INTERRUPT exits. The overlaps above
come from the same host TID and same host monotonic interval: Native
host-scheduler.cpu0.trace.gz lines 489279 / 489284; image CPU1 lines
460659 / 460664, under raw/realtime/20261116-host-kvm-parallel-pilot/pilot-*
respectively. Summing phase duration and scheduler wait would count this
overlap twice. Their positions are not bound to either guest's final maximum.
Reasons such as HLT also occur and can include intentional guest idle.

08ddd4050d shares the existing loss qualifier across guest correlation,
UART clock observations and host phase reports. Host reports expose both
retained_events_lossless and whether exit events were captured; missing
events or counters leave candidate associations, and missing exit capture
does not mean zero delay. Read-only 1230 / 1231 replay the lossy and qualified
Native captures into separate host-scheduler-loss-qualified.json files;
both actually run c8747f20ab, finishing in 18 / 16 target seconds. Their
loss flags are false / true respectively. All existing values and intervals
remain exactly equal; the scope text now states the loss qualification.
Original raw and candidate reports remain intact.

Conclusion: short controls qualify the richer observer on both installed
images and expose overlap between host scheduling and VM-exit phases. These
two short controls do not replace ten alternating pairs, establish 60-second
zero-loss capacity, or supply a per-cycle cross-clock attribution. The approved
workloads, original paired ratios and six measurement definitions are unchanged.

## Current repaired isolation image, November 17

Question: what is the 1 kHz comparison on the repaired, booting isolation
image, with the existing plain host-contention records on every arm? Job 1323
runs the unchanged ten alternating 60-second pairs, four priority-80 FIFO
threads, stress-ng and PostgreSQL, on four individually pinned vCPUs and
4 GiB per guest. It finishes in 1,555 seconds. Pipeline source is d282ca8027,
with kernel c6acd9425e; the image is the earlier 1300 producer, b25c104fa1.
It predates the newest source-effect, spill-description and allocation-hint
changes. No image was rebuilt during these pairs.

All twenty arms retain the same actual mapping 0→0, 1→1, 2→2, 3→3. Native is
5,022,720 bytes /mtime_ns1794885071234767836; the compiled image is
6,575,104 bytes /1794892297194251808. Thus this comparison has one fixed
base and image. It is not an isolated timing effect of the new compiler.
The existing 60-second workload parameters and every observation remain.

| Observation | Value |
| --- | ---: |
| Completed alternating pairs |10 |
| Median paired compiled/Native maximum ratio |1.085777 |
| Median paired maximum gap |+1,631.5 us |
| Paired maximum-ratio range |0.050248–4.800638 |
| Paired gap range |−617,927 to+152,512 us |
| Largest Native observation |650,619 us |
| Largest compiled observation |309,199 us |
| Median paired PostgreSQL throughput cost |1.037333 |
| PostgreSQL paired cost range |0.942758–1.131905 |

The two population maxima belong to different pairs and cannot establish
a paired worst-case improvement. Native's largest observation occurs in
pair 9, whose compiled maximum is 32,692 us. Minimum thread progress ranges
from 58,458–59,139 cycles Native and 58,525–59,165 compiled, below 60,000
requested cycles. Neither image establishes the requested sustained
deadline objective or a hard latency bound.

The existing collector records host load, visible process IDs/command names,
visible running queue jobs, per-vCPU scheduler counters and guest CPU
counters for every arm. Host one-minute-load maxima across arms range
5.17–7.88. Summed per-vCPU runnable-wait deltas range 3,883.071–4,145.544 ms
per observed host window. Every reported guest steal fraction is zero;
that does not prove absence of host scheduling delay or exclusive CPUs.
The capture's visible process namespace may omit other host guests.
Its own per-thread spans remain in contention.json.

These cumulative runnable-wait observations are exposure records, not a
clock-aligned attribution of an individual cyclictest outlier. In particular,
no tail is subtracted or relabelled a kernel delay from these aggregates.
The large spread remains, including Native's 650.619 ms observation.
The paired order and fixed placement expose both images to the same shared
host arrangement, but do not make its individual time windows identical.
A causal kernel-path explanation remains open. The stopped host scheduler
trace-observer route was not restarted, and no PREEMPT_RT kernel was built.

The complete rows are [pairs-current-image-20261117.csv](pairs-current-image-20261117.csv)
and [arms-current-image-20261117.csv](arms-current-image-20261117.csv). Raw
JSON, host samples, pinning/configuration/input receipts and logs stay at
TREE/raw/realtime/20261117-current-image-1khz. The report phase only reads
that completed cohort. Earlier 1129 and 1102 results keep their original
conditions; their maxima are not pooled into this comparison.


### Alternating loaded ROS 2 dataflow, November 17

The approved next control program uses the existing controller manager,
standard simulated hardware, joint-state broadcaster and forward-position
controller, with the unchanged 1,000 Hz request and priority 50. Job 1337
adds an outer ten-pair alternating Native/AOT loop around the existing loaded
pilot: the same ten-second PostgreSQL window, stress-ng workers, four pinned
vCPUs, 4 GiB, host exposure and guest steal capture. The four-second topic-rate
observer and existing query deadlines are unchanged. This is simulated
hardware dataflow, not physical robot timing. Logged controller overruns
and state-delivery intervals have distinct meanings; neither is a complete
control-loop latency distribution or a replacement for cyclictest's result.

The initial job, requested/actual 191d8a1d41 / kernel c6acd9425e, stops after
313 seconds with eight arms collected and three complete pair rows. Cycle 3
Native's position query returns one: its stderr says it could not determine
the topic's type and stdout says /joint_states does not appear published yet.
The other seven statuses are zero, and both controllers are listed active.
This is an observation/discovery failure, not a successful ten-pair cohort
or evidence of a kernel fault. Every arm and its partial metrics remain in
raw/realtime/20261117-current-image-ros2-pairs and
[ros2-arms-interrupted-20261117.csv](ros2-arms-interrupted-20261117.csv).

Source 38ef3d01ea supplies the existing sensor_msgs/msg/JointState type to
the same echo command, removing its unnecessary type-discovery query while
keeping the publisher, control parameters, load and deadlines. The paired
adapter now retains nonzero dataflow statuses and proceeds through later
arms rather than discarding the remainder of a batch; the pre-existing
single-pilot caller still raises on a failed status. Each pair records both
completion flags and every status. Missing observer output remains missing,
never a zero delay. Fresh job 1341 has a separate raw directory,
20261117-current-image-ros2-typed-pairs. Its eventual complete/failed-arm
result, rather than queue completion alone, determines the cohort's scope.
The initial eight arms are retained separately, never silently replaced.


Job 1341 completes the fresh cohort in 770 seconds, recording source
38ef3d01ea / kernel c6acd9425e. All twenty arms have eight zero statuses,
both controllers active and observed joint position 1.0 after the command.
The ten pairs alternate order. All 80 per-vCPU affinity observations match
host CPUs 0–3. The sole Native base is constant at 5,022,720 bytes /
mtime_ns 1794885071234767836; the restored full AOT image is constant at
6,566,912 bytes / 1794900692552075985. These compiled objects retain
producer 1300's full manifest and predate the current source-metadata fixes;
this is not a performance comparison of the new compiler change.

| Observed ROS 2 quantity | Result | Scope |
| --- | ---: | --- |
| Complete loaded dataflow pairs | 10 of 10 | Twenty arms, all eight statuses zero |
| Median paired logged maximum-loop ratio | 1.218807 | AOT / Native, ten pairs |
| Median paired logged maximum-loop gap | +0.503734 ms | AOT minus Native, ten pairs |
| Logged maximum-loop ratio range | 0.091378–35.812511 | Every pair retained |
| Logged maximum-loop gap range | −49.612138 to +104.265141 ms | Every pair retained |
| Largest logged Native / AOT loop | 65.436390 / 107.260189 ms | Population maxima, different windows |
| Median paired PostgreSQL throughput cost | 1.066733 | Range 0.902165–1.396127 |
| Median paired state-delivery maximum-gap ratio | 0.875 | Nine observable pairs |
| Median paired state-delivery maximum-gap difference | −1.0 ms | Nine observable pairs |

Reported state-rate observations range 764.059–992.106 Hz Native and
901.509–989.441 Hz AOT; they are brief observer windows, not a sustained
control-frequency guarantee. One Native frequency observer produces no rate
or delivery gap. Its dataflow still succeeds, and that absent observation
is retained rather than turned into a zero or silently paired. Available
reported state-delivery maxima range 4–14 ms Native and 4–10 ms AOT. The
controller's overrun log is thresholded: its maximum is not cyclictest's
wake-up latency, a complete per-cycle distribution or a hard bound.

Each arm retains plain host load, visible guests/processes and queue jobs,
per-vCPU schedstat and guest CPU counters. Host load maxima range 6.62–12.12;
summed vCPU runnable-wait exposure ranges 977.966–1,241.156 ms per captured
window. Every guest steal fraction is zero. Independent source-contract
check 1340 overlaps early arms; its visibility is part of the capture, not a
reason to remove samples. The namespace may hide other host activity.
Aggregate host exposure cannot locate a specific controller overrun inside
a kernel path, and zero steal cannot establish exclusive host CPU time.
No host scheduler trace, second kernel/base or PREEMPT_RT build is used.

All observations are in [ros2-pairs-20261117.csv](ros2-pairs-20261117.csv) and
[ros2-arms-20261117.csv](ros2-arms-20261117.csv). Full standard ROS outputs,
controller logs, PostgreSQL/stress results, pinning, image/input records and
contention captures remain under
TREE/raw/realtime/20261117-current-image-ros2-typed-pairs. Both control
programs now have their own ten-pair current-image cohorts. The observed
tails still leave the approved real-time objective and kernel-path
attribution open. The paper and benchmark definitions remain unchanged.

## Repaired full image, ten cyclictest pairs, November 17

Question: what latency gap remains on the repaired full isolation image
against its own Native base, with host exposure recorded for every arm?
Job 1403 /1794919663074157526 runs actual source 4dfb4a0b7b with kernel
4e83a3af00. It completes in 1,652 seconds at 16:05:05 UTC. The preceding
full-image smoke and paired-cost reader 1402 passes. This cohort uses the
original cyclictest 2.11, 1,000 us period, four priority-80 threads,
60-second measured runs, stress-ng 0.17.06 and PostgreSQL interference,
4 GiB guest RAM and ten alternating Native/AOT pairs. Four vCPUs remain
individually pinned to host CPUs 0–3. No tracing or IP sampling is enabled.

Every arm records CONFIG_HZ=1000, high-resolution timers and PREEMPT_LAZY.
All twenty pinning maps match. Native stays 5,018,624 bytes /
mtime_ns 1794919156527520609, AOT 6,550,528 /
1794929003245344062 across all twenty arm configuration receipts.
The existing report phase reads retained data only; it boots no new guest.

| Observation | Result |
| --- | ---: |
| Complete alternating pairs | 10 |
| Native largest observed latency | 258,467 us |
| AOT largest observed latency | 295,602 us |
| Difference of cohort maxima, AOT minus Native | +37,135 us |
| Median within-pair maximum-latency ratio | 0.967612 |
| Full within-pair ratio range | 0.022460–28.764332 |
| Median within-pair gap | −1,829 us |
| Full within-pair gap range | −176,792 to +157,396 us |
| Median PostgreSQL throughput cost | 1.047641 |
| Full PostgreSQL cost range | 0.984754–1.137108 |

The cohort maxima occur in different pairs: Native's maximum is pair 0,
whose AOT maximum is 250,691 us; AOT's maximum is pair 1, whose Native
maximum is 147,890 us. Their +37,135 us difference is therefore not a
within-pair latency gap. The largest AOT-minus-Native paired gap is
+157,396 us in pair 7 (163,065 versus 5,669 us). Every pair and tail stays;
no subtraction, exclusion or pooling with earlier images is performed.

The median ratio below one does not establish a reliable latency improvement
with this spread. Both images exceed the 1 ms period by large margins.
Minimum per-thread progress ranges 58,451–58,988 cycles Native and
58,489–59,334 AOT, below the requested 60,000. This is neither a sustained
deadline demonstration nor a hard latency bound. It does not isolate a
particular compiler fix from the simultaneously changed base and bodies.

Plain host records cover all arms: maximum one-minute load per arm ranges
5.72–8.42, summed vCPU runnable-wait exposure ranges
4,028.427377–4,211.433039 ms per captured window, and every guest steal
fraction is zero. Visible queue observations include 1403 and CONFIGS's
1424, 1426, 1429, 1430 and 1431 memory/load probes. Their actual process
names and queue snapshots remain in each arm's host-contention.jsonl.
These windows do not have identical competing work; alternating order and
fixed placement distribute exposure without proving equal host scheduling.
The visible process namespace can omit other guests, and zero steal does
not establish exclusive host CPU time.

Aggregate runnable wait cannot attribute an individual outlier to a kernel
path or be subtracted from its cyclictest maximum. The large tails stay
unattributed pending temporally aligned evidence separating host scheduling
from guest kernel execution. The stopped host scheduler trace route is not
restarted. PREEMPT_RT remains published context only; no second kernel
build/base is introduced. The approved real-time objective remains open.

The complete extracts are
[pairs-restored-full-20261117.csv](pairs-restored-full-20261117.csv) and
[arms-restored-full-20261117.csv](arms-restored-full-20261117.csv).
Raw receipts, requested settings, cyclictest JSON, PostgreSQL/stress output,
per-arm inputs, affinity and contention records remain under
TREE/raw/realtime/20261117-restored-full-control-loops. Results of ROS2
reader 1406 belong to its separate `-ros2` tree and are pending here.
Frozen benchmark settings, paper numbers and design are unchanged.

## Repaired full image, loaded ROS2 pairs and returned state, November 17

Question: do the original loaded ROS2 commands and state observations
complete on the repaired pair, and what do the logged control-loop
durations show? Job 1406 /1794919821117427380 runs actual 521d810ff1 /
kernel 4e83a3af00, finishes in 745 seconds at 16:17:31 UTC. The standard
simulated-hardware controller manager, joint-state broadcaster and forward
position controller keep the original 1,000 Hz request, priority 50,
ten-second PostgreSQL window, stress workers, four-second rate observer,
query deadlines and four vCPUs individually pinned to host 0–3. This
simulated dataflow is not physical robot timing or cyclictest latency.

All twenty arms return zero for the eight recorded commands/processes and
list both controllers active. However, the first returned joint position
is 0.0 in `04-aot`, `06-native` and `07-native`, despite publication of
the requested 1.0. The other seventeen first observations are 1.0: eight
Native and nine AOT. Seven pairs observe 1.0 on both sides. A single echo
cannot establish whether the other three later reach 1.0, nor locate the
cause of an old first state. These are neither hidden failures nor evidence
that a kernel change caused a missed command. All twenty observers also
report one lost state message. Successful exit statuses do not establish
loss-free or completed command application.

The original collector incorrectly named its status-only summary
`complete_dataflow_pairs`. Source 4e563ed86a renames that observation to
`completed_status_pairs` and reports returned-position histograms and the
positions in each pair. It leaves all workload commands, counts, deadlines,
failure handling and timing calculations unchanged; it adds no acceptance
gate. The same pair reducer can read retained arm metrics into a separate
`report/` directory. Focused host job 1432 /1794932563448137836 runs at
4e563ed86a and passes in less than a second, with no guest. Every old numeric
ratio/gap summary matches exactly. Original arm metrics, pair CSV and
summary remain untouched as execution evidence. No rerun or extra wait for
a desired value is introduced.

| Observation | Result | Scope |
| --- | ---: | --- |
| Completed command-status pairs | 10 | All eight statuses zero in twenty arms |
| First returned position equals requested 1.0 | 17 of 20 arms | Seven pairs on both sides |
| Median paired logged maximum-loop ratio | 0.943435 | AOT / Native, all ten pairs |
| Median paired logged maximum-loop gap | −0.174992 ms | All ten pairs |
| Logged maximum-loop ratio range | 0.405220–1.922596 | Every pair retained |
| Logged maximum-loop gap range | −1.721548 to +1.491661 ms | Every pair retained |
| Largest logged Native / AOT loop | 3.353701 / 3.108469 ms | Different observation windows |
| Median paired PostgreSQL throughput cost | 1.067600 | Range 0.958511–1.303466 |
| Median state-delivery maximum-gap ratio / gap | 1.0 / 0.0 ms | Seven pairs with observations |

Available reported state rates range 763.444–984.799 Hz Native and
782.333–994.651 Hz AOT; available delivery maxima range 3–9 ms Native
and 4–18 ms AOT. Rate/gap observations are absent in `05-native`,
`08-native`, `04-aot` and `08-aot`; they remain missing, never zero. The
seven pairs with delivery observations differ from the seven with matching
first command positions. Neither observer's short window supplies a
sustained control-frequency guarantee. Thresholded overrun logs supply
neither the complete cycle distribution nor a hard bound. The median below
one therefore does not establish the approved real-time objective.

All twenty affinity maps match. Native remains 5,018,624 bytes /
mtime_ns 1794919156527520609, AOT 6,550,528 /
1794929003245344062 throughout. Per-arm host load maxima range 4.97–7.84;
summed vCPU runnable wait ranges 991.475262–1,032.957181 ms per captured
window; steal fractions are zero. Visible queue samples contain 1406 only,
which cannot establish exclusive host CPUs or reveal activity outside the
process namespace. These aggregates do not temporally attribute an
individual logged overrun to a guest kernel path. Base, code and host
windows differ from earlier cohorts, so smaller logs here cannot isolate
one compiler repair's benefit. Every arm remains in the result.

Corrected extracts are
[ros2-pairs-restored-full-20261117.csv](ros2-pairs-restored-full-20261117.csv)
and [ros2-arms-restored-full-20261117.csv](ros2-arms-restored-full-20261117.csv).
Original standard outputs, command/state records, image/input receipts and
host samples stay at TREE/raw/realtime/20261117-restored-full-control-loops-ros2;
the corrected replay is its `report/` child. Both original control programs
have complete ten-pair measurement cohorts on this pair; command application
and causal real-time improvement remain open. No second PREEMPT_RT build,
stopped host trace route, benchmark setting, design or paper number changes.

### Retained host steal counters, November 17 follow-up

The existing host snapshots also retain /proc/stat CPU lines. A read-only,
parallel replay of all twenty cyclictest windows and twenty loaded-ROS2
windows finds zero first-to-last steal-tick deltas, both for the aggregate
CPU row and for every visible per-CPU row. The sampled spans are
64.635547–65.143566 seconds for cyclictest and 15.027883–15.032765 seconds
for ROS2. These are the host observer's actual spans, not newly asserted
60-second/four-second exact kernel windows. All original samples stay in
each arm's host-contention.jsonl; no latency sample or ratio changes.
This supplies no evidence of steal time charged to the visible host during
those windows. It does not exclude host runqueue delay, blocked vCPU work,
hardware/VM-exit stalls or unobserved competing work, and does not turn the
remaining maximum into a guest kernel-path attribution.

A separate current read of the visible task's unified CPU-cgroup ancestry
finds four non-root cpu.max values of "max 100000", zero recorded throttled
periods/usec, and effective CPUs 0–23 at each visible level. The hierarchy
root has cpu.stat but no cpu.max. This is a current diagnostic observation,
not a retained per-arm cgroup record or proof of historical limits; it is
not used to subtract or discard any tail. No quota, affinity, trace setting,
benchmark command, duration, kernel, base or image is changed.

## Rate-observer exit receipt, November 19

Question: can a rate-less ROS2 observation be distinguished from the observer's
exit status? A parallel read of all twenty retained job1406 captures confirms
that none recorded `frequency.rc`. Four arms (`04-aot`, `05-native`, `08-aot`,
`08-native`) contain only the topic-not-yet-published warning and no frequency
statistics. Two additional arms print that warning and later report rates,
so the warning alone cannot establish the cause of an empty observation.
All twenty historical exit codes remain unknown. This is the November 17
isolation cohort/kernel `4e83a3af00` identified above, not the current image.

`7c73bbd77f` records the existing four-second rate command's exit status and
reads it into separate `state_rate_observer_returncode` metadata. The field
stays outside the six/eight command-status map and its existing completion
predicate. No new gate, retry, timeout, waiting period, acceptance rule or
frequency estimate is introduced. The ordinary and loaded generated guest
commands differ from their predecessors only by the added receipt write.
Existing workload commands, settings and measurement definitions stay.

| Focused host control | Result | Scope |
| --- | --- | --- |
| 1610, test source `a35fabb0ae` | Expected failure in 0.85 s: missing observer field | Before later userspace executable controls |
| 1611, fix `7c73bbd77f` | One existing item passes in 3.82 s | Generated observation fragment, child statuses 23/0, legacy unknown status |
| Retained reader inspection | All twenty previous metric dictionaries agree after excluding the new null field | Old exit codes stay unknown; four rate-less arms stay rate-less |
| Generated commands, plain and loaded | Only one added receipt line in each | All actual guest/application operations intercepted |

Both jobs use eight workers, a 4 GiB bound and their own make dry-run first.
The existing host node substitutes the ROS command, executes the real shell
fragment and reads its captured receipt; it also preserves the existing
installed-clang memfd userspace helper and parallel mapped-page fork controls
after the new assertions pass. No project compiler/kernel product or KVM
guest runs. The failed and passing JUnit/worker outputs are retained. Source
references identify changes; the direct jobs did not record full runner HEADs.

Production adds three lines and existing test support adds 28, with zero new
public items. This is an observed capture omission repaired, not a reduction
claim or a new ROS2 result. Raw outputs, historical reports, all old metrics,
paper/story/design and the frozen kernel/compiler remain. The control and
limitations are in `observer-receipt-20261119.json` and shared-tree
`raw/realtime-observer-receipt-20261119/control.json`. The next real ROS2 run
can retain the exit code; its rate and timing observations still stand on
their own. These host controls supply no execution result on the final image.


## Relinked 04-isolation, 2026-11-21 (job 1851)

Ten alternating Native/AOT pairs completed in real KVM at kernel
`c6426300d83284b1a41d6fc039ca20944912e017`, using relink job 1804's image.
Native is 5,006,336 B, mtime 1795211259818360614 ns; AOT is 6,685,696 B,
mtime 1795245295036380412 ns. All ten arms of each image retain those facts.
Reader started at efaa6c53aa; job 1851/trial 1795252300554599159 returned 0.
Raw: `/workspaces/store/trees/edit-loop-native/raw/realtime/20261121-relinked-isolation-case3`.

| Metric | Observed value |
| --- | ---: |
| Completed pairs / arms | 10 / 20 |
| Worst Native / AOT latency | 12,188 / 19,243 us |
| Median paired maximum-latency ratio | 1.0901266324 |
| Median paired maximum gap | +455.5 us |
| Median PostgreSQL throughput cost ratio (Native/AOT) | 1.0574656123 |
| Host one-minute load range over arms | 4.63–7.39 |
| Sum of pinned-vCPU runqueue wait per arm | 4,381.085–4,584.927 ms |

The existing workload is four 1-kHz cyclictest threads, priority 80, beside
stress-ng and PostgreSQL, 60 s per arm with 5-s application warmup, four
vCPUs individually pinned to host CPUs 0/1/2/3. HZ=1000, high-resolution
timers and PREEMPT_LAZY are recorded. Every arm's guest steal fraction is 0;
that does not establish exclusive host CPU access. Minimum per-thread cycle
counts are 58,686–59,147 Native and 58,987–59,235 AOT. Keep every tail:
cohort maxima differ by +7,055 us, not a matched-pair causal attribution.
Host runqueue waits sum across four vCPUs and cannot be subtracted from a
latency maximum. No hard real-time bound, PREEMPT_RT comparison, changed
real-time implementation or ROS2 result follows from this cohort.
`arms-20261121.csv` preserves all twenty image/pinning/host-exposure rows;
`pairs-20261121.csv` preserves all ten matched pairs and both image identities.

## Scoped arms of case 3, jobs 2492 and 2508: miss share per run and per group (2026-12-01)

Source: `will-20261124/component/recording-results/source-export-scoped-run-2492/scope-windows.csv` (40 planned arms: 10 cycles x {Native, AOT} x {workloads, process}; 36 observed, 4 infrastructure failures). The queue directories `/workspaces/store/queue/job-2492` and `job-2508` hold only logs and receipts; the raw trees are `/workspaces/store/trees/edit-loop-native/raw/realtime/20261129-verify-ros2-scopes-source-export/`. Per-run rows: `scoped-ros2-2492-2508-runs.csv`; group sums: `scoped-ros2-2492-2508-groups.csv`.

Definition, identical to the 1725, 1704 and 2009 rows: miss share = `execution_over_period` / `execution_samples`, where execution is the controller_manager total_time read/update/write measurement excluding sleep, period 1000 us, 10 s window per run (requested_duration_seconds 10).

| Group | Arms observed | Executions over 1000 us / samples | Share |
|---|---:|---:|---:|
| Native, workloads scope | 8/10 | 496 / 138,505 | 0.358% |
| Native, process scope | 9/10 | 941 / 160,379 | 0.587% |
| AOT, workloads scope | 10/10 | 723 / 177,060 | 0.408% |
| AOT, process scope | 9/10 | 588 / 166,086 | 0.354% |
| All 36 runs | 36/40 | 2,748 / 642,030 | 0.428% |

The paper's 0.35%-0.59% is the range of these four pooled group shares (0.354% to 0.587%). Single runs range from 0.006% (cycle 0, Native process) to 2.323% (cycle 4, Native process); per-run samples 11,774 to 23,113, execution max 1,679.9 us to 77,379.1 us (single-run maximum of completion interval 4,764,790 us), host load1 max 4.26 to 26.35. The four missing arms (01-native-process, 01-native-workloads, 03-aot-process, 08-native-workloads) are not counted as meeting a deadline. Each arm was run once; the control (1725), global (1704) and RT (2009) arms are single runs with 0.759%, 0.130% and 0.108%.
