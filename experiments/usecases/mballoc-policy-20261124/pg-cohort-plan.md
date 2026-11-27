# P1 r4 PostgreSQL cohort (VERIFY, 2026-11-27)

RQ2: can replacing a kernel component provide an application benefit while
preserving functionality? This supporting experiment tests whether r4's
observed extent reduction improves PostgreSQL sequential scan time and TPS.
The existing 1670/1680 boots establish the layout effect but host contention
confounds their throughput comparison. Reanalysis cannot supply the missing
paired large-table scan. A positive result supports this particular policy;
a negative or mixed result bounds its workload benefit, leaving the existing
extent result intact. The central thesis is not decided by this policy alone.

One cohort of five pairs, ten boots, using the existing pg_ext4_arm.py and
application_cases.py switch-run path. Each arm starts from the same 8 GiB
pg-flags.ext4 template, with the existing Native image and r4 package. r4 is
published globally before initdb, remains through allocation, scan and clients,
and is restored afterwards. The original arm uses the image allocator.
Both arms use /service-data/policy-rel/data and /service-data/policy-wal/pg_wal;
the adapter's --arm policy names that directory, not the component choice.
Both directories already have the required inheritable inode flags.

Fixed setup before timing: 2048 MiB, four vCPUs pinned to host CPUs 0-3;
shared_buffers=128MB; pgbench PostgreSQL 16.4 scale 200 (20,000,000 accounts,
expected heap about 2.6 GB, above all guest RAM and thus guest page-cache
capacity). Record pg_relation_size and /proc/meminfo. One heap aggregate scan
before the existing five-second warmup, then the standard pgbench TPC-B-like
workload, seed 42, prepared protocol, 16 clients, four workers, 60 seconds.
The scan includes abalance and filler so the primary-key index cannot cover
it; retain EXPLAIN ANALYZE BUFFERS and execution time. Keep default PostgreSQL
planner/parallelism and mount/device settings. nginx and Redis peers use the
existing settings. No cache dropping, tuning, tracing or debugger timing.

Primary metric is sequential scan execution milliseconds; paired benefit is
original minus r4. TPS is a separate throughput result with paired r4 minus
original. Keep each benefit only when its five-pair median is greater than
zero and the existing integrity and publication/restoration checks pass.
Report both decisions when mixed; add no all-pairs, percentage or zero-request-
error gate. Retain pgbench errors, service tails, extent layout, host load and
runqueue wait alongside each arm. The existing normal rejection of r4
(R12 ptr_inode off=-144) and trusted fallback remain explicit.

Order: original/r4 in pairs 00,02,04; r4/original in pairs 01,03. All boots are
sequential in one KVM job using the same placement. This is the only cohort;
a rerun needs a named execution bug. Existing successful r4 boots are real
preflight evidence, not new observations of this large table. Prepare the
actual scripts and paths before submission; the first pair is part of the
cohort, not a discarded pilot. No image/component compilation or added checks.

Command: `sh experiments/usecases/mballoc-policy-20261124/run-pg-cohort.sh`
via tools.jobs submit --kvm --lane VERIFY, memory reference 8 GiB, inherited
address-space limit 12 GiB. Raw disks/status/extent outputs:
/workspaces/store/trees/edit-loop-native/raw/mballoc-r4-pg-cohort-20261127.
Guest archives, standard switch metrics and host contention:
raw/usecase-applications/20261127-mballoc-r4-pg-pair-<00..04>-<original|r4>.
Completion requires ten arms and five actual pairs, with partial failures
retained. No partial-prefix keep decision; report medians/differences and the
limits of a shared host. The paper and its numbers remain paused.

The standard workloads and scan outputs follow PostgreSQL 16's official
[pgbench documentation](https://www.postgresql.org/docs/16/pgbench.html) and
[EXPLAIN documentation](https://www.postgresql.org/docs/16/sql-explain.html).
