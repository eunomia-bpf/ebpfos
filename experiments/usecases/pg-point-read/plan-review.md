# Plan review

Fresh read-only reviewer: no blocking scientific or correctness defect for
this limited comparison. Core select_task_rq preserves affinity,
migration-disabled and CPU-validity fallback. Preserve record_wakee, the
explicit WF_CURRENT_CPU preference and the original fallback path.

Current-cgroup publication is correctly narrowed to PostgreSQL waker context,
not wakee ownership. Report one fixed-order same-guest comparison, actual
loaded tier and restoration. Trusted compat isolation is not verification.
Trace association must retain CPUs, callback/callsite and loss statistics;
not every CAL/RES interrupt can be attributed to application wakeups.

The adapter reuses shared payload/execution and metrics instead of another
application implementation; no test/fixture bloat. Cohort publication,
per-window logs and interrupt endpoints must be implemented before claiming
cohort host preparation. Optional extra replicas/controls are not blockers.

Implementation follow-up: no blocking defect in placement.patch or the
completed cohort path. Per-arm logs, warmups and interrupt endpoints are
separate; client remains outside the selected cgroup. Approximately130
runner lines reuse existing execution/metrics, with no test/fixture bloat.
The review requested checking actual loaded tier, publication/restoration
errors and nonmissing CAL/RES endpoints before reporting completion; these
existing result fields are now included in the completion check.

## Request-response services and neighbour

Fresh review finds no scientific blocker for the three matched cohorts.
Actual Redis commandstats counts/errors,wrk request/socket/HTTP counts,
root clients,recorded server cgroups and joint PG/nginx interrupt accounting
are appropriate. Each case uses its own Native comparison; prior PG results
are not pooled.

Implementation follow-up confirms the generated cgroup daemon launch,
concurrent neighbour clients,per-operation brackets and existing metric
parsers. One material initial-keyspace issue was corrected before execution:
both Redis arms now require FLUSHDB SYNC to return exact OK before identical
seeded warmups. The affected host dry run passes again. This confirms script
preparation,not yet a successful guest FLUSHDB or performance result.
Allocator history/fixed order remain explicit. No blocking finding remains.
Approximately175added runner lines serve all3cases through shared
application/execution/metric APIs; no new tests,fixtures or control framework.
Host preparations:Redis11files,nginx11files,PG/nginx737files,shell0.

## Redis/nginx placement transfer and per-service table

Fresh read-only review finds no scientific or executability blocker.
Actual package has one select_task_rq_fair entry; both generated launches
select only the server cgroup and retain root clients. Workloads,Redis
flush/seeded warmups,request/error accounting and CAL/RES windows match
3184/3185. Existing affinity/frozen fallback is retained; no new source,
image or kernel change. Both host dry runs pass11files/shell0.

Keep distinct matched Native rows and job IDs for every strategy. Mixed
SET/GET or latency effects require explicit tradeoffs,not invented traffic
weights or a universal winner. Only plan/data growth is needed.
