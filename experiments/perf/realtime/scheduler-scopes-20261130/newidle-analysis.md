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
