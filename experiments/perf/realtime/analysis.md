# Real-time workload preparation and feasibility

## Question

Can the one installed eBPFOS image sustain a requested 1 kHz control loop
under stress-ng and PostgreSQL, and what is its observed latency gap against
its own Native base? This checkpoint completes workload preparation and
short diagnostic runs. The required ten alternating matched pairs remain open.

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

The current Native image is the network configuration. The installed AOT
image remains the isolation per-object configuration from job 985, dated
05:23:02, 6,554,624 bytes. Its Native base has since been replaced by the
network build. `inputs.json` records both artifacts separately. These two
images cannot form a same-configuration paired result. The run's
`configuration.json` labels the tree's requested configuration as requested,
not as a measurement of the booted image's configuration.

## Results

All latencies below are observed maxima in short diagnostics, in microseconds.

| Job | Configuration and scope | Minimum cycles per thread | Maximum latency | PostgreSQL TPS | PostgreSQL p99, ms |
| --- | --- | ---: | ---: | ---: | ---: |
| 1029 | Network Native, timer/stress-only diagnostic, stopped early | 1796 | 156784 | — | — |
| 1031 | Isolation per-object AOT, full two-second workload pilot | 379 | 125069 | 2143.564714 | 90.359 |
| 1032 | Isolation per-object AOT, separately sampled pilot | 373 | 80605 | 1855.485289 | 91.795 |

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

The current network config disables SIGNALFD and POSIX_TIMERS, and disables
HIGH_RES_TIMERS with HZ=250. PostgreSQL's Native bootstrap explicitly fails
at signalfd. A duration-based timer diagnostic also failed to terminate;
work-count and explicit diagnostic termination were used to recover evidence.
The isolation fragment enables SIGNALFD and POSIX_TIMERS, while the current
base fragments provide no high-resolution-timer setting. The requested
1 ms period must therefore remain distinct from achieved wakeup behavior.
No kernel configuration, source policy or benchmark setting was changed to
hide these limitations.

The primary result still needs the owner-restored matching isolation base
and image, a complete alternating ten-pair run, and separate attribution.
There is no Native/AOT cost ratio for this checkpoint and no new use-case
specialization gain. The prior complete application ratios stay unchanged.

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
manager and the mock-component library are present; no ROS 2 guest execution
is claimed. The candidate package versions and raw catalog are recorded in
`ros2-packages.json`. The RRBot example package is absent from that catalog,
and the documented kilted source branch lookup returns no match. Hardware
description, guest runtime closure and controller startup remain open;
cyclictest measurements and that application remain separate steps.

## Conclusion

The standard control/stress tools, complete PostgreSQL runtime, per-vCPU
pinning, raw export, paired runner and separate attribution are prepared.
The installed isolation per-object image runs the full short workload. The
matching Native baseline and the 1 kHz timing objective remain unresolved;
the observed configuration and host constraints are reported as measured.
