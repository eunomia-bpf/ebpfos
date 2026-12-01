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
via tools.jobs submit --kvm --workstream VERIFY, memory reference 8 GiB, inherited
address-space limit 12 GiB. Raw disks/status/extent outputs:
/workspaces/store/trees/edit-loop-native/raw/mballoc-r4-pg-cohort-readyfix-20261127.
Guest archives, standard switch metrics and host contention:
raw/usecase-applications/20261127-mballoc-r4-pg-readyfix-pair-<00..04>-<original|r4>.
Completion requires ten arms and five actual pairs, with partial failures
retained. No partial-prefix keep decision; report medians/differences and the
limits of a shared host. The paper and its numbers remain paused.

The standard workloads and scan outputs follow PostgreSQL 16's official
[pgbench documentation](https://www.postgresql.org/docs/16/pgbench.html) and
[EXPLAIN documentation](https://www.postgresql.org/docs/16/sql-explain.html).

## Named preparation defect, job2014

The first control reached 20,000,000 inserted rows in 289.42s and was still
creating primary keys when the small-data runner's 6000 x 0.05s warm-ready
loop expired. Guest launch.rc124; exported returncode0 only confirms export.
No scan, warm-ready database marker, timed clients, publication or pair result
exists. A kernel page-allocation warning is retained, with no OOM-kill marker
in the exported kernel log. The failure is retained under pg-cohort-failed-2014.

For this large-table profile the adapter replaces that fixed preparation loop
with the same warm-ready condition as an event wait. The existing host
serial-idle watchdog is unchanged. This repairs premature setup termination;
scale, SQL, cache, clients, duration, placement, policy, keep rule and all
measurement settings are unchanged. The failed setup consumes no timed pair;
continue the original five pairs using the readyfix raw names above.

## Continuation after job2017

Pairs00/01 completed. Pair02 original hit host console-idle600s after the
client-start marker, leaving no final archive or paired observation. Preserve
that failed attempt; no proven application or observation defect is inferred.
Run the original five unstarted arms using the same command with argument
`02-original`, an explicit resume position. No completed/failed timed arm is
repeated. Interpret all ten planned rows, including failure and missing data.
Actual r4 startup uses outer database-cgroup binding during initialization
and scan and an inner global publication during clients; both arms continue
the same existing path. Final exported receipts do not distinguish all
nested transactions. Host contention begins at the client marker after scan.

After2033,02-r4 has a complete guest archive and raw scan/TPS but an existing
overlap rejection (nginx finished before after-withdraw). It is retained with
that status and not repeated. Resume after02-r4 selects only the remaining
four unstarted cells; the driver continues across failed cells and returns
their failure at the end. All measured settings and validation stay fixed.

Final record: all ten planned cells were attempted. Independent result review
finds the run incomplete and the hypothesis inconclusive. Four runner passes,
one exported overlap/phase-integrity failure and five incomplete guests leave
two complete pairs; no five-pair keep result is available. See the result
review and phase-specific CSV fields. All failed/partial raw data is retained.
