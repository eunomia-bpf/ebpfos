# TTWU_QUEUE on real services

The upstream commit 539fbb5be0da disabled queued remote wakeups for RT because some maximum latencies increased by more than fivefold, while the mechanism reduces runqueue-lock contention/cache bouncing. [Original commit announcement](https://lkml.iu.edu/2110.0/04072.html). Those are different workloads/platforms; this experiment does not predict the same effects for nginx/PostgreSQL or claim opposite local signs before measurement.

The frozen image has a resident ttwu_queue_wakelist entry (ffffffff8128f390). One Source component forces its existing TTWU_QUEUE guard off; the original caller retains its synchronous activation and lock protocol. Native, kernel c6426300d8 and configuration stay frozen. No new scheduler hook is added. The image default remains on. The same boot measures global-on, global-off, then nginx-on/PostgreSQL-off, with the existing scheduler-scopes runner. Each workload includes its client/server in its cgroup. Selection follows current waker task view; wakee isolation and outside softirq coverage are not inferred.

The inherited workload protocol is nginx 200 connections/4 threads and pgbench read-only 250 clients/4 threads/scale1, 5 s warmup then 20 s timing per arm, 4-vCPU/8-GiB KVM. The plan requests throughput/p99 for nginx, TPS/mean latency and any available tail metric for PostgreSQL, all command statuses, component tier/publication/restoration, membership and host contention. Fixed phase order and shared host conditions constrain causality. All completed arms and failures remain reported; no outcome-based selection or unchanged rerun.

Preparation3052 returned1 before compilation because the shared flat-TU projector expects patch paths a/core.c and b/core.c, while the initial patch used kernel/sched/core.c. Corrected just those headers and exercised the existing projector successfully. No candidate entered a guest. The fresh plan review also confirmed two resident calls from try_to_wake_up and the exact waker-task scope boundary; no local opposite-sign claim is assumed.

Producer3053 returned0 in10.689 s but emitted0 entries/0 retained units: the constant-false static root disappeared during the C frontend optimization. No publication or guest was attempted. The candidate now marks that existing entry used to retain its Native ABI body; the disabled algorithm remains return-false and the original caller retains all activation semantics. Retrying this named retention defect in a separate raw output directory preserves3053.

Producer3055 returned0 in15.634 s with1 real text-target entry for ttwu_queue_wakelist. The Native C ABI and source scope are retained through the existing producer. Host dry run parsed all4 shells and verified staged inputs before KVM submission; no host build is claimed as execution. Actual verifier/admission tier will be taken from the guest receipt, not tier=auto in the proposal.

## Executed result: 3056

Job3056 returned0 in101.630666013s. The retained QEMU invocation uses
-enable-kvm -smp4 -m8192; Native reports Linux7.1.8+, with TSC before/after.
Both publications loaded1trusted/0verified and linked/restored1/1;
publication/restoration/pipeline errors0. Global-off uses entry_link;
the PostgreSQL waker-task scope uses kernel_rule. Inventory
function_counts.verified=1 is not actual admission: execution_tier=trusted
and the verifier log says safety proof skipped. Isolation is not verification.

| Phase | nginx RPS | nginx p99 ms | PostgreSQL TPS | PostgreSQL mean ms |
|---|---:|---:|---:|---:|
| global-on | 15261.37 | 145.99 | 51712.568260 | 4.834 |
| global-off | 17893.26 | 34.97 | 87775.583799 | 2.848 |
| nginx-on-postgres-off | 13835.18 | 38.26 | 89609.926130 | 2.790 |

Global-off versus the first image-on phase: nginx throughput+17.245%,
p99-76.046%; PostgreSQL TPS+69.737%, mean latency-41.084%.
The scoped phase versus global-off: nginx throughput-22.679%,p99+9.408%;
PostgreSQL TPS+2.090%,mean latency-2.037%. Scoped versus first image:
nginx throughput-9.345%,p99-73.793%; PostgreSQL TPS+73.285%,mean-42.284%.
These are observed fixed-order comparisons, not causal feature gains.
Both services have higher throughput under the second global-off phase;
this cohort does not establish opposite workload effects. PostgreSQL has
no measured p99 in this protocol; its reported latency is the mean.

All6 warmup,6 timed and3 controller statuses are0, with0 reported HTTP/
socket errors and0 failed PostgreSQL transactions. However, the first
PostgreSQL5s warmup completed0 transactions (failed0,NaN percentage), while
the following warmups completed308856/303589. Thus return0 does not mean
that first phase reached a warmed state. Timed phases completed
950883/1734458/1767692 transactions; pgbench reports initial connection
1710.435/325.685/345.351ms and TPS excluding initial connection time.
This initial-state difference, cache/history, phase order and host conditions
bound causality. Every timing and preparation result is retained; no replay.

Cgroup IDs13/28 and membership records identify nginx/PostgreSQL;
client records name /sched-nginx and /sched-postgres. The scoped policy
selects the current PostgreSQL waker task, not all PostgreSQL wakees or
outside softirq processing. Both services also share runqueue state.
There is no direct body-hit witness. Candidate IDs5/10 have run_cnt0 in
64 sampling records; direct Native calls may not increment those counters,
so zero is neither proof of absence nor an execution witness. The reviewer
found532 scoped queries, establishing query activity only.

Host71 samples cover80.172596s, load1max5.05, cumulative vCPU runqueue
wait195.938260ms; vCPU0-3 pinned to hostCPU0-3, guest steal0. These
measurements do not establish a controlled or contention-free host.
Fresh independent raw wrk/pgbench recomputation matched all6 rows.
Raw compressed output, command/export metadata, receipts, metrics,
contention and effect calculations are retained under ttwu-* here; the
complete raw directory is also linked at results/scheduler-ttwu-20261130
(untracked). No kernel, image, verifier or paper source changed.
