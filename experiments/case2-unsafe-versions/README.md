# Changed kernel versions beside compilation

This family observes a real userspace build while a changed kernel version is scoped to the compiler and nginx, PostgreSQL and Redis continue running. The finite compilation workload builds libbpf with installed tools in the retained guest environment.

[The completed cohort](compilation-services-20261123/analysis.md) records jobs2114/2115 controls and2121/2122 scoped logic arms. Native/AOT scoped builds finish in 30.284557/30.411897 seconds; all four builds and ELF reads return 0, producing 1,975,704-byte libraries. Both scoped receipts publish/restore one entry and load 1 trusted / 0 verified program. The Native/AOT scoped nginx p99 values are 32.27/24.52 ms and PostgreSQL p99 values are 91.397/92.374 ms. Trusted components provide isolation without normal-verifier proof.

Run one real compilation using the existing shared runner and prebuilt data disk:

```sh
python3 -m tools.eval.workloads.compilation --tree /workspaces/store/trees/edit-loop-native --workload libbpf --image native --disk /workspaces/store/trees/edit-loop-native/inputs/workloads/compilation/workload-data.ext4 --one --out results/libbpf-compilation-example
```

This command reproduces the compilation path; the report's full co-running scoped-service comparison also needs its retained logic package and controller inputs. [The cohort configuration](compilation-services-20261123/config.json) names all four arms, and the report retains their exact setup and overlap intervals.

The original raw service arms are under `/workspaces/store/trees/edit-loop-native/raw/usecase-applications/20261123-compilation-services-held-native`, `20261123-compilation-services-held-aot`, `20261123-compilation-services-logic-native` and `20261123-compilation-services-logic-aot`. Shared-host load and long Redis request completion windows remain part of the observations; these timings do not isolate a kernel-version speedup.

The original raw path is on the producing system and is not present in this documentation Workspace. Retrieve the matching retained inputs and archives to reproduce that cohort; the committed tables remain available independently.
