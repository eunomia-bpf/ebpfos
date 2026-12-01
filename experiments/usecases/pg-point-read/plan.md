# PostgreSQL wakeup placement

RQ7, supporting application evidence: does service-context wakeup placement
reduce cross-CPU IPI work and improve real PostgreSQL point reads?
Coordinator2026-12-01T01:05UTC authorizes the scoped scheduler component and
one Native/component cohort. Unlike job3139, this directly compares actual
loaded code without RIP sampling. Positive/mixed/negative results bound this
policy on this workload; no paper or design change follows automatically.

First inspect retained data (job3139 has no wakeup trace), then one1s Native
tracefs diagnostic using existing sched_waking/sched_wakeup and ipi_send_cpu
events. Retain callback/callsite, source/target CPU, waker/wakee and trace
loss statistics. A1s trace is diagnostic, not the application comparison.

Proposed choice: select_task_rq_fair, prefer an affinity-allowed waker CPU
for synchronous wakeup, otherwise retain an idle allowed previous CPU,
and keep the frozen decision for other cases. Core select_task_rq retains
its is_cpu_allowed/fallback and migration-disabled handling. Existing producer
source.py compiles the changed frozen fair.c function; Native/image stay
frozen. Existing cgroup publication selects by current waker context.
PostgreSQL-only publication therefore changes backend-origin wakeups,
including backend-to-pgbench; client-origin backend wakeups remain Native.
No wakee-cgroup ownership claim or broader publication is made.

Host shell/payload/package dry run precedes guests. One uninstrumented
same-boot cohort: Native30s then PostgreSQL-context component30s, each with
SELECT warmup5s, clients16/threads4/scale1/seed42/prepared/TCP127.0.0.1,
four vCPUs/2048MiB/host0-3, same initialized database and frozen Native.
No RIP sampling or tracing during timing. /proc/interrupts snapshots bracket
each pgbench measurement; report summed CAL and RES deltas separately and
their sum per completed transaction. These include all guest CPUs/background
work and cannot alone assign causal IPI ownership. TPS/failed transactions
come from pgbench, p50/p99 from its transaction logs. Report publication,
actual loaded tier, restoration, all failures and host contention. Candidate
code selection restores when image-link exits; its package remains alive
through the workload. No independent replicas/significance or isolated
placement-cost estimate is claimed. No additional cohort is authorized.

Command entry: run.py --tree T --out O --trace or --package P for cohort;
--prepare-only performs host preparation. Raw data stays in
T/raw/pg-point-read/{wakeup-trace,cohort}; producer in T/raw/pg-point-read/producer.

## Next decision after3155: direct wakeup queueing

The coordinator authorizes another gain-oriented step after recording3155.
IPI/transaction fell60.457863%, but TPS did not improve and p50 worsened.
Next test the second queueing decision, rather than assume more IPI reduction
guarantees throughput. Frozen try_to_wake_up can call ttwu_queue_wakelist
while the wakee is still on_cpu, before select_task_rq_fair is reached.
Native disassembly confirms two calls to the actual out-of-line wakelist
entry, one before select_task_rq and one for final activation.

The scoped replacement returns false, selecting the existing on_cpu
acquire-wait and direct rq-lock activation paths, as when TTWU_QUEUE is
disabled. It changes neither task state/order protocol nor CPU affinity/
migration fallback. This can let early wakeups reach the already-produced
local placement decision, but may increase waker spinning or runqueue lock
cost. That tradeoff, not an assumed guaranteed gain, motivates the next step.
Scope remains PostgreSQL current/waker context, including backend-to-client.
Client-origin wakeups retain Native selection.

Prepare this second source unit through the existing producer, with frozen
kernel/sched/core.c and kernel/sched/.core.o.cmd. Host dry run passes and the
replacement signature matches one frozen definition. Queue producer output
at T/raw/pg-point-read/producer-direct-queue. The current coordinator requests the direct-queueing component against
Native using the existing runner and the same application load/CAL/RES
metrics. This cohort publishes only ttwu_queue_wakelist; the3155 placement
comparison and its measured mixed results remain separate.
This producer job itself supplies no guest or application gain result.


## Direct queueing cohort

One same-boot Native→direct-queueing comparison, using
producer-direct-queue-entry/package after retaining the constant-return
publication root. PostgreSQL current/waker cgroup only; clients remain root.
Each window uses5s SELECT warmup,30s measurement,scale1/seed42/prepared
TCP127.0.0.1,c16/j4,4vCPU/2048MiB/host0-3. No RIP sampling or tracefs.
Report TPS,p50,p99,failed transactions,CAL and RES separately per transaction,
their sum,actual load tier,publication/restoration and host contention.
The direct path can reduce queueing IPIs while increasing on_cpu spin or rq
lock cost. Performance remains unknown. Existing Native scheduler placement
decides the CPU in this standalone comparison;3155's separate placement
policy is not part of this package.

Actual package host dry run must precede this cohort. Raw output is
T/raw/pg-point-read/cohort-direct-queue; prior cohorts and producer3157's
empty output remain retained.
