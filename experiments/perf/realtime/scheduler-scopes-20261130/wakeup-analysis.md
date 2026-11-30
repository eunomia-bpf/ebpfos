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
