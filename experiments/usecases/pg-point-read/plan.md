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
