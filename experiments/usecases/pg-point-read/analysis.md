# PostgreSQL point-read Native profile

## Question and setup

Does a PostgreSQL-service-scoped socket receive, wakeup or reply function
offer an identifiable saving for primary-key SELECT transactions?

Reuse the completed Native profile job3139 (returncode0), submitted by VIEW
from runner commit213c89395b. This is the task's single profiling run; it was
not repeated. The runner and its plan remain at
../uc1-specialized/postgres-point-read-20261201/. This folder records its
previously uncommitted measurements, not another implementation of the runner.

Frozen Linux7.1.8, kernel checkout c6426300d8, existing edit-loop-native
inputs/native.bzImage, PostgreSQL16.4, scale1 (100000 accounts), seed42,
prepared SELECT-only over TCP127.0.0.1, clients16, threads4, warmup5s,
requested measurement30s, guest4vCPU/2048MiB, host CPUs0-3. Both warmup and
measurement use pgbench -S. PostgreSQL enters its cgroup before pg_ctl;
pgbench runs in the root cgroup. No image or kernel build occurred.
The existing shared applications/realtime harness supplies payloads,
execution, pinning, host observations and QMP RIP sampling.

Read the final-real-applications harness and case1 configuration pattern,
plus redis-tcp-20261127/run.py, tcp_recvmsg.c and r28-plan.md. Redis's retained
GET path uses a snapshot and receive callback to answer a bounded immutable
request before waking the service. That result does not establish that SQL
execution or PostgreSQL protocol state can be bypassed safely here.

## Results

| Observation | Native profile |
|---|---:|
| Transactions | 1753085 |
| TPS | 54756.885438 |
| Mean latency (ms) | 0.292 |
| p50 latency (ms) | 0.157 |
| p99 latency (ms) | 0.895 |
| Failed transactions | 0 |
| Successful latency rows | 1753085 |
| Malformed latency rows | 0 |
| Benchmark / launch returncode | 0 / 0 |
| RIP snapshots | 8532 |
| Snapshots in definition census | 4273 |
| Other image text snapshots | 396 |
| No text symbol snapshots | 3863 |
| Host load1 maximum | 18.04 |
| Aggregate vCPU runqueue wait (ms) | 243.85288 |

Nearest-rank p50/p99 use the same successful pgbench transaction log column.
Guest uptime markers span32.09s; the recorded host contention window spans
32.573605674s. These instrumented timings are diagnostic, not a Native
performance baseline for a later uninstrumented comparison.

| Function | Snapshots | Snapshots/transaction | All snapshots (%) |
|---|---:|---:|---:|
| __default_send_IPI_dest_field | 855 | 0.000487712 | 10.0211 |
| native_apic_mem_eoi | 466 | 0.000265817 | 5.4618 |
| ___slab_alloc | 256 | 0.000146028 | 3.0005 |
| clockevents_program_event | 181 | 0.000103247 | 2.1214 |
| default_idle | 172 | 0.000098113 | 2.0159 |
| queued_spin_lock_slowpath | 114 | 0.000065028 | 1.3361 |
| _raw_spin_lock_irqsave | 108 | 0.000061606 | 1.2658 |
| tcp_ack | 59 | 0.000033655 | 0.6915 |
| tcp_sendmsg_locked | 35 | 0.000019965 | 0.4102 |
| tcp_recvmsg_locked | 28 | 0.000015972 | 0.3282 |
| __wake_up_common | 22 | 0.000012549 | 0.2579 |

profile.csv preserves all268 observed definition rows and exact ratios.
Counts are all-vCPU snapshots, not invocation counts, cycles, time fractions
or saved work per transaction. They mix client/server, interrupts and idle
execution. The3863 unsymbolized snapshots cannot all be labeled userspace.
Low counts and absent functions do not prove a path unimportant.

## Selection and next candidate

No single function is demonstrated worth a scoped replacement by this
profile. This is an evidence limit, not a claim that PostgreSQL cannot gain.

The largest named function, __default_send_IPI_dest_field
(kernel/arch/x86/kernel/apic/ipi.c:174), waits for ICR availability and writes
the destination and interrupt command. Service identity does not justify
omitting interrupt delivery or its ordering. APIC EOI, allocator, timer and
locking snapshots likewise do not identify removable PostgreSQL-specific work.
The smaller receive/send/wakeup counts lack server attribution and a proven
specialization assumption. Frozen tcp_recvmsg retains socket locking,
receive/error and ancillary-data semantics; no observed condition authorizes
removing them. No component was produced or published, and no timing cohort
was run under an unsupported performance claim.

Next candidate: sock_def_readable socket notification through scheduler
wakeup/remote-reschedule IPI. Establish caller/vector and PostgreSQL-backend
attribution before choosing a replacement: the855 IPI snapshots alone do not
identify reschedule IPIs. That investigation is a follow-up, not a second
profile queued by this task.

## Validation and retained data

Host preparation of the existing runner passes:726 payload files exist,
shell syntax returncode0, guest=false, image_build=false. No new test or
runner was added. Raw guest logs, exact commands, transaction logs, RIPs,
pinning and host observations remain under
/workspaces/store/trees/edit-loop-native/raw/postgres-point-read-20261201/profile/.
Queue receipt:
/workspaces/store/queue/job-3139/trials/1796085632216211512/receipt.json.
config.json records the command inputs and host-preparation output path.
