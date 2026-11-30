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
reported separately; trusted execution is not verification.

Component production and all six workload observations are pending.


Preparation 2939 returns 1 after 0.488 s before compilation: the patch
used kernel/sched/fair.c while this producer's source-projection input map
uses the basename fair.c. The projected flat fair.c was absent. Corrected
only the two patch header paths to a/fair.c and b/fair.c; actual projection
now produces projection/new/fair.c on the host. The failed job receipt and
original projection records remain. No guest was launched by this failure.

Download 2940 returns 0 in 3.201 s, retaining the official 149614860-byte
archive. Its extracted canonical application binary reports v26.3.6;
start-single-node and workload run kv help were read from that binary.
Runtime uses the existing ELF dependency mapper. No application is compiled.


Producer 2941 returns 0 in 7.078 s but reports zero entries: the selected
sched_balance_newidle has no separate symbol in the frozen Native image;
its deciding code is inlined into pick_next_task_fair. The retained
preparation records this zero-entry result. Select the real existing
pick_next_task_fair entry for the same source patch so the inlined decision
is replaced as part of one component. No noinline attribute, new entry,
hook or kernel change is introduced. The producer and runtime still decide
whether that compiled component can be emitted and loaded.


2943 emits one component for the resident pick_next_task_fair caller,
return 0 in 18.224 s, sampled peak PSS 480728064 B.
This includes the patched inlined newidle decision; it does not create an
out-of-line native sched_balance_newidle. The same existing runtime tier
selection will report loading and publication independently.

The common scheduler runner now accepts either PostgreSQL or CockroachDB,
with configured default/global/scoped phase selection. CockroachDB keeps
256 MiB cache, 256 MiB SQL memory and a 1 GiB temporary guest store in all
phases. Its own workload __result totals supply cumulative ops/s and p99
using the upstream formatter's fields. No per-operation trace is added.
Both server/client cgroup memberships and overlapping windows are retained.


Actual cohort 2944/trial1796038542130546203 starts 2026-11-30
11:35:42.748 UTC, kvm/VERIFY, 12 GiB memory reference, AS limit 20 GiB.
The exact live queue command and request are checked; host preparation
parses four shells and maps 20 actual application/component/runtime files.
27 GiB was available before submission. This is the first newidle guest
cohort; no previously measured setting is repeated. All six numbers and
actual publication/restoration results remain pending until guest export.


## Actual one-boot cohort 2944

| NI_RANDOM setting | nginx requests/s | nginx p99 ms | CockroachDB operations/s | CockroachDB p99 ms | CockroachDB operations/errors |
|---|---:|---:|---:|---:|---:|
|global-on|18897.15|80.72|1736.2|486.5|34749/0|
|global-off|20972.18|51.02|1561.7|352.3|31240/0|
|nginx-on-cockroach-off|20201.48|45.04|1654.5|318.8|33093/0|

All six timed commands, six warmups and three phase controllers return 0.
All nginx socket/HTTP counters and CockroachDB workload error counters are
zero. The cumulative built-in kv __result rows report 34749, 31240 and
33093 operations (99082 total); rounded cumulative rates and p99 values
above are read directly from those rows. They are operations/s, not SQL
transaction counts. nginx completes 379865, 421209 and 405839 requests,
respectively. Full outputs remain compressed in the original raw store.

Global-off publishes pick_next_task_fair using entry_link (program 7),
and the split publishes the same body using kernel_rule for the CockroachDB
cgroup (program 15). Each actually loads one trusted/zero verified program,
publishes and restores one entry, and records zero load, publication,
restoration and pipeline errors. The default global-on phase has no
publisher. A trusted load is execution evidence, not a verification proof.

Cgroup IDs are 13 nginx and 28 CockroachDB. Both server and client scripts
enter the matching cgroups. nginx service members 88/90/91/92/94 persist
across phases; CockroachDB server 110 persists, with the final membership
snapshot additionally recording 324/386. Timed client memberships are
sched-nginx and sched-cockroach in every phase.

global-on: timed starts [79.84, 79.84], ends [100.0, 103.08]; concurrent window 20.16 seconds of guest uptime.

global-off: timed starts [112.33, 112.33], ends [132.44, 134.19]; concurrent window 20.11 seconds of guest uptime.

nginx-on-cockroach-off: timed starts [145.16, 145.16], ends [165.29, 167.22]; concurrent window 20.13 seconds of guest uptime.

In this one cohort, global-off raises nginx throughput and lowers
CockroachDB throughput relative to global-on. Both applications have lower
observed p99 under the split than under either global setting. All rows
remain reported; no result chooses publication and no setting is repeated.

Split versus default global-on, nginx: throughput +6.902%, p99 -44.202%. Split versus global-off: throughput -3.675%, p99 -11.721%.

Split versus default global-on, cockroach: throughput -4.706%, p99 -34.471%. Split versus global-off: throughput +5.942%, p99 -9.509%.

These are three sequential observations in one four-vCPU guest, including
phase order, evolving database and shared runqueue state, plus normal host
contention. They do not reproduce the 96-vCPU/two-NUMA Red Hat setup or
isolate a host-independent causal effect. Cgroup selection follows the task
triggering the inlined decision; publication and membership do not prove
which body every idle CPU used.

Queue return 0; interval 183.079 s, ending 2026-11-30 11:38:45 UTC.
Sampled peak PSS 2369032192 B against a 12 GiB reference, no reference
overrun. Host load1 max 19.77, 81 samples, summed vCPU runnable wait
89420.135437 ms over 93.51618857 s. Kernel log 13941 B/251 lines has zero
OOM, killed-process, WARNING, BUG and Oops records. Compressed guest
exports occupy 31836 B in raw/realtime/20261130-verify-ni-random-scopes.

Current assigned work is complete: retained timing-gate removal and
recomputation, the same-boot 1875 scope pair, NEXT_BUDDY's six observations,
and NI_RANDOM's six observations are all reported. Earlier failed/zero-entry
preparation records remain alongside the final producer and measurement.
No kernel/image/Native rebuild, paper edit or unchanged rerun was needed.
