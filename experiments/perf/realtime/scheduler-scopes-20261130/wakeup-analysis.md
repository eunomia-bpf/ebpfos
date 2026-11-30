# WAKEUP_PREEMPTION on/off per workload

Assigned14:30 as the next independent scheduler feature. The TCP component
cohorts currently require a socket ownership path, so this unrelated
assigned experiment proceeds while that mechanism gap is reported.
RQ7: 按作用域的内核能满足真实需求吗？ RQ3: 两个进程能在同一个内核上同时跑不同组合吗？
Hypothesis: disabling wakeup preemption can trade interactive nginx latency
for PostgreSQL throughput; per-scope choice may expose that tradeoff.
Both positive and contrary/mixed effects constrain this feature/workload;
no direction threshold selects any result. This supports the assigned
per-service scheduler comparison, rather than a new system-wide guarantee.

Use the existing deciding function wakeup_preempt_fair and existing producer.
Force only its existing WAKEUP_PREEMPTION guard off. Image feature is on.
Global-on/image, global-off/component, then nginx-on/PostgreSQL-off run in
one4-vCPU8192-MiB guest, with the existing two service commands: nginx
200connections/4threads, pgbench read-only scale1/250clients/4jobs,5s warmup
and20s measured per phase. Same cgroup setup, publication/rollback receipts,
nginx RPS/p99 and PG TPS/mean latency as earlier scheduler runs. All six
observations/errors reported. Original-image control is the strongest
matched baseline; rollback separates phases. Order/cache/contention and
selection by triggering task while runqueue state is shared remain limits.
No unchanged repeats. Host dry-run shell/path checks precede the guest.
Producer and RTT checks are dependencies, not research results. The fresh
review covers this plan before guest execution; actual metrics and a fresh
result review follow the one cohort. No paper file is changed.

Fresh plan reviewer wakeup_plan_review found the source guard, default-on
feature, three phases, scoped PostgreSQL off and workload definitions
consistent. The one execution defect was a hardcoded config selection in
the existing runner. A generic --scheduler-config argument now supplies
wakeup-config.json without adding another feature-specific runner/phase.
Actual command uses scheduler-scopes --scheduler-config <this config>
--loop-package /workspaces/store/trees/edit-loop-native/raw/scheduler-wakeup-off-20261130/package.
All phase scripts and input paths will be checked by --dry-run before
queueing the guest. Task-triggered scope, shared runqueue state and fixed
order remain in interpretation; no extra baseline/repetition was requested.

## Executed result

Producer3011 completed0 in13.719013022s,1 deciding entry. Dry run parsed4
shells/738 inputs. Guest3013 completed0 in113.342054687s, one real KVM
4-vCPU8192-MiB boot, affinity0-3, TSC before/after. All6 warmup,6 timed and
3 controllers0; HTTP/PG errors0. Both publications linked/restored1/1,
actual trusted1/verified0, publication/restoration/pipeline errors0.
Arena/compat isolation is not verification.

| Phase | nginx RPS | p99 ms | PG TPS | Mean ms |
|---|---:|---:|---:|---:|
| global-on/image | 13776.89 | 120.44 | 38987.931122 | 6.412 |
| global-off/component | 11727.57 | 81.69 | 39548.141959 | 6.321 |
| nginx-on/PG-off | 4743.20 | 260.41 | 18524.314289 | 13.496 |

Global-off vs on: nginx throughput-14.875%,p99-32.174%; PG TPS+1.437%.
Scoped vs on throughput-65.571%/-52.487%. Every row is reported. Fixed
order/cache, current-task selection and shared runqueue/host contention
bound causality; this does not establish isolated benefit or full callback
engagement. Host load1 max7.81, accumulated vCPU wait78952.225276ms;
guest steal0 does not imply no contention. Two candidate arms have19/15
samples with run_cnt0, proving neither execution nor absence; no direct
callback witness. Inventory function_counts.verified=1 differs from actual
loaded_programs.trusted=1; report actual tier, logs say safety proof skipped.
Independent raw wrk/PG recomputation matches6/6 rows, no metric bug found,
no unchanged replay. Raw and receipts are in wakeup-* and raw path above.
