# Real-time workload preparation and feasibility

## Question

Can the one installed eBPFOS image sustain a requested 1 kHz control loop
under stress-ng and PostgreSQL, and what is its observed latency gap against
its own Native base? This checkpoint reports ten alternating matched pairs
and supporting workload diagnostics. Requested 1 kHz operation remains
unachieved on this fixed configuration and shared KVM host.

## Setup

The shared tree is `edit-loop-native`, Linux 7.1.8, four guest vCPUs and
4 GiB guest memory. Each vCPU is individually pinned through QMP to its
corresponding host CPU 0–3; `pinning.json` retains the actual thread IDs and
affinity. The host is an ordinary shared KVM host, with CORE's compiler job
active. The tests provide feasibility feedback, not a hard real-time bound.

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

## Ten matched pairs on the repaired isolation image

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
The historical isolation per-object image runs the full short workload;
restored isolation Native runs both that workload and the standard ROS 2
dataflow under interference. Ten matched timing pairs are complete. The
requested 1 kHz objective remains unachieved, and the large observed tails
still need causal attribution; configuration and host constraints stay explicit.
