# Container execution in a verified view

This family compares container programs outside and inside a selected kernel view, recording functional results beside trusted service throughput, latency and host contention. The retained view requests 1,368 verified functions; actual load receipts establish the tier used by each changed body.

The [upstream program table](upstream-tests.csv) contains 20 rows and five measured program pairs. Four pairs have different exit codes. Three differing programs execute changed verified bodies, covering two unique functions: timestamp_truncate and clone_mnt. The BTF identifier difference executes a trusted body.

| Program | Outside / inside jobs | Exit codes | Assertion result |
|---|---|---|---|
| timestamp endpoint |2368 / 2369|1 / 0|Changed timestamp_truncate verified|
| upstream mount-namespace suite |3065 / 3066|1 / 0|1 pass / 5 fail becomes 6 pass / 0 fail|
| overlay idmapped mounts |3005 / 3006|1 / 1|0 pass / 6 fail on each side|

See [the case report](analysis.md) and [mount report](mount/analysis.md) for all service windows and prior attempts. The mount suite's inside nginx rate is 10,172.57 requests/s with p99 9.39 ms; PostgreSQL is 800.280003 TPS with p99 81.674 ms. Different host scheduling delays prevent isolating a throughput effect.

Reproduce one inside arm using the existing upstream program and retained clone_mnt package:

```sh
python3 -m tools.eval.views --selftest-group mount --selftest-case mntns_unbindable_test --arm aot-census-view --guest-memory-mib 4096 --view-package /workspaces/store/trees/edit-loop-native/raw/case5-mount-20261130/view-clone-mnt-imports --run case5-mount-example
```

The program binary, frozen image and service data must already be present in the retained tree. Add `--dry-run` for host preparation. Original job3066 raw data is under `/workspaces/store/trees/edit-loop-native/raw/usecase-applications/case5-mntns-unbindable-20261130-aot-view`; [the mount analysis](mount/analysis.md) names its exact trial and raw archives. Every recorded preparation failure and control remains in the tables.
