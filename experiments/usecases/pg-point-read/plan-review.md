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
