# PostgreSQL point SELECT

RQ7: can per-scope kernel implementations satisfy real application needs?
This application experiment tests whether a PostgreSQL-server-scoped receive,
wakeup or reply implementation shortens primary-key point reads relative to
frozen Native. Existing HTTP and immutable Memcached measurements do not answer
this question: PostgreSQL executes a SQL query against its initialized table.
A positive result adds workload evidence; mixed or negative results bound this
path, without changing the paper thesis. The role is supporting application
evidence. Native is the matched current-practice baseline.

First run the frozen Native guest with the existing application payload:
scale 1, seed 42, prepared mode, 16 clients, 4 threads, 5-second SELECT warmup,
30-second SELECT measurement over 127.0.0.1 TCP. All guest work shares four
vCPUs and 2048 MiB; the server enters its cgroup before postmaster starts,
while the client returns to the root cgroup. Existing QMP RIP sampling observes
the timed interval. Report function snapshots per completed transaction and
sample shares; these are neither invocation counts nor nanoseconds saved.
Idle and user/unmapped snapshots do not imply optimization opportunities.
Profiling changes timing; these TPS and latency observations are diagnostic.

Choose a reachable server-side function from the profile and frozen source.
Produce the changed component through tools/eval/composition/source.py and the
existing producer, keeping query semantics and reporting the actual loaded
tier. Host preparation precedes a single uninstrumented cohort comparing
Native and Native plus the scoped component. Keep seed, query, dataset,
clients, threads and duration matched. Report TPS, p50/p99 from successful
transaction logs, failed transactions, publication/restoration, and host load.
Every completed, failed, mixed or incomplete run is recorded with its numbers.
No image, kernel, verifier or unrelated service changes are part of this task.

Profile command (append --prepare-only for host preparation):

```sh
python3 experiments/usecases/uc1-specialized/postgres-point-read-20261201/point_read.py --tree /workspaces/store/trees/edit-loop-native --out /workspaces/store/trees/edit-loop-native/raw/postgres-point-read-20261201/profile
```

Raw: the named output, including compressed guest files, transaction logs,
RIP observations, symbol counts and host contention. Record profile results
before selecting the component. Final comparison command follows that choice.
Metrics follow PostgreSQL's pgbench interface:
https://www.postgresql.org/docs/current/pgbench.html . One cohort gives a
descriptive difference under shared-host contention, not significance.
