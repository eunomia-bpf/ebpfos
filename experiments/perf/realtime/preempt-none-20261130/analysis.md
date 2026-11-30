# Scoped tick preemption under PostgreSQL and neighbours

RQ2: can a genuinely different policy be published under running applications, and what difference does it make? RQ3/RQ7: does PostgreSQL benefit while nginx/Redis keep the default?

One boot, three 30-second image/candidate/image windows. Continuous pgbench simple-update (-N, 128 clients, 8 threads), continuous existing HTTP/Redis clients. Report each window TPS/transaction p99, neighbour p99, errors, publication and rollback. Both image windows show drift; adjacent comparisons are not independent repetitions. All results are reported. Earlier virtio/ext4 runs do not answer this scheduler question.

The v6.19 sched_tick body equals the frozen body. PREEMPT_NONE makes dynamic_preempt_lazy false; the candidate specializes this branch away. Deferred scheduling at user return and explicit reschedule paths remain. This restores that tick semantic per scope, not a complete PREEMPT_NONE build or another whole scheduler. The existing producer compiles the complete sched_tick against frozen headers and publishes only to database cgroup. Outer loader and controller both use that scope. PostgreSQL postmaster and children join it before launch; neighbours remain outside.

CONFIG_PREEMPT_LAZY=y, !CONFIG_PREEMPT_DYNAMIC, CONFIG_NR_CPUS=8. Workspace has 16 CPUs without quota; guest uses frozen maximum 8. No kernel/image/Native rebuild. PostgreSQL max_connections=160 allows128 clients plus management. Prewarm and timed commands both use -N. Transaction logs supply TPS/p99; existing amcheck follows. Shared-host scheduling, single cohort, remaining immediate-reschedule paths, and possible native/eBPF execution differences limit attribution.

Hypothesis: suppressing tick lazy-to-immediate conversion increases PostgreSQL TPS under contention while neighbours retain their policy. A loss or mixed response bounds this policy/workload. Missing execution or failed workloads leave incomplete evidence, with their numbers still reported. No claim to reproduce the 96-vCPU arm64 AWS magnitude.

Prepare via experiments/perf/realtime/will-20261124/component/prepare.py --tree /workspaces/store/trees/edit-loop-native --out /workspaces/store/trees/edit-loop-native/raw/preempt-none-20261130 --definition experiments/perf/realtime/preempt-none-20261130/sched-tick.c --source kernel/sched/core.c --recipe kernel/sched/.core.o.cmd --roots sched_tick. Host --dry-run precedes heavy job; network shell dry run precedes KVM. Inputs are in config.json; numbers in results.csv, compressed raw under tree.

Plan review: a fresh read-only reviewer identified max_connections, missing -N and outer-loader scope. These are incorporated before guest execution; no expanded baseline or new gate.

Sources: [upstream](https://github.com/torvalds/linux/blob/v6.19/kernel/sched/core.c), [AWS report](https://lkml.iu.edu/hypermail/linux/kernel/2604.0/05932.html), [maintainer](https://lkml.iu.edu/2604.0/06091.html), [pgbench](https://www.postgresql.org/docs/current/pgbench.html).

Status: ec32486d85 pushed. Heavy job2920 returned0 in20.64s and produced one sched_tick entry. Host producer and network shell dry runs returned0. The final cohort is also the real-path preflight: every window, including partial or failing windows, remains reported. Service measurements pending.

The shared segmented controller now recovers scoped kernel_rule members from the existing loader receipt and producer plan, using the same loaded-members adapter as the update stream. bpftool exposes members directly only for global entry links. This named execution defect was repaired before the first guest. Package has1 trusted BPF root,55,047 stored bytes across5 files.
