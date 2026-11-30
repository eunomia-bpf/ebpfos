# Per-scope newidle balancing

The Red Hat 2026-08-04 report identifies NI_RANDOM-dependent CockroachDB
throughput losses up to 93% on large multi-NUMA machines, while small
single-NUMA systems were mostly unaffected. That evidence selects the
actual database application here; no regression or benefit is predicted
for this four-vCPU guest. The feature is on in the frozen kernel, so the
component disables its one randomization condition. Other balancing code
and shared scheduler state remain unchanged.

One boot will compare global-on default, global-off using the component,
and the same component only for CockroachDB while nginx uses the default.
nginx 200 connections/four threads; CockroachDB built-in kv, 128 workers,
60% reads; five-second warmup and 20-second measured window per setting.
The existing official application binary v26.3.6 is selected from the
publisher's release page (November 18, 2026); download URL and version are
in newidle-config.json. No source build or extra kernel image is needed.

This source function runs with current still on_cpu during picking, as its
own comment states. Cgroup selection follows the task triggering the
call, while runqueue/domain objects stay shared. Scope publication and
process membership are evidence of selection setup, not a proof that
every idle CPU used a specific body. Actual loaded tier and results are
reported separately; trusted execution provides isolation, not verification.

Component production and all six workload observations are pending.
