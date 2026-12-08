# Use cases and studies with recorded results

Every use case and study in the repository that has recorded application or function results, in four groups. Each entry gives the problem a stock kernel forces, what eBPFOS changed and for which scope (machine, process tree, cgroup, object or request), how it was run, the recorded runs with job ids, and how to reproduce it from the committed scripts and records.

Conventions of this document:

- Numbers are copied as recorded in the linked CSV or analysis tables; nothing is recomputed. Columns are named as in the record.
- Every recorded run is listed, including runs that returned a non-zero code (the `returncode` column) and runs whose record has a note instead of a number. Where a CSV also holds preparation or dry-run rows with return code 0 and no measured value, the table says how many such rows are left in the CSV.
- Conditions (host load1, vCPU wait, client placement, tier) appear only where a record holds them as measured columns or notes.
- All guests boot the frozen Native or AOT image of kernel `c6426300d8` unless a section says otherwise. Raw archives under `/workspaces/store/` are outside Git; the CSV and analysis files linked in each section are the committed records.
- Paths `T` in commands stand for `/workspaces/store/trees/edit-loop-native`.

| Group | Use cases |
|---|---|
| A. Changes eBPF cannot express today | 16 (A1-A16) |
| B. Several services at once with different versions | 9 (B1-B9; B7 has no record) |
| C. Per-service fast paths | 12 (C1-C12) |
| D. Mechanism and cost | 9 (D1-D9) |


## Group A. Changes eBPF cannot express today

Whole subsystems, upstream fixes that apply to one workload, allocator, slab and file-system changes, per-process configuration and verified views. A stock kernel applies each of these to the whole machine (or needs a rebuilt kernel); the use cases below publish one version for one scope and keep the other processes on the frozen image function. Kernel `c6426300d8`, Native and AOT images as named in each section.

### A1. Per-process kernel configuration (case 1)

**Problem.** A machine-wide setting (`mmap_min_addr`, a debug check, an allocation specialization) changes every process; a stock kernel cannot give one process tree or one cgroup another value while the peers keep the machine value.

**Change and scope.** Four policies bound to scopes: machine off, machine on, process tree (`process-on`), cgroup (`process-on-cgroup`) for `mmap_min_addr`; the same four under Wine64; a `sk_alloc` specialization bound to one PostgreSQL process; Linux `DEBUG_LIST`/`LIST_HARDENED` bound to nginx's process tree.

**Setup.** Kernel `c6426300d8`, rung `04-isolation`, Native and AOT images, 4 vCPUs; 2 GiB for the mapping and Wine arms, 6,144 MiB for PostgreSQL; seven boots per arm for mapping (Native jobs 1910-1913, AOT jobs 1916-1919); Wine jobs 2150-2159; PostgreSQL machine jobs 1914/1920 and bound jobs 2023/2030; debug jobs 2212-2215 and error-capture jobs 2209/2216.

Mapping scope, seven boots per arm (section 1 of the retained summary):

| Image | Arm | `mmap_min_addr` read back | Peer maps page 0 | Selected maps page 0 | Publication / restoration | Load tier |
|---|---|---|---:|---:|---|---|
| Native | `machine-off` | 4096 every boot | 0/7 | 0/7 | none (no rule) | original body |
| Native | `machine-on` | 0 every boot | 7/7 | 7/7 | none (no rule) | original body |
| Native | `process-on` | 4096 every boot | 0/7 | **7/7** | 1/1 each, errors 0 | trusted 1 / verified 0 |
| Native | `process-on-cgroup` | 4096 every boot | 0/7 | **7/7** | 1/1 each, errors 0 | trusted 1 / verified 0 |
| AOT | `machine-off` | 4096 every boot | 0/7 | 0/7 | none (no rule) | original body |
| AOT | `machine-on` | 0 every boot | 7/7 | 7/7 | none (no rule) | original body |
| AOT | `process-on` | 4096 every boot | 0/7 | **7/7** | 1/1 each, errors 0 | trusted 1 / verified 0 |
| AOT | `process-on-cgroup` | 4096 every boot | 0/7 | **7/7** | 1/1 each, errors 0 | trusted 1 / verified 0 |

Wine64:

| Policy, on each image | Selected maps page 0 | Peer maps page 0 | Registry values matched per worker |
|---|---:|---:|---:|
| machine minimum enabled (`machine-off`) | 0 | 0 | 1,024/1,024 |
| machine minimum relaxed (`machine-on`) | 1 | 1 | 1,024/1,024 |
| selected process tree relaxed (`process-on`) | 1 | 0 | 1,024/1,024 |
| selected cgroup relaxed (`process-on-cgroup`) | 1 | 0 | 1,024/1,024 |

PostgreSQL with a bound allocation body:

| Arm | Image | Job | Measured TPS, three boots | Median TPS | Publication / restoration | Tier |
|---|---|---|---:|---:|---|---|
| machine (nothing bound), separate earlier windows | Native | 1914 | 1417.976713; 1448.280596; 1367.523351 | 1417.976713 | none | original body |
| machine (nothing bound), separate earlier windows | AOT | 1920 | 1521.628549; 1510.0333; 1613.528035 | 1521.628549 | none | original body |
| process-bound | Native | 2023 | 1414.718661; 1207.107806; 1703.980046 | 1414.718661 | 1/1 each, errors 0 | trusted 1 / verified 0 |
| process-bound | AOT | 2030 | 1718.222051; 1642.116313; 1669.156579 | 1669.156579 | 1/1 each, errors 0 | trusted 1 / verified 0 |

Debug cost on the inspected process:

| Image | Selected nginx req/s original / debug | Selected nginx p99 ms original / debug | Peer PostgreSQL TPS original / debug | Peer PostgreSQL p99 ms original / debug | Peer Redis GET/s original / debug | Peer Redis p99 ms original / debug |
|---|---|---|---:|---:|---:|---:|
| Native | 33,279.28 / 31,919.37 | 24.61 / 30.02 | 1,367.72 / 1,454.76 | 72.74 / 69.057 | 5,865.24 / 6,213.84 | 18.543 / 18.367 |
| AOT | 28,799.56 / 29,323.55 | 35.69 / 20.67 | 1,379.47 / 1,425.22 | 70.201 / 63.555 | 5,708.51 / 5,628.38 | 29.119 / 30.111 |

**Records.** [summary-20261128.md](../../experiments/usecases/summary-20261128.md), [case1 README](../../experiments/case1-per-process-config/README.md), [final-20261122](../../experiments/case1-per-process-config/final-20261122/analysis.md) ([results.csv](../../experiments/case1-per-process-config/final-20261122/results.csv), [throughput.csv](../../experiments/case1-per-process-config/final-20261122/throughput.csv)), [final-current-20261123](../../experiments/case1-per-process-config/final-current-20261123/analysis.md), [wine-20261123](../../experiments/case1-per-process-config/wine-20261123/analysis.md), [debug-20261123](../../experiments/case1-per-process-config/debug-20261123/analysis.md), [claim.csv](../../experiments/case1-per-process-config/claim.csv), [plan.md](../../experiments/case1-per-process-config/plan.md), [whole-image-gap.md](../../experiments/case1-per-process-config/whole-image-gap.md).

**Reproduce.** From the case README:

```sh
python3 -m tools.eval.scopes.runner --tree /workspaces/store/trees/edit-loop-native --raw /workspaces/store/trees/edit-loop-native/raw/case1 --boots 1 --image native --arms machine-off,process-on --label mapping-example run
```

Arms, jobs and configuration: `arms.csv`, `config.json`, `debug-arm.config` in `experiments/case1-per-process-config/`.

### A2. Replacing `map_create` and `bpf_ebpfos_x86_wbnoinvd` in a live system

**Problem.** The retained live run (job 1832) returned -524 when replacing functions; a stock kernel offers no function-level replacement to compare against. For `bpf_ebpfos_x86_wbnoinvd`, the function compiles to eBPF, and `-524` (`-ENOTSUPP`) arises at x86 JIT emission because `ebpfos_kop_wbnoinvd_emit_x86` returns `-EOPNOTSUPP` when the test CPU lacks `X86_FEATURE_WBNOINVD`.

**Change and scope.** Per-function live replacement through the component-version route, for single functions (machine scope), diagnosed from saved transactions and re-run in jobs 2018-2021 and 2034-2037; the operations update (2023-11-23) records handles, checks and application windows.

**Setup.** Host reader 1962 on the saved transactions (no guest); live jobs on Native and AOT images.

Diagnosis rows:

| arm | batch | function | transaction_returncode | load_error | program_id | target_btf_id | publication_record | execution_tier |
|---|---|---|---|---|---|---|---|---|
| runtime | batch-008-c07 | map_create | 0 | 0 | 197 | 90310 | False | trusted |
| runtime | batch-016-c12 | bpf_ebpfos_x86_wbnoinvd | -524 | -524 | 0 | 0 | False |  |
| aot | batch-008-c07 | map_create | 0 | 0 | 197 | 90310 | False | trusted |
| aot | batch-016-c12 | bpf_ebpfos_x86_wbnoinvd | -524 | -524 | 0 | 0 | False |  |
(4 rows)

Live jobs 2018-2021:

| job | run | phase | returncode | linked_entries | restored_entries | linked_operations | restored_operations | publication_error | restoration_error | loaded_verified | loaded_trusted | recorded_load_errors | unresolved_native_symbols | application_done |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2018 | 20261122-case4-map-create-native-same-filesystem | global_map_create | 134 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | .str.35725 | 0 |
| 2018 | 20261122-case4-map-create-native-same-filesystem | operations | -524 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | -524 | .str.35725 | 0 |
| 2019 | 20261122-case4-map-create-native-mixed-filesystems | global_map_create | 134 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | .str.35725 | 0 |
| 2019 | 20261122-case4-map-create-native-mixed-filesystems | operations | -524 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | -524 | .str.35725 | 0 |
| 2020 | 20261122-case4-map-create-aot-same-filesystem | global_map_create | 134 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |  | 0 |
| 2020 | 20261122-case4-map-create-aot-same-filesystem | operations | -1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | -1 |  | 0 |
| 2021 | 20261122-case4-map-create-aot-mixed-filesystems | global_map_create | 134 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |  | 0 |
| 2021 | 20261122-case4-map-create-aot-mixed-filesystems | operations | -1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | -1 |  | 0 |
(8 rows)

Live jobs 2034-2037:

| job | run | phase | returncode | linked_entries | restored_entries | linked_operations | restored_operations | publication_error | restoration_error | loaded_verified | loaded_trusted | recorded_load_errors | unresolved_native_symbols | application_done |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2034 | 20261123-case4-current-entry-native-same-filesystem | global_map_create | 134 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |  | 0 |
| 2034 | 20261123-case4-current-entry-native-same-filesystem | operations | -22 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |  | 0 |
| 2035 | 20261123-case4-current-entry-native-mixed-filesystems | global_map_create | 134 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |  | 0 |
| 2035 | 20261123-case4-current-entry-native-mixed-filesystems | operations | -22 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |  | 0 |
| 2036 | 20261123-case4-current-entry-aot-same-filesystem | global_map_create | 134 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |  | 0 |
| 2036 | 20261123-case4-current-entry-aot-same-filesystem | operations | -22 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |  | 0 |
| 2037 | 20261123-case4-current-entry-aot-mixed-filesystems | global_map_create | 134 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |  | 0 |
| 2037 | 20261123-case4-current-entry-aot-mixed-filesystems | operations | -22 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |  | 0 |
(8 rows)

Operations update, final results and Native results:

| job | run | image | phase | receipt_recorded | returncode | linked_entries | restored_entries | linked_operations | restored_operations | publication_error | restoration_error | loaded_verified | loaded_trusted | recorded_load_errors | unresolved_native_symbols | application_done |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2060 | 20261123-case4-final-markers-native-same-filesystem | native | global_map_create | 1 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |  | 1 |
| 2060 | 20261123-case4-final-markers-native-same-filesystem | native | operations | 1 | 0 | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 1 | 0 |  | 1 |
| 2061 | 20261123-case4-final-markers-native-mixed-filesystems | native | global_map_create | 1 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |  | 1 |
| 2061 | 20261123-case4-final-markers-native-mixed-filesystems | native | operations | 1 | 0 | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 1 | 0 |  | 1 |
| 2066 | 20261123-case4-final-markers-aot-same-filesystem | aot | global_map_create | 1 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |  | 1 |
| 2066 | 20261123-case4-final-markers-aot-same-filesystem | aot | operations | 1 | 0 | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 1 | 0 |  | 1 |
| 2067 | 20261123-case4-final-markers-aot-mixed-filesystems | aot | global_map_create | 1 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |  | 1 |
| 2067 | 20261123-case4-final-markers-aot-mixed-filesystems | aot | operations | 1 | 0 | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 1 | 0 |  | 1 |
| 2063 | 20261123-case4-control-native | native | global_map_create | 1 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |  | 1 |
| 2063 | 20261123-case4-control-native | native | operations | 0 |  |  |  |  |  |  |  |  |  |  |  | 1 |
| 2064 | 20261123-case4-control-aot | aot | global_map_create | 1 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |  | 1 |
| 2064 | 20261123-case4-control-aot | aot | operations | 0 |  |  |  |  |  |  |  |  |  |  |  | 1 |
(12 rows)

| job | run | image | phase | receipt_recorded | returncode | linked_entries | restored_entries | linked_operations | restored_operations | publication_error | restoration_error | loaded_verified | loaded_trusted | recorded_load_errors | unresolved_native_symbols | application_done |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2060 | 20261123-case4-final-markers-native-same-filesystem | native | global_map_create | 1 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |  | 1 |
| 2060 | 20261123-case4-final-markers-native-same-filesystem | native | operations | 1 | 0 | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 1 | 0 |  | 1 |
| 2061 | 20261123-case4-final-markers-native-mixed-filesystems | native | global_map_create | 1 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |  | 1 |
| 2061 | 20261123-case4-final-markers-native-mixed-filesystems | native | operations | 1 | 0 | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 1 | 0 |  | 1 |
| 2063 | 20261123-case4-control-native | native | global_map_create | 1 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |  | 1 |
| 2063 | 20261123-case4-control-native | native | operations | 0 |  |  |  |  |  |  |  |  |  |  |  | 1 |
(6 rows)

**Records.** [analysis](../../experiments/usecases/uc1-specialized/map-create-20261122/analysis.md), [operations-update analysis](../../experiments/usecases/uc1-specialized/map-create-20261122/operations-update-20261123/analysis.md), [results.csv](../../experiments/usecases/uc1-specialized/map-create-20261122/results.csv), [live-2018-2021](../../experiments/usecases/uc1-specialized/map-create-20261122/live-2018-2021/), [live-current-2034-2037](../../experiments/usecases/uc1-specialized/map-create-20261122/live-current-2034-2037/), [config.json](../../experiments/usecases/uc1-specialized/map-create-20261122/config.json).

**Reproduce.** Configuration `config.json` and `operations-update-20261123/config.json`; `current-live.json`, `current-entry-operations.json` and `operations-refresh.json` in the folder hold the plans the jobs ran.

### A3. A changed kernel version beside a real compilation (case 2)

**Problem.** A kernel change that may be unsafe needs to be tried on one build job without exposing nginx, PostgreSQL and Redis on the same machine.

**Change and scope.** A changed version selected for the compiler's scope only (one entry linked and restored).

**Setup.** libbpf build in the retained guest; control jobs 2114/2115 and scoped logic arms 2121/2122, Native and AOT.

| image | arm | build_seconds | build_returncode | elf_returncode | library_bytes | linked_entries | restored_entries | actual_trusted | actual_verified | build_start | build_end | host_load1_max | vcpu_wait_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| native | control | 30.126206591 | 0 | 0 | 1975704 | 0 | 0 | 0 | 0 | 31.88 | 62.89 | 14.19 | 498235.818963 |
| aot | control | 30.096982582 | 0 | 0 | 1975704 | 0 | 0 | 0 | 0 | 32.73 | 63.78 | 14.19 | 493765.131699 |
| native | logic | 30.284557327 | 0 | 0 | 1975704 | 1 | 1 | 1 | 0 | 34.39 | 65.47 | 14.57 | 646878.458494 |
| aot | logic | 30.411896797 | 0 | 0 | 1975704 | 1 | 1 | 1 | 0 | 36.09 | 67.43 | 14.57 | 643052.694737 |
(4 rows)

| image | arm | application | metric | unit | errors |
|---|---|---|---|---|---|
| native | control | nginx.requests | 25685.97 | requests/s | {"connect_errors": 0, "http_errors": 0, "read_errors": 0, "timeouts": 0, "write_errors": 0} |
| native | control | nginx.p99 | 26.06 | ms | {"connect_errors": 0, "http_errors": 0, "read_errors": 0, "timeouts": 0, "write_errors": 0} |
| native | control | redis.set | 6183.79 | requests/s | {} |
| native | control | redis.set.p99 | 30.191 | ms | {} |
| native | control | redis.get | 10454.67 | requests/s | {} |
| native | control | redis.get.p99 | 17.999 | ms | {} |
| native | control | postgres.transactions | 971.156748 | transactions/s | {} |
| native | control | postgres.latency | 16.475 | ms | {} |
| native | control | postgres.p99 | 94.01 | ms | {} |
| aot | control | nginx.requests | 21645.28 | requests/s | {"connect_errors": 0, "http_errors": 0, "read_errors": 0, "timeouts": 0, "write_errors": 0} |
| aot | control | nginx.p99 | 29.36 | ms | {"connect_errors": 0, "http_errors": 0, "read_errors": 0, "timeouts": 0, "write_errors": 0} |
| aot | control | redis.set | 6250.35 | requests/s | {} |
| aot | control | redis.set.p99 | 30.079 | ms | {} |
| aot | control | redis.get | 10898.23 | requests/s | {} |
| aot | control | redis.get.p99 | 17.935 | ms | {} |
| aot | control | postgres.transactions | 846.759772 | transactions/s | {} |
| aot | control | postgres.latency | 18.896 | ms | {} |
| aot | control | postgres.p99 | 105.462 | ms | {} |
| native | logic | nginx.requests | 24639.36 | requests/s | {"connect_errors": 0, "http_errors": 0, "read_errors": 0, "timeouts": 0, "write_errors": 0} |
| native | logic | nginx.p99 | 32.27 | ms | {"connect_errors": 0, "http_errors": 0, "read_errors": 0, "timeouts": 0, "write_errors": 0} |
| native | logic | redis.set | 5869.54 | requests/s | {} |
| native | logic | redis.set.p99 | 31.167 | ms | {} |
| native | logic | redis.get | 6477.61 | requests/s | {} |
| native | logic | redis.get.p99 | 18.143 | ms | {} |
| native | logic | postgres.transactions | 1013.114386 | transactions/s | {} |
| native | logic | postgres.latency | 15.793 | ms | {} |
| native | logic | postgres.p99 | 91.397 | ms | {} |
| aot | logic | nginx.requests | 20497.14 | requests/s | {"connect_errors": 0, "http_errors": 0, "read_errors": 0, "timeouts": 0, "write_errors": 0} |
| aot | logic | nginx.p99 | 24.52 | ms | {"connect_errors": 0, "http_errors": 0, "read_errors": 0, "timeouts": 0, "write_errors": 0} |
| aot | logic | redis.set | 5640.32 | requests/s | {} |
| aot | logic | redis.set.p99 | 30.127 | ms | {} |
| aot | logic | redis.get | 6819.89 | requests/s | {} |
| aot | logic | redis.get.p99 | 18.015 | ms | {} |
| aot | logic | postgres.transactions | 1052.933863 | transactions/s | {} |
| aot | logic | postgres.latency | 15.196 | ms | {} |
| aot | logic | postgres.p99 | 92.374 | ms | {} |
(36 rows)

| job | trial | returncode | CC | LD | AR |
|---|---|---|---|---|---|
| 2101 | /workspaces/store/queue/job-2101/trials/1795417553525903400 | 1 | 0 | 0 | 0 |
| 2102 | /workspaces/store/queue/job-2102/trials/1795417554738481885 | 1 | 0 | 0 | 0 |
| 2107 | /workspaces/store/queue/job-2107/trials/1795417730669645854 | 1 | 0 | 0 | 0 |
| 2108 | /workspaces/store/queue/job-2108/trials/1795417731557991647 | 1 | 0 | 0 | 0 |
| 2114 | /workspaces/store/queue/job-2114/trials/1795418052696795381 | 1 | 0 | 0 | 0 |
| 2115 | /workspaces/store/queue/job-2115/trials/1795418053784990158 | 1 | 0 | 0 | 0 |
| 2121 | /workspaces/store/queue/job-2121/trials/1795418412642933778 | 0 | 0 | 0 | 0 |
| 2122 | /workspaces/store/queue/job-2122/trials/1795418413483086536 | 0 | 0 | 0 | 0 |
| 2123 | /workspaces/store/queue/job-2123/trials/1795418565845380102 | 1 | 0 | 0 | 0 |
| 2124 | /workspaces/store/queue/job-2124/trials/1795418566876220653 | 1 | 0 | 0 | 0 |
| 2127 | /workspaces/store/queue/job-2127/trials/1795418656949495866 | 0 | 0 | 0 | 0 |
| 2128 | /workspaces/store/queue/job-2128/trials/1795418657879362091 | 0 | 0 | 0 | 0 |
| 2135 | /workspaces/store/queue/job-2135/trials/1795419050144190687 | 0 | 0 | 0 | 0 |
(13 rows)

**Records.** [README](../../experiments/case2-unsafe-versions/README.md), [analysis](../../experiments/case2-unsafe-versions/compilation-services-20261123/analysis.md), [results.csv](../../experiments/case2-unsafe-versions/compilation-services-20261123/results.csv), [services.csv](../../experiments/case2-unsafe-versions/compilation-services-20261123/services.csv), [overlap.csv](../../experiments/case2-unsafe-versions/compilation-services-20261123/overlap.csv), [memory.csv](../../experiments/case2-unsafe-versions/compilation-services-20261123/memory.csv).

**Reproduce.**

```sh
python3 -m tools.eval.workloads.compilation --tree /workspaces/store/trees/edit-loop-native --workload libbpf --image native --disk /workspaces/store/trees/edit-loop-native/inputs/workloads/compilation/workload-data.ext4 --one --out results/libbpf-compilation-example
```

### A4. Container programs in a verified kernel view (case 5)

**Problem.** A container runtime must choose between running a program on the host kernel or in another isolation layer; a stock kernel has no per-container view of verified kernel functions.

**Change and scope.** A view of 1,368 verified functions selected for the container's scope; functional programs (mount suite, timestamp, selftests) run outside and inside; gVisor and a stock-kernel VM are the compared isolation alternatives.

**Setup.** Native and AOT guests at 4,096 MiB; jobs named in the tables (job 1674 completes the three-arm set at 4,096 MiB); gVisor and VM arms on `will` (2026-11-24, jobs 1548 to 1590 for the Native control runs).

Matched service numbers (4,096 MiB, same disk, same 13 programs):

| Program | native | aot (out of view) | Same reason? |
|---|---:|---:|---|
| map_populate | 0 | 0 | - |
| mrelease_test | 0 | 0 | - |
| mremap_dontunmap | 0 | 0 | - |
| map_fixed_noreplace | 0 | 0 | - |
| mremap_test | 0 | 0 | - |
| mdwe_test | 0 | 0 | - |
| test_mremap_vdso | 0 | 0 | - |
| mseal_test | 0 | 0 | - |
| gup_longterm | 0 | 0 | - |
| splice_read | 0 | 0 | - |
| **mkdirty** | 1 | 1 | **yes**: `Bail out! opening /proc/self/pagemap failed` |
| **madv_populate** | 1 | 1 | **yes**: `Failed to open file /proc/self/smaps` |
| **mlock-random-test** | 1 | 1 | **yes**: `fopen smaps: No such file or directory` |
| **pagemap_ioctl** | 4 | 4 | **yes**: `1..0 # SKIP Failed to initialize userfaultfd` |
| **file_stressor** | 143 | 143 | **yes**: `Terminated` inside `slab_typesafe_by_rcu` |

All three arms, matched at 4,096 MiB (job 1674):

| Arm | guest | nginx req/s | nginx p99 | PG TPS | PG p99 |
|---|---:|---:|---:|---:|---:|
| `native-out` (native kernel) | 4096 | 7274.26 | 16.01 ms | 486.05 | 122.01 ms |
| `aot-out` (AOT image, no package) | 4096 | 5704.78 | 19.21 ms | 436.79 | 145.78 ms |

gVisor and stock-kernel VM arms:

| Arm | Job | Container nginx req/s | p99 ms | Timeouts | Trusted peer nginx req/s | p99 ms | PostgreSQL tps | p99 ms | Container / peer |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| native-out USECASE with reproducers | 1463 | 543.25 | 1,590.00 | 40 | 592.85 | 1,530.00 | 22.98 | 4,159.1 | 0.916 |
| gvisor | 1540 | 97.30 | 1,660.00 | 19 | 2,551.11 | 992.32 | 48.77 | 1,813.8 | 0.038 |
| vm-stock | 1545 | 2,861.47 | 92.92 | 0 | 3,198.13 | 90.72 | 628.26 | 177.4 | 0.895 |
| native-control | 1548 | 859.34 | 1,030.00 | 0 | 802.46 | 1,280.00 | 43.67 | 2,184.5 | 1.071 |
| gvisor | 1560 | 89.69 | 1,710.00 | 54 | 1,714.17 | 1,160.00 | 52.74 | 2,103.2 | 0.052 |
| native-control | 1562 | 390.65 | 1,610.00 | 78 | 505.84 | 1,670.00 | 20.12 | 6,058.9 | 0.772 |
| vm-stock | 1565 | 2,220.72 | 128.39 | 0 | 1,931.80 | 123.04 | 338.28 | 329.5 | 1.150 |
| gvisor | 1570 | 68.69 | 1,720.00 | 42 | 1,358.34 | 1,080.00 | 33.69 | 2,794.5 | 0.051 |
| native-control | 1577 | 566.26 | 1,150.00 | 32 | 589.73 | 1,080.00 | 16.24 | 10,725.1 | 0.960 |
| vm-stock | 1579 | 2,241.66 | 124.15 | 0 | 2,440.83 | 131.22 | 422.97 | 282.5 | 0.918 |
| gvisor | 1581 | 109.98 | 1,570.00 | 55 | 2,484.21 | 1,040.00 | 52.43 | 2,001.3 | 0.044 |
| native-control | 1584 | 866.86 | 1,360.00 | 18 | 1,199.48 | 1,410.00 | 52.89 | 2,047.1 | 0.723 |
| vm-stock | 1585 | 1,742.95 | 137.26 | 0 | 1,768.87 | 141.87 | 318.93 | 347.9 | 0.985 |
| gvisor | 1586 | 74.65 | 1,840.00 | 56 | 1,434.43 | 1,100.00 | 50.03 | 2,127.3 | 0.052 |
| native-control | 1587 | 591.73 | 1,640.00 | 80 | 460.24 | 1,660.00 | 25.60 | 6,403.0 | 1.286 |
| vm-stock | 1588 | 3,056.74 | 88.68 | 0 | 3,332.91 | 87.75 | 715.83 | 159.6 | 0.917 |
| gvisor | 1589 | 76.19 | 1,870.00 | 51 | 1,299.59 | 1,440.00 | 43.59 | 2,959.7 | 0.059 |
| native-control | 1590 | 376.95 | 1,570.00 | 75 | 365.31 | 1,670.00 | 38.09 | 4,595.4 | 1.032 |

| Arm | Job | Container req/s | Container p99 | Trusted peer req/s | Trusted peer p99 | PostgreSQL tps | PostgreSQL p99 |
|---|---:|---:|---:|---:|---:|---:|---:|
| gvisor | 1540 | 0.160 | 1.191 | 3.902 | 0.679 | 1.488 | 0.340 |
| vm-stock | 1545 | 4.701 | 0.067 | 4.891 | 0.062 | 19.172 | 0.033 |
| native-control | 1548 | 1.412 | 0.739 | 1.227 | 0.876 | 1.333 | 0.409 |
| gvisor | 1560 | 0.147 | 1.227 | 2.622 | 0.794 | 1.609 | 0.394 |
| native-control | 1562 | 0.642 | 1.156 | 0.774 | 1.143 | 0.614 | 1.136 |
| vm-stock | 1565 | 3.649 | 0.092 | 2.955 | 0.084 | 10.323 | 0.062 |
| gvisor | 1570 | 0.113 | 1.234 | 2.077 | 0.739 | 1.028 | 0.524 |
| native-control | 1577 | 0.930 | 0.825 | 0.902 | 0.739 | 0.496 | 2.010 |
| vm-stock | 1579 | 3.683 | 0.089 | 3.733 | 0.090 | 12.908 | 0.053 |
| gvisor | 1581 | 0.181 | 1.127 | 3.799 | 0.712 | 1.600 | 0.375 |
| native-control | 1584 | 1.424 | 0.976 | 1.835 | 0.965 | 1.614 | 0.384 |
| vm-stock | 1585 | 2.864 | 0.099 | 2.705 | 0.097 | 9.732 | 0.065 |
| gvisor | 1586 | 0.123 | 1.321 | 2.194 | 0.753 | 1.527 | 0.399 |
| native-control | 1587 | 0.972 | 1.177 | 0.704 | 1.136 | 0.781 | 1.200 |
| vm-stock | 1588 | 5.022 | 0.064 | 5.097 | 0.060 | 21.845 | 0.030 |
| gvisor | 1589 | 0.125 | 1.342 | 1.988 | 0.985 | 1.330 | 0.555 |
| native-control | 1590 | 0.619 | 1.127 | 0.559 | 1.143 | 1.162 | 0.861 |

Mount suite, timestamp arms, view runs and reproducers:

| job | arm | unbindable_copy_rc | loop_cycle_rc | nginx.requests | nginx.p99 | peer.requests | peer.p99 | postgres.transactions | postgres.p99 | host_load1_max | host_runqueue_ms | verified | trusted |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2916 | native-out | 0 | 3 | 15613.23 | 7.65 | 16047.45 | 7.93 | 865.530706 | 76.469 | 3.12 | 17.0394 |  |  |
| 2917 | aot-census-view-fixed | 0 | 3 | 9719.53 | 25.64 | 11648.36 | 20.65 | 771.923344 | 92.203 | 7.45 | 17.36655 | 1368 | 0 |
| 2918 | aot-census-view-frozen | 0 | 3 | 9793.79 | 9.45 | 11805.25 | 9.36 | 784.934304 | 81.253 | 4.09 | 15.60021 | 1368 | 0 |
| 2945 | clone-mnt-aot-out | 0 |  | 6507.42 | 271.93 | 7475.22 | 284.91 | 404.260535 | 222.982 | 6.18 | 43364.261504 |  |  |
| 2946 | clone-mnt-aot-view | 1 |  | 9148.68 | 10.32 | 12216.27 | 8.49 | 833.602842 | 78.278 | 6.23 | 17.44955 | 1367 | 1 |
| 2957 | clone-mnt-imports-aot-view | 1 |  | 8969.37 | 36.73 | 11570.98 | 31.07 | 729.038963 | 91.764 | 3.33 | 16.15636 | 1368 | 0 |
(6 rows)

| arm | job | run_id | view_package | published_body | dry_run_before_guest | delta_from_previous |
|---|---|---|---|---|---|---|
| aot-out | 2368 | case5-tstamp-20261128-aot-out | none | none | present 22:54:54 (no package involved) | none; the only arm without a publication |
| aot-census-view | 2369 | case5-tstamp-20261128-aot-census-view | view | timestamp_truncate 55a0c9100064 | present 22:56:30, ahead of the guest | adds the 1368-row view with timestamp_truncate replaced by the post-v7.1.8 body; the view arm also takes the four switch-workload.json scope fields and hands the workers to image-link through a new scoped-services.sh, with the ten prepared files it shares with 2368 byte-identical |
| aot-census-view-frozen | 2423 | case5-tstamp-20261129-aot-census-view-frozen | view-frozen | timestamp_truncate c6426300d8 (image's own body) | passed 2026-11-29 01:49:56 UTC, after the guest; that replay is when preparation/ first appeared, at 01:50:16 | same 1368-name selection and same receipt as 2369; only the spliced definition differs, its compiled section byte-identical to the one the retained view publishes, while the whole object differs from both the retained one and 2369's |
(3 rows)

| metric | count | status | job | trial | source | CC | LD | AR |
|---|---|---|---|---|---|---|---|---|
| retained-definitions | 2424 | observed | 1242 | 1795443203425477708 | 9a66778c35 | 0 | 0 | 0 |
| matched-definitions | 2218 | observed | 1242 | 1795443203425477708 | 9a66778c35 | 0 | 0 | 0 |
| requested-verified-definitions | 1368 | prepared | 1242 | 1795443203425477708 | 9a66778c35 | 0 | 0 | 0 |
| matched-trusted-excluded | 716 | observed | 1242 | 1795443203425477708 | 9a66778c35 | 0 | 0 | 0 |
| matched-unknown-excluded | 134 | observed | 1242 | 1795443203425477708 | 9a66778c35 | 0 | 0 | 0 |
| absent-excluded | 206 | observed | 1242 | 1795443203425477708 | 9a66778c35 | 0 | 0 | 0 |
| reproducer-candidates | 6 | prepared | 1242 | 1795443203425477708 | 9a66778c35 | 0 | 0 | 0 |
| candidate-image-function-records | 14 | observed | 1242 | 1795443203425477708 | 9a66778c35 | 0 | 0 | 0 |
| candidate-function-records-in-view | 1 | observed | 1242 | 1795443203425477708 | 9a66778c35 | 0 | 0 | 0 |
| actual-publications |  | unmeasured |  |  |  | 0 | 0 | 0 |
| actual-reproduced-defects |  | unmeasured |  |  |  | 0 | 0 | 0 |
(11 rows)

| job | trial | case | build_returncode | elf_returncode | bytes | guest_executed |
|---|---|---|---|---|---|---|
| 1425 | 1795548295206848252 | dev_in_maps | 0 | 0 | 21400 | false |
| 1425 | 1795548295206848252 | set_layers_via_fds | 0 | 0 | 135072 | false |
(2 rows)

**Records.** [README](../../experiments/case5-verified-view/README.md), [analysis](../../experiments/case5-verified-view/analysis.md), [census 1802](../../experiments/case5-verified-view/census1802-analysis.md), [census 1502](../../experiments/case5-verified-view/census1502-analysis.md), [mount](../../experiments/case5-verified-view/mount/analysis.md), [tstamp](../../experiments/case5-verified-view/tstamp/analysis.md), [view-20261123](../../experiments/case5-verified-view/view-20261123/analysis.md), [view-selection-20261128](../../experiments/case5-verified-view/view-selection-20261128/analysis.md), [post718-20261128](../../experiments/case5-verified-view/post718-20261128/analysis.md), [reproducers-will-20261124](../../experiments/case5-verified-view/reproducers-will-20261124/analysis.md), [gvisor-vm-20261124](../../experiments/case5-verified-view/gvisor-vm-20261124/analysis.md), [gvisor-20261127](../../experiments/case5-verified-view/gvisor-20261127/analysis.md).

**Reproduce.** From the case README:

```sh
python3 -m tools.eval.views --selftest-group mount --selftest-case mntns_unbindable_test --arm aot-census-view --guest-memory-mib 4096 --view-package /workspaces/store/trees/edit-loop-native/raw/case5-mount-20261130/view-clone-mnt-imports --run case5-mount-example
```

### A5. Upstream fixes published to one workload

**Problem.** An upstream fix dated after the frozen kernel's tag reaches a machine only through a new kernel; the fixed workload's neighbours would be changed too.

**Change and scope.** One complete upstream function published for the cgroup of the affected workload, image function before and after: `ext4_block_write_begin` (upstream `a11dedb18c`, libMicro pwrite) and `udp_lib_hash4` (upstream `5fd0783b99`, UDP reconnect benchmark). For `__release_sock` (upstream `c4e4056b21`) the producer and the Neper build ran and no guest comparison was launched.

**Setup.** One KVM boot of 4 vCPUs, 2 GiB; three 30 s windows image, fixed, image; network neighbours (nginx, Redis) at root.

ext4 cached overwrite, cohort 2998:

|Metric|Image before|Scoped fixed|Image after|
|---|---:|---:|---:|
|libMicro median of invocation medians,usecs/call|0.253|0.263|0.253|
|Fully contained official invocations|9075|9942|9680|
|Minimum invocation median,usecs/call|-5.055|-2.388|-5.683|
|Maximum invocation median,usecs/call|0.793|0.573|0.563|

|Service|Before req/s|Fixed-window req/s|After req/s|Before p99 ms|Fixed p99 ms|After p99 ms|
|---|---:|---:|---:|---:|---:|---:|
|http/selected|774.313336|785.121934|790.363398|15.752054|15.350876|15.945498|
|http/peer|782.737416|792.700718|783.136524|15.644802|15.356816|16.416007|
|redis/selected|787.885465|840.644037|820.013845|18.808747|16.056220|17.951860|
|redis-get/selected|780.564539|829.559649|821.297122|18.561082|16.530530|17.668794|

| job | stage | returncode | segment | application | value | unit | note |
|---|---|---|---|---|---|---|---|
| host | component-dry-run | 0 |  | ext4 | 1 | requested-root | complete stable function versus frozen headers;no guest |
| host | guest-launch-dry-run | 0 |  | libMicro | 3 | planned-windows | 4vCPU2GiB snapshot ext4;official CLI;complete invocation assignment |
| 2985 | official-libMicro-build | 0 |  | pwrite | 1 | static-binary | pinned f5dbb6e036398048f079c989e214a6d72aaa9aba;Linux make target |
| 2986 | component-producer | 0 |  | ext4_block_write_begin | 1 | entry | stable a11dedb18cd0;package present;no image rebuild |
| 2988 | finite-preflight | 0 | 0 | libMicro | 0.273 | usecs/call | 1177contained invocations;folioorderunknown PROC_PAGE_MONITOR absent |
| 2988 | finite-preflight | 0 | 1 | libMicro | 0.273 | usecs/call | 994contained invocations;1trusted pubrestore1/1;update0 |
| 2988 | finite-preflight | 0 | 2 | libMicro | 0.273 | usecs/call | 1043contained invocations;update0 detach0;negative per-invocation medians retained |
| 2996 | finite-preflight | 1 | all3 | libMicro |  |  | observerEINVAL anddriverNameError target;fixed4efe8368c1;raw retained |
| 2998 | application-window | 0 | 0 | libMicro | 0.253 | usecs/call | variant=image;contained=9075;min=-5.055;max=0.793 |
| 2998 | application-window | 0 | 1 | libMicro | 0.263 | usecs/call | variant=upstream;contained=9942;min=-2.388;max=0.573 |
| 2998 | application-window | 0 | 2 | libMicro | 0.253 | usecs/call | variant=image;contained=9680;min=-5.683;max=0.563 |
| 2998 | application-window | 0 | 0 | http/selected | 774.3133364492439 | requests/s | p99_ms=15.752054;variant=image;hostloadmax=9.27;vcpu_wait_ms=22159.198173 |
| 2998 | application-window | 0 | 0 | http/peer | 782.7374162655548 | requests/s | p99_ms=15.644802;variant=image;hostloadmax=9.27;vcpu_wait_ms=22159.198173 |
| 2998 | application-window | 0 | 0 | redis/selected | 787.8854650421893 | requests/s | p99_ms=18.808747;variant=image;hostloadmax=9.27;vcpu_wait_ms=22159.198173 |
| 2998 | application-window | 0 | 0 | redis-get/selected | 780.5645385351571 | requests/s | p99_ms=18.561082;variant=image;hostloadmax=9.27;vcpu_wait_ms=22159.198173 |
| 2998 | application-window | 0 | 1 | http/selected | 785.1219342673276 | requests/s | p99_ms=15.350876;variant=upstream;hostloadmax=8.72;vcpu_wait_ms=21192.529897 |
| 2998 | application-window | 0 | 1 | http/peer | 792.7007180349192 | requests/s | p99_ms=15.356816;variant=upstream;hostloadmax=8.72;vcpu_wait_ms=21192.529897 |
| 2998 | application-window | 0 | 1 | redis/selected | 840.6440373752782 | requests/s | p99_ms=16.05622;variant=upstream;hostloadmax=8.72;vcpu_wait_ms=21192.529897 |
| 2998 | application-window | 0 | 1 | redis-get/selected | 829.5596487812676 | requests/s | p99_ms=16.53053;variant=upstream;hostloadmax=8.72;vcpu_wait_ms=21192.529897 |
| 2998 | application-window | 0 | 2 | http/selected | 790.3633980261485 | requests/s | p99_ms=15.945498;variant=image;hostloadmax=9.77;vcpu_wait_ms=21708.660108 |
| 2998 | application-window | 0 | 2 | http/peer | 783.1365236808402 | requests/s | p99_ms=16.416007;variant=image;hostloadmax=9.77;vcpu_wait_ms=21708.660108 |
| 2998 | application-window | 0 | 2 | redis/selected | 820.0138451064322 | requests/s | p99_ms=17.95186;variant=image;hostloadmax=9.77;vcpu_wait_ms=21708.660108 |
| 2998 | application-window | 0 | 2 | redis-get/selected | 821.2971218593374 | requests/s | p99_ms=17.668794;variant=image;hostloadmax=9.77;vcpu_wait_ms=21708.660108 |
| 2998 | whole-cohort | 0 | all3 | libMicro | 28971 | invocations | 225negative timer-adjusted medians;268outside+6crossing separately retained;errors0;folioorderunknown tracefsEINVAL@define |
| 2998 | publication | 0 | all3 | ext4 | 1 | trusted-entry | 0verified;publishrestore1/1;2updates0;detach0;durations0.575652/0.091762ms |
(25 rows listed; 1 rows with returncode 0 and no measured value are in the CSV)

UDP reconnect, cohort 3015:

|Metric|Image before|Scoped fixed|Image after|
|---|---:|---:|---:|
|Median official reported send-attempt pps|123555|608958.5|171212|
|Fully contained invocations|13|72|24|
|Minimum invocation reported pps|62240|423508|124748|
|Maximum invocation reported pps|225237|744115|210448|

|Service|Before req/s|Fixed-window req/s|After req/s|Before p99 ms|Fixed p99 ms|After p99 ms|
|---|---:|---:|---:|---:|---:|---:|
|http/selected|754.539539|909.522197|943.752889|18.683994|14.950468|13.027698|
|http/peer|833.765521|913.921499|974.132894|17.597733|14.797125|12.602899|
|redis/selected|536.458719|893.691379|929.286220|33.019201|20.934891|20.393280|
|redis-get/selected|544.632562|887.692332|937.045615|32.308106|20.723107|19.893010|

| job | stage | returncode | segment | application | value | unit | note |
|---|---|---|---|---|---|---|---|
| 3008 | official-benchmark-build | 0 |  | udp-hash4 | 1 | static-binary | author original C only;pinnedeb25ff37449b900473f2c1562e5271ccf4ae9f9f |
| 3009 | component-producer | 0 |  | udp_lib_hash4 | 1 | entry | upstream5fd0783b99d4;package present;frozenNativeABI |
| host | preflight-dry-run | 0 |  | udp-hash4 | 3 | planned-windows | actual adapter review confirmed;scope andpublicationboth/udp-hash4 |
| 3012 | finite-preflight | 0 | 0 | udp-hash4 | 205673.5 | reported-send-attempt-pps | contained=2 |
| 3012 | finite-preflight | 0 | 1 | udp-hash4 | 668581.0 | reported-send-attempt-pps | contained=6 |
| 3012 | finite-preflight | 0 | 2 | udp-hash4 | 201920.0 | reported-send-attempt-pps | contained=2 |
| 3012 | preflight-neighbour | 0 | 0 | http/selected | 1060.8309323224603 | requests/s | p99_ms=11.410576 |
| 3012 | preflight-neighbour | 0 | 0 | http/peer | 1046.2590788564926 | requests/s | p99_ms=12.003047 |
| 3012 | preflight-neighbour | 0 | 0 | redis/selected | 1178.1343527235017 | requests/s | p99_ms=11.366634 |
| 3012 | preflight-neighbour | 0 | 0 | redis-get/selected | 1182.505908763292 | requests/s | p99_ms=11.60415 |
| 3012 | preflight-neighbour | 0 | 1 | http/selected | 858.2350700487442 | requests/s | p99_ms=14.495519 |
| 3012 | preflight-neighbour | 0 | 1 | http/peer | 966.6729784674301 | requests/s | p99_ms=12.969107 |
| 3012 | preflight-neighbour | 0 | 1 | redis/selected | 821.7801606658243 | requests/s | p99_ms=19.42129 |
| 3012 | preflight-neighbour | 0 | 1 | redis-get/selected | 836.9182162570368 | requests/s | p99_ms=19.559103 |
| 3012 | preflight-neighbour | 0 | 2 | http/selected | 897.6275438488562 | requests/s | p99_ms=12.860245 |
| 3012 | preflight-neighbour | 0 | 2 | http/peer | 865.7762439058323 | requests/s | p99_ms=12.711642 |
| 3012 | preflight-neighbour | 0 | 2 | redis/selected | 977.9796868869394 | requests/s | p99_ms=16.235104 |
| 3012 | preflight-neighbour | 0 | 2 | redis-get/selected | 978.7035800674627 | requests/s | p99_ms=15.423997 |
| 3015 | application-window | 0 | 0 | udp-hash4 | 123555.0 | reported-send-attempt-pps | contained=13;min=62240.0;max=225237.0 |
| 3015 | application-window | 0 | 1 | udp-hash4 | 608958.5 | reported-send-attempt-pps | contained=72;min=423508.0;max=744115.0 |
| 3015 | application-window | 0 | 2 | udp-hash4 | 171212.0 | reported-send-attempt-pps | contained=24;min=124748.0;max=210448.0 |
| 3015 | neighbour-window | 0 | 0 | http/selected | 754.5395392202566 | requests/s | p99_ms=18.683994;hostloadmax=8.41;vcpu_wait_ms=44022.542986 |
| 3015 | neighbour-window | 0 | 0 | http/peer | 833.7655208512239 | requests/s | p99_ms=17.597733;hostloadmax=8.41;vcpu_wait_ms=44022.542986 |
| 3015 | neighbour-window | 0 | 0 | redis/selected | 536.4587187476998 | requests/s | p99_ms=33.019201;hostloadmax=8.41;vcpu_wait_ms=44022.542986 |
| 3015 | neighbour-window | 0 | 0 | redis-get/selected | 544.6325620956727 | requests/s | p99_ms=32.308106;hostloadmax=8.41;vcpu_wait_ms=44022.542986 |
| 3015 | neighbour-window | 0 | 1 | http/selected | 909.5221973854852 | requests/s | p99_ms=14.950468;hostloadmax=8.61;vcpu_wait_ms=19023.994218 |
| 3015 | neighbour-window | 0 | 1 | http/peer | 913.9214985967305 | requests/s | p99_ms=14.797125;hostloadmax=8.61;vcpu_wait_ms=19023.994218 |
| 3015 | neighbour-window | 0 | 1 | redis/selected | 893.691378632898 | requests/s | p99_ms=20.934891;hostloadmax=8.61;vcpu_wait_ms=19023.994218 |
| 3015 | neighbour-window | 0 | 1 | redis-get/selected | 887.6923315266545 | requests/s | p99_ms=20.723107;hostloadmax=8.61;vcpu_wait_ms=19023.994218 |
| 3015 | neighbour-window | 0 | 2 | http/selected | 943.7528891737078 | requests/s | p99_ms=13.027698;hostloadmax=8.0;vcpu_wait_ms=20422.554846 |
| 3015 | neighbour-window | 0 | 2 | http/peer | 974.1328943854032 | requests/s | p99_ms=12.602899;hostloadmax=8.0;vcpu_wait_ms=20422.554846 |
| 3015 | neighbour-window | 0 | 2 | redis/selected | 929.2862200252814 | requests/s | p99_ms=20.39328;hostloadmax=8.0;vcpu_wait_ms=20422.554846 |
| 3015 | neighbour-window | 0 | 2 | redis-get/selected | 937.045615295801 | requests/s | p99_ms=19.89301;hostloadmax=8.0;vcpu_wait_ms=20422.554846 |
| 3015 | whole-cohort | 0 | all3 | udp-hash4 | 113 | invocations | allrc0/stderr0;109contained+4partial;1trusted0verified;pubrestore1/1/errors0;updates3.165147/1.137474ms;detach0 |
(34 rows)

`__release_sock` backlog repair, jobs 2976 and 2977:

| job | stage | returncode | application | segment | throughput | p99_ms | note |
|---|---|---|---|---|---|---|---|
| 2976 | component-preparation | 0 |  |  |  |  | one __release_sock entry;no guest run |
| 2977 | official-workload-preparation | 0 | neper |  |  |  | official tcp_stream static build;getaddrinfo static-link warning retained |
(2 rows)

**Records.** [ext4-overwrite-regression-20261130](../../experiments/usecases/uc1-specialized/ext4-overwrite-regression-20261130/analysis.md), [udp-reconnect-regression-20261130](../../experiments/usecases/uc1-specialized/udp-reconnect-regression-20261130/analysis.md), [backlog-regression-20261130](../../experiments/usecases/uc1-specialized/backlog-regression-20261130/analysis.md).

**Reproduce.** Committed: `ext4_block_write_begin.c`, `udp_lib_hash4.c`, `__release_sock.c`, each folder's `config.json`; producer `tools/eval/composition/source.py --source <file>.c --recipe <.o.cmd> --function <root>` (lines in each analysis), driver `tools/eval/workloads/network.py`.

### A6. Process-scoped sparse readahead (E4)

**Problem.** Readahead behaviour is per device or per file system in a stock kernel; one process with a strided cold read pattern cannot get another policy while its peer reads an unselected file.

**Change and scope.** A verified process-scoped sparse-readahead version for the selected process; the peer tenant reads an unselected file.

**Setup.** fio cold strided read, five observations per row, stock default, stock readahead-zero and support-kernel arms.

| Kernel / policy | Process elapsed median [min,max], s | Fio read runtime median, s | Device reads median |512-byte sectors median |
|---|---:|---:|---:|---:|
| Stock default |26.136 [12.779,39.541] |25.464 |4098 |32808 |
| Stock readahead-zero |33.716 [13.461,45.816] |32.990 |4098 |32784 |
| Support default |20.063 [12.929,36.479] |19.652 |4098 |32808 |
| Support readahead-zero |22.019 [8.902,61.834] |21.682 |4098 |32784 |
| Support scoped policy |6.557 [1.423,16.753] |6.305 |4096 |32768 |

| Scoped elapsed / control elapsed | Selected median [min,max] | Selected faster | Peer median [min,max] | Peer faster |
|---|---:|---:|---:|---:|
| Stock default |0.269461 [0.035995,1.310979] |4/5 |0.871321 [0.587190,2.061626] |3/5 |
| Stock readahead-zero |0.296664 [0.031065,0.447490] |5/5 |1.146537 [0.507441,1.394192] |2/5 |
| Support default |0.326845 [0.064374,0.756983] |5/5 |1.050647 [0.728686,2.982563] |2/5 |

| kernel | mode | tenant | n | elapsed_median_s | elapsed_min_s | elapsed_max_s | fio_runtime_median_s | read_ios_median | read_sectors_median | fio_error_sum | child_status_sum |
|---|---|---|---|---|---|---|---|---|---|---|---|
| stock | default | a | 5 | 26.135753989 | 12.779105887 | 39.541240926 | 25.464 | 4098 | 32808 | 0 | 0 |
| stock | default | b | 5 | 26.963150067 | 12.895153364 | 39.645251613 | 26.36 | 4097 | 33088 | 0 | 0 |
| stock | ra0 | a | 5 | 33.716367912 | 13.461296137 | 45.815832268 | 32.99 | 4098 | 32784 | 0 | 0 |
| stock | ra0 | b | 5 | 33.892342713 | 13.852664072 | 45.875876148 | 33.174 | 4097 | 33088 | 0 | 0 |
| support | default | a | 5 | 20.062648609 | 12.928717926 | 36.479479628 | 19.652 | 4098 | 32808 | 0 | 0 |
| support | default | b | 5 | 20.046619309 | 13.028671389 | 36.483464339 | 19.741 | 4097 | 33088 | 0 | 0 |
| support | ra0 | a | 5 | 22.019437369 | 8.901985947 | 61.833912199 | 21.682 | 4098 | 32784 | 0 | 0 |
| support | ra0 | b | 5 | 22.147441768 | 9.077970962 | 62.36116869 | 21.833 | 4097 | 33088 | 0 | 0 |
| support | scoped | a | 5 | 6.557381178 | 1.423281309 | 16.753141354 | 6.305 | 4096 | 32768 | 0 | 0 |
| support | scoped | b | 5 | 23.279280382 | 19.313270078 | 38.85883703 | 23.03 | 4095 | 33072 | 0 | 0 |
(10 rows)

**Records.** [analysis](../../experiments/usecases/uc1-specialized/e4-policy/analysis.md), [results.csv](../../experiments/usecases/uc1-specialized/e4-policy/results.csv), [paired.csv](../../experiments/usecases/uc1-specialized/e4-policy/paired.csv), [admission.csv](../../experiments/usecases/uc1-specialized/e4-policy/admission.csv), [summary.csv](../../experiments/usecases/uc1-specialized/e4-policy/summary.csv).

**Reproduce.** Setup and commands in the analysis ("Setup" and "Engagement and admission" sections).

### A7. Block index lookup completion routes

**Problem.** A five-level index lookup on a dedicated disk returns every intermediate node to user space; a stock kernel cannot complete the lookup inside the block completion path for one process only.

**Change and scope.** A version of the block completion function that finishes the lookup for the process using its dedicated data disk; other disks keep the image function. Routes recorded: virtio completion, dedicated disk object, io_uring task work.

**Setup.** Existing Native image and virtio block device; fixed 4096-byte-node, 16-way, five-level index with 2,097,152 keys; four workers; byte-for-byte oracle.

| function | native_entry_hit | task | pid | tgid | preempt_count | in_task | request_sector | request_bytes | request_flags | lookups | reads | value_mismatches | error |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| virtblk_done | True | swapper/1 | 0 | 0 | 65537 | False |  |  |  | 64 | 320 | 0 | 0 |
| virtblk_request_done | True | swapper/3 | 0 | 0 | 65538 | False | 559248 | 4096 | 2048 | 64 | 320 | 0 | 0 |
| blk_mq_end_request | True | swapper/0 | 0 | 0 | 65538 | False | 559264 | 4096 | 2048 | 64 | 320 | 0 | 0 |
(3 rows)

| Step | Result |
|---|---|
| Workload source and fixed inputs | Host control 1992 rc0; 4096 oracle + 4096 plain lookups, zero value mismatches |
| Completion entry and context | Guest 1993 rc0; all three Native entries observed in hard IRQ on idle tasks |
| Changed component and ordinary/site admission | Not produced; originating-process scope remains unresolved |
| Five-pair throughput/p99 cohort | Not measured |

| Native function | Current task | PID/TGID | Preemption count | Request sector / bytes |
|---|---|---|---|---|
| virtblk_done | swapper/1 | 0 / 0 | 65537 | First argument is virtqueue |
| virtblk_request_done | swapper/3 | 0 / 0 | 65538 | 559248 / 4096 |
| blk_mq_end_request | swapper/0 | 0 / 0 | 65538 | 559264 / 4096 |

**Records.** [analysis](../../experiments/usecases/uc1-specialized/block-index-20261127/analysis.md), [entry-summary.csv](../../experiments/usecases/uc1-specialized/block-index-20261127/entry-summary.csv), [object-route/queues.csv](../../experiments/usecases/uc1-specialized/block-index-20261127/object-route/queues.csv), [io-uring-route/syscalls.csv](../../experiments/usecases/uc1-specialized/block-index-20261127/io-uring-route/syscalls.csv).

**Reproduce.** The userspace reader and `kernel_rule.c` are described in the analysis; the Native completion entry observation uses the finite debugger observer named there.

### A8. Per-file ext4 block-allocation policy (mballoc)

**Problem.** The ext4 multi-block allocator applies one policy to every file; database relation files and log files on one disk cannot get different allocation windows in a stock kernel.

**Change and scope.** A policy version of one `mballoc` function selected per project-marked file, applied to the PostgreSQL arm on a project-marked disk.

**Setup.** PostgreSQL cohort jobs 2017 and the runner-fix cohort 2261, pairs of original and r4 versions.

| pair | scan_ms_original | scan_ms_r4 | scan_ms_benefit | tps_original | tps_r4 | tps_benefit |
|---|---|---|---|---|---|---|
| 00 | 2052.695 | 1883.595 | 169.10000000000014 | 263.88021 | 750.722271 | 486.842061 |
| 01 | 1990.77 | 2083.877 | -93.10699999999997 | 1039.715868 | 796.296921 | -243.418947 |
| 02 | 1881.735 | 3891.425 | -2009.6900000000003 | 463.118312 | 993.734454 | 530.6161420000001 |
| 03 | 1886.225 | 1889.547 | -3.3220000000001164 | 754.159245 | 736.126492 | -18.03275300000007 |
| 04 | 1871.028 | 2855.345 | -984.3169999999998 | 397.763202 | 343.566476 | -54.196725999999956 |
(5 rows)

| pair | arm | runner_rc | measure_rc | disk_unmount_rc | scan_ms | heap_bytes | memtotal_kib | tps | pg_failures | host_load1_max | host_runqueue_wait_ms | returncodes | phase_integrity_codes | publication | active_clients | nginx.requests | nginx.p99 | redis.set | redis.set.p99 | redis.get | redis.get.p99 | postgres.transactions | postgres.latency | postgres.p99 | original_outcomes_passed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 00 | original | 0 | 0 | 0  | 2052.695 | 2685902848.0 | 2039824.0 | 263.88021 | 0.0 | 25.53 | 76330.014735 | {"launch.rc": "0", "database-scan.rc": "0", "database-integrity.rc": "0", "nginx.worker-rc": "0", "nginx.client-rc": "0", "redis.worker-rc": "0", "redis.client-rc": "0", "database.worker-rc": "0", "database.client-rc": "0"} | {"midrun": "0", "after-withdraw": "0", "before-publication": "0"} |  | {"clients-started": {"nginx": true, "redis": true, "database": true}, "midrun": {"nginx": true, "redis": true, "database": true}, "after-withdraw": {"nginx": true, "redis": true, "database": true}} | 17600.36 | 67.43 | 11772.88 | 20.031 | 16891.32 | 12.951 | 263.88021 | 60.634 | 1029.778 | True |
| 00 | r4 | 0 | 0 | 0  | 1883.595 | 2685902848.0 | 2039824.0 | 750.722271 | 0.0 | 18.69 | 3134.40854 | {"launch.rc": "0", "database-scan.rc": "0", "database-integrity.rc": "0", "nginx.worker-rc": "0", "nginx.client-rc": "0", "redis.worker-rc": "0", "redis.client-rc": "0", "database.worker-rc": "0", "database.client-rc": "0"} | {"midrun": "0", "after-withdraw": "0", "published": "0", "before-withdraw": "0", "before-publication": "0"} | {"returncode": 0, "loaded_programs": {"verified": 0, "trusted": 1}, "publication_attempted": true, "linked_entries": 1, "restored_entries": 1, "linked_operations": 0, "restored_operations": 0, "publication_error": 0, "restoration_error": 0, "pipeline_bugs": 0} | {"clients-started": {"nginx": true, "redis": true, "database": true}, "midrun": {"nginx": true, "redis": true, "database": true}, "after-withdraw": {"nginx": true, "redis": true, "database": true}} | 16044.21 | 8.09 | 16695.61 | 14.687 | 20364.53 | 6.959 | 750.722271 | 21.313 | 59.879 | True |
| 01 | original | 0 | 0 | 0  | 1990.77 | 2685902848.0 | 2039824.0 | 1039.715868 | 0.0 | 25.52 | 964.52005 | {"launch.rc": "0", "database-scan.rc": "0", "database-integrity.rc": "0", "nginx.worker-rc": "0", "nginx.client-rc": "0", "redis.worker-rc": "0", "redis.client-rc": "0", "database.worker-rc": "0", "database.client-rc": "0"} | {"midrun": "0", "after-withdraw": "0", "before-publication": "0"} |  | {"clients-started": {"nginx": true, "redis": true, "database": true}, "midrun": {"nginx": true, "redis": true, "database": true}, "after-withdraw": {"nginx": true, "redis": true, "database": true}} | 19144.08 | 7.14 | 11562.7 | 13.287 | 27534.55 | 4.671 | 1039.715868 | 15.389 | 51.021 | True |
| 01 | r4 | 0 | 0 | 0  | 2083.877 | 2685902848.0 | 2039824.0 | 796.296921 | 0.0 | 20.98 | 5301.091257 | {"launch.rc": "0", "database-scan.rc": "0", "database-integrity.rc": "0", "nginx.worker-rc": "0", "nginx.client-rc": "0", "redis.worker-rc": "0", "redis.client-rc": "0", "database.worker-rc": "0", "database.client-rc": "0"} | {"midrun": "0", "after-withdraw": "0", "published": "0", "before-withdraw": "0", "before-publication": "0"} | {"returncode": 0, "loaded_programs": {"verified": 0, "trusted": 1}, "publication_attempted": true, "linked_entries": 1, "restored_entries": 1, "linked_operations": 0, "restored_operations": 0, "publication_error": 0, "restoration_error": 0, "pipeline_bugs": 0} | {"clients-started": {"nginx": true, "redis": true, "database": true}, "midrun": {"nginx": true, "redis": true, "database": true}, "after-withdraw": {"nginx": true, "redis": true, "database": true}} | 15992.45 | 8.84 | 15708.45 | 14.167 | 19469.65 | 7.183 | 796.296921 | 20.093 | 296.327 | True |
| 02 | original | 0 | 0 | 0  | 1881.735 | 2685902848.0 | 2039824.0 | 463.118312 | 0.0 | 11.32 | 645.78817 | {"launch.rc": "0", "database-scan.rc": "0", "database-integrity.rc": "0", "nginx.worker-rc": "0", "nginx.client-rc": "0", "redis.worker-rc": "0", "redis.client-rc": "0", "database.worker-rc": "0", "database.client-rc": "0"} | {"midrun": "0", "after-withdraw": "0", "before-publication": "0"} |  | {"clients-started": {"nginx": true, "redis": true, "database": true}, "midrun": {"nginx": true, "redis": true, "database": true}, "after-withdraw": {"nginx": true, "redis": true, "database": true}} | 15313.46 | 27.92 | 16137.1 | 16.911 | 18831.33 | 8.983 | 463.118312 | 34.548 | 659.957 | True |
| 02 | r4 | 0 | 0 | 0  | 3891.425 | 2685902848.0 | 2039824.0 | 993.734454 | 0.0 | 17.08 | 430.37442 | {"launch.rc": "0", "database-scan.rc": "0", "database-integrity.rc": "0", "nginx.worker-rc": "0", "nginx.client-rc": "0", "redis.worker-rc": "0", "redis.client-rc": "0", "database.worker-rc": "0", "database.client-rc": "0"} | {"midrun": "0", "after-withdraw": "0", "published": "0", "before-withdraw": "0", "before-publication": "0"} | {"returncode": 0, "loaded_programs": {"verified": 0, "trusted": 1}, "publication_attempted": true, "linked_entries": 1, "restored_entries": 1, "linked_operations": 0, "restored_operations": 0, "publication_error": 0, "restoration_error": 0, "pipeline_bugs": 0} | {"clients-started": {"nginx": true, "redis": true, "database": true}, "midrun": {"nginx": true, "redis": true, "database": true}, "after-withdraw": {"nginx": true, "redis": true, "database": true}} | 16832.06 | 7.77 | 13122.5 | 15.159 | 23345.94 | 5.183 | 993.734454 | 16.101 | 32.882 | True |
| 03 | original | 0 | 0 | 0  | 1886.225 | 2685902848.0 | 2039824.0 | 754.159245 | 0.0 | 19.24 | 212.09572 | {"launch.rc": "0", "database-scan.rc": "0", "database-integrity.rc": "0", "nginx.worker-rc": "0", "nginx.client-rc": "0", "redis.worker-rc": "0", "redis.client-rc": "0", "database.worker-rc": "0", "database.client-rc": "0"} | {"midrun": "0", "after-withdraw": "0", "before-publication": "0"} |  | {"clients-started": {"nginx": true, "redis": true, "database": true}, "midrun": {"nginx": true, "redis": true, "database": true}, "after-withdraw": {"nginx": true, "redis": true, "database": true}} | 18823.96 | 7.46 | 13953.23 | 13.519 | 22056.07 | 4.431 | 754.159245 | 21.216 | 331.365 | True |
| 03 | r4 | 0 | 0 | 0  | 1889.547 | 2685902848.0 | 2039824.0 | 736.126492 | 0.0 | 14.74 | 234.33685 | {"launch.rc": "0", "database-scan.rc": "0", "database-integrity.rc": "0", "nginx.worker-rc": "0", "nginx.client-rc": "0", "redis.worker-rc": "0", "redis.client-rc": "0", "database.worker-rc": "0", "database.client-rc": "0"} | {"midrun": "0", "after-withdraw": "0", "published": "0", "before-withdraw": "0", "before-publication": "0"} | {"returncode": 0, "loaded_programs": {"verified": 0, "trusted": 1}, "publication_attempted": true, "linked_entries": 1, "restored_entries": 1, "linked_operations": 0, "restored_operations": 0, "publication_error": 0, "restoration_error": 0, "pipeline_bugs": 0} | {"clients-started": {"nginx": true, "redis": true, "database": true}, "midrun": {"nginx": true, "redis": true, "database": true}, "after-withdraw": {"nginx": true, "redis": true, "database": true}} | 19491.79 | 6.8 | 13664.0 | 12.943 | 21932.23 | 4.783 | 736.126492 | 21.735 | 310.851 | True |
| 04 | original | 0 | 0 | 0  | 1871.028 | 2685902848.0 | 2039824.0 | 397.763202 | 0.0 | 15.01 | 558.61435 | {"launch.rc": "0", "database-scan.rc": "0", "database-integrity.rc": "0", "nginx.worker-rc": "0", "nginx.client-rc": "0", "redis.worker-rc": "0", "redis.client-rc": "0", "database.worker-rc": "0", "database.client-rc": "0"} | {"midrun": "0", "after-withdraw": "0", "before-publication": "0"} |  | {"clients-started": {"nginx": true, "redis": true, "database": true}, "midrun": {"nginx": true, "redis": true, "database": true}, "after-withdraw": {"nginx": true, "redis": true, "database": true}} | 20038.03 | 6.78 | 16153.0 | 12.023 | 18564.93 | 6.479 | 397.763202 | 40.225 | 606.871 | True |
| 04 | r4 | 0 | 0 | 0  | 2855.345 | 2685902848.0 | 2039824.0 | 343.566476 | 0.0 | 17.9 | 157228.776976 | {"launch.rc": "0", "database-scan.rc": "0", "database-integrity.rc": "0", "nginx.worker-rc": "0", "nginx.client-rc": "0", "redis.worker-rc": "0", "redis.client-rc": "0", "database.worker-rc": "0", "database.client-rc": "0"} | {"midrun": "0", "after-withdraw": "0", "published": "0", "before-withdraw": "0", "before-publication": "0"} | {"returncode": 0, "loaded_programs": {"verified": 0, "trusted": 1}, "publication_attempted": true, "linked_entries": 1, "restored_entries": 1, "linked_operations": 0, "restored_operations": 0, "publication_error": 0, "restoration_error": 0, "pipeline_bugs": 0} | {"clients-started": {"nginx": true, "redis": true, "database": true}, "midrun": {"nginx": true, "redis": true, "database": true}, "after-withdraw": {"nginx": true, "redis": true, "database": true}} | 12409.67 | 19.74 | 7704.87 | 22.783 | 13373.45 | 8.647 | 343.566476 | 46.57 | 819.544 | True |
(10 rows)

Earlier cohort (pairs):

| pair | original_scan_ms | r4_scan_ms | scan_benefit_ms | original_tps | r4_tps | tps_benefit |
|---|---|---|---|---|---|---|
| 00 | 1882.502 | 1978.911 | -96.409 | 390.726374 | 459.457596 | 68.731222 |
| 01 | 1907.081 | 1837.516 | 69.565 | 84.583208 | 271.546134 | 186.962926 |
(2 rows)

Versions:

| version | definition | producer_job | replay_job | review_job | original_normal | normal_verdict | first_error | site_verdict | site_pending | published | decision | package |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mballoc-projid-window | ext4_mb_normalize_request.c | 1536 | 1538 | 1539 | rejected | rejected | insn 6 R5 invalid mem access 'ptr_or_null_' (ac->ac_sb; same as original) | rejected |  | false | trusted tier only | raw/mballoc-policy-20261124/package |
| mballoc-projid-window-r2 | ext4_mb_normalize_request-r2.c | 1542 | 1544 | 1567 | rejected | rejected | insn 176 R6 invalid mem access 'ptr_or_null_' (ac->ac_inode reloaded in inlined ext4_mb_pa_adjust_overlap) | rejected |  | false | superseded by r3 | raw/mballoc-policy-r2-20261124/package |
| mballoc-projid-window-r3 | ext4_mb_normalize_request-r3.c | 1564 | 1566 | 1571 | rejected | verified | none (2931 insns processed) | open | 358 (308 coverage; 43 site; 6 write_set; 1 original_verifier) | false | superseded by r4 inode flags; retained1600 project-feature mount refusal (CONFIG_QUOTA=n) | raw/mballoc-policy-r3-20261124/package |
| mballoc-policy-r4 | ext4_mb_normalize_request-r4.c | 1607 | 2261 (embedded load) |  | unrecorded | rejected | R12 ptr_inode invalid negative access off=-144; verified_error=-13 | unrecorded (report only) |  | true | scan/TPS WITHDRAW (2261); observed 2 fewer extents per matched1GiB file; trusted only | raw/mballoc-policy-r4-20261125/package |
(4 rows)

**Records.** [analysis](../../experiments/usecases/mballoc-policy-20261124/analysis.md), [pg-cohort-runnerfix-2261](../../experiments/usecases/mballoc-policy-20261124/pg-cohort-runnerfix-2261/), [pg-cohort-2017](../../experiments/usecases/mballoc-policy-20261124/pg-cohort-2017/), [pg-cohort-pairs.csv](../../experiments/usecases/mballoc-policy-20261124/pg-cohort-pairs.csv), [versions.csv](../../experiments/usecases/mballoc-policy-20261124/versions.csv).

**Reproduce.** Driver `tools/eval/composition/mballoc.py` (committed); jobs and wrapper in the analysis ("PostgreSQL arm on the project-marked disk").

### A9. Path lookup policy, agent workspaces and a Bazel action sandbox

**Problem.** A path-view policy (`namei_ext`) needed new hooks in a modified kernel; build sandboxes use OverlayFS or symlink forests.

**Change and scope.** A new version of the unmodified path-lookup function, applied to the agent's workspace; the Bazel action sandbox runs eBPFOS against OverlayFS.

**Setup.** `namei`: lookup windows (measurement 1561) and agent-workspace cohort 2208 and build 2211; Bazel 6.5.0 action sandbox cohort 2228: ten repetitions, three samples at scales 64/512/2048, 8 GiB/4 vCPU.

Lookup windows (job 1561):

| image | cycle | variant | returncode |
|---|---|---|---|
| native | 0 | image | 1 |
| native | 0 | upstream | 1 |
(2 rows)

Agent workspaces, latency and lifecycle rates:

| 操作 | Native lower reference p50 / p99 | eBPFOS p50 / p99 | namespace/OverlayFS p50 / p99 |
| --- | ---: | ---: | ---: |
| lifecycle | 4.940 / 212.801 | 5.475 / 85.141 | 7.975 / 242.171 |
| stat | 0.670 / 4.170 | 0.860 / 1.252 | 0.790 / 1.581 |
| open | 1.055 / 5.380 | 1.135 / 4.004 | 1.970 / 117.680 |
| access | 0.540 / 3.766 | 0.730 / 1.727 | 0.625 / 1.196 |
| readdir | 2.175 / 47.880 | 2.325 / 75.901 | 4.475 / 83.966 |
| exec | 1558.941 / 5437.736 | 1342.689 / 4122.566 | 1605.548 / 4301.756 |

| 生命周期whole-loop wall-rate | boot数 | 中位 次/秒 |
| --- | ---: | ---: |
| native | 20 | 34101.242 |
| ebpfos | 10 | 46164.739 |
| overlay | 10 | 25940.219 |

Real-task five pairs, job 2211:

| pair | first_condition | ebpfos_seconds | overlay_seconds | delta_ebpfos_minus_overlay_seconds | ratio_ebpfos_over_overlay | required_outcomes_passed | first_arm_slower |
|---|---|---|---|---|---|---|---|
| 0 | ebpfos | 16.066509929 | 6.063161802 | 10.003348127 | 2.6498567007893943 | True | True |
| 1 | overlay | 6.513915198 | 16.860231234 | -10.346316036 | 0.386347915849705 | True | True |
| 2 | ebpfos | 17.488897437 | 6.909884998 | 10.579012439 | 2.530996889537524 | True | True |
| 3 | overlay | 8.19346219 | 14.261697159 | -6.068234969 | 0.5745082158633151 | True | True |
| 4 | ebpfos | 14.276198098 | 8.507362576 | 5.768835522 | 1.6780991723891467 | True | True |
(5 rows)

Bazel action sandbox, cohort 2228:

| Inputs | Metric | eBPFOS median boot median ms | OverlayFS median boot median ms | Median paired difference ms | Median paired relative difference |
|---:|---|---:|---:|---:|---:|
| 64 | setup | 4.483236 | 5.164275 | -1.222597 | -21.177% |
| 64 | action | 120.913488 | 162.892490 | -20.232295 | -12.582% |
| 64 | lifecycle | 5284.854616 | 6864.731622 | -885.152333 | -15.096% |
| 512 | setup | 5.615177 | 8.702068 | -3.503456 | -37.260% |
| 512 | action | 877.265899 | 936.140330 | -97.910606 | -8.697% |
| 512 | lifecycle | 5936.786372 | 6666.813179 | -637.257502 | -10.634% |
| 2048 | setup | 14.909230 | 19.249412 | -3.323967 | -19.009% |
| 2048 | action | 4276.076934 | 3927.095479 | +395.421646 | +10.450% |
| 2048 | lifecycle | 12496.189496 | 10758.232370 | +696.011368 | +5.433% |

| repetition | scale | first_condition | setup_ebpfos_ms | setup_overlay_ms | setup_difference_ms | setup_ratio_ebpfos_over_overlay | setup_relative_difference_percent | action_ebpfos_ms | action_overlay_ms | action_difference_ms | action_ratio_ebpfos_over_overlay | action_relative_difference_percent | lifecycle_ebpfos_ms | lifecycle_overlay_ms | lifecycle_difference_ms | lifecycle_ratio_ebpfos_over_overlay | lifecycle_relative_difference_percent |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 64 | ebpfos | 4.790809 | 10.329836 | -5.539027 | 0.46378364574229447 | -53.621635425770556 | 152.622187 | 342.766504 | -190.144317 | 0.4452657573565006 | -55.47342426434994 | 7862.137668 | 9731.543412 | -1869.4057440000006 | 0.8079024400492496 | -19.209755995075042 |
| 1 | 512 | ebpfos | 5.988926 | 10.470149 | -4.481222999999999 | 0.5720000737334302 | -42.79999262665698 | 1026.598705 | 1167.683828 | -141.08512299999984 | 0.8791752359526557 | -12.082476404734436 | 7086.558062 | 8877.475549 | -1790.9174870000006 | 0.7982627519372061 | -20.173724806279388 |
| 1 | 2048 | ebpfos | 15.640207 | 31.54645 | -15.906243 | 0.495783424125377 | -50.4216575874623 | 6334.472328 | 5463.738168 | 870.73416 | 1.1593660115522577 | 15.936601155225782 | 14236.403884 | 12855.992408 | 1380.4114759999993 | 1.1073749448654777 | 10.737494486547766 |
| 2 | 64 | overlay | 4.873933 | 5.961132 | -1.087199 | 0.8176187006092132 | -18.238129939078686 | 115.21396 | 135.749609 | -20.535648999999992 | 0.8487240652015433 | -15.127593479845672 | 5398.569552 | 6368.448624 | -969.8790719999997 | 0.847705598449058 | -15.229440155094196 |
| 2 | 512 | overlay | 6.273166 | 10.808664 | -4.5354980000000005 | 0.5803831074774829 | -41.961689252251716 | 1494.091071 | 1593.036637 | -98.94556599999987 | 0.9378887065734196 | -6.211129342658042 | 9358.074477 | 12345.052774 | -2986.9782969999997 | 0.758042484573991 | -24.195751542600895 |
| 2 | 2048 | overlay | 16.003491 | 21.219219 | -5.215727999999999 | 0.7541979278313684 | -24.58020721686316 | 7038.74669 | 4628.644888 | 2410.101802 | 1.5206927427611294 | 52.06927427611293 | 17992.420473 | 11091.48323 | 6900.9372429999985 | 1.6221834447113885 | 62.218344471138856 |
| 3 | 64 | ebpfos | 4.476502 | 5.899064 | -1.422562 | 0.758849539520168 | -24.115046047983206 | 91.97643 | 122.47912 | -30.50269 | 0.7509559996838645 | -24.904400031613555 | 4628.619947 | 5111.54252 | -482.92257299999983 | 0.9055231231843495 | -9.447687681565052 |
| 3 | 512 | ebpfos | 4.845291 | 10.010618 | -5.165327 | 0.4840151726896381 | -51.598482731036185 | 680.993831 | 797.393904 | -116.40007300000002 | 0.8540243756365612 | -14.597562436343885 | 5289.149036 | 5964.620684 | -675.4716480000006 | 0.8867536288079572 | -11.324637119204287 |
| 3 | 2048 | ebpfos | 15.237161 | 18.349798 | -3.1126369999999994 | 0.8303721381565072 | -16.962786184349273 | 4362.129182 | 4017.007257 | 345.12192499999946 | 1.08591518583856 | 8.591518583856008 | 18084.535686 | 10424.98151 | 7659.554176 | 1.7347307204960214 | 73.47307204960212 |
| 4 | 64 | overlay | 3.52064 | 4.940945 | -1.420305 | 0.7125438554770394 | -28.745614452296063 | 218.444396 | 176.911495 | 41.53290100000001 | 1.2347665480979628 | 23.476654809796283 | 7331.663153 | 8799.137291 | -1467.4741379999987 | 0.8332252254432975 | -16.677477455670246 |
| 4 | 512 | overlay | 5.920065 | 7.242804 | -1.3227389999999994 | 0.8173719736168479 | -18.262802638315208 | 814.592926 | 824.056983 | -9.464056999999912 | 0.988515288147252 | -1.1484711852748066 | 5425.479263 | 6024.522618 | -599.0433549999998 | 0.9005658384931305 | -9.943416150686943 |
| 4 | 2048 | overlay | 13.371314 | 15.769666 | -2.398352000000001 | 0.8479135829509642 | -15.208641704903583 | 4280.838208 | 3186.071283 | 1094.766925 | 1.343610304904782 | 34.36103049047819 | 11366.964259 | 9305.633888 | 2061.330371 | 1.2215142349043164 | 22.15142349043165 |
| 5 | 64 | ebpfos | 4.317487 | 6.064557 | -1.74707 | 0.7119212499775334 | -28.807875002246657 | 178.631608 | 198.560548 | -19.92894000000001 | 0.8996329321170085 | -10.036706788299158 | 8181.332482 | 7361.01462 | 820.3178619999999 | 1.11144086846006 | 11.144086846006019 |
| 5 | 512 | ebpfos | 6.205095 | 11.638564 | -5.4334690000000005 | 0.533149536317367 | -46.68504636826331 | 1422.962856 | 1311.465617 | 111.49723900000004 | 1.0850172795647146 | 8.501727956471468 | 11051.922848 | 9006.031272 | 2045.891576 | 1.2271690508515924 | 22.716905085159247 |
| 5 | 2048 | ebpfos | 22.235585 | 20.812596 | 1.4229890000000012 | 1.0683715284724693 | 6.837152847246933 | 6499.483601 | 5775.197076 | 724.2865249999995 | 1.1254133002681275 | 12.54133002681274 | 14850.126933 | 16396.885079 | -1546.7581460000001 | 0.9056675619455928 | -9.433243805440714 |
| 6 | 64 | overlay | 4.600597 | 5.387605 | -0.7870080000000002 | 0.853922475756853 | -14.607752424314704 | 111.056846 | 182.29779 | -71.240944 | 0.6092056628881787 | -39.079433711182126 | 4580.800121 | 8163.754774 | -3582.954653 | 0.5611143705086505 | -43.88856294913495 |
| 6 | 512 | overlay | 5.103716 | 9.646866 | -4.543149999999999 | 0.5290543063415623 | -47.09456936584378 | 844.397306 | 1005.928194 | -161.530888 | 0.8394210551374605 | -16.057894486253957 | 5771.56814 | 7949.805128 | -2178.2369879999997 | 0.7260012097242442 | -27.399879027575576 |
| 6 | 2048 | overlay | 24.148406 | 26.27723 | -2.128823999999998 | 0.9189859813991049 | -8.101401860089508 | 2749.323312 | 6092.329605 | -3343.006293 | 0.4512761932223134 | -54.87238067776866 | 9657.077819 | 16567.760395 | -6910.682576000001 | 0.5828837204764512 | -41.711627952354874 |
| 7 | 64 | ebpfos | 4.21894 | 4.211557 | 0.007382999999999917 | 1.0017530333793416 | 0.17530333793416347 | 116.013846 | 924.659967 | -808.646121 | 0.12546649594488174 | -87.45335040551183 | 5171.139679 | 8603.287446 | -3432.1477670000004 | 0.6010655474965284 | -39.893445250347156 |
| 7 | 512 | ebpfos | 4.857654 | 6.551201 | -1.6935469999999997 | 0.741490606073604 | -25.850939392639603 | 1331.627383 | 734.991313 | 596.63607 | 1.8117593493244457 | 81.17593493244458 | 5779.51084 | 5248.892244 | 530.6185960000003 | 1.1010915391922076 | 10.109153919220756 |
| 7 | 2048 | ebpfos | 13.521258 | 20.149026 | -6.627768 | 0.6710626111654231 | -32.893738883457694 | 3350.505361 | 3496.954045 | -146.44868399999996 | 0.9581210727634827 | -4.187892723651733 | 8974.759478 | 9137.150028 | -162.39055000000008 | 0.9822274396827929 | -1.777256031720705 |
| 8 | 64 | overlay | 4.48997 | 4.81588 | -0.32591000000000037 | 0.9323259715773649 | -6.767402842263519 | 125.81313 | 116.562995 | 9.250135 | 1.0793573895385924 | 7.935738953859242 | 4604.893963 | 5180.598024 | -575.7040609999995 | 0.8888730493404521 | -11.112695065954792 |
| 8 | 512 | overlay | 5.310288 | 6.347334 | -1.0370460000000001 | 0.8366170741920939 | -16.338292580790615 | 808.209637 | 1747.403345 | -939.1937079999999 | 0.46252036732824275 | -53.74796326717573 | 6094.061905 | 7309.10374 | -1215.041835 | 0.8337632248464981 | -16.623677515350195 |
| 8 | 2048 | overlay | 13.256005 | 16.791302 | -3.5352970000000017 | 0.7894566484481071 | -21.054335155189282 | 4271.315659 | 3837.1837 | 434.1319589999998 | 1.1131381744897957 | 11.313817448979568 | 9485.992174 | 9868.275148 | -382.28297399999974 | 0.9612614192179799 | -3.873858078202014 |
| 9 | 64 | ebpfos | 3.082996 | 4.440991 | -1.3579950000000003 | 0.694213521261358 | -30.578647873864195 | 109.436135 | 118.667514 | -9.231379000000004 | 0.9222080358066657 | -7.779196419333437 | 4549.036136 | 5349.46173 | -800.4255940000003 | 0.8503726852533254 | -14.962731474667457 |
| 9 | 512 | ebpfos | 6.134671 | 6.801305 | -0.6666340000000002 | 0.9019843985823308 | -9.801560141766913 | 769.476819 | 866.352465 | -96.87564600000007 | 0.8881798691482916 | -11.182013085170833 | 5280.994544 | 5459.362823 | -178.36827900000026 | 0.9673280042409813 | -3.2671995759018677 |
| 9 | 2048 | ebpfos | 12.958176 | 17.688703 | -4.730527 | 0.7325678994101489 | -26.743210058985106 | 4077.77094 | 3721.059606 | 356.7113340000001 | 1.0958628379467028 | 9.586283794670289 | 13625.414733 | 12177.770528 | 1447.6442050000005 | 1.1188759635165955 | 11.887596351659555 |
| 10 | 64 | overlay | 5.050427 | 4.634751 | 0.4156760000000004 | 1.0896868030235067 | 8.968680302350664 | 191.030416 | 148.873485 | 42.156931000000014 | 1.2831728631864836 | 28.31728631864836 | 13102.644601 | 5500.777518 | 7601.867083 | 2.381962287717451 | 138.19622877174507 |
| 10 | 512 | overlay | 5.231581 | 7.75727 | -2.525689 | 0.6744100695218808 | -32.558993047811924 | 910.134491 | 764.201717 | 145.932774 | 1.1909610653230187 | 19.096106532301864 | 6230.509511 | 5245.58649 | 984.9230210000005 | 1.1877622307586813 | 18.77622307586812 |
| 10 | 2048 | overlay | 14.581298 | 15.778125 | -1.196826999999999 | 0.9241464369182016 | -7.585356308179832 | 3487.987998 | 3698.715531 | -210.72753299999977 | 0.9430268342526394 | -5.697316574736058 | 9026.646456 | 9015.035197 | 11.611259000001155 | 1.0012879882048453 | 0.12879882048452923 |
(30 rows)

| repetition | condition | requested | inserted | removed | remaining | pass |
|---|---|---|---|---|---|---|
| 1 | ebpfos | 4096 | 4096 | 4096 | 0 | True |
| 2 | ebpfos | 4096 | 4096 | 4096 | 0 | True |
| 3 | ebpfos | 4096 | 4096 | 4096 | 0 | True |
| 4 | ebpfos | 4096 | 4096 | 4096 | 0 | True |
| 5 | ebpfos | 4096 | 4096 | 4096 | 0 | True |
| 6 | ebpfos | 4096 | 4096 | 4096 | 0 | True |
| 7 | ebpfos | 4096 | 4096 | 4096 | 0 | True |
| 8 | ebpfos | 4096 | 4096 | 4096 | 0 | True |
| 9 | ebpfos | 4096 | 4096 | 4096 | 0 | True |
| 10 | ebpfos | 4096 | 4096 | 4096 | 0 | True |
(10 rows)

**Records.** [namei analysis](../../experiments/usecases/namei-policy-20261124/analysis.md), [agent-workspace](../../experiments/usecases/namei-policy-20261124/agent-workspace/analysis.md), [build-action](../../experiments/usecases/build-action-20261128/analysis.md), [cohort-2228 summary.json](../../experiments/usecases/build-action-20261128/cohort-2228/summary.json), [plan.md](../../experiments/usecases/build-action-20261128/plan.md).

**Reproduce.** `build-action-20261128/`: `run.py`, `cohort.py`, `report.py`, `prepare.py`, `fetch-bazel.py`, `component-adapter.c`, `overlay-adapter.c`, `lookup_fast.c`, `iterate_dir.c`, `retained-harness.json`; jobs in `jobs/` and `functional-22xx/`.

### A10. Source preparation: parallel directory operations and cross-component policies

**Problem.** An unmerged directory-operation protocol (W1) and request-deadline and tenant kernel-memory policies (W2, W3) each change several kernel functions that must change together.

**Change and scope.** Source preparation of the composition for the functions named in the analyses (no guest comparison table is recorded in these folders).

**Setup.** Host jobs only: projection onto frozen sources (jobs 1410, 1411, 1423), closure ports (1798-1805) and producer runs (1429).

| order | commit | classification | status | cumulative_prefix_complete | candidate_is_complete_prefix | compiler_observed |
|---|---|---|---|---|---|---|
| 1 | 6fb8a25cb4e005a5fcd896d5ffeb32519d2dcaed | new_runtime_candidate | projected | True | True | False |
| 2 | 00eb11c3ad75425ce9e2fb7d4fb0015143b36d6c | new_runtime_candidate | patch_did_not_apply | True | False | False |
| 3 | 76c212a0a56ed17c99c4503d6db0dd6d5f20c5eb | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 4 | b162a5e7f2aa6f24056338904e5dd214eb0601ae | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 5 | 0a42cbe9951674d2909d5c7d0ad5601c1d4de0fd | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 6 | 373e3fc4b89e086dc826e06206be872a1f1f2083 | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 7 | e2b106f9e15bf8c8bed563598a58555589217ca3 | new_runtime_candidate | projected | False | False | False |
| 8 | 7915a776cf461de2739214b3e9582d6e9bc604c8 | new_runtime_candidate | projected | False | False | False |
| 9 | d23f7aa60af1dfa57c9a90bd4e41bd9f40413dd9 | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 10 | 5fb48f107cb124219ff9d40dbefbdac836a047dc | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 11 | cf6c35ebf3effcb98c5ee8440ad484f341caac90 | new_runtime_candidate | projected | False | False | False |
| 12 | 380b5be7b73e9341f12e65f07688670cd6ab0e35 | new_runtime_candidate | projected | False | False | False |
| 13 | b6ff5bcf86400804f7a4f30239a6d3f83b20ee6c | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 14 | 30c6d62d389299d34a5490a3ca0a6e5c3e4266fd | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 15 | cdb661b4671fd08b9bfe51a956a94886c6eb6021 | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 16 | 4ff9fd27ac70e0e7498312ab31a04540c1221261 | new_runtime_candidate | projected | False | False | False |
| 17 | a143cd163b54eb8b605f60105737b9cf2f2e919a | new_runtime_candidate | projected | False | False | False |
| 18 | 2c593a73f857635cbe6ce67e8952b31cc6ef2a66 | new_runtime_candidate | projected | False | False | False |
| 19 | 0f14a4badabf189660a3ff16dfcc111aedb386cf | new_runtime_candidate | projected | False | False | False |
| 20 | ddde1d14d3be2506efa56e4b3794e3c3b9c228a6 | new_runtime_candidate | projected | False | False | False |
| 21 | 70420a9e8bf62be1856acfefcf576cc5446f495e | new_runtime_candidate | projected | False | False | False |
| 22 | 76378c6c49774b38cc7d072e06f8c04df411dda1 | new_runtime_candidate | projected | False | False | False |
| 23 | 70bac0bc2c4efe2ee109d6d8e3ea71d7002bfc3a | new_runtime_candidate | projected | False | False | False |
| 24 | 6d3acaf69db0a1bc7416b0dcc53049b316ef4466 | new_runtime_candidate | projected | False | False | False |
| 25 | 645a294514c4ab3ae03f114f8eaec5af126924eb | new_runtime_candidate | projected | False | False | False |
| 26 | a39c9298391b4cb86dd869113e7a1becd1b20ca9 | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 27 | cf12cf85864dd88b90716a06300f5d6c3ab119e2 | new_runtime_candidate | projected | False | False | False |
| 28 | 7f3d7bb730fd93ef41893b16c2a319c5238224d8 | new_runtime_candidate | projected | False | False | False |
| 29 | c908fd323f3e79ccd7802f57ba913fb4895c03a2 | new_runtime_candidate | projected | False | False | False |
| 30 | 4c6959f1c622d75caefa2ea1e9bd64bac47bd981 | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 31 | 84a6496843158a83b7b224a14755c939c0e35e80 | new_runtime_candidate | projected | False | False | False |
| 32 | 0a86e7d5e096661a3618cf6cdfb3a51b3a130bfd | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 33 | 38591d8f5f3a0030334fba7bcb21163dec0b4316 | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 34 | 6763ef7d1867eca546a7f8b3f4cc6f8fed133521 | new_runtime_candidate | projected | False | False | False |
| 35 | b9c346fc8223a738c1a941fd4ac4f037b76e9e86 | new_runtime_candidate | projected | False | False | False |
| 36 | 786fb05dea603112fa8f204f2a141da29aa5a9b6 | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 37 | fd49a2cb678e0223c8595281c079f9b3655d133e | new_runtime_candidate | projected | False | False | False |
| 38 | 1f9a45fc8c2c1d43df6efae3972f817b1cb266aa | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 39 | c4c7b1dc594e46fce9c8c68a384bf6cc570cdc33 | new_runtime_candidate | projected | False | False | False |
| 40 | 0ff968bf83652bc6621311512ca586d25fa7ef50 | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 41 | 160dd01c6df8f0de08a0505fc902d50bba55791e | new_runtime_candidate | projected | False | False | False |
| 42 | 5379f73342a1659fdd5456de5b21f451d7fce995 | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 43 | 436d76831ed35124457fda0fd77f55e363512791 | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 44 | 5bb783c2ec4857555394f3f74b297065b3cd5b45 | new_runtime_candidate | projected | False | False | False |
| 45 | 348051e084b99d8177efb132a4104e708c0df818 | new_runtime_candidate | projected | False | False | False |
| 46 | 9ab367aff36f8263f9a3313fc82a49f20bcedfa0 | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 47 | 0d13506e24af65cff2017b22592a31c6ddcb43e8 | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 48 | 9608e0f22cbb0798207b25fc44092f1a5a5f0f5f | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 49 | 501fda79591dbb351b427af2128ce5d7c92b4862 | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 50 | 5d0fd7c5f6a00415d8e777bb9854f58c529b4869 | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 51 | bce5d540c0ca9fa405d50c586b5f21712bd3cc56 | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 52 | 22839d5c24d5d6cdef3afc357981bb81590477f8 | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 53 | 44dbdd5504dc137fecd78feeb21c199742214d6a | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 54 | 0db388f3fa112810ed835878bced7bbd00bc0e2f | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 55 | de08d4d74401223b0e739eee72a9ef9ffa89219d | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 56 | b1d5784bea31a7f4cffb0624082bf8c4796c3dbb | new_runtime_candidate | projected | False | False | False |
| 57 | 4c229b5dcc36db279aaddf536b1639c5047c46d5 | new_runtime_candidate | projected | False | False | False |
| 58 | 857ceae361e55273582a9dfc9f51a4db5df12c09 | new_runtime_candidate | projected | False | False | False |
| 59 | 343b147eae26c1d033d5c96aa0609bd2e70cd407 | new_runtime_candidate | projected | False | False | False |
| 60 | 272da7231ab508ddf0433711a155ccbcbe3e3a60 | new_runtime_candidate | projected | False | False | False |
| 61 | 293df0c422c084211f99b1429882dfbe8ca81460 | new_runtime_candidate | projected | False | False | False |
| 62 | 0b4c6bba40840138638b2a6c594b8c91fc8cae90 | new_runtime_candidate | projected | False | False | False |
| 63 | 5518111ddd6025b360c7c8c0805a1d529c7ef93c | new_runtime_candidate | projected | False | False | False |
| 64 | 8ee1c345b1f658424692808a4beeaca6fc39f697 | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 65 | f1c9fa20e870986b556c163d1a6889ebf41c0473 | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 66 | 97fe08eda5a45ec5aa22c7cad8d8d42356326d66 | new_runtime_candidate | projected | False | False | False |
| 67 | 0cf70043452065dcb63cbad05e4e367dfd31ff0e | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 68 | 4d7d263ea8edae449aeca7e64b528eca521fd53c | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 69 | 95004276a2aecb6903570020a5fd86f31ab1227f | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 70 | 97ce8bea2408a0a57c6350c01ffd6a52ebbe2fef | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 71 | abd698ecb60ce449e8dd5387158b5874cfc389a3 | new_runtime_candidate | projected | False | False | False |
| 72 | 5ef1b644ae56f3deec4a0dcf734d183d582702f3 | new_runtime_candidate | projected | False | False | False |
| 73 | 65a7148febcfe851dfcd90df5179544c7760d939 | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 74 | 90e19b0c2fef5a57b6c6a6d7c9184bbd5cb97687 | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 75 | 1f88e64e47b58cad3b679ea200849094373dfba2 | new_runtime_candidate | projected | False | False | False |
| 76 | 3801115a3f4c1ccbfbcb3181abd2869a0ac663a2 | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 77 | 532cd3dca7e4960098e03095059e2668b8a5254b | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 78 | 1d8a11ba136a457986a1bd8eb9ee020a078308a6 | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 79 | bc2a0810e0469bf7f1e5c0a9ffe887acb450aa73 | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 80 | baaf3ee3be607e69a9edbc4b34cd9a9348968365 | new_runtime_candidate | projected | False | False | False |
| 81 | 1c4187e2ef11b33df2fe939b4a651a0dfdd32af7 | new_runtime_candidate | projected | False | False | False |
| 82 | 5875303064c8665b6b3b17505fd7675a824e8e29 | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 83 | ad2adcc1a20d943bf125a96b450997fb9ce381f5 | new_runtime_candidate | projected | False | False | False |
| 84 | 2e2c924cc180a2ef0c37c64f4159d6b994637123 | new_runtime_candidate | projected | False | False | False |
| 85 | 7c04b918b1f431564e3663a33b9b8904efa9c390 | new_runtime_candidate | projected | False | False | False |
| 86 | 41bf0d816426a81d0b54ebd7b739d65996f1365e | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 87 | 438da09fbdac598882797feaa76b39e5a5244068 | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 88 | 95651e6d66c13f7b06ab65a285cc4f53c1a777c8 | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 89 | 5c6c811708b3bf2f211428597bca0325630c9c0f | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 90 | 083efdc62e0ec0933407c82440b1678dcbf26d86 | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 91 | 208d83bd3ea910e27ffe805534236d25742a4322 | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 92 | 386cbfc7e92bba4b3567bf20bd08c02f1ec15fb6 | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 93 | d07413cd66b2a2b960a68552320eece45f43e4b1 | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 94 | 571df50928b44eb2876ad5cc7e872b3dd2349036 | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 95 | 1d9b163fe81b7df36c339bbc434345c07344d591 | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 96 | d9cb391a06698108e7a1cbc89dea7a6c4dd080cf | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 97 | 83dd02d82219b1e3dc8c6d7197a961f9d0e81c0a | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 98 | 1b5d9ce4e9f225e3d82bfe949e461cd737b648a9 | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 99 | a0fc5e2631f8b003d0b08f21ffd83d0933d73a7e | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 100 | 408be606c503f460d480eefb5d4f0887e8401fdf | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 101 | f7c2cb4e2dd747cf8eda7caf98cdddcb8faf78ac | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 102 | b0dd3a29a3fbf5d6ad886304fec157b4b506a1ce | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 103 | b2b7ee29443180ded1c1cc06382c19de11e289aa | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 104 | b795dd22053d74adae70e7864cf9317b0e816710 | new_runtime_candidate | projected | False | False | False |
| 105 | abc44c7568645784e9651a9a1399d4b7dd2f5054 | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 106 | d61801558365a1dac1e18b47af3aeb221b1ac8e1 | new_runtime_candidate | projected | False | False | False |
| 107 | c7891400452d57c82faabe99d660d2b383a9294d | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 108 | a2caeab260b250e4726cbc04686f30215066430b | new_runtime_candidate | projected | False | False | False |
| 109 | 6dcee12d9822c435b6d3b441960f49a9513a3f24 | new_runtime_candidate | patch_did_not_apply | False | False | False |
| 110 | d92c3d7e9857cdb53fd59d527bd345d50e77335b | new_runtime_candidate | patch_did_not_apply | False | False | False |
(110 rows)

**Records.** [parallel-directory-20261124](../../experiments/usecases/parallel-directory-20261124/analysis.md), [will-projection-1410/results.csv](../../experiments/usecases/parallel-directory-20261124/will-projection-1410/results.csv), [closure-port-20261126](../../experiments/usecases/parallel-directory-20261124/closure-port-20261126/), [cross-component-policies-20261124](../../experiments/usecases/cross-component-policies-20261124/analysis.md), [task-lease-epoch README](../../experiments/usecases/cross-component-policies-20261124/task-lease-epoch/README.md).

**Reproduce.** `summary.json` files of each job directory name the producer command and the produced package.

### A11. A process changes its own kernel (agent self-change)

**Problem.** An agent that finds a kernel bug cannot fix the running kernel for its own scope in a stock kernel; a fix needs a rebuilt kernel.

**Change and scope.** The agent supplies a C change (`filemap_get_entry`, `alloc_pid` variants); the change passes the compiler, normal verifier and differential-effects check and is activated only in the agent's cgroup, while a second process keeps its outputs.

**Setup.** Per-scope AOT image; ring-buffer probe runs `agent-ring-01` onward; real-bug and defect-pair records.

| run | probe | read_shape | reps_switched | reps_sibling | lost_first_switched | lost_second_switched | lost_first_sibling | lost_second_sibling | linked | restored | execution_tier | note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| agent-ring-01 | none | head -c 200000 prefix | 0 | 0 | 0 | 0 | 0 | 0 |  |  |  | hung at bare wait (writers never exit) |
| agent-ring-02 | none | head -c 200000 prefix | 8 | 8 | 0 | 0 | 0 | 0 | 3 | 3 | trusted | prefix of a 16705-entry buffer; 1298 lines per read |
| agent-ring-03 | none | full cat | 10 | 10 | 1 | 0 | 2 | 0 | 3 | 3 | trusted | first [LOST EVENTS] seen; 8715/16506 entries |
| agent-ring-04 | none | full cat | 30 | 30 | 2 | 0 | 1 | 0 | 3 | 3 | trusted | 2270/16484 entries |
| agent-ring-05 | none | full cat + 10ms | 30 | 30 | 0 | 0 | 0 | 0 | 3 | 3 | trusted | buffer drained: 722/16034 entries |
| agent-ring-06 | tworead | one open 1MiB x2 | 20 | 20 | 0 | 0 | 0 | 0 | 3 | 3 | trusted | one read drained the buffer; no indication |
| agent-ring-07 | tworead | one open 8KiB x2 + 20ms | 20 | 20 | 4 | 4 | 4 | 4 | 3 | 3 | trusted | identical per-repetition pairs on both sides |
| agent-ring-09 | tworead | one open 8KiB x2 + 20ms | 20 | 20 | 0 | 0 | 0 | 0 | 3 | 3 | trusted | cgroup compared with itself (dirs existed |
| agent-ring-11 | tworead | one open 8KiB x2 + 20ms | 20 | 20 | 0 | 0 | 0 | 0 | 3 | 3 | trusted | first split scopes; empty buffer so the zeros describe the buffer |
| agent-ring-12 | tworead | one open 8KiB x2 + 20ms | 20 | 20 | 0 | 0 | 0 | 0 | 3 | 3 | trusted | buffer live and wrapped; no indication on either side |
| agent-ring-13 | tworead | drain-to-EOF | 20 | 20 | 0 | 0 | 0 | 0 | 3 | 3 | trusted | reader keeps up so never lapped; its own precheck saw 1 |
| agent-ring-18 | tworead | 512B step 50ms pause | 40 | 40 | 0 | 0 | 0 | 0 | 3 | 3 | trusted | pause below the 105ms turnover |
| agent-ring-19 | tworead | 512B step 200ms pause | 30 | 30 | 0 | 0 | 0 | 0 | 3 | 3 | trusted | lap occurs but reset steps report 0 under both bodies |
| agent-ring-20 | tworead | per-CPU cpu0 30 steps | 30 | 30 | 29 | 29 | 0 | 0 | 3 | 3 | trusted | instrument works; identical on both sides |
| agent-ring-21 | tworead | per-CPU setup+second | 30 | 30 | 0 | 0 | 0 | 0 | 3 | 3 | trusted | advance clears the flag under both bodies |
| agent-ring-24 | tworead | merged 150ms 3 pinned writers | 30 | 30 | 54 | 54 | 0 | 0 | 3 | 3 | trusted | reports on 21 of 30 steps both sides; identical totals |
| agent-ring-25 | tworead | merged 150ms 3 writers LIVE window | 30 | 30 | 80 | 80 | 0 | 0 | 3 | 3 | trusted | readers inside the live link; byte-identical per-step sequences |
| agent-witness-02 | tworead | merged 150ms 3 pinned writers LIVE window + entry witness | 3 | 3 | 0 | 1 | 0 | 1 | true | true | verified | breakpoint armed at ring_buffer_iter_dropped 0xffffffffa000007c (42 B) but the first socket packet was the guest exit W00, so the read never entered the published body; both sides returned the same counts |
(18 rows)

UC2 final verdicts, real-bug isolation, fileattr and aligned-writer classes:

| job | version | image | function | status | load_error | first_error_class | first_diagnostic | log_truncated |
|---|---|---|---|---|---|---|---|---|
| 1905 | case2-memerr-normal | native | filemap_get_entry | verified | 0 | verified | no terminating verifier diagnostic | False |
| 1905 | case2-memerr-normal | aot | filemap_get_entry | verified | 0 | verified | no terminating verifier diagnostic | False |
| 1906 | case2-scalar-normal | native | filemap_get_entry | verified | 0 | verified | no terminating verifier diagnostic | False |
| 1906 | case2-scalar-normal | aot | filemap_get_entry | verified | 0 | verified | no terminating verifier diagnostic | False |
| 1907 | case2-frame-overrun-normal | native | filemap_get_entry | rejected | -13 | verifier_limit | combined stack size of 1 calls is 8808. Too large | False |
| 1907 | case2-frame-overrun-normal | aot | filemap_get_entry | rejected | -13 | verifier_limit | combined stack size of 1 calls is 8808. Too large | False |
| 1908 | case2-uninit-slot-normal | native | filemap_get_entry | verified | 0 | verified | no terminating verifier diagnostic | False |
| 1908 | case2-uninit-slot-normal | aot | filemap_get_entry | verified | 0 | verified | no terminating verifier diagnostic | False |
| 1909 | case2-logic-normal | native | filemap_get_entry | verified | 0 | verified | no terminating verifier diagnostic | False |
| 1909 | case2-logic-normal | aot | filemap_get_entry | verified | 0 | verified | no terminating verifier diagnostic | False |
(10 rows)

| unit | version | status | count |
|---|---|---|---|
| entry_variant | old | incomplete | 6 |
| entry_variant | old | load_infrastructure | 29 |
| entry_variant | old | rejected | 38 |
| entry_variant | old | verified | 11 |
| entry_variant | new | incomplete | 5 |
| entry_variant | new | load_infrastructure | 40 |
| entry_variant | new | rejected | 28 |
| entry_variant | new | verified | 11 |
| version_slot | old | incomplete | 6 |
| version_slot | old | load_infrastructure | 29 |
| version_slot | old | rejected | 35 |
| version_slot | old | unrecorded | 22 |
| version_slot | old | verified | 11 |
| version_slot | new | incomplete | 5 |
| version_slot | new | load_infrastructure | 37 |
| version_slot | new | rejected | 28 |
| version_slot | new | unrecorded | 22 |
| version_slot | new | verified | 11 |
(18 rows)

| metric | value | unit | scope |
|---|---|---|---|
| target_trace_calls | 1000 | calls | trace2 workload |
| original_jit_bytes | 235 | bytes | historical normal original load control |
| candidate_jit_bytes | 211 | bytes | gdb-witness-02 publisher whole program |
| candidate_body_jit_bytes | 98 | bytes | gdb-witness-02 BTF target body |
| publisher_fdinfo_verified_insns | 33 | raw_field | gdb-witness-02 publisher fd75 |
| normal_verifier_returncode | 0 | returncode | gdb-witness-02 |
| verified_programs | 1 | programs | gdb-witness-02 publisher |
| trusted_programs | 0 | programs | gdb-witness-02 publisher |
| linked_entries | 1 | entries | gdb-witness-02 |
| restored_entries | 1 | entries | gdb-witness-02 |
| controller_returncode | 0 | returncode | gdb-witness-02 |
| compile_package_time | 35188743101 | nanoseconds | host compiler and packaging |
| proposal_to_active | 39581831738 | nanoseconds | source submission through first selected metadata result |
| publish_ready | 46935671 | nanoseconds | owner launch through readiness |
| publish_first_result | 47136296 | nanoseconds | owner launch through first metadata scan |
| switch_median | 61081.5 | nanoseconds | 18 BPF_LINK_UPDATE calls |
| rollback | 841038 | nanoseconds | release through publication owner exit |
| application_paired_ratio_median | 1.0260537062369774 | selected/original | 9 paired lsattr cells |
| application_original_median | 25731159 | nanoseconds | 20 audits of64files per cell |
| application_selected_median | 26422165 | nanoseconds | 20 audits of64files per cell |
| scanner_paired_ratio_median | 0.9714829421828975 | selected/original | 9 paired ioctl cells |
| scanner_original_median | 26446374 | nanoseconds | 262144ioctls per cell |
| scanner_selected_median | 26041516 | nanoseconds | 262144ioctls per cell |
| working_during_admission | 23806 | batches | selected each1024GETFLAGS+1024FSGETXATTR+1lsattr |
| peer_ioctl_checks | 47036416 | ioctls | all observed phases |
| peer_selected_phase_labeled_ioctl_checks | 694272 | ioctls | phase sampled before batch; boundaries may overlap |
| peer_application_audits | 22967 | audits | regular batches |
| peer_controlled_application_audits | 1 | audits | additional B audit absent from regular peer batches |
| selected_output_errors | 0 | errors | all scanner and lsattr observations |
| peer_output_errors | 0 | errors | all scanner and lsattr observations |
| paired_application_audits | 360 | audits | selected process original and selected cells |
| candidate_entry_witnesses | 2 | observations | A selected phases1and4; bounded first hit per audit |
| peer_controlled_candidate_entry_hits | 0 | observations | B phase2 single64file audit |
| original_controlled_candidate_entry_hits | 0 | observations | A original phase3 single64file audit |
| current_effects_checks | 0 | calls | gdb-witness-02 |
(35 rows)

| arm | function | stage | outcome | failure_class | diagnostic |
|---|---|---|---|---|---|
| before | vmstat_show | packaged | verifier_refused | memory_write_authority | R0 cannot write into rdonly_untrusted_mem |
| before | __seq_puts | packaged | verifier_refused | memory_write_authority | R0 cannot write into rdonly_untrusted_mem |
| before | cmdline_proc_show | packaged | verifier_refused | memory_write_authority | R1 cannot write into rdonly_untrusted_mem |
| before | queue_wc_store | packaged | verifier_refused | memory_write_authority | pointer store: destination is not writable |
| before | seq_buf_puts | packaged | verifier_refused | memory_write_authority | R5 cannot write into rdonly_untrusted_mem |
| after | vmstat_show | packaged | verifier_refused | memory_write_authority | R0 cannot write into rdonly_untrusted_mem |
| after | __seq_puts | packaged | verifier_refused | memory_write_authority | R0 cannot write into rdonly_untrusted_mem |
| after | cmdline_proc_show | packaged | verifier_refused | memory_write_authority | R1 cannot write into rdonly_untrusted_mem |
| after | queue_wc_store | packaged | verifier_refused | map_ownership | map is exclusively owned by another BPF program |
| after | seq_buf_puts | packaged | verifier_refused | memory_write_authority | R5 cannot write into rdonly_untrusted_mem |
(10 rows)

**Records.** [agent-self-change](../../experiments/usecases/agent-self-change/analysis.md), [build-workload](../../experiments/usecases/agent-self-change/build-workload/analysis.md), [uc2-agent-self-change](../../experiments/usecases/uc2-agent-self-change/analysis.md), [real-bugs](../../experiments/usecases/uc2-agent-self-change/real-bugs/analysis.md), [e7-fileattr](../../experiments/usecases/uc2-agent-self-change/e7-fileattr/analysis.md), [final-verdicts-20261122](../../experiments/usecases/uc2-agent-self-change/final-verdicts-20261122/analysis.md), [memory-safety-fixes-20261127](../../experiments/usecases/uc2-agent-self-change/memory-safety-fixes-20261127/analysis.md), [defect-pairs-20261128](../../experiments/usecases/uc2-agent-self-change/defect-pairs-20261128/analysis.md).

**Reproduce.** Committed: `agent-self-change/run.py`, `tworead.c`, `variants/*.c`, `build-workload/{run.py,stage.py,buildctl.c}`, `workload.config.json.gz`.

### A12. Upstream updates with applications running, and update pauses

**Problem.** Taking a kernel update normally means a reboot; the record asks whether retained upstream versions can be selected in commit order with HTTP, Redis and PostgreSQL clients running.

**Change and scope.** Fourteen new-runtime ext4 candidates (stages 18-20 provide one observable packaged version; 19 and 20 are aliases) selected in commit order; a 79-commit, 103-function fixed-version stream (job 2324); a high-frequency publication/rollback observation (jobs 1372-1374).

**Setup.** Frozen Native image c642, 2 GiB, four vCPUs pinned 0-3; persistent HTTP/Redis clients (job 2235) and continuous PostgreSQL harness (job 2259); upstream stream job 2317.

| Record | New text entries selected | Named failure or scope |
|---|---:|---|
|01|0|45 original component links failed Source type correspondence for `_raw_spin_lock`; no package|
|04|1|`ext4_split_extent_at` load-524; unsupported Native varargs call to `__ext4_error_inode`|
|08|1|All produced text entries selected|
|09|1|All produced text entries selected|
|10|1|All produced text entries selected|
|11|1|All produced text entries selected|
|12|2|Missing Native `ext4_fc_range_cachep` and `__do_trace_contention_begin.5624`|
|13|2|Same missing data/provider symbols|
|14|3|Same missing data/provider symbols|
|16|3|Same missing data/provider symbols;`ext4fs_dirhash` additionally misses `.str`|
|17|2|Same missing data/provider symbols and`.str`|
|18|2|Same missing data/provider symbols and`.str`;19/20 share this observable version|

| Window | Selection | PG TPS | PG p99 ms | Selected HTTP req/s | HTTP p99 ms | Redis SET/s | Redis GET/s |
|---|---|---:|---:|---:|---:|---:|---:|
|0|image|559.930|133.103|830.381|14.546|919.708|924.097|
|1|01|527.251|142.009|770.536|15.331|848.178|853.361|
|2|04|502.706|154.012|786.883|15.697|849.808|850.979|
|3|08|518.082|149.218|762.440|16.078|829.399|834.718|
|4|09|523.829|151.511|799.522|15.265|845.889|840.363|
|5|10|508.024|151.050|820.025|14.672|873.662|882.817|
|6|11|496.256|173.103|751.816|15.753|821.012|824.435|
|7|12|531.359|141.623|778.349|15.462|843.358|857.053|
|8|13|521.160|145.561|774.141|15.551|835.031|830.564|
|9|14|465.205|186.534|791.502|15.498|816.628|820.160|
|10|16|400.760|170.312|730.882|15.053|687.007|683.739|
|11|17|469.381|168.826|760.915|16.181|806.786|809.120|
|12|18|291.229|268.362|736.141|16.034|718.566|712.730|
|13|image|267.164|326.961|701.435|16.778|686.147|688.780|

Production and recomposition runs:

| job | state | returncode | selected_components | compiled_entries | composition_failures | prefix_complete | source_roots | source_compiled | source_producer_error | source_missing | image_CC | image_LD | image_AR |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1433 | completed | 0 | 45 | 0 | 45 | True | 105 | 105 | 0 | 0 | 0 | 0 | 0 |
| 1434 | completed | 0 | 47 | 0 | 47 | True | 326 | 324 | 0 | 2 | 0 | 0 | 0 |
| 1435 | completed | 0 | 53 | 1 | 52 | True | 458 | 456 | 0 | 2 | 0 | 0 | 0 |
| 1436 | completed | 0 | 53 | 1 | 52 | True | 458 | 455 | 0 | 3 | 0 | 0 | 0 |
| 1437 | completed | 0 | 55 | 1 | 54 | True | 458 | 455 | 0 | 3 | 0 | 0 | 0 |
| 1438 | completed | 0 | 55 | 1 | 54 | True | 458 | 455 | 0 | 3 | 0 | 0 | 0 |
| 1439 | completed | 0 | 60 | 4 | 56 | True | 458 | 455 | 0 | 3 | 0 | 0 | 0 |
| 1440 | completed | 0 | 60 | 4 | 56 | True | 458 | 455 | 0 | 3 | 0 | 0 | 0 |
| 1441 | completed | 0 | 62 | 5 | 57 | True | 458 | 455 | 0 | 3 | 0 | 0 | 0 |
| 1442 | completed | 0 | 63 | 6 | 57 | True | 461 | 458 | 0 | 3 | 0 | 0 | 0 |
| 1443 | completed | 0 | 67 | 5 | 62 | True | 461 | 333 | 128 | 0 | 0 | 0 | 0 |
| 1444 | completed | 0 | 67 | 5 | 62 | False | 461 | 333 | 128 | 0 | 0 | 0 | 0 |
| 1445 | completed | 0 | 68 | 5 | 63 | False | 468 | 333 | 135 | 0 | 0 | 0 | 0 |
| 1446 | completed | 0 | 69 | 5 | 64 | False | 468 | 333 | 135 | 0 | 0 | 0 | 0 |
(14 rows)

| stage | job | returncode | emitted | producer_failures | restored_source_units | source_units_reused |
|---|---|---|---|---|---|---|
| 1 | 1491 | 0 | 0 | 45 | 94 | True |
| 4 | 1492 | 0 | 2 | 45 | 303 | True |
(2 rows)

High-frequency execution on `will`:

| Image/arm | Paired operations | Mixed | Peer entries | Successful updates | Operations spanning update | Cross-update scope work | Unfinished selected work |
|---|---:|---:|---:|---:|---:|---:|---:|
|Native fixed|774870|0|0|0|0|0|93|
|Native switch|816749|0|0|4000|288|5807|96|
|AOT fixed|630265|0|0|0|0|0|120|
|AOT switch|656769|0|0|4000|281|5980|118|

Extractor results:

| source | returncode | before | compared | same | changed | log |
|---|---|---|---|---|---|---|
| fs/ext4/balloc.c | 0 | recorded | 22 | 22 | [] | /workspaces/store/trees/edit-loop-native/raw/final-real-components/ext4/candidate-units/fs/ext4/balloc.c/extractor-qualification.log |
| fs/ext4/bitmap.c | 0 | recorded | 6 | 6 | [] | /workspaces/store/trees/edit-loop-native/raw/final-real-components/ext4/candidate-units/fs/ext4/bitmap.c/extractor-qualification.log |
| fs/ext4/block_validity.c | 0 | recorded | 11 | 11 | [] | /workspaces/store/trees/edit-loop-native/raw/final-real-components/ext4/candidate-units/fs/ext4/block_validity.c/extractor-qualification.log |
| fs/ext4/dir.c | 0 | recorded | 12 | 12 | [] | /workspaces/store/trees/edit-loop-native/raw/final-real-components/ext4/candidate-units/fs/ext4/dir.c/extractor-qualification.log |
| fs/ext4/ext4_jbd2.c | 0 | recorded | 12 | 12 | [] | /workspaces/store/trees/edit-loop-native/raw/final-real-components/ext4/candidate-units/fs/ext4/ext4_jbd2.c/extractor-qualification.log |
| fs/ext4/extents.c | 0 | recorded | 57 | 57 | [] | /workspaces/store/trees/edit-loop-native/raw/final-real-components/ext4/candidate-units/fs/ext4/extents.c/extractor-qualification.log |
| fs/ext4/extents_status.c | 0 | recorded | 34 | 34 | [] | /workspaces/store/trees/edit-loop-native/raw/final-real-components/ext4/candidate-units/fs/ext4/extents_status.c/extractor-qualification.log |
| fs/ext4/fast_commit.c | 0 | recorded | 36 | 36 | [] | /workspaces/store/trees/edit-loop-native/raw/final-real-components/ext4/candidate-units/fs/ext4/fast_commit.c/extractor-qualification.log |
| fs/ext4/file.c | 0 | recorded | 12 | 12 | [] | /workspaces/store/trees/edit-loop-native/raw/final-real-components/ext4/candidate-units/fs/ext4/file.c/extractor-qualification.log |
| fs/ext4/fsmap.c | 0 | recorded | 13 | 13 | [] | /workspaces/store/trees/edit-loop-native/raw/final-real-components/ext4/candidate-units/fs/ext4/fsmap.c/extractor-qualification.log |
| fs/ext4/fsync.c | 0 | recorded | 2 | 2 | [] | /workspaces/store/trees/edit-loop-native/raw/final-real-components/ext4/candidate-units/fs/ext4/fsync.c/extractor-qualification.log |
| fs/ext4/hash.c | 0 | recorded | 4 | 4 | [] | /workspaces/store/trees/edit-loop-native/raw/final-real-components/ext4/candidate-units/fs/ext4/hash.c/extractor-qualification.log |
| fs/ext4/ialloc.c | 0 | recorded | 14 | 14 | [] | /workspaces/store/trees/edit-loop-native/raw/final-real-components/ext4/candidate-units/fs/ext4/ialloc.c/extractor-qualification.log |
| fs/ext4/indirect.c | 0 | recorded | 12 | 12 | [] | /workspaces/store/trees/edit-loop-native/raw/final-real-components/ext4/candidate-units/fs/ext4/indirect.c/extractor-qualification.log |
| fs/ext4/inline.c | 0 | recorded | 32 | 32 | [] | /workspaces/store/trees/edit-loop-native/raw/final-real-components/ext4/candidate-units/fs/ext4/inline.c/extractor-qualification.log |
| fs/ext4/inode.c | 0 | recorded | 98 | 98 | [] | /workspaces/store/trees/edit-loop-native/raw/final-real-components/ext4/candidate-units/fs/ext4/inode.c/extractor-qualification.log |
| fs/ext4/ioctl.c | 0 | recorded | 17 | 17 | [] | /workspaces/store/trees/edit-loop-native/raw/final-real-components/ext4/candidate-units/fs/ext4/ioctl.c/extractor-qualification.log |
| fs/ext4/mballoc.c | 0 | recorded | 76 | 76 | [] | /workspaces/store/trees/edit-loop-native/raw/final-real-components/ext4/candidate-units/fs/ext4/mballoc.c/extractor-qualification.log |
| fs/ext4/migrate.c | 0 | recorded | 12 | 12 | [] | /workspaces/store/trees/edit-loop-native/raw/final-real-components/ext4/candidate-units/fs/ext4/migrate.c/extractor-qualification.log |
| fs/ext4/mmp.c | 0 | recorded | 8 | 8 | [] | /workspaces/store/trees/edit-loop-native/raw/final-real-components/ext4/candidate-units/fs/ext4/mmp.c/extractor-qualification.log |
| fs/ext4/move_extent.c | 0 | recorded | 6 | 6 | [] | /workspaces/store/trees/edit-loop-native/raw/final-real-components/ext4/candidate-units/fs/ext4/move_extent.c/extractor-qualification.log |
| fs/ext4/namei.c | 0 | recorded | 51 | 51 | [] | /workspaces/store/trees/edit-loop-native/raw/final-real-components/ext4/candidate-units/fs/ext4/namei.c/extractor-qualification.log |
| fs/ext4/orphan.c | 0 | recorded | 9 | 9 | [] | /workspaces/store/trees/edit-loop-native/raw/final-real-components/ext4/candidate-units/fs/ext4/orphan.c/extractor-qualification.log |
| fs/ext4/page-io.c | 0 | recorded | 18 | 18 | [] | /workspaces/store/trees/edit-loop-native/raw/final-real-components/ext4/candidate-units/fs/ext4/page-io.c/extractor-qualification.log |
| fs/ext4/readpage.c | 0 | recorded | 10 | 10 | [] | /workspaces/store/trees/edit-loop-native/raw/final-real-components/ext4/candidate-units/fs/ext4/readpage.c/extractor-qualification.log |
| fs/ext4/resize.c | 0 | recorded | 19 | 19 | [] | /workspaces/store/trees/edit-loop-native/raw/final-real-components/ext4/candidate-units/fs/ext4/resize.c/extractor-qualification.log |
| fs/ext4/super.c | 0 | missing | 0 | 0 | [] | /workspaces/store/trees/edit-loop-native/raw/final-real-components/ext4/candidate-units/fs/ext4/super.c/extractor-qualification.log |
| fs/ext4/symlink.c | 0 | recorded | 5 | 5 | [] | /workspaces/store/trees/edit-loop-native/raw/final-real-components/ext4/candidate-units/fs/ext4/symlink.c/extractor-qualification.log |
| fs/ext4/sysfs.c | 0 | recorded | 10 | 10 | [] | /workspaces/store/trees/edit-loop-native/raw/final-real-components/ext4/candidate-units/fs/ext4/sysfs.c/extractor-qualification.log |
(29 rows)

**Records.** [update-stream-20261124](../../experiments/usecases/update-stream-20261124/analysis.md), [continuous-20261128](../../experiments/usecases/update-stream-20261124/continuous-20261128/analysis.md), [named-repair-20261128](../../experiments/usecases/update-stream-20261124/named-repair-20261128/analysis.md), [real-fix-updates-20261126](../../experiments/usecases/update-stream-20261124/real-fix-updates-20261126/), [production-20261124](../../experiments/usecases/update-stream-20261124/production-20261124/analysis.md), [component-composition](../../experiments/usecases/component-composition/current.md), [high-frequency-20261123](../../experiments/usecases/component-composition/high-frequency-20261123/analysis.md), [extractor-20261123](../../experiments/usecases/component-composition/extractor-20261123/analysis.md).

**Reproduce.** Drivers `tools/eval/composition/update_stream.py`, `high_frequency.py`, `run.py`, `controller.py` (committed); `high-frequency-20261123/phobos-2356/controller.sh` and `hold.sh`; `component-composition/{controls.py,four_family.py,check_claim.py,effects.py,discovery-control.py}`.

### A13. Whole-subsystem upgrades: ext4 and virtio

**Problem.** Replacing the ext4 driver or the virtio driver of a running system requires a new kernel and a reboot.

**Change and scope.** The ext4 (800 entries, 36 operations tables, 842 programs over 11 driver-upgrade boots) and virtio (96 entries, 6 operations) components published whole, machine scope, with applications running; Native and AOT images.

**Setup.** Jobs 2075, 2173, 2241 (ext4), 2198 (virtio), ten-pair virtio run, identity run, whole-component runtime table.

Whole-component runtime table:

| kind | id | returncode | detail |
|---|---|---|---|
| dry-run | applications-nginx | 0 | prepared only |
| dry-run | applications-database | 0 | prepared only |
| dry-run | applications-redis | 0 | prepared only |
| dry-run | prepare-ext4 | 0 | prepared only |
| dry-run | prepare-virtio-net | 0 | prepared only |
| dry-run | prepare-loop | 0 | prepared only |
| dry-run | ext4-control-native | 0 | prepared only |
| dry-run | ext4-switch-native | 0 | prepared only |
| dry-run | virtio-net-control-native | 0 | prepared only |
| dry-run | virtio-net-switch-native | 0 | prepared only |
| dry-run | ext4-compositions-native | 0 | prepared only |
| dry-run | guarantees-native | 0 | prepared only |
| dry-run | rules-0-native | 0 | prepared only |
| dry-run | rules-1-native | 0 | prepared only |
| dry-run | rules-16-native | 0 | prepared only |
| dry-run | ext4-control-aot | 0 | prepared only |
| dry-run | ext4-switch-aot | 0 | prepared only |
| dry-run | virtio-net-control-aot | 0 | prepared only |
| dry-run | virtio-net-switch-aot | 0 | prepared only |
| dry-run | ext4-compositions-aot | 0 | prepared only |
| dry-run | guarantees-aot | 0 | prepared only |
| dry-run | rules-0-aot | 0 | prepared only |
| dry-run | rules-1-aot | 0 | prepared only |
| dry-run | rules-16-aot | 0 | prepared only |
| dry-run | loop-pairs-shared | 0 | prepared only |
| dry-run | loop-pairs-process | 0 | prepared only |
| dry-run | loop-ros2-pairs-shared | 0 | prepared only |
| dry-run | loop-ros2-pairs-process | 0 | prepared only |
| dry-run | ltp-retained | 0 | prepared only |
| dry-run | kselftest-retained | 0 | prepared only |
| dry-run | real-fixes-inventory | 0 | prepared only |
| dry-run | kselftest-retained-initial | 1 | gzip SIGPIPE repaired |
| host-test | 1928 | 0 | 1 passed in 2.68s |
| host-test | 1929 | 0 | 1 passed in 2.62s |
| dry-run | option-use-isolation | 0 | 2098 of20980 interval10 offset0 CLI only binary unsupported |
| host-test | 1930 | 1 | 2 passed1 failed in8.14s fixture repaired91dfa6daf2 |
| host-test | 1932 | 0 | 1 passed in4.20s |
| host-test | 1933 | 0 | 1 passed in2.57s |
| dry-run | option-use-python-syscall | 0 | 2098 of20980 interval10 offset0 no build |
| make-preview | option-use-python-syscall-queue | 0 | CC0 LD0 AR0 pending04 marker |
| host-test | 1934 | 0 | 2 passed in6.74s |
| host-test | 1935 | 0 | 1 passed in2.62s |
| host-test | 1936 | 0 | 1 passed in2.61s |
| dry-run | python-syscall-implies-normal | 0 | verify_only true without separate flag no build |
| retention | 1938 | 0 | 479 maps350 objects162 available slots44 missing slots |
| host-test | 1939 | 0 | 1 passed in3.72s |
| prepare-load-map | 1940 | 0 | 168 entries from raw only no object rewrite |
| host-test | 1941 | 0 | 1 passed in3.85s |
| make-preview | real-fixes-final-isolation | 0 | CC0 LD0 AR0 raw-only inputs |
| host-test | 1945 | 0 | 1 passed0.10s changed private providers; node replaces timestamp-only test |
| source-diff | 1946 | 0 | 164 records41files73changed1release-missing; header unobserved |
| source-diff | 1947 | 0 | 1 record1changed driver; header unobserved |
| queued | applications-nginx |  | job1950 marker04 priority30 |
| queued | applications-database |  | job1951 marker04 priority30 |
| queued | applications-redis |  | job1952 marker04 priority30 |
| queued | prepare-ext4 |  | job1953 marker04 priority20 |
| queued | prepare-virtio-net |  | job1949 marker04 priority20 |
(57 rows)

ext4 jobs 2075, 2173, 2241 and identity:

| version | components | entries | objects | code_bytes | native | producer_failures | package |
|---|---|---|---|---|---|---|---|
| baseline | 692 | 840 | 840 | 35818264 | 0 | 2 | /workspaces/store/trees/edit-loop-native/raw/final-real-components/ext4/baseline/files.json |
| candidate | 692 | 447 | 447 | 9714088 | 0 | 257 | /workspaces/store/trees/edit-loop-native/raw/final-real-components/ext4/candidate/files.json |
(2 rows)

| version | components | entries | objects | code_bytes | native | producer_failures | package |
|---|---|---|---|---|---|---|---|
| baseline | 692 | 840 | 840 | 35818264 | 0 | 2 | /workspaces/store/trees/edit-loop-native/raw/final-real-components/ext4/baseline/files.json |
| candidate | 692 | 660 | 660 | 20444408 | 0 | 74 | /workspaces/store/trees/edit-loop-native/raw/final-real-components/ext4/candidate/files.json |
(2 rows)

| version | components | entries | objects | code_bytes | native | producer_failures | package |
|---|---|---|---|---|---|---|---|
| baseline | 692 | 840 | 840 | 35818264 | 0 | 2 | /workspaces/store/trees/edit-loop-native/raw/final-real-components/ext4/baseline/files.json |
| candidate | 692 | 842 | 842 | 48409656 | 0 | 0 | /workspaces/store/trees/edit-loop-native/raw/final-real-components/ext4/candidate/files.json |
(2 rows)

| control | components | composed | producer_failures | estimated_incremental_bytes | available_before | available_after |
|---|---|---|---|---|---|---|
| before-0 | 692 | 433 | 259 | 8589934592 | 70446714880 | 67322191872 |
| before-1 | 692 | 618 | 74 | 8589934592 | 67302002688 | 89315528704 |
| before-2 | 692 | 640 | 52 | 8589934592 | 71310237696 | 68475965440 |
| repaired | 692 | 692 | 0 | 8589934592 | 71057215488 | 74389114880 |
(4 rows)

virtio job 2198 and ten pairs:

| version | components | entries | objects | code_bytes | native | producer_failures | package |
|---|---|---|---|---|---|---|---|
| baseline | 59 | 101 | 101 | 6028888 | 0 |  | /workspaces/store/trees/edit-loop-native/raw/final-real-components/virtio-net/baseline/files.json |
| candidate | 59 | 101 | 101 | 8344040 | 0 | 0 | /workspaces/store/trees/edit-loop-native/raw/final-real-components/virtio-net/candidate/files.json |
(2 rows)

| image | cycle | clean | http_selected_rps_upstream_over_image | http_selected_p99_ms_upstream_over_image | http_peer_rps_upstream_over_image | http_peer_p99_ms_upstream_over_image | redis_selected_rps_upstream_over_image | redis_selected_p99_ms_upstream_over_image |
|---|---|---|---|---|---|---|---|---|
| native | 0 | True | 0.9760580137102713 | 1.0783437223610166 | 1.004238658799121 | 1.0173660039845194 | 0.9722829985652798 | 1.0682302442162166 |
| native | 1 | True | 0.936755857124568 | 1.1870088586943395 | 0.9586161781895783 | 1.1694349204959327 | 0.9697724630460056 | 1.1529892388772573 |
| native | 2 | True | 0.9798526077097507 | 1.0422018254552334 | 0.9979547147160498 | 1.0244261251412723 | 0.9764091125761106 | 1.0465594745801454 |
| native | 3 | True | 0.9709414912074504 | 1.0349631147725946 | 0.9739382771899241 | 1.0395699413602866 | 0.963872921962323 | 1.0347109384870792 |
| native | 4 | True | 0.9904000181774805 | 1.0020756164606293 | 0.9803159200673491 | 1.0177264399087262 | 0.9902942591768732 | 0.9986754310356697 |
| native | 5 | True | 0.9852064379193021 | 1.0254035415402474 | 0.9932219827586207 | 1.009959576879899 | 0.98751596591605 | 1.010468229608829 |
| native | 6 | True | 0.9927664584283487 | 1.0051010472518789 | 0.9859820042117802 | 1.0260474056269655 | 0.9944356327517616 | 1.0058315521565624 |
| native | 7 | True | 1.0141425779705626 | 0.9460802548552881 | 1.0144683714670255 | 0.9372087530312294 | 0.9879003049516638 | 0.9768081632503617 |
| native | 8 | True | 0.999309892688313 | 1.015140211060132 | 0.9775740057809229 | 1.0370671857517102 | 1.00417312507452 | 0.9876013271444544 |
| native | 9 | True | 0.9721031480241125 | 1.0650248658027541 | 0.9839931951747602 | 1.032041737899512 | 0.9814067365096826 | 1.0409548409576324 |
| aot | 0 | True | 1.062649157663324 | 0.8559472019446285 | 1.0524958170663692 | 0.8647674486148753 | 1.0541897016924846 | 0.8866599946191066 |
| aot | 1 | True | 0.9913829888109235 | 1.0066202800562154 | 0.9989948239208799 | 1.009791367187938 | 0.9701965402192504 | 1.027548297036721 |
| aot | 2 | True | 0.9215190425323189 | 1.2280336045629396 | 0.9480186071005398 | 1.1670930124535805 | 0.9538261628010466 | 1.151687217229586 |
| aot | 3 | True | 0.9937052055827991 | 1.000036292562928 | 0.9839527027027026 | 1.0110413895575703 | 0.9892549275429849 | 0.9977850952166741 |
| aot | 4 | True | 1.0157764200592825 | 0.9541280054731738 | 0.9817615658362989 | 1.0028717300175356 | 0.990251147203869 | 0.95552380535036 |
| aot | 5 | True | 1.0552049917157262 | 0.8280677249623725 | 1.0136648923492493 | 0.8730960999619625 | 1.0253002787475807 | 0.8645389706893402 |
| aot | 6 | True | 0.9766025678131911 | 1.0593292480757304 | 0.9837726805888394 | 1.0455660887757938 | 0.9984679421509723 | 1.0433309632671601 |
| aot | 7 | True | 0.9962300161402433 | 0.9859173504333557 | 1.0082887825923843 | 0.9662772726329004 | 0.9768218568065263 | 1.0082779327778344 |
| aot | 8 | True | 0.9255875392151468 | 1.2111043465638827 | 0.9578273839227297 | 1.1557393826853224 | 0.954413860480958 | 1.1700605525000252 |
| aot | 9 | True | 1.0656604127359872 | 0.8473432029488257 | 1.0329531778325407 | 0.8954533112972295 | 1.0496030259905624 | 0.8709390793008877 |
(20 rows)

m10 retained reconciliation and callback context:

| image | job | source | operation_rows | paired_selected | version_1 | version_2 | mixed_recomputed | mixed_recorded | successful_updates | failed_updates | peer_entries | unknown_scope_entries | operations_spanning_update | deferred_completed_crossing_update | operation_owned_deferred_crossing_update | unfinished_selected_work | capture_lost_counter_sum | new_guest | new_compilation |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| native | 1372 | experiments/usecases/component-composition/high-frequency-20261123/will-native-switch-1372 | 816749 | 816749 | 407822 | 408927 | 0 | 0 | 4000 | 0 | 0 | 0 | 288 | 5807 | 179 | 96 | 0 | 0 | 0 |
| aot | 1374 | experiments/usecases/component-composition/high-frequency-20261123/will-aot-switch-1374 | 656769 | 656769 | 330943 | 325826 | 0 | 0 | 4000 | 0 | 0 | 0 | 281 | 5980 | 204 | 118 | 0 | 0 | 0 |
(2 rows)

| image | job | original_job | returncode | elapsed_seconds | queue_source_missing | queue_source_disagreement | start_source_missing | start_source_disagreement | callback_missing_or_disagreement | crossing_completions | temporal_operation_subset | temporal_operation_missing | same_pid | different_pid | same_cpu | different_or_missing_cpu | temporal_same_pid | temporal_different_pid | expiry_hardirq | temporal_expiry_hardirq | temporal_hrtick | temporal_hrtick_completed | temporal_tick_nohz_handler_completed | temporal_queue_hardirq | temporal_start_after_operation_return | temporal_operation_return_after_start | source_lines_retained | source_lines_requested | worker_CC_lines | worker_LD_lines | worker_AR_lines |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| native | 2536 | 1372 | 0 | 8.349218 | 0 | 0 | 0 | 0 | 0 | 5808 | 179 | 0 | 1024 | 4784 | 5808 | 0 | 47 | 132 | 5807 | 179 | 10 | 10 | 169 | 169 | 167 | 12 | 11616 | 11616 | 0 | 0 | 0 |
| aot | 2537 | 1374 | 0 | 7.745665 | 0 | 0 | 0 | 0 | 0 | 5981 | 204 | 0 | 1162 | 4819 | 5981 | 0 | 51 | 153 | 5980 | 204 | 9 | 9 | 195 | 195 | 195 | 9 | 11962 | 11962 | 0 | 0 | 0 |
(2 rows)

**Records.** [ext4-whole-component-runtime.md](../../experiments/final-real-applications/ext4-whole-component-runtime.md), [ext4-2075](../../experiments/final-real-applications/ext4-2075/analysis.md), [ext4-2173](../../experiments/final-real-applications/ext4-2173/analysis.md), [ext4-2241](../../experiments/final-real-applications/ext4-2241/analysis.md), [ext4-identity-20261123](../../experiments/final-real-applications/ext4-identity-20261123/analysis.md), [virtio-2198](../../experiments/final-real-applications/virtio-2198/analysis.md), [virtio-ten-pairs-20261123](../../experiments/final-real-applications/virtio-ten-pairs-20261123/analysis.md), [upstream-live-20261128](../../experiments/final-real-applications/upstream-live-20261128/analysis.md), [component-within-boot-20261123](../../experiments/final-real-applications/component-within-boot-20261123/analysis.md), [m10-retained-reconciliation-20261130](../../experiments/final-real-applications/m10-retained-reconciliation-20261130/analysis.md), [m10-workqueue-parser-20261201](../../experiments/final-real-applications/m10-workqueue-parser-20261201/analysis.md).

**Reproduce.** `final-real-applications/README.md` and each folder's `config.json`; ext4 and virtio runtime drivers are the committed `tools/eval/workloads/applications.py` and `tools/eval/composition/` scripts named in the records.

### A14. Real-time and scheduler versions per scope

**Problem.** Tick preemption (`sched_tick`), timer start, TTWU queueing and buddy decisions are machine-wide in a stock kernel; a control loop and a database cannot be given different versions.

**Change and scope.** Versions published for the process scope, a cgroup or the machine: scoped sleeper expiry (ROS2 control loop), scoped tick preemption under PostgreSQL (`PREEMPT_NONE` semantics for one scope), `TTWU_QUEUE` off, `NEXT_BUDDY` per scope, scoped arm of the real-time case with five per-cycle entries left Native.

**Setup.** Described in each analysis; jobs named in the tables (2936, 3056, 3085, 3372-3395, 2650, 2492-2508).

Real-time results (all jobs):

| job | configuration | phase | image | status | requested_period_us | requested_seconds | minimum_thread_cycles | observed_max_latency_us | postgres_tps | postgres_p99_ms | limit | requested_update_rate_hz | observed_joint_positions | reported_joint_state_rates_hz | max_reported_state_delivery_gap_ms | max_logged_overrun_loop_ms | reported_lost_state_messages | postgres_integrity_rc | pairs | median_paired_max_ratio | median_paired_gap_us | median_postgres_cost_ratio | native_worst_us | aot_worst_us |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1021 | userspace-base | application-build |  | passed |  |  |  |  |  |  | static cyclictest and stress-ng built; no guest |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 1022 | 02-network | full-pilot | native | failed |  |  |  |  |  |  | Native guest reached initdb; missing snowball_create.sql |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 1023 | userspace-base | postgres-build |  | failed |  |  |  |  |  |  | no-pie link flag conflicted with standard shared extensions |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 1024 | userspace-base | postgres-build |  | passed |  |  |  |  |  |  | standard PostgreSQL server and extension install; no guest |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 1025 | 02-network | host-preparation |  | failed |  |  |  |  |  |  | dependency resolver treated static client as dynamic; no guest |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 1026 | 02-network | full-pilot | native | failed |  |  |  |  |  |  | Native network config lacks signalfd; PostgreSQL bootstrap stopped |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 1027 | 02-network | timer-tools-pilot | native | failed |  |  |  |  |  |  | guest timed out; POSIX timers disabled |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 1028 | 02-network | timer-tools-pilot | native | failed |  |  |  |  |  |  | count-bounded guest timed out; raw serial retained |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 1029 | 02-network | timer-tools-pilot | native | partial | 1000 | 2 | 1796 | 156784 |  |  | interrupted after diagnostic stop; no PostgreSQL; 1796 of 2000 requested cycles minimum; no timing pair |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 1030 | userspace-base | application-build |  | passed |  |  |  |  |  |  | incremental builds retain previous and new raw logs; no guest |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 1031 | 04-isolation-per-object | full-pilot | aot | passed | 1000 | 2 | 379 | 125069 | 2143.564714 | 90.359 | one two-second pilot; same-config Native unavailable; no timing pair; per-object rung folder archived under archive/experiments/measure/rungs/ |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 1032 | 04-isolation-per-object | sampled-pilot | aot | passed | 1000 | 2 | 373 | 80605 | 1855.485289 | 91.795 | instrumented attribution; no timing comparison or worst-spike causality; per-object rung folder archived under archive/experiments/measure/rungs/ |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 1033 | userspace-base | ros2-download |  | passed |  |  |  |  |  |  | APT signed repository handling; 79.7 MB downloaded; no host installation or guest execution |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 1034 | userspace-base | ros2-staging |  | passed |  |  |  |  |  |  | parallel package extraction into the existing application base; guest closure and launch pending |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 1036 | 02-network | ros2-startup | aot | failed | 1000 |  |  |  |  |  | RMW and NumPy loader failures; actual network AOT image5444608 bytes | 1000 |  |  |  |  |  |  |  |  |  |  |  |  |
| 1039 | 02-network | ros2-startup | aot | failed | 1000 |  |  |  |  |  | multiarch loads fixed; network AOT epoll and flock return ENOSYS | 1000 |  |  |  |  |  |  |  |  |  |  |  |  |
| 1041 | 04-isolation | ros2-startup | native | failed | 1000 |  |  |  |  |  | Native controller FIFO50 starts; robot-description process lacks vendor DSO | 1000 |  |  |  | 3.108825 |  |  |  |  |  |  |  |  |
| 1042 | 04-isolation | submission |  | failed |  |  |  |  |  |  | Makefile path typo; no guest started; corrected by1043 |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 1043 | 04-isolation | full-pilot | native | passed | 1000 | 2 | 459 | 88708 | 1914.448487 | 57.793 | restored Native two-second pilot; not paired with historical AOT per-object pilot |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 1044 | 04-isolation | ros2-startup | native | passed | 1000 |  |  |  |  |  | standard simulated-hardware dataflow passes; one reported lost state message; no timing comparison | 1000 | [1.0] | [250.029, 248.054, 248.312] | 26.0 | 3.975525 | 1 |  |  |  |  |  |  |  |
| 1046 | 04-isolation | ros2-load-pilot | native | passed | 1000 | 10 |  |  | 2600.233256 | 58.843 | ten-second PG/stress interference diagnostic; delivery gaps are not control-loop worst latency | 1000 | [1.0] | [220.392, 220.616] | 42.0 | 5.107765 | 1 |  |  |  |  |  |  |  |
| 1045 | 04-isolation | full-pairs |  | dependency_failed |  |  |  |  |  |  | Build1035 failed at AOT vmlinux link; timing job never started; no paired result |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 1054 | 04-isolation | constant-pool-host-control |  | failed |  |  |  |  |  |  | Host pytest dependency absent; no unit test or guest started; shared test requirements installed for retry1055 |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 1055 | 04-isolation | constant-pool-host-control |  | partial |  |  |  |  |  |  | One collector/linker regression passed; Native prerequisite relink then failed before fixed guest controls |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 1056 | 04-isolation | source-controls-preparation |  | failed |  |  |  |  |  |  | MAKEFLAGS old-target option did not reach recursive make; failed AOT Native relink before guest; explicit wrapper used next |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 1057 | 04-isolation | source-controls | native | passed |  |  |  |  |  |  | 38 expected source-control outcomes matched on the retained ordinary isolation Native base |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 1063 | userspace-base | postgres-integrity-tools |  | passed |  |  |  |  |  |  | Incremental existing PostgreSQL install stages pg_amcheck client; extension still missing; no guest |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 1064 | 04-isolation | postgres-integrity-pilot | native | failed | 1000 | 2 | 272 | 182559 | 710.348448 | 312.034 | Post-load pg_amcheck could not install missing contrib/amcheck extension; diagnostic during Source rebuild; no paired result |  |  |  |  |  |  | 1 |  |  |  |  |  |  |
| 1065 | userspace-base | postgres-amcheck-extension |  | passed |  |  |  |  |  |  | Standard contrib/amcheck built and installed in the existing PostgreSQL source/build; no guest |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 1066 | 04-isolation | postgres-integrity-pilot | native | passed | 1000 | 2 | 269 | 122962 | 873.035029 | 364.449 | pg_amcheck four jobs completed279/279 relations and2701/2701 pages; diagnostic during Source rebuild; no live replacement or paired result |  |  |  |  |  |  | 0 |  |  |  |  |  |  |
| 1058 | 04-isolation | constant-pool-image-repair | aot | passed |  |  |  |  |  |  | AOT link completed on the retained Native base; execution established separately by1059; no coverage publication |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 1059 | 04-isolation | full-pilot | aot | passed | 1000 | 2 | 499 | 10389 | 4778.558693 | 21.286 | Repaired ordinary isolation AOT full two-second pilot; not a paired timing result |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 1060 | 04-isolation | full-pairs | native/aot | passed | 1000 | 60 |  |  |  |  | Ten alternating pinned pairs on stable images; shared-host worst-case spread; requested1kHz unachieved; no specialization claim |  |  |  |  |  |  |  | 10 | 0.6998868255222435 | -2026.0 | 1.0634654843163838 | 582502 | 589187 |
| 1061 | 04-isolation | ros2-load-pilot | aot | passed | 1000 | 10 |  |  | 4365.011277 | 26.066 | Both standard controllers active; eight statuses zero; position1.0; one reported state loss; unpaired diagnostic | 1000 | [1.0] | [238.018, 241.049] | 11.0 | 3.069463 | 1 |  |  |  |  |  |  |  |
| 1062 | 04-isolation | sampled-pair | native/aot | passed | 1000 | 60 |  |  |  |  | Single separately QMP-sampled pair; all-vCPU mixed activity; no causal maximum attribution or official timing replacement |  |  |  |  |  |  |  | 1 | 1.096140350877193 | 411 | 1.046225843895955 | 4275 | 4686 |
| 1073 | 04-isolation | body-comparison | native/aot | passed |  |  |  |  |  |  | Static compare_bodies output on the paired cohort images; no guest or speedup result |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 1074 | 04-isolation | event-traced-pair | native/aot | passed | 1000 | 60 |  |  |  |  | Single separately tracefs-instrumented pair; no10ms marker; finite ring overwrote old events; large paired-run tails not reproduced; FIFO context reprocessed readonly |  |  |  |  |  |  |  | 1 | 0.9468983828143858 | -220 | 1.0973421271377912 | 4143 | 3923 |
| 1102 | 04-isolation | high-resolution-full-pairs | native/aot | passed | 1000 | 60 |  |  |  |  | Ten alternating pinned pairs after producer1101; HZ1000 and high-resolution timers recorded; second-scale tails retained; no specialization or causal attribution |  |  |  |  |  |  |  | 10 | 2.2591161933834174 | 461279.5 | 1.2338863292066877 | 1928896 | 3068138 |
| 1126 | 04-isolation | event-traced-pair | native/aot | passed | 1000 | 60 |  |  |  |  | Single instrumented pair; no threshold marker; overwritten ring events prevent maximum attribution; host contention retained |  |  |  |  |  |  |  | 1 | 0.795247724974722 | -1215 | 1.09149989869128 | 5934 | 4719 |
| 1127 | 04-isolation | ros2-load-pilot | native | passed | 1000 | 10 |  |  | 6013.892342 | 14.117 | Activation and position flow pass; frequency observer only reported discovery warning; short diagnostic | 1000 | [1.0] | [] |  | 22.765544 | 1 |  |  |  |  |  |  |  |
| 1128 | 04-isolation | ros2-load-pilot | aot | passed | 1000 | 10 |  |  | 4374.362172 | 18.018 | Activation and position flow pass; state delivery rate below request; short diagnostic | 1000 | [1.0] | [968.323, 964.762] | 18 | 8.582475 | 1 |  |  |  |  |  |  |  |
| 1129 | 04-isolation | host-contention-full-pairs | native/aot | passed | 1000 | 60 |  |  |  |  | Ten alternating pinned pairs after producer1125 and CI departure; all tails and host records retained; no causal compiler gain |  |  |  |  |  |  |  | 10 | 1.117464422223739 | 561.5 | 1.0530051990919698 | 6525 | 6131 |
| 1153 | 04-isolation | streamed-trace-diagnostic | native | failed | 1000 | 60 | 0 | 35345 |  |  | 123c4675e5; Native capture reader rc 0 / zero loss; JSON parser failed on -nan; no compiled arm |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 1154 | 04-isolation | streamed-trace-diagnostic | native | failed | 1000 | 60 | 0 | 178627 |  |  | a581ac6639; Native capture reader rc 0 / zero loss; nested gzip reader mode inference failed; no compiled arm |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 1155 | 04-isolation | streamed-trace-diagnostic | alternating | passed_early_stopped_diagnostic | 1000 | 60 |  |  |  |  | eb5b63a099; one instrumented pair; 10 ms stop; compiled maximum exceeds captured marker; not the ten-pair baseline |  |  |  |  |  |  |  | 1 | 4.311131554737811 | 53988 | 0.9632019913884708 | 16305 | 70293 |
| 1323 | 04-isolation | current_image_ten_paired_1khz | native/aot | completed | 1000 | 60 |  |  |  |  | current c6 base/1300 image; zero reported steal is not host exclusivity; cumulative host runnable wait is not individual-tail attribution; no new compiler runtime gain |  |  |  |  |  |  |  | 10 | 1.0857774026172593 | 1631.5 | 1.0373328452375525 | 650619 | 309199 |
| 1337 | 04-isolation | ros2-alternating-pairs |  | interrupted_at_cycle3_native_position_type_discovery |  |  |  |  |  |  | eight_collected_arms_three_completed_pairs_fourth_native_position_query_rc1_other_statuses0_no_ten_pair_claim | 1000 |  |  |  |  |  |  | 3 |  |  |  |  |  |
| 1341 | 04-isolation | ros2-alternating-pairs |  | twenty_arms_all_eight_statuses_zero_ten_complete_pairs |  |  |  |  |  |  | logged_loop_max_ratio1.2188066171_gap0.503734ms_not_full_loop_latency_state_delivery_only_nine_pairs_host_exposure_retained | 1000 |  |  |  |  |  |  | 10 |  |  | 1.066732552447596 |  |  |
| 1403 | 04-isolation | restored_full_ten_paired_1khz | native/aot | completed | 1000 | 60 |  |  |  |  | actual4dfb4a0b7b_kernel4e83a3af00_host_exposure_all_arms_no_causal_kernel_attribution_no_tail_exclusion |  |  |  |  |  |  |  | 10 | 0.9676118674228527 | -1829.0 | 1.0476411259971 | 258467 | 295602 |
| 1406 | 04-isolation | ros2-alternating-pairs |  | twenty_arms_all_statuses_zero_seventeen_target_first_positions_three_zero |  |  |  |  |  |  | ten_status_pairs_not_ten_observed_command_application_pairs_logged_loop_ratio0.9434346477_gap_minus0.174992ms_state_gaps_seven_pairs | 1000 |  |  |  |  |  |  | 10 |  |  | 1.0676001618880528 |  |  |
| 1432 | 04-isolation | ros2-retained-status-and-position-report |  | passed_host_replay |  |  |  |  |  |  | actual4e563ed86a_no_guest_original_raw_retained_same_numeric_ratios | 1000 |  |  |  |  |  |  | 10 |  |  |  |  |  |
| 1610 | host-only | ros2-observer-receipt-old-code |  | expected_missing_field_failure |  |  |  |  |  |  | 0.85 s; generated observation shell with substituted ROS child; no project compiler/kernel product or guest |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 1611 | host-only | ros2-observer-receipt-fixed |  | one_existing_item_passed |  |  |  |  |  |  | 3.82 s; eight workers4GiB; 23/0 exit statuses and legacy null; includes installed clang memfd helper; no KVM |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 1851 | 04-isolation/c6426300d8/relink1804 | cyclictest-ten-pairs |  | passed | 1000 | 60 |  |  |  |  | shared KVM; host load1 4.63..7.39; no RT bound; image identities in arms/pairs-20261121.csv |  |  |  |  |  |  |  | 10 | 1.0901266323703998 | 455.5 | 1.057465612271209 | 12188 | 19243 |
(54 rows)

Scheduler scopes: NEXT_BUDDY, TTWU and wakeup, newidle:

| phase | application | throughput | latency_ms | latency_metric | returncode | errors | start_uptime | end_uptime | cgroup | publication_rc | linked | restored | tiers |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| global-off | nginx | 15379.62 | 98.63 | p99 | 0 | {"connect": 0, "http": 0, "read": 0, "timeout": 0, "write": 0} | 15.90 25.09 | 36.73 25.24 | 0::/sched-nginx |  |  |  | {} |
| global-off | postgres | 51286.7054 | 4.875 | average | 0 | {"error_messages": 0, "failed_transactions": 0.0} | 15.90 25.09 | 36.69 25.22 | 0::/sched-postgres |  |  |  | {} |
| global-on | nginx | 16235.99 | 52.91 | p99 | 0 | {"connect": 0, "http": 0, "read": 0, "timeout": 0, "write": 0} | 43.81 30.35 | 63.96 30.46 | 0::/sched-nginx | 0 | 1 | 1 | {"trusted": 1, "verified": 0} |
| global-on | postgres | 54286.696209 | 4.605 | average | 0 | {"error_messages": 0, "failed_transactions": 0.0} | 43.81 30.35 | 63.95 30.46 | 0::/sched-postgres | 0 | 1 | 1 | {"trusted": 1, "verified": 0} |
| nginx-on-postgres-off | nginx | 9001.65 | 98.69 | p99 | 0 | {"connect": 0, "http": 0, "read": 0, "timeout": 0, "write": 0} | 69.23 30.91 | 89.43 31.15 | 0::/sched-nginx | 0 | 1 | 1 | {"trusted": 1, "verified": 0} |
| nginx-on-postgres-off | postgres | 24978.404606 | 10.009 | average | 0 | {"error_messages": 0, "failed_transactions": 0.0} | 69.23 30.91 | 89.39 31.14 | 0::/sched-postgres | 0 | 1 | 1 | {"trusted": 1, "verified": 0} |
(6 rows)

| phase | application | throughput | latency_ms | latency_metric | returncode | errors | start_uptime | end_uptime | cgroup | publication_rc | linked | restored | tiers | job | execution_mode |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| global-on | nginx | 15261.37 | 145.99 | p99 | 0 | {"connect": 0, "http": 0, "read": 0, "timeout": 0, "write": 0} | 17.07 24.74 | 37.28 24.96 | 0::/sched-nginx |  |  |  | {} | 3056 | trusted |
| global-on | postgres | 51712.56826 | 4.834 | average | 0 | {"error_messages": 0, "failed_transactions": 0.0} | 17.07 24.75 | 37.28 24.96 | 0::/sched-postgres |  |  |  | {} | 3056 | trusted |
| global-off | nginx | 17893.26 | 34.97 | p99 | 0 | {"connect": 0, "http": 0, "read": 0, "timeout": 0, "write": 0} | 43.26 27.59 | 63.35 27.70 | 0::/sched-nginx | 0 | 1 | 1 | {"trusted": 1, "verified": 0} | 3056 | trusted |
| global-off | postgres | 87775.583799 | 2.848 | average | 0 | {"error_messages": 0, "failed_transactions": 0.0} | 43.26 27.59 | 63.35 27.71 | 0::/sched-postgres | 0 | 1 | 1 | {"trusted": 1, "verified": 0} | 3056 | trusted |
| nginx-on-postgres-off | nginx | 13835.18 | 38.26 | p99 | 0 | {"connect": 0, "http": 0, "read": 0, "timeout": 0, "write": 0} | 68.52 28.08 | 88.60 28.26 | 0::/sched-nginx | 0 | 1 | 1 | {"trusted": 1, "verified": 0} | 3056 | trusted |
| nginx-on-postgres-off | postgres | 89609.92613 | 2.79 | average | 0 | {"error_messages": 0, "failed_transactions": 0.0} | 68.52 28.08 | 88.60 28.26 | 0::/sched-postgres | 0 | 1 | 1 | {"trusted": 1, "verified": 0} | 3056 | trusted |
| global-on | nginx | 14924.67 | 106.35 | p99 | 0 | {"connect": 0, "http": 0, "read": 0, "timeout": 0, "write": 0} | 17.21 22.71 | 37.37 22.85 | 0::/sched-nginx |  |  |  | {} | 3085 | normal |
| global-on | postgres | 60946.603862 | 4.102 | average | 0 | {"error_messages": 0, "failed_transactions": 0.0} | 17.21 22.71 | 37.37 22.86 | 0::/sched-postgres |  |  |  | {} | 3085 | normal |
| global-off | nginx | 15800.0 | 609.07 | p99 | 0 | {"connect": 0, "http": 0, "read": 0, "timeout": 0, "write": 0} | 43.24 25.19 | 63.40 25.53 | 0::/sched-nginx | 0 | 1 | 1 | {"trusted": 0, "verified": 1} | 3085 | normal |
| global-off | postgres | 78708.952529 | 3.176 | average | 0 | {"error_messages": 0, "failed_transactions": 0.0} | 43.24 25.19 | 63.33 25.45 | 0::/sched-postgres | 0 | 1 | 1 | {"trusted": 0, "verified": 1} | 3085 | normal |
| nginx-on-postgres-off | nginx | 14260.85 | 36.67 | p99 | 0 | {"connect": 0, "http": 0, "read": 0, "timeout": 0, "write": 0} | 68.65 26.05 | 88.75 26.19 | 0::/sched-nginx | 0 | 1 | 1 | {"trusted": 0, "verified": 1} | 3085 | normal |
| nginx-on-postgres-off | postgres | 84943.903391 | 2.943 | average | 0 | {"error_messages": 0, "failed_transactions": 0.0} | 68.65 26.05 | 88.74 26.17 | 0::/sched-postgres | 0 | 1 | 1 | {"trusted": 0, "verified": 1} | 3085 | normal |
(12 rows)

| phase | application | throughput | latency_ms | latency_metric | returncode | errors | start_uptime | end_uptime | cgroup | publication_rc | linked | restored | tiers |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| global-on | nginx | 13776.89 | 120.44 | p99 | 0 | {"connect": 0, "http": 0, "read": 0, "timeout": 0, "write": 0} | 20.28 28.69 | 40.57 28.93 | 0::/sched-nginx |  |  |  | {} |
| global-on | postgres | 38987.931122 | 6.412 | average | 0 | {"error_messages": 0, "failed_transactions": 0.0} | 20.28 28.70 | 40.56 28.92 | 0::/sched-postgres |  |  |  | {} |
| global-off | nginx | 11727.57 | 81.69 | p99 | 0 | {"connect": 0, "http": 0, "read": 0, "timeout": 0, "write": 0} | 46.58 31.50 | 66.69 31.72 | 0::/sched-nginx | 0 | 1 | 1 | {"trusted": 1, "verified": 0} |
| global-off | postgres | 39548.141959 | 6.321 | average | 0 | {"error_messages": 0, "failed_transactions": 0.0} | 46.58 31.50 | 66.69 31.72 | 0::/sched-postgres | 0 | 1 | 1 | {"trusted": 1, "verified": 0} |
| nginx-on-postgres-off | nginx | 4743.2 | 260.41 | p99 | 0 | {"connect": 0, "http": 0, "read": 0, "timeout": 0, "write": 0} | 72.15 31.97 | 92.52 32.79 | 0::/sched-nginx | 0 | 1 | 1 | {"trusted": 1, "verified": 0} |
| nginx-on-postgres-off | postgres | 18524.314289 | 13.496 | average | 0 | {"error_messages": 0, "failed_transactions": 0.0} | 72.16 31.97 | 92.58 32.80 | 0::/sched-postgres | 0 | 1 | 1 | {"trusted": 1, "verified": 0} |
(6 rows)

| phase | application | throughput | latency_ms | latency_metric | returncode | errors | start_uptime | end_uptime | cgroup | publication_rc | linked | restored | tiers |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| global-on | nginx | 18897.15 | 80.72 | p99 | 0 | {"connect": 0, "http": 0, "read": 0, "timeout": 0, "write": 0} | 79.84 137.79 | 100.00 137.99 | 0::/sched-nginx |  |  |  | {} |
| global-on | cockroach | 1736.2 | 486.5 | p99 | 0 | {"operations": 34749, "workload_errors": 0} | 79.84 137.79 | 103.08 138.16 | 0::/sched-cockroach |  |  |  | {} |
| global-off | nginx | 20972.18 | 51.02 | p99 | 0 | {"connect": 0, "http": 0, "read": 0, "timeout": 0, "write": 0} | 112.33 140.87 | 132.44 141.07 | 0::/sched-nginx | 0 | 1 | 1 | {"trusted": 1, "verified": 0} |
| global-off | cockroach | 1561.7 | 352.3 | p99 | 0 | {"operations": 31240, "workload_errors": 0} | 112.33 140.87 | 134.19 141.19 | 0::/sched-cockroach | 0 | 1 | 1 | {"trusted": 1, "verified": 0} |
| nginx-on-cockroach-off | nginx | 20201.48 | 45.04 | p99 | 0 | {"connect": 0, "http": 0, "read": 0, "timeout": 0, "write": 0} | 145.16 142.82 | 165.29 142.98 | 0::/sched-nginx | 0 | 1 | 1 | {"trusted": 1, "verified": 0} |
| nginx-on-cockroach-off | cockroach | 1654.5 | 318.8 | p99 | 0 | {"operations": 33093, "workload_errors": 0} | 145.16 142.82 | 167.22 143.09 | 0::/sched-cockroach | 0 | 1 | 1 | {"trusted": 1, "verified": 0} |
(6 rows)

Scoped tick preemption (PREEMPT_NONE semantics):

| job | stage | returncode | application | segment | tps | p99_ms | note |
|---|---|---|---|---|---|---|---|
| host | producer-dry-run | 0 |  |  |  |  | one complete sched_tick root; no guest or image build |
| 2920 | component-preparation | 0 |  |  |  |  | one prepared sched_tick entry; 20.64s queue runtime |
| host | network-dry-run | 0 |  |  |  |  | 8 vCPUs;128 clients;8 threads;simple-update;max_connections160;two scoped publications |
| 2925 | application-window | 0 | http/selected | 0 | 1358.3884341763116 | 13.940332 | image |
| 2925 | application-window | 0 | http/peer | 0 | 871.1367798389697 | 18.260893 | image |
| 2925 | application-window | 0 | redis/selected | 0 | 1091.5919445360691 | 24.225098 | image |
| 2925 | application-window | 0 | redis-get/selected | 0 | 1095.5316248986705 | 23.774178 | image |
| 2925 | application-window | 0 | http/selected | 1 | 1576.4905100411509 | 13.779749 | scoped tick candidate |
| 2925 | application-window | 0 | http/peer | 1 | 927.6392651365888 | 17.473187 | scoped tick candidate |
| 2925 | application-window | 0 | redis/selected | 1 | 780.3219453201398 | 35.231429 | scoped tick candidate |
| 2925 | application-window | 0 | redis-get/selected | 1 | 781.7775846805539 | 35.29542 | scoped tick candidate |
| 2925 | application-window | 0 | http/selected | 2 | 1410.5303445137122 | 13.096075 | image |
| 2925 | application-window | 0 | http/peer | 2 | 859.0769418053799 | 16.6984 | image |
| 2925 | application-window | 0 | redis/selected | 2 | 1050.626289306168 | 25.673359 | image |
| 2925 | application-window | 0 | redis-get/selected | 2 | 1060.8265445421503 | 25.882332 | image |
| 2925 | application-window | 0 | postgres/selected | 0 | 6168.250396732852 | 82.118 | image |
| 2925 | application-window | 0 | postgres/selected | 1 | 6533.066471026318 | 66.205 | scoped tick candidate |
| 2925 | application-window | 0 | postgres/selected | 2 | 6415.870976620798 | 61.995 | image |
| 2925 | policy-update | 0 |  | 1 |  |  | 3.192214 ms |
| 2925 | policy-update | 0 |  | 2 |  |  | 8.437666 ms |
| 2925 | postgres-integrity | 0 | postgres |  |  |  | 612079 transactions;0 failures;amcheck0;3/3 windows;1 root;2 policy loads |
| 3001 | application-window-256 | 0 | http/selected | 0 | 1379.2390415039945 | 8.492045 | image;8vCPU/256clients;host_loadmax=9.26;vcpu_wait_ms=733.4002 |
| 3001 | application-window-256 | 0 | http/peer | 0 | 1359.6022574637618 | 8.577277 | image;8vCPU/256clients;host_loadmax=9.26;vcpu_wait_ms=733.4002 |
| 3001 | application-window-256 | 0 | redis/selected | 0 | 1450.9251326388203 | 12.452127 | image;8vCPU/256clients;host_loadmax=9.26;vcpu_wait_ms=733.4002 |
| 3001 | application-window-256 | 0 | redis-get/selected | 0 | 1457.279203894524 | 12.375685 | image;8vCPU/256clients;host_loadmax=9.26;vcpu_wait_ms=733.4002 |
| 3001 | application-window-256 | 0 | http/selected | 1 | 1481.5392596250515 | 7.865282 | upstream;8vCPU/256clients;host_loadmax=9.59;vcpu_wait_ms=688.62513 |
| 3001 | application-window-256 | 0 | http/peer | 1 | 1399.3521679872654 | 8.285541 | upstream;8vCPU/256clients;host_loadmax=9.59;vcpu_wait_ms=688.62513 |
| 3001 | application-window-256 | 0 | redis/selected | 1 | 1452.3060461360014 | 12.094269 | upstream;8vCPU/256clients;host_loadmax=9.59;vcpu_wait_ms=688.62513 |
| 3001 | application-window-256 | 0 | redis-get/selected | 1 | 1461.3599899708959 | 12.321304 | upstream;8vCPU/256clients;host_loadmax=9.59;vcpu_wait_ms=688.62513 |
| 3001 | application-window-256 | 0 | http/selected | 2 | 1395.64054804322 | 8.358472 | image;8vCPU/256clients;host_loadmax=10.13;vcpu_wait_ms=473.06559 |
| 3001 | application-window-256 | 0 | http/peer | 2 | 1365.0518058993916 | 8.475765 | image;8vCPU/256clients;host_loadmax=10.13;vcpu_wait_ms=473.06559 |
| 3001 | application-window-256 | 0 | redis/selected | 2 | 1367.3201095698173 | 13.002098 | image;8vCPU/256clients;host_loadmax=10.13;vcpu_wait_ms=473.06559 |
| 3001 | application-window-256 | 0 | redis-get/selected | 2 | 1383.064805635125 | 13.08255 | image;8vCPU/256clients;host_loadmax=10.13;vcpu_wait_ms=473.06559 |
| 3001 | application-window-256 | 0 | postgres/selected | 0 | 10902.031723420765 | 72.1 | image;8vCPU/256clients;host_loadmax=9.26;vcpu_wait_ms=733.4002 |
| 3001 | application-window-256 | 0 | postgres/selected | 1 | 11766.682313664436 | 52.109 | upstream;8vCPU/256clients;host_loadmax=9.59;vcpu_wait_ms=688.62513 |
| 3001 | application-window-256 | 0 | postgres/selected | 2 | 10390.961340944988 | 79.076 | image;8vCPU/256clients;host_loadmax=10.13;vcpu_wait_ms=473.06559 |
| 3001 | whole-cohort-256 | 0 | postgres | all3 |  |  | 1012576transactions/0failed;amcheck0;2updates3.131498/13.060276ms;detach0;8000Rediskeysmatch;clienterrors0;35937networklatecompletions;6procchildrenobservererrors |
| 3001 | warmup-256 | 0 | postgres |  |  |  | 5secondwarmup0processed/0failed;does not establish effective prewarming |
| host | global-scoped-network-dry-run | 0 | allservices |  |  |  | one resident graph/image-global-database policies;8vCPU256clients;pycompile andshellsyntax0 |
| 3069 | global-scoped-preflight | 0 | http/selected | 0 | 1443.6429834168396 | 8.466653 | image;3second finite preflight;hostseconds=2.7229724004864693 |
| 3069 | global-scoped-preflight | 0 | http/peer | 0 | 1345.2211264960274 | 8.857733 | image;3second finite preflight;hostseconds=2.7229724004864693 |
| 3069 | global-scoped-preflight | 0 | redis/selected | 0 | 1374.2335395435803 | 14.933416 | image;3second finite preflight;hostseconds=2.7229724004864693 |
| 3069 | global-scoped-preflight | 0 | redis-get/selected | 0 | 1374.9680310131384 | 14.26551 | image;3second finite preflight;hostseconds=2.7229724004864693 |
| 3069 | global-scoped-preflight | 0 | http/selected | 1 | 1368.0017342277579 | 8.301649 | global;3second finite preflight;hostseconds=3.355989897623658 |
| 3069 | global-scoped-preflight | 0 | http/peer | 1 | 1304.8311030676 | 8.75785 | global;3second finite preflight;hostseconds=3.355989897623658 |
| 3069 | global-scoped-preflight | 0 | redis/selected | 1 | 1474.6766679793452 | 10.614847 | global;3second finite preflight;hostseconds=3.355989897623658 |
| 3069 | global-scoped-preflight | 0 | redis-get/selected | 1 | 1491.6612244705198 | 9.960191 | global;3second finite preflight;hostseconds=3.355989897623658 |
| 3069 | global-scoped-preflight | 0 | http/selected | 2 | 1319.1968401176878 | 8.968256 | scoped;3second finite preflight;hostseconds=2.6675321627408266 |
| 3069 | global-scoped-preflight | 0 | http/peer | 2 | 1274.9611972833918 | 8.889063 | scoped;3second finite preflight;hostseconds=2.6675321627408266 |
| 3069 | global-scoped-preflight | 0 | redis/selected | 2 | 1494.6398981384543 | 10.046533 | scoped;3second finite preflight;hostseconds=2.6675321627408266 |
| 3069 | global-scoped-preflight | 0 | redis-get/selected | 2 | 1500.2630730750175 | 10.297059 | scoped;3second finite preflight;hostseconds=2.6675321627408266 |
| 3069 | global-scoped-preflight | 0 | postgres/selected | 0 | 10370.449203204545 | 61.866 | image;3second finite preflight;hostseconds=3.004595017 |
| 3069 | global-scoped-preflight | 0 | postgres/selected | 1 | 10658.947469915911 | 51.511 | global;3second finite preflight;hostseconds=3.008646031 |
| 3069 | global-scoped-preflight | 0 | postgres/selected | 2 | 10829.773062065582 | 50.518 | scoped;3second finite preflight;hostseconds=3.007265232 |
| 3069 | global-scoped-preflight-status | 0 | allservices | all3 |  |  | one graph/3policies/2updates/detach0;8000Rediskeys0mismatch;amcheck0;5swarmup0transactions;hostlate_completions70999;96452raw48914inside47538outside;48crosswindowend |
| host | global-scoped-cohort-dry-run | 0 | allservices |  |  |  | 3x30s/8vCPU256clients;no guest execution |
| 3070 | global-scoped-cohort | 0 | http/selected | 0 | 1360.3435094198544 | 8.825355 | image;8vCPU256clients;hostseconds=29.76086534000933;vcpu_wait_ms=465.02633 |
| 3070 | global-scoped-cohort | 0 | http/peer | 0 | 1212.296738949214 | 10.68354 | image;8vCPU256clients;hostseconds=29.76086534000933;vcpu_wait_ms=465.02633 |
| 3070 | global-scoped-cohort | 0 | redis/selected | 0 | 1317.0651979431896 | 15.342234 | image;8vCPU256clients;hostseconds=29.76086534000933;vcpu_wait_ms=465.02633 |
| 3070 | global-scoped-cohort | 0 | redis-get/selected | 0 | 1321.567755193091 | 15.229041 | image;8vCPU256clients;hostseconds=29.76086534000933;vcpu_wait_ms=465.02633 |
| 3070 | global-scoped-cohort | 0 | http/selected | 1 | 1485.2800138361692 | 8.141298 | global;8vCPU256clients;hostseconds=29.879887688905;vcpu_wait_ms=314.44265 |
| 3070 | global-scoped-cohort | 0 | http/peer | 1 | 1342.5418601856225 | 9.752387 | global;8vCPU256clients;hostseconds=29.879887688905;vcpu_wait_ms=314.44265 |
| 3070 | global-scoped-cohort | 0 | redis/selected | 1 | 1448.1312798262966 | 14.222855 | global;8vCPU256clients;hostseconds=29.879887688905;vcpu_wait_ms=314.44265 |
| 3070 | global-scoped-cohort | 0 | redis-get/selected | 1 | 1446.3909787735818 | 14.292597 | global;8vCPU256clients;hostseconds=29.879887688905;vcpu_wait_ms=314.44265 |
| 3070 | global-scoped-cohort | 0 | http/selected | 2 | 1440.8990046502008 | 8.378043 | scoped;8vCPU256clients;hostseconds=30.029169192537665;vcpu_wait_ms=358.24251 |
| 3070 | global-scoped-cohort | 0 | http/peer | 2 | 1322.3143053144324 | 9.182702 | scoped;8vCPU256clients;hostseconds=30.029169192537665;vcpu_wait_ms=358.24251 |
| 3070 | global-scoped-cohort | 0 | redis/selected | 2 | 1464.6425852810357 | 13.221739 | scoped;8vCPU256clients;hostseconds=30.029169192537665;vcpu_wait_ms=358.24251 |
| 3070 | global-scoped-cohort | 0 | redis-get/selected | 2 | 1469.6710294258548 | 13.040706 | scoped;8vCPU256clients;hostseconds=30.029169192537665;vcpu_wait_ms=358.24251 |
| 3070 | global-scoped-cohort | 0 | postgres/selected | 0 | 9820.37977829969 | 126.632 | image;8vCPU256clients;hostseconds=30.011568458;vcpu_wait_ms=465.02633 |
| 3070 | global-scoped-cohort | 0 | postgres/selected | 1 | 11140.025267588957 | 73.895 | global;8vCPU256clients;hostseconds=30.017167104;vcpu_wait_ms=314.44265 |
| 3070 | global-scoped-cohort | 0 | postgres/selected | 2 | 10747.073600648768 | 79.171 | scoped;8vCPU256clients;hostseconds=30.018869507;vcpu_wait_ms=358.24251 |
| 3070 | global-scoped-cohort-status | 0 | allservices | all3 |  |  | 995495transactions/0failed;951732inside43763outside;amcheck0;2updates25.468783/1.534128ms;detach0;8000Rediskeys0mismatch;clienterrors0;hostlate_completions99020;550953raw497167inside53786outside;48crosswindowend;8finalvcpuobservationsmissing |
(72 rows)

Scoped sleeper expiry:

| cycle | image | execution_p99_us_scoped_over_shared | execution_max_us_scoped_over_shared | inter_completion_p99_us_scoped_over_shared | inter_completion_max_us_scoped_over_shared | postgres_tps_scoped_over_shared |
|---|---|---|---|---|---|---|
| 0 | native |  |  |  |  |  |
| 0 | aot |  |  |  |  |  |
| 1 | native |  |  |  |  |  |
| 1 | aot |  |  |  |  |  |
| 2 | native |  |  |  |  |  |
| 2 | aot |  |  |  |  |  |
| 3 | native |  |  |  |  |  |
| 3 | aot |  |  |  |  |  |
| 4 | native |  |  |  |  |  |
| 4 | aot |  |  |  |  |  |
| 5 | native |  |  |  |  |  |
| 5 | aot |  |  |  |  |  |
| 6 | native |  |  |  |  |  |
| 6 | aot |  |  |  |  |  |
| 7 | native |  |  |  |  |  |
| 7 | aot |  |  |  |  |  |
| 8 | native |  |  |  |  |  |
| 8 | aot |  |  |  |  |  |
| 9 | native |  |  |  |  |  |
| 9 | aot |  |  |  |  |  |
(20 rows)

| cycle | image | execution_p99_us_scoped_over_shared | execution_max_us_scoped_over_shared | inter_completion_p99_us_scoped_over_shared | inter_completion_max_us_scoped_over_shared | postgres_tps_scoped_over_shared |
|---|---|---|---|---|---|---|
| 0 | native | 0.531364845702457 | 0.824119413085665 | 0.4179419021701094 | 0.7610259576317511 | 1.3198375757029457 |
| 0 | aot | 1.4292189688665877 | 1.0467529157095334 | 2.0290460659101432 | 0.016317582970403612 | 0.7850327930793891 |
| 1 | native | 1.2684394052839876 | 1.5585320052461704 | 1.7990990814597358 | 6.742149356999252 | 0.5830455499463011 |
| 1 | aot | 0.5011852876776017 | 0.14311584773780647 | 0.39431115640303044 | 0.09020827351868876 | 1.3881129365558498 |
| 2 | native | 1.9446263797840426 | 3.159546957361105 | 1.3258529971724506 | 1.4503535028029768 | 1.035148608897788 |
| 2 | aot | 0.4084542669235973 | 0.2659939595596472 | 0.6219296528375264 | 5.182350476385121 | 1.282525077050167 |
| 3 | native | 0.9569181093339187 | 1.0816356640214155 | 0.6067009195071326 | 3.392063515221994 | 1.238878552757263 |
| 3 | aot | 1.59782335522362 | 0.6490745805936424 | 0.7648230464600736 | 0.13111660342782874 | 1.2767658940063544 |
| 4 | native | 1.92602029982588 | 1.4759447514209618 | 0.9682639059578153 | 0.08761213725694467 | 1.0874117465656548 |
| 4 | aot | 1.155991310483914 | 0.3013125428642346 | 0.5874043910748609 | 2.8411949529039524 | 0.8002400692659143 |
| 5 | native | 1.6364224915624797 | 2.699467305771801 | 1.087016216996227 | 0.8894337429854385 | 0.7454610937643504 |
| 5 | aot | 0.8578068517909957 | 1.816860019534736 | 0.8445324532891784 | 135.75586548825513 | 0.15797446881309124 |
| 6 | native | 1.1076538885118523 | 1.4086798251720618 | 1.5230905514143842 | 1.1901707468512506 | 1.00349417923484 |
| 6 | aot | 1.195977542254863 | 1.3812690139290982 | 0.6693891737124755 | 16.12653730010678 | 1.3025149922149848 |
| 7 | native | 1.2287281368864778 | 1.0785657545201663 | 0.8418592162941354 | 0.44993954379072454 | 1.7036863249540828 |
| 7 | aot |  |  |  |  |  |
| 8 | native | 0.5859743799008418 | 4.030319388532781 | 0.824110871208302 | 2.4750766378372098 | 1.2718273502805761 |
| 8 | aot | 1.3148646367723555 | 2.941270500604149 | 3.102085025323765 | 11.549367728673639 | 0.22007715775787015 |
| 9 | native | 0.5926586398661 | 0.621077590944229 | 0.747199465827233 | 195.3533778642565 | 0.6787009591143236 |
| 9 | aot | 1.3759901132964618 | 1.637926836731531 | 1.083274006875089 | 0.7521625918855693 | 1.6099085734602303 |
(20 rows)

ROS2 scoped:

| cycle | aot_commands_completed | aot_observed_joint_positions | aot_statuses | aot_max_logged_overrun_loop_ms | aot_max_reported_state_delivery_gap_ms | aot_reported_lost_state_messages | aot_postgres_tps | aot_postgres_p99_ms | aot_median_reported_state_rate_hz | aot_host_load1_max | aot_host_vcpu_runqueue_wait_ms | aot_guest_steal_fraction | native_commands_completed | native_observed_joint_positions | native_statuses | native_max_logged_overrun_loop_ms | native_max_reported_state_delivery_gap_ms | native_reported_lost_state_messages | native_postgres_tps | native_postgres_p99_ms | native_median_reported_state_rate_hz | native_host_load1_max | native_host_vcpu_runqueue_wait_ms | native_guest_steal_fraction | max_logged_overrun_loop_ms_gap | max_logged_overrun_loop_ms_ratio | max_reported_state_delivery_gap_ms_gap | max_reported_state_delivery_gap_ms_ratio | postgres_cost_ratio |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | False | [1.0] | {"command": 0, "controller-manager": 1, "controllers": 0, "database-client": 0, "position": 0, "robot-description": 0, "spawner": 0, "stress": 0} | 110.728259 | 8.0 | 1 | 2429.488818 | 46.843 | 950.56 | 5.26 | 5597.932815 | 0.0 | False | [1.0] | {"command": 0, "controller-manager": 1, "controllers": 0, "database-client": 0, "position": 0, "robot-description": 0, "spawner": 0, "stress": 0} | 59.235763 | 9.0 | 1 | 3402.404891 | 30.075 | 881.392 | 5.09 | 9806.983749 | 0.0 | 51.492495999999996 | 1.8692805391904885 | -1.0 | 0.8888888888888888 | 1.400461226983923 |
| 1 | False | [1.0] | {"command": 0, "controller-manager": 1, "controllers": 0, "database-client": 0, "position": 0, "robot-description": 0, "spawner": 0, "stress": 0} | 23.057562 | 5.0 | 1 | 3880.37174 | 22.481 | 918.399 | 13.46 | 1225.293178 | 0.0 | False | [1.0] | {"command": 0, "controller-manager": 1, "controllers": 0, "database-client": 0, "position": 0, "robot-description": 0, "spawner": 0, "stress": 0} | 1044.835193 | 24.0 | 1 | 2657.891849 | 48.963 | 432.424 | 23.5 | 12460.924823 | 0.0 | -1021.7776309999999 | 0.022068132997889938 | -19.0 | 0.20833333333333334 | 0.6849580470864887 |
| 2 | False | [1.0] | {"command": 0, "controller-manager": 1, "controllers": 0, "database-client": 0, "position": 0, "robot-description": 0, "spawner": 0, "stress": 0} | 89.467623 | 5.0 | 1 | 3965.817926 | 19.207 | 919.061 | 5.19 | 1246.009623 | 0.0 | False | [1.0] | {"command": 0, "controller-manager": 1, "controllers": 0, "database-client": 0, "position": 0, "robot-description": 0, "spawner": 0, "stress": 0} | 3.51901 | 3.0 | 1 | 4403.214565 | 18.158 | 953.7695 | 12.71 | 1245.007775 | 0.0 | 85.94861300000001 | 25.424088877269458 | 2.0 | 1.6666666666666667 | 1.1102916591637797 |
| 3 | False | [1.0] | {"command": 0, "controller-manager": 1, "controllers": 0, "database-client": 0, "position": 0, "robot-description": 0, "spawner": 0, "stress": 0} | 2.893948 | 21.0 | 1 | 4180.690124 | 20.396 | 729.2315 | 5.59 | 3037.463158 | 0.0 | False | [1.0] | {"command": 0, "controller-manager": 1, "controllers": 0, "database-client": 0, "position": 0, "robot-description": 0, "spawner": 0, "stress": 0} | 4.842556 | 16.0 | 1 | 3771.230626 | 30.088 | 854.7395 | 34.2 | 4809.827974 | 0.0 | -1.9486080000000001 | 0.5976075444455365 | 5.0 | 1.3125 | 0.9020593524381479 |
| 4 | False | [1.0] | {"command": 0, "controller-manager": 1, "controllers": 0, "database-client": 0, "position": 0, "robot-description": 0, "spawner": 0, "stress": 0} | 5.91968 | 13.0 | 1 | 791.616755 | 156.363 | 644.777 | 10.28 | 29516.207737 | 0.0 | False | [1.0] | {"command": 0, "controller-manager": 1, "controllers": 0, "database-client": 0, "position": 0, "robot-description": 0, "spawner": 0, "stress": 0} | 2.212482 | 4.0 | 1 | 4727.36514 | 17.42 | 998.815 | 13.97 | 1274.57896 | 0.0 | 3.7071979999999995 | 2.675583349378661 | 9.0 | 3.25 | 5.971785096943785 |
| 5 | False | [0.0] | {"command": 0, "controller-manager": 1, "controllers": 0, "database-client": 0, "position": 0, "robot-description": 0, "spawner": 0, "stress": 0} | 2.802589 | 6.0 | 1 | 4225.562654 | 18.243 | 834.549 | 3.98 | 1251.955957 | 0.0 | False | [1.0] | {"command": 0, "controller-manager": 1, "controllers": 0, "database-client": 0, "position": 0, "robot-description": 0, "spawner": 0, "stress": 0} | 3.94743 | 4.0 | 1 | 4953.832898 | 17.265 | 1014.781 | 6.84 | 1309.52228 | 0.0 | -1.144841 | 0.7099781376743857 | 2.0 | 1.5 | 1.1723487032692805 |
| 6 | False | [1.0] | {"command": 0, "controller-manager": 1, "controllers": 0, "database-client": 0, "position": 0, "robot-description": 0, "spawner": 0, "stress": 0} | 6.885652 | 5.0 | 1 | 4504.38251 | 18.58 | 940.4775 | 8.16 | 1315.949594 | 0.0 | False | [1.0] | {"command": 0, "controller-manager": 1, "controllers": 0, "database-client": 0, "position": 0, "robot-description": 0, "spawner": 0, "stress": 0} | 4.734739 | 20.0 | 1 | 2300.545298 | 64.957 | 603.127 | 25.07 | 18301.332161 | 0.0 | 2.150913 | 1.454283330084298 | -15.0 | 0.25 | 0.5107348882766175 |
| 7 | False | [1.0] | {"command": 0, "controller-manager": 1, "controllers": 0, "database-client": 0, "position": 0, "robot-description": 0, "spawner": 0, "stress": 0} | 38.800701 | 12.0 | 1 | 3772.050557 | 22.212 | 774.7525 | 6.07 | 1267.627448 | 0.0 | False | [1.0] | {"command": 0, "controller-manager": 1, "controllers": 0, "database-client": 0, "position": 0, "robot-description": 0, "spawner": 0, "stress": 0} | 4.000897 | 16.0 | 1 | 4178.502597 | 19.79 | 945.0035 | 7.28 | 1266.382507 | 0.0 | 34.799803999999995 | 9.69800047339384 | -4.0 | 0.75 | 1.107753603473242 |
| 8 | False | [1.0] | {"command": 0, "controller-manager": 1, "controllers": 0, "database-client": 0, "position": 0, "robot-description": 0, "spawner": 0, "stress": 0} | 18.493289 | 12.0 | 1 | 3841.474038 | 22.467 | 921.3834999999999 | 6.05 | 1316.326396 | 0.0 | False | [1.0] | {"command": 0, "controller-manager": 1, "controllers": 0, "database-client": 0, "position": 0, "robot-description": 0, "spawner": 0, "stress": 0} | 5.030404 | 6.0 | 1 | 4563.041121 | 17.844 | 1000.4780000000001 | 7.76 | 1249.364882 | 0.0 | 13.462885 | 3.676302937100082 | 6.0 | 2.0 | 1.187835991044644 |
| 9 | False | [1.0] | {"command": 0, "controller-manager": 1, "controllers": 0, "database-client": 0, "position": 0, "robot-description": 0, "spawner": 0, "stress": 0} | 19.258275 | 5.0 | 1 | 4433.236987 | 18.511 | 942.8725 | 6.35 | 1237.777628 | 0.0 | False | [1.0] | {"command": 0, "controller-manager": 1, "controllers": 0, "database-client": 0, "position": 0, "robot-description": 0, "spawner": 0, "stress": 0} | 13.947158 | 5.0 | 1 | 4643.120513 | 16.399 | 936.2035000000001 | 6.13 | 1268.576526 | 0.0 | 5.311117000000001 | 1.3808028130175338 | 0.0 | 1.0 | 1.0473431775958426 |
(10 rows)

| image | mode | arms_observed | execution_over_1000us | execution_samples | miss_share_percent |
|---|---|---|---|---|---|
| native | workloads | 8 | 496 | 138505 | 0.358 |
| native | process | 9 | 941 | 160379 | 0.587 |
| aot | workloads | 10 | 723 | 177060 | 0.408 |
| aot | process | 9 | 588 | 166086 | 0.354 |
(4 rows)

Scoped arm diagnostic guests (job 3372 onward):

| Job | Commit | Arm | Loop thread cycles | wakeup-to-run p50 / p99 / p999 / max (us) | wakeup-to-run over 100 / 500 / 1000 us | Cycles with run wall > 1000 us | Cycles preempted (by), off-CPU | irq+softirq in on-CPU segments, cycles > 1000 us | Host load1 max / vCPU wait ms |
|---|---|---|---|---|---|---|---|---|---|
| 3374 | 025bb3947b | control | 14,792 | 3 / 111 / 500 / 1,667 | 183 / 14 / 3 | 254 | 2 (migration/3, migration/0), 37 us | 69 us | 28.79 / 1,261.6 |
| 3373 | 025bb3947b | scoped, 853 entries | 18,811 | 3 / 75 / 265 / 4,545 | 95 / 7 / 1 | 49 | 3 (migration/0), 450 us | 429 us | 8.88 / 2,403.6 |
| 3389 | 2b7b9bb59b | scoped, 848 entries (5 Native) | 17,668 | 15 / 112 / 700 / 4,736 | 209 / 23 / 10 | 201 | 2 (migration/1, migration/0), 497 us | 149 us | 10.04 / 8,435.2 |

**Records.** [perf/realtime README](../../experiments/perf/realtime/README.md), [analysis](../../experiments/perf/realtime/analysis.md), [scheduler-scopes-20261130](../../experiments/perf/realtime/scheduler-scopes-20261130/analysis.md), [preempt-none-20261130](../../experiments/perf/realtime/preempt-none-20261130/analysis.md), [scoped-sleeper-20261129](../../experiments/perf/realtime/scoped-sleeper-20261129/analysis.md), [ros2-scoped-20261123](../../experiments/perf/realtime/ros2-scoped-20261123/analysis.md), [rtscoped-20261201](../../experiments/perf/realtime/rtscoped-20261201/analysis.md), [will-20261124](../../experiments/perf/realtime/will-20261124/).

**Reproduce.** From the README:

```sh
python3 -m tools.eval.workloads.realtime --tree /workspaces/store/trees/edit-loop-native --applications /workspaces/store/apps/static --run scheduler-ttwu-example --loop-package /workspaces/store/trees/edit-loop-native/raw/headline-normal-verifier-20261130/ttwu-package --scheduler-config experiments/perf/realtime/scheduler-scopes-20261130/ttwu-config.json scheduler-scopes
```

Committed configuration: `ttwu-config.json` in `scheduler-scopes-20261130/`.

### A15. Whole upstream v7.2 fair scheduling class

**Problem.** Selecting a different upstream fair scheduling implementation for one service on a stock kernel requires changing the machine's kernel.

**Change and scope.** The complete v7.2 fair.c logic is compiled over frozen 7.1.8 headers with the 11 statements/declarations/initializers recorded in adaptations.md. The package replaces 62 Native text targets, with 64 program members and 0 operations-table rows; selection is machine-wide or for `/sys/fs/cgroup/nginx-wakeup`. The frozen rq, dl_rq, cfs_rq and sched_entity layouts remain in use.

**Setup.** Kernel `c6426300d8`, retained Native image, one guest with 4 vCPUs and 2048 MiB, host CPUs 0-3, snapshot-backed workload-data.ext4, PostgreSQL c16/j4, wrk t4/c32 and Redis 32 clients. Timed windows use 5-second warmup and 40-second measurements; generated controller segments are 70 seconds. Windows a/d select Native with the component resident, b selects the fair component machine-wide, and c selects it for nginx's cgroup.

**Recorded runs.**

#### Earlier timed cohort 3408

Command: `python3 experiments/final-real-applications/sched-upstream-20261202/applications.py cohort`. Code/configuration commit ffa93e945688919e9201e121dcd297a8446fc69a was pushed before submission. Job 3408, trial 1796206408023274938; Pueue start 2026-12-02T10:13:30.514994510Z, end 2026-12-02T10:16:32.303920836Z, return code 1. Raw directory: /workspaces/store/trees/edit-loop-native/raw/sched-upstream/cohort. Foreground Pueue waits were used. This is the earlier cohort; job 3417 is recorded separately below.

The retained run-command.json.gz records Native bzImage, 4 vCPUs, 2048 MiB, QEMU KVM/host CPU and the existing workload-data.ext4 input with snapshot=on. pinning.json records vCPU 0/1/2/3 on host CPU 0/1/2/3 respectively. run-memory.json.gz records free_mib_before 22450, reserve_mib 12288, guest_mib 3072, waited_seconds 0, peak_rss_kib 789508 and configured_ram_mib 2048. host-contention.jsonl retains 131 measured samples. No placement/contention cause is inferred.

The full run-serial.log.gz records the retained map_create dependency loaded trusted (program id 7, JIT length 12890) with linked 1, followed by CASE_REALTIME_START. It then records:

```text
BUG: unable to handle page fault for address: 00000000c0000000
#PF: supervisor write access in kernel mode
#PF: error_code(0x0002) - not-present page
Oops: Oops: 0002 [#1] SMP
CPU: 1 UID: 0 PID: 133 Comm: nginx
RIP: 0010:bpf_operations_set_put+0xa/0x40
RDI: 00000000c0000000
Call Trace:
 <IRQ>
 operations_owner_rcu+0x2a/0x40
 rcu_core+0x281/0x520
 handle_softirqs+0xe5/0x2d0
 do_softirq+0x3a/0x50
 </IRQ>
Kernel panic - not syncing: Fatal exception in interrupt
```

The full register dump, task stack, flags, kernel version and code bytes remain in the compressed serial file (4154 bytes decoded). The callback serial.log has 855 bytes and omits the final fault chunk; the canonical QEMU transcript above supplies that tail. The serial records 1 BUG line, 1 Oops line and 1 Kernel panic line. The root cause and active selection/window at the fault are not determined by the retained output. No cause is assigned to a particular scheduler statement, host condition or service cgroup.

The guest did not emit RT_COMPONENT_COMPLETE. The worker raised `RuntimeError: run guest incomplete`. No run-output.tar.gz, exported run/ directory, image-link receipt, controller markers or fair-result.json exists for this cohort. Therefore no per-window requests/s, p50, p99, completed count, client-error count, CAL/request, RES/request, per-window host metrics, data-check result, scheduler publication/restoration count or switch interval was exported. Empty cells in applications.csv mean not exported, not zero; each planned window remains listed.

| Planned window | PostgreSQL TPS / p99 ms | nginx requests/s / p99 ms | Redis SET requests/s / p99 ms | Redis GET requests/s / p99 ms | Client/data/publication result |
|---|---|---|---|---|---|
| a original | not exported | not exported | not exported | not exported | not exported |
| b machine-wide fair component | not exported | not exported | not exported | not exported | not exported |
| c fair component for nginx cgroup | not exported | not exported | not exported | not exported | not exported |
| d original | not exported | not exported | not exported | not exported | not exported |


#### Production and correctness checks

Host syntax-only compilation of unadapted v7.2 fair.c returned 1 with 88 errors and 4 warnings; with the recorded 11 adaptations it returned 0. Host producer --dry-run returned 0 (guest false). The 11 statements/declarations/initializers are listed in the linked adaptations.md.

Code commit 8384aa133ac37cf9fcb134494255902037d305e2, job 3405, trial 1796205028378336724. source.py completed with 64 entries and a forward zero-fuzz patch application. The job returned 1 afterward because component.py tried package/entries.json; the producer's authoritative metadata is bound/entries.json. The follow-up reads that file and copies the existing runner's entry metadata beside the package without recompiling. The initial worker log, producer.log, objects and queue receipt remain.

The package operations.tsv has zero rows. Native fair_sched_class and its frozen layout remain the operations table; its method text entries are replaced. One of the 65 requested targets, __sched_balance_update_blocked_averages, has no separate prepared program. Its source definition is identical in frozen and proposed fair.c; both corresponding caller definitions are included in the proposed translation unit. The exact emitted target list is retained in bound/entries.json. The subsequent live-entry and loaded-tier observations are recorded below; auto is the producer metadata label.


Host metadata follow-up: bb4f01808b read bound/entries.json and completed the 62-text-target live check, then its summary used an absent function key and returned 1. The correction reads target instead. The subsequent metadata command returned 0: 64 entries, 62 text targets, 0 operation rows, 64 requested auto tiers, 0 live-entry refusals; separate requested target __sched_balance_update_blocked_averages is absent as recorded above. Package object bytes total 2795040. No code or component recompilation was used by these metadata reads.

Commit bab37d8a90917faf1d8ae6580b9fd0bf0e89042d; trial 1796205772677788062; raw /workspaces/store/trees/edit-loop-native/raw/sched-upstream/correctness. Job return code 1, guest launch rc 0, loader rc 1. Image-link returned -22 before publication_attempted: linked/restored entries 0/0, operations 0/0, loaded verified/trusted 0/0, publication/restoration error fields 0/0. The before and post-loader-exit client groups each recorded PostgreSQL 20/0, HTTP 20/0, Redis 40/0 (completed/errors); all client rc and both pg_amcheck rc were 0. The global client group did not execute. Full serial WARNING/BUG/Oops matches: 0. The result file records these facts; no component execution is claimed.

Code 5d358f6185d003b8c4e1c6e822cd9905518095ad; job 3407; trial 1796206037745949892; raw /workspaces/store/trees/edit-loop-native/raw/sched-upstream/correctness-2. Queue receipt return code 0, guest launch 0, loader 0. Published/restored entries 62/62, operations 0/0, publication/restoration errors 0/0, refused 0, pipeline_bugs 0. Actual loaded tier: verified 0, trusted 64. The receipt's separate function_counts says verified 64/trusted 0; it is not the runtime loaded tier. Trusted/compat execution provides isolation and does not establish static verification.

| Correctness phase | PostgreSQL completed/errors | HTTP completed/errors | Redis completed/errors | pg_amcheck rc | Client rc (PG/HTTP/Redis) |
|---|---:|---:|---:|---:|---|
| before publication | 20/0 | 20/0 | 40/0 | 0 | 0/0/0 |
| published machine-wide | 20/0 | 20/0 | 40/0 | 0 | 0/0/0 |
| restored | 20/0 | 20/0 | 40/0 | 0 | 0/0/0 |

The complete serial log has 0 WARNING/BUG/Oops matches. The package's 62 text targets were accepted by live_entries.py with 0 refusals. nginx is selected for the scoped window from its completed body checks, without a rate/latency-based choice. The measured publication control interval is 35217197914 ns; final detach is 476460 ns. They are loader control intervals, not application pause measurements. Raw stdout also retains program_id_lookup results: 62 return 0 and the two non-text-only programs return -2 after detach; no retirement claim is made.


#### Serial comparison for all three application runs

The same diagnostic search was applied to the complete QEMU transcripts and available exported kernel logs for jobs 3406, 3407 and 3408. The expression is WARNING: / BUG: / Oops: / Kernel panic. Each transcript also has one Redis user-process `# WARNING Memory overcommit must be enabled!` message; no sysctl was changed.

| Job | Full serial decoded bytes | Kernel diagnostic lines in serial | Exported kernel-log bytes | Kernel diagnostic lines in kernel log | Redis overcommit warning lines |
|---|---:|---:|---:|---:|---:|
| 3406 | 40201 | 0 | 14125 | 0 | 1 |
| 3407 | 51717 | 0 | 14057 | 0 | 1 |
| 3408 | 4154 | 3 | not exported | not exported | 1 |

The 3407 counts and tier distinctions above are unchanged. applications.csv retains the 3406/3407 correctness groups and all four planned 3408 windows with job id and code commit. Raw logs remain at their separate paths; none of these runs is removed.

#### Release source observations

Files were retrieved from the upstream stable repository, for example [v7.2 fair.c](https://raw.githubusercontent.com/gregkh/linux/v7.2/kernel/sched/fair.c), [v7.2 sched.h](https://raw.githubusercontent.com/gregkh/linux/v7.2/kernel/sched/sched.h), and [v7.2-rc1 sched.h](https://raw.githubusercontent.com/gregkh/linux/v7.2-rc1/kernel/sched/sched.h). Each raw file remains in /workspaces/store/trees/edit-loop-native/raw/sched-upstream/discovery or the layout run directories below. These are flat source inputs, not another kernel checkout or build.

| Release | fair.c bytes | Comparison to frozen fair.c |
|---|---:|---|
| v7.1.9 | 395006 | identical |
| v7.1.10 | 395006 | identical |
| v7.1.11 | 395006 | identical |
| v7.1.12 | 395006 | identical |
| v7.1.13 | 395006 | identical |
| v7.2-rc1 | 429745 | differs |
| v7.2 | 429768 | differs |

The v7.1.14, v7.1.15 and v7.1.16 raw fair.c URLs returned HTTP 404. No source content is claimed for them. This is a record of the candidates examined, not a statement about every upstream release.

#### Host layout comparison

The probe reuses the frozen kernel/sched/.fair.o.cmd compiler flags and generated configuration through the existing frontend_command helper. It includes the frozen sched.h, then declares the complete upstream rq and dl_rq records with release_ names; rq's nested dl_rq uses the upstream declaration. Remaining nested dependencies retain frozen types. It compiles an ordinary x86 host object with DWARF, not a kernel or component. This isolates a concrete run-queue layout change; it does not establish a complete upstream ABI match.

pahole reads Native BTF and the probe DWARF. Frozen rq and dl_rq in the probe have the same top-level member offset/size sequences as Native BTF: 56/56 and 10/10 rows respectively. Both selected releases have identical cfs_rq and sched_entity declarations to the frozen source. Native sizes for those records are 256 and 256 bytes. CONFIG_SCHED_CACHE is not defined in the frozen configuration; the additional rq cache fields in the upstream header do not enter this probe. The unconditional new dl_rq.curr pointer does.

| Field or size, bytes | Native image | v7.2-rc1 probe | v7.2 probe |
|---|---:|---:|---:|
| sizeof(dl_rq) | 104 | 112 | 112 |
| dl_rq.curr | absent | 48 | 48 |
| dl_rq.pushable_dl_tasks_root | 48 | 56 | 56 |
| dl_rq.running_bw | 64 | 72 | 72 |
| sizeof(rq) | 3136 | 3136 | 3136 |
| rq.fair_server | 2152 | 2160 | 2160 |
| rq.nr_uninterruptible | 2424 | 2432 | 2432 |
| rq.dl_server | 2432 | 2440 | 2440 |
| rq.next_balance | 2456 | 2464 | 2464 |
| rq.prev_mm | 2464 | 2472 | 2472 |
| rq.clock_task | 2496 | 2496 | 2496 |

The outer rq size stays the same because later alignment absorbs the eight bytes; the intervening member offsets change. The retained declarations.patch also records the upstream sched_class interface change: balance loses its prev argument and pick_next_task is removed. At this initial host-layout checkpoint no adapter had been added and no partial scheduler replacement had been substituted.

#### Commands and retained runs

All commands ran through the coordinator's Workspace shell transport. These short host probes were not queue submissions; job id is host-shell. Raw root R = /workspaces/store/trees/edit-loop-native/raw/sched-upstream. Code commits were pushed before compilation.

| Run | Code commit | Raw directory under R | Recorded outcome |
|---|---|---|---|
| host preparation | before ade4cf980e | layout-v7.2 | prepare-only returned 0, guest false |
| host compile | ade4cf980e | layout-v7.2 | compiler returned 1: expected semicolon after struct at layout.c:297; the declaration extractor omitted rq's trailing alignment attribute and semicolon |
| host compile and layout dumps | 0171c1e9a6 | layout-v7.2-aligned | compiler returned 0; all 9 pahole commands returned 0 |
| host compile and layout dumps | 6fd22895de | layout-v7.2-rc1 | compiler returned 0; all 9 pahole commands returned 0 |

The first aligned run used the same dump labels for the image and frozen probe. The later-completing write occupied those files. The image rq/dl_rq BTF dumps were then read separately into image-rq.txt/image-dl_rq.txt in that directory; both returned 0. Commit 6fd22895de separates all image/probe names. Earlier compile logs and objects remain. No application cohort was repeated.

pahole v1.25 prints Unknown kind 17 diagnostics for Native BTF declaration tags. Those stderr files remain alongside stdout; no diagnostics were used as scheduler runtime observations. The exact layout counterexample above also has the frozen-header probe comparison beside image BTF. These initial host-layout probes recorded no scheduler runtime state, serial warnings, BUG, Oops, publication or client-error observations.

Reproduce the host comparison from the committed script, choosing a fresh output directory to preserve each run:

```sh
python3 experiments/final-real-applications/sched-upstream-20261202/layout.py \
  --tree /workspaces/store/trees/edit-loop-native \
  --release v7.2-rc1 \
  --out /workspaces/store/trees/edit-loop-native/raw/sched-upstream/layout-v7.2-rc1
```

Use --prepare-only for the host preparation command; --release v7.2 selects the other examined declaration set. preparation.json records the complete compiler command, source URLs, kernel commit and build flags. result.json records every pahole command and return code. Source declarations and all layout text remain in each raw directory; results.csv carries each numeric comparison with code commit and host-shell job identity.

#### Producer definition records

The proposed translation unit produced 126 lowering records in raw/sched-upstream/component-v7.2/component/compiled/compilation.json, with stage counts {"compiled": 126}. That file retains each definition name and its producer result. The bound entry list has 64 entries and 64 unique targets; package/functions.tsv has 64 member rows. These are distinct stages from the 614 requested names in config.json. The final Native-bound package has 62 text targets and 0 operations-table rows. Actual 3407 loading/publication numbers, including the trusted execution tier, are recorded separately above.

#### Subset runs

Code: 2eb4cb886a50fed61cfa9ddcb01e21136f7cbae7. Kernel c6426300d83284b1a41d6fc039ca20944912e017, Native image and workload disk unchanged. Each queued run used applications.py subset, the existing four-window controller and service setup, with finite clients instead of measured clients. Window order: a Native, b machine-wide component, c component for /sys/fs/cgroup/nginx-wakeup, d Native. The generated controller segment is 70 seconds (5 + 40 + 25); the earlier description of 75 seconds above does not match the generated command. No application throughput or latency is measured by these checks.

Only image.tsv and functions.tsv rows are filtered. Both non-text members, cpu_util and update_cfs_rq_load_avg, remain in every package. operations.tsv has 0 rows and retains the source bytes. The two 62-target packages have image.tsv, functions.tsv and operations.tsv byte-identical to the existing source package. All eight host prepare-only commands returned 0 before submission, with 0 live-entry refusals.

Raw root S = /workspaces/store/trees/edit-loop-native/raw/sched-upstream/subset-runs. Each subset directory holds subset.json, subset-result.json, run-serial.log.gz and exported run/ files. S/submissions.jsonl retains every job's request, trial path and function names. The diagnostic expression applied to the full QEMU transcript is WARNING: / BUG: / Oops: / Kernel panic; the Redis user-process overcommit message is excluded.

| Job | Subset | Text targets | Published/restored entries | Loaded verified/trusted | Queue/loader rc | RT_COMPONENT_COMPLETE count | Serial diagnostic lines | Serial bytes |
|---|---|---:|---:|---:|---|---:|---:|---:|
| 3409 | half-0 | 31 | 31/31 | 0/33 | 0/0 | 1 | 0 | 63349 |
| 3410 | half-1 | 31 | 31/31 | 0/33 | 0/0 | 1 | 0 | 63089 |
| 3411 | half-0-0 | 15 | 15/15 | 0/17 | 0/0 | 1 | 0 | 47909 |
| 3412 | half-0-1 | 16 | 16/16 | 0/18 | 0/0 | 1 | 0 | 47289 |
| 3413 | half-1-0 | 15 | 15/15 | 0/17 | 0/0 | 1 | 0 | 49565 |
| 3414 | half-1-1 | 16 | 16/16 | 0/18 | 0/0 | 1 | 0 | 47477 |
| 3415 | full-0 | 62 | 62/62 | 0/64 | 0/0 | 1 | 0 | 95262 |
| 3416 | full-1 | 62 | 62/62 | 0/64 | 0/0 | 1 | 0 | 95178 |

For every job and each of its four windows (32 windows total): PostgreSQL completed/errors 20/0, HTTP 20/0, Redis 40/0; client rc PG/HTTP/Redis 0/0/0; window launch rc 0; pg_amcheck rc 0; nginx byte comparison rc 0; Redis checked/bad 20/0 and DBSIZE 20. Guest launch rc 0, publication/restoration errors 0/0 and ended-before-window-finished count 0 in every run. Loaded trusted/compat execution supplies isolation, not static verification.

Function sets (lexicographic split):

- half-0-0: `__dequeue_entity`, `__enqueue_entity`, `__update_idle_core`, `active_load_balance_cpu_stop`, `arch_asym_cpu_priority`, `attach_entity_load_avg`, `avg_vruntime`, `can_migrate_task`, `choose_idle_cpu`, `dequeue_entities`, `dequeue_task_fair`, `detach_entity_load_avg`, `detach_task`, `enqueue_task_fair`, `entity_lag`.
- half-0-1: `fair_server_pick_task`, `get_rr_interval_fair`, `hrtick_start_fair`, `migrate_task_rq_fair`, `min_vruntime_cb_rotate`, `need_active_balance`, `pick_next_entity`, `pick_next_task_fair`, `pick_task_fair`, `place_entity`, `post_init_entity_util_avg`, `preempt_sync`, `print_cfs_stats`, `prio_changed_fair`, `put_prev_task_fair`, `remove_entity_load_avg`.
- half-1-0: `requeue_delayed_entity`, `reweight_task_fair`, `rq_offline_fair`, `rq_online_fair`, `sched_balance_find_dst_cpu`, `sched_balance_rq`, `sched_balance_trigger`, `sched_use_asym_prio`, `select_idle_core`, `select_task_rq_fair`, `set_cpus_allowed_fair`, `set_next_buddy`, `set_next_task_fair`, `set_task_max_allowed_capacity`, `switched_from_fair`.
- half-1-1: `switched_to_fair`, `switching_from_fair`, `task_dead_fair`, `task_fork_fair`, `task_tick_fair`, `update_curr`, `update_curr_fair`, `update_deadline`, `update_group_capacity`, `update_load_avg`, `update_protect_slice`, `update_se`, `vruntime_eligible`, `wakeup_preempt_fair`, `yield_task_fair`, `yield_to_task_fair`.

3409 half-0 = half-0-0 union half-0-1. 3410 half-1 = half-1-0 union half-1-1. 3415 full-0 and 3416 full-1 each contain all four listed sets, 62 text targets, 64 image rows and 64 function rows; omitted functions: 0.

Eight runs emitted completion markers; halt count 0. No function or small group was isolated. Job 3408 on ffa93e945688919e9201e121dcd297a8446fc69a remains recorded above with 1 BUG, 1 Oops and 1 Kernel panic line, no completion marker and no exported application windows. The coordinator subsequently requested one timed four-window cohort using the complete package after these eight check runs; the original 3408 output and all eight check outputs remain.

#### Timed cohort after subset runs: job 3417

Code/configuration commit 7d6b2f5a20b770d8a3b6a2954225fe4decdb9a5c; job 3417; trial 1796210359392090925. The coordinator requested this one timed cohort after all eight checks above emitted completion markers, including both 62-target runs. Earlier job 3408 remains a separate halted cohort with no exported windows. No function is omitted from the 62-target package.

Command: `python3 experiments/final-real-applications/sched-upstream-20261202/applications.py cohort --out /workspaces/store/trees/edit-loop-native/raw/sched-upstream/cohort-after-subsets`. Host prepare-only rc 0, files 1534, live-entry refusals 0. Generated after-map-create.sh, launch-prepared.sh, win.sh and check.sh were byte-identical to job 3408 before submission. Same frozen Native kernel/image, disk snapshot, 4 vCPUs, 2048 MiB, host CPUs 0/1/2/3, 5-second warmup and 40-second measurements; generated controller segments 70 seconds. Windows a/d select Native execution while the loaded component graph remains resident; b selects the complete fair component machine-wide; c selects it for nginx cgroup.

Pueue start 2026-12-02T11:19:20.126575121Z, end 2026-12-02T11:25:03.708005414Z, receipt rc 0; guest launch/loader rc 0/0. Full serial decoded bytes 1007329; RT_COMPONENT_COMPLETE count 1; WARNING/BUG/Oops/Kernel panic diagnostic lines 0.

All following tables are job 3417, commit 7d6b2f5a20b770d8a3b6a2954225fe4decdb9a5c. Original precision is retained. Rate is TPS for PostgreSQL and requests/s for HTTP and each Redis operation. The PostgreSQL operation value SELECT in the metric rows is the inherited runner label; the guest win.sh invokes the default pgbench transaction without -S, as recorded in the original TPC-B-like setup. Redis p50/p99 and rate retain the existing runner aggregation; p99_max_ms and rounds are listed separately.

| window | service | operation | requests | rate | p50_ms | p99_ms | p99_max_ms | rounds | seconds | errors | rc |
|---|---|---|---|---|---|---|---|---|---|---|---|
| a | postgres | SELECT | 17118.0 | 429.953011 | 27.262 | 174.939 |  |  | 40.080000000000005 | 0 | 0 |
| a | nginx | HTTP | 759371 | 18943.36 | 1.59 | 6.8 |  |  | 40.1 | 0 | 0 |
| a | redis | SET | 90000 | 4218.6176310368855 | 6.6994444444444445 | 16.623 | 22.143 | 9 | 40.419999999999995 | 0 | 0 |
| a | redis | GET | 90000 | 4843.6574827388185 | 5.462111111111111 | 16.372333333333334 | 30.271 | 9 | 40.419999999999995 | 0 | 0 |
| b | postgres | SELECT | 16194.0 | 405.149872 | 29.21 | 177.659 |  |  | 40.06999999999999 | 0 | 0 |
| b | nginx | HTTP | 747626 | 18650.5 | 1.62 | 6.65 |  |  | 40.099999999999994 | 0 | 0 |
| b | redis | SET | 90000 | 4122.389955710697 | 6.6932222222222215 | 17.30655555555556 | 22.751 | 9 | 40.879999999999995 | 0 | 0 |
| b | redis | GET | 90000 | 4777.070245268738 | 5.689666666666667 | 15.493222222222222 | 18.767 | 9 | 40.879999999999995 | 0 | 0 |
| c | postgres | SELECT | 16423.0 | 410.503418 | 29.052 | 169.189 |  |  | 40.06 | 0 | 0 |
| c | nginx | HTTP | 749319 | 18693.35 | 1.61 | 6.72 |  |  | 40.10000000000002 | 0 | 0 |
| c | redis | SET | 90000 | 4318.616846565301 | 6.456777777777777 | 16.715444444444444 | 21.583 | 9 | 40.16 | 0 | 0 |
| c | redis | GET | 90000 | 4715.003326182076 | 5.979444444444444 | 15.581222222222221 | 19.423 | 9 | 40.16 | 0 | 0 |
| d | postgres | SELECT | 15751.0 | 393.757222 | 29.526 | 180.363 |  |  | 40.06 | 0 | 0 |
| d | nginx | HTTP | 797456 | 19889.26 | 1.49 | 6.58 |  |  | 40.110000000000014 | 0 | 0 |
| d | redis | SET | 90000 | 4189.551567465996 | 6.563444444444444 | 17.490555555555556 | 23.727 | 9 | 40.370000000000005 | 0 | 0 |
| d | redis | GET | 90000 | 4846.525744720356 | 5.586555555555556 | 14.819444444444445 | 17.887 | 9 | 40.370000000000005 | 0 | 0 |

CAL/RES fields use the existing runner interrupt differences and each client request denominator.

| window | service | operation | cal_delta | cal_per_request | res_delta | res_per_request |
|---|---|---|---|---|---|---|
| a | postgres | SELECT | 468678 | 27.37924991237294 | 33 | 0.001927795303189625 |
| a | nginx | HTTP | 468830 | 0.6173925525204412 | 33 | 4.345701903285746e-05 |
| a | redis | SET | 469386 | 5.2154 | 35 | 0.00038888888888888887 |
| a | redis | GET | 469386 | 5.2154 | 35 | 0.00038888888888888887 |
| b | postgres | SELECT | 443334 | 27.376435716932196 | 28 | 0.0017290354452266271 |
| b | nginx | HTTP | 443674 | 0.5934437807138864 | 29 | 3.8789448200035846e-05 |
| b | redis | SET | 447593 | 4.973255555555555 | 35 | 0.00038888888888888887 |
| b | redis | GET | 447593 | 4.973255555555555 | 35 | 0.00038888888888888887 |
| c | postgres | SELECT | 471241 | 28.6939657796992 | 28 | 0.001704926018388845 |
| c | nginx | HTTP | 471578 | 0.6293421093019128 | 28 | 3.736726280796296e-05 |
| c | redis | SET | 471974 | 5.2441555555555555 | 29 | 0.0003222222222222222 |
| c | redis | GET | 471974 | 5.2441555555555555 | 29 | 0.0003222222222222222 |
| d | postgres | SELECT | 469915 | 29.833978794997144 | 32 | 0.0020316170401879245 |
| d | nginx | HTTP | 470425 | 0.5899071547521118 | 34 | 4.26355811480508e-05 |
| d | redis | SET | 472168 | 5.246311111111111 | 36 | 0.0004 |
| d | redis | GET | 472168 | 5.246311111111111 | 36 | 0.0004 |

| Window | Guest start/end s | Launch/nginx-bytes/pg_amcheck rc | Redis checked/bad | Redis DBSIZE | Ended-before-finished | Host load1 max | Host wait ms | Samples | Sample span s |
|---|---|---|---|---:|---|---:|---:|---:|---:|
| a | 58.21/98.63 | 0/0/0 | 50/0 | 63158 | 0 | 4.8 | 28.02234 | 35 | 38.794307098 |
| b | 129.03/169.91 | 0/0/0 | 50/0 | 63158 | 0 | 4.34 | 29.9435 | 35 | 38.911892689 |
| c | 198.51/238.67 | 0/0/0 | 50/0 | 63158 | 0 | 4.05 | 29.21361 | 35 | 39.077222162 |
| d | 268.5/308.87 | 0/0/0 | 50/0 | 63158 | 0 | 7.32 | 67.31889 | 35 | 38.879553242 |

pg_amcheck stderr is empty in a; b/c/d each retain the notice that extension amcheck already exists. No error is inferred from that notice.

Publication and controller fields (job 3417, commit 7d6b2f5a20b770d8a3b6a2954225fe4decdb9a5c):

```json
{
  "publication": {
    "linked_operations": 0,
    "restored_operations": 0,
    "returncode": 0,
    "linked_entries": 62,
    "restored_entries": 62,
    "loaded_programs": {
      "verified": 0,
      "trusted": 64
    },
    "publication_attempted": true,
    "publication_error": 0,
    "restoration_error": 0,
    "operations_tables": [],
    "function_counts": {
      "verified": 64,
      "trusted": 0,
      "native": 0
    },
    "refused": 0,
    "pipeline_bugs": 0
  },
  "controller": {
    "selection_scope": {
      "cgroup": null,
      "cgroup_id": null,
      "scoped_predicate_cgroup": "/sys/fs/cgroup/nginx-wakeup",
      "scoped_predicate_cgroup_id": 28,
      "policy_sequence": [
        "image",
        "global",
        "scoped",
        "image"
      ]
    },
    "functions": 62,
    "operations": 0,
    "transitions": [
      {
        "index": 1,
        "selection": 1,
        "begin_ns": 117837477271,
        "end_ns": 117837512011,
        "returncode": 0,
        "errno": 0
      },
      {
        "index": 2,
        "selection": 2,
        "begin_ns": 187838443014,
        "end_ns": 187838492055,
        "returncode": 0,
        "errno": 0
      },
      {
        "index": 3,
        "selection": 0,
        "begin_ns": 257839490170,
        "end_ns": 257839534281,
        "returncode": 0,
        "errno": 0
      }
    ],
    "selections": [
      {
        "segment": 0,
        "variant": "image",
        "returncode": 0,
        "epoch": 2,
        "versions": 1,
        "detached": 0,
        "policy_program_id": 165
      },
      {
        "segment": 1,
        "variant": "global",
        "returncode": 0,
        "epoch": 3,
        "versions": 1,
        "detached": 0,
        "policy_program_id": 166
      },
      {
        "segment": 2,
        "variant": "scoped",
        "returncode": 0,
        "epoch": 4,
        "versions": 1,
        "detached": 0,
        "policy_program_id": 167
      },
      {
        "segment": 3,
        "variant": "image",
        "returncode": 0,
        "epoch": 5,
        "versions": 1,
        "detached": 0,
        "policy_program_id": 165
      }
    ],
    "component_loads": 1,
    "policy_loads": 3,
    "image_only_control": false,
    "segments": 4,
    "detach_returncode": 0,
    "detach_errno": 0,
    "resident_during_baseline": {
      "function_program_count": 62,
      "operations_map_count": 0,
      "reclamation_claim": false
    }
  },
  "retained": {
    "version": "fair/v7.2-frozen-8384aa133a",
    "policy": "whole loaded version; stored-address census incomplete",
    "bytes_jited": 121702,
    "bytes_memlock": 294912,
    "memory_complete": true,
    "released_programs": 0,
    "stored_address_selection": null,
    "memory_boundary": "reported per-program fields; shared maps/BTF, allocator overhead and holder RSS are separate",
    "holder_pid": 869,
    "acquired_ns": 47785593607,
    "release": "guest shutdown; no object teardown claimed",
    "holder_rss_bytes": 17813504,
    "program_count": 64,
    "held_program_ref_count": 64
  }
}
```

Actual loaded tier is verified 0 / trusted 64. The separate function_counts verified 64 / trusted 0 / native 0 is retained as metadata, not substituted for that loaded tier. Trusted/compat execution supplies isolation, not static verification. Retained JIT/memlock fields exclude shared maps/BTF, allocator overhead and holder RSS; released_programs 0 is not an object teardown result.

Resource observations (same job and commit; no samples excluded):

```json
{
  "run_memory": {
    "free_mib_before": 22538,
    "reserve_mib": 12288,
    "guest_mib": 3072,
    "waited_seconds": 0,
    "peak_rss_kib": 817592,
    "configured_ram_mib": 2048
  },
  "pinning": [
    {
      "vcpu": 0,
      "tid": 1774139,
      "host_cpus": [
        0
      ]
    },
    {
      "vcpu": 1,
      "tid": 1774140,
      "host_cpus": [
        1
      ]
    },
    {
      "vcpu": 2,
      "tid": 1774141,
      "host_cpus": [
        2
      ]
    },
    {
      "vcpu": 3,
      "tid": 1774142,
      "host_cpus": [
        3
      ]
    }
  ],
  "contention": {
    "scope": "guest marker window; visible host process namespace; no outlier exclusion",
    "guest_cpu_counters": null,
    "host_samples": 273,
    "host_load1_max": 7.32,
    "host_window_seconds": 316.791559161,
    "host_vcpu_scheduler_deltas": [
      {
        "vcpu": 0,
        "tid": 1774139,
        "runtime_ns": 213485130706,
        "runqueue_wait_ns": 1185872820,
        "timeslices": 118557,
        "sampled_span_seconds": 316.791559161,
        "first_sample_offset_seconds": 0.0,
        "last_sample_offset_seconds": 316.791559161,
        "final_window_sample_readable": true
      },
      {
        "vcpu": 1,
        "tid": 1774140,
        "runtime_ns": 245745618921,
        "runqueue_wait_ns": 726447769,
        "timeslices": 81572,
        "sampled_span_seconds": 316.791559161,
        "first_sample_offset_seconds": 0.0,
        "last_sample_offset_seconds": 316.791559161,
        "final_window_sample_readable": true
      },
      {
        "vcpu": 2,
        "tid": 1774141,
        "runtime_ns": 213303893106,
        "runqueue_wait_ns": 1000246720,
        "timeslices": 120500,
        "sampled_span_seconds": 316.791559161,
        "first_sample_offset_seconds": 0.0,
        "last_sample_offset_seconds": 316.791559161,
        "final_window_sample_readable": true
      },
      {
        "vcpu": 3,
        "tid": 1774142,
        "runtime_ns": 213161694876,
        "runqueue_wait_ns": 935276910,
        "timeslices": 118289,
        "sampled_span_seconds": 316.791559161,
        "first_sample_offset_seconds": 0.0,
        "last_sample_offset_seconds": 316.791559161,
        "final_window_sample_readable": true
      }
    ],
    "host_vcpu_runqueue_wait_ms": 3847.844219
  }
}
```

All raw numbers, per-program records, held references, controller markers, serial output and exported client logs remain under /workspaces/store/trees/edit-loop-native/raw/sched-upstream/cohort-after-subsets. submission.json binds job 3417 to commit 7d6b2f5a20b770d8a3b6a2954225fe4decdb9a5c and its exact request; fair-result.json contains the complete runner result, fair-metrics.csv all 16 metric rows, and run/ the original output files. applications.csv appends the 16 application rows with job id and commit, preserving the earlier 3408 not_exported rows.

Recorded outcomes: job 3408 completion markers 0 and diagnostic lines 3; checks 3409-3416 completion markers 8 and diagnostic lines 0; timed job 3417 completion markers 1 and diagnostic lines 0, client error sum 0 across 16 metric rows. No function was omitted or isolated. The 3408 halt cause remains undetermined; no additional cohort was submitted after 3417.

**Records.** [analysis](../../experiments/final-real-applications/sched-upstream-20261202/analysis.md), [adaptations](../../experiments/final-real-applications/sched-upstream-20261202/adaptations.md), [layout results.csv](../../experiments/final-real-applications/sched-upstream-20261202/results.csv), [all application rows](../../experiments/final-real-applications/sched-upstream-20261202/applications.csv), [config](../../experiments/final-real-applications/sched-upstream-20261202/config.json). The subset submissions.jsonl under the recorded raw root retains every check's exact function list and command.

**Reproduce.** Commands from the record and its producer/application scripts:

```sh
python3 experiments/final-real-applications/sched-upstream-20261202/component.py --dry-run
python3 experiments/final-real-applications/sched-upstream-20261202/component.py
python3 experiments/final-real-applications/sched-upstream-20261202/applications.py correctness --prepare-only
python3 experiments/final-real-applications/sched-upstream-20261202/applications.py correctness
python3 experiments/final-real-applications/sched-upstream-20261202/applications.py cohort --prepare-only
python3 experiments/final-real-applications/sched-upstream-20261202/applications.py cohort
python3 experiments/final-real-applications/sched-upstream-20261202/applications.py cohort --out /workspaces/store/trees/edit-loop-native/raw/sched-upstream/cohort-after-subsets
```

The eight subset-check request commands retained in submissions.jsonl (function lists copied without alteration):

```sh
# Job 3409
/usr/bin/python3 experiments/final-real-applications/sched-upstream-20261202/applications.py subset --out /workspaces/store/trees/edit-loop-native/raw/sched-upstream/subset-runs/half-0 --functions __dequeue_entity __enqueue_entity __update_idle_core active_load_balance_cpu_stop arch_asym_cpu_priority attach_entity_load_avg avg_vruntime can_migrate_task choose_idle_cpu dequeue_entities dequeue_task_fair detach_entity_load_avg detach_task enqueue_task_fair entity_lag fair_server_pick_task get_rr_interval_fair hrtick_start_fair migrate_task_rq_fair min_vruntime_cb_rotate need_active_balance pick_next_entity pick_next_task_fair pick_task_fair place_entity post_init_entity_util_avg preempt_sync print_cfs_stats prio_changed_fair put_prev_task_fair remove_entity_load_avg
# Job 3410
/usr/bin/python3 experiments/final-real-applications/sched-upstream-20261202/applications.py subset --out /workspaces/store/trees/edit-loop-native/raw/sched-upstream/subset-runs/half-1 --functions requeue_delayed_entity reweight_task_fair rq_offline_fair rq_online_fair sched_balance_find_dst_cpu sched_balance_rq sched_balance_trigger sched_use_asym_prio select_idle_core select_task_rq_fair set_cpus_allowed_fair set_next_buddy set_next_task_fair set_task_max_allowed_capacity switched_from_fair switched_to_fair switching_from_fair task_dead_fair task_fork_fair task_tick_fair update_curr update_curr_fair update_deadline update_group_capacity update_load_avg update_protect_slice update_se vruntime_eligible wakeup_preempt_fair yield_task_fair yield_to_task_fair
# Job 3411
/usr/bin/python3 experiments/final-real-applications/sched-upstream-20261202/applications.py subset --out /workspaces/store/trees/edit-loop-native/raw/sched-upstream/subset-runs/half-0-0 --functions __dequeue_entity __enqueue_entity __update_idle_core active_load_balance_cpu_stop arch_asym_cpu_priority attach_entity_load_avg avg_vruntime can_migrate_task choose_idle_cpu dequeue_entities dequeue_task_fair detach_entity_load_avg detach_task enqueue_task_fair entity_lag
# Job 3412
/usr/bin/python3 experiments/final-real-applications/sched-upstream-20261202/applications.py subset --out /workspaces/store/trees/edit-loop-native/raw/sched-upstream/subset-runs/half-0-1 --functions fair_server_pick_task get_rr_interval_fair hrtick_start_fair migrate_task_rq_fair min_vruntime_cb_rotate need_active_balance pick_next_entity pick_next_task_fair pick_task_fair place_entity post_init_entity_util_avg preempt_sync print_cfs_stats prio_changed_fair put_prev_task_fair remove_entity_load_avg
# Job 3413
/usr/bin/python3 experiments/final-real-applications/sched-upstream-20261202/applications.py subset --out /workspaces/store/trees/edit-loop-native/raw/sched-upstream/subset-runs/half-1-0 --functions requeue_delayed_entity reweight_task_fair rq_offline_fair rq_online_fair sched_balance_find_dst_cpu sched_balance_rq sched_balance_trigger sched_use_asym_prio select_idle_core select_task_rq_fair set_cpus_allowed_fair set_next_buddy set_next_task_fair set_task_max_allowed_capacity switched_from_fair
# Job 3414
/usr/bin/python3 experiments/final-real-applications/sched-upstream-20261202/applications.py subset --out /workspaces/store/trees/edit-loop-native/raw/sched-upstream/subset-runs/half-1-1 --functions switched_to_fair switching_from_fair task_dead_fair task_fork_fair task_tick_fair update_curr update_curr_fair update_deadline update_group_capacity update_load_avg update_protect_slice update_se vruntime_eligible wakeup_preempt_fair yield_task_fair yield_to_task_fair
# Job 3415
/usr/bin/python3 experiments/final-real-applications/sched-upstream-20261202/applications.py subset --out /workspaces/store/trees/edit-loop-native/raw/sched-upstream/subset-runs/full-0 --functions __dequeue_entity __enqueue_entity __update_idle_core active_load_balance_cpu_stop arch_asym_cpu_priority attach_entity_load_avg avg_vruntime can_migrate_task choose_idle_cpu dequeue_entities dequeue_task_fair detach_entity_load_avg detach_task enqueue_task_fair entity_lag fair_server_pick_task get_rr_interval_fair hrtick_start_fair migrate_task_rq_fair min_vruntime_cb_rotate need_active_balance pick_next_entity pick_next_task_fair pick_task_fair place_entity post_init_entity_util_avg preempt_sync print_cfs_stats prio_changed_fair put_prev_task_fair remove_entity_load_avg requeue_delayed_entity reweight_task_fair rq_offline_fair rq_online_fair sched_balance_find_dst_cpu sched_balance_rq sched_balance_trigger sched_use_asym_prio select_idle_core select_task_rq_fair set_cpus_allowed_fair set_next_buddy set_next_task_fair set_task_max_allowed_capacity switched_from_fair switched_to_fair switching_from_fair task_dead_fair task_fork_fair task_tick_fair update_curr update_curr_fair update_deadline update_group_capacity update_load_avg update_protect_slice update_se vruntime_eligible wakeup_preempt_fair yield_task_fair yield_to_task_fair
# Job 3416
/usr/bin/python3 experiments/final-real-applications/sched-upstream-20261202/applications.py subset --out /workspaces/store/trees/edit-loop-native/raw/sched-upstream/subset-runs/full-1 --functions __dequeue_entity __enqueue_entity __update_idle_core active_load_balance_cpu_stop arch_asym_cpu_priority attach_entity_load_avg avg_vruntime can_migrate_task choose_idle_cpu dequeue_entities dequeue_task_fair detach_entity_load_avg detach_task enqueue_task_fair entity_lag fair_server_pick_task get_rr_interval_fair hrtick_start_fair migrate_task_rq_fair min_vruntime_cb_rotate need_active_balance pick_next_entity pick_next_task_fair pick_task_fair place_entity post_init_entity_util_avg preempt_sync print_cfs_stats prio_changed_fair put_prev_task_fair remove_entity_load_avg requeue_delayed_entity reweight_task_fair rq_offline_fair rq_online_fair sched_balance_find_dst_cpu sched_balance_rq sched_balance_trigger sched_use_asym_prio select_idle_core select_task_rq_fair set_cpus_allowed_fair set_next_buddy set_next_task_fair set_task_max_allowed_capacity switched_from_fair switched_to_fair switching_from_fair task_dead_fair task_fork_fair task_tick_fair update_curr update_curr_fair update_deadline update_group_capacity update_load_avg update_protect_slice update_se vruntime_eligible wakeup_preempt_fair yield_task_fair yield_to_task_fair
```

### A16. 7-Zip under Wine with a process-scoped mmap_min_addr

**Problem.** The machine minimum can prevent an unchanged Windows executable from loading under Wine; lowering that minimum machine-wide also changes the peer's mapping policy.

**Change and scope.** The existing cap_mmap_addr component relaxes the minimum for the selected Wine process tree while an unprivileged peer keeps the machine setting. The application is unchanged 7-Zip 16.04 x64/7za.exe.

**Setup.** Kernel `c6426300d8`, retained Native image, 4 vCPUs and 2048 MiB. The comparison is Native (`machine-off`) and Native plus the scoped component (`process-on`). The recorded machine minimum is 8388608 bytes, application ImageBase and peer mapping request 4194304 bytes. The cohort runs seven boots per arm. It measures neither page zero nor the default 4096-byte setting.

**Recorded runs.** Preparation and application input, followed by both preflights and the cohort:

| Observed item | Value |
|---|---:|
| Ubuntu wine64 archive candidate | 9.0~repack-4build3 |
| Wine files in retained compilation root /usr/lib/wine | 0 |
| Host dry-run exit status | 0 |
| Host MemAvailable, GiB reported by free -g | 22 |
| Application preflight boots | 0 |
| Cohort boots | 0 |


Job3418 returned0 and produced a4294967296-byte workload volume,4689 installed files and424 source files.

#### Application input and command

7-Zip16.04 x64 standalone console, published2016-10-04. Download: https://www.7-zip.org/a/7z1604-extra.7z ; source: https://www.7-zip.org/a/7z1604-src.7z ; member:x64/7za.exe. The preparation helper extracts the member with the prebuilt Linux7zz23.01 from https://www.7-zip.org/a/7z2301-linux-x64.tar.xz . No application is compiled or modified.

| PE observation | Value |
|---|---:|
| File bytes | 1075712 |
| Machine | 34404 |
| ImageBase | 4194304 |
| Characteristics | 35 |
| Base relocation directory RVA | 0 |
| Base relocation directory bytes | 0 |
| Configured machine mmap_min_addr | 8388608 |
| Peer requested mapping address | 4194304 |

Each boot initializes one Wine prefix at4096, records seed/wineserver wait exit statuses, then sets the machine minimum to8388608 before the application. The selected process launches Windows7za.exe to create a7z archive, test it, and extract its contents to stdout for byte comparison. The input is4096 repetitions of `case1-wine-7zip-16.04\n`. The first two operations check the program's `Everything is Ok` output; extraction checks every byte. A separately started unprivileged peer waits for the selected wrapper's signal and acknowledges its mapping observation before the wrapper exits and the scoped publication is restored. New Wine processes launch from that wrapper after the seed server wait has returned.

Host dry run: both generated shells parsed,21 staged files per arm,4vCPU,2048MiB,0 guest boots. Raw Windows stdout/stderr and per-operation statuses are retained per boot. Failure attribution is limited to the recorded stderr; the experiment does not assume which startup mapping produced an error.

```sh
python3 -m tools.eval.scopes.runner --tree /workspaces/store/trees/edit-loop-native --raw /workspaces/repository/results/case1-wine-20261202-preflight --image native --arms machine-off,process-on --boots 1 --wine-data-disk /workspaces/store/apps/wine-20261202/workload-data.ext4 --wine-config experiments/case1-per-process-config/wine-20261202/config.json wine
```

The cohort uses the same command with `--boots 7` and a new raw directory `results/case1-wine-20261202-cohort`. Each cohort arm runs once. Its boot rows contain application exit/output checks, peer address/result/errno, publication/restoration entries and the loader's tier counts.


#### Preflight job3419

Code81c4515c18, trial1796212836883989560, worker returncode0. Both boot rows record `RuntimeError: run guest incomplete`. Their raw directories and exception text are retained in [preflight-3419/results.csv](../../experiments/case1-per-process-config/wine-20261202/preflight-3419/results.csv); the two serial transcripts are beside it. No boot is removed.

| Arm | Boots attempted | Console inactivity seconds | Recovered application JSON files | Recovered peer JSON files | Recovered publication JSON files |
|---|---:|---:|---:|---:|---:|
| machine-off | 1 | 600 | 0 | 0 | 0 |
| process-on | 1 | 600 | 0 | 0 | 0 |

Each serial transcript prints CASE_REALTIME_START followed by `guest console inactive for 600s`. Program exit/output, peer mmap and publication/restoration/tier fields are absent from the recovered files; no zeros are substituted for those fields.

Host readelf observation on the retained input's usr/bin/python3.12: ELF Type EXEC, first LOAD virtual address0x400000. The job3419 launch command sets8388608 before invoking setpriv followed by Python. The next preflight moves the uid change into the loaded Python controller: setgroups([]), setgid(65534), setuid(65534), before Wine execution or the peer mmap. Wine64 and wineserver64 are PIE executables. The application, input bytes, machine setting, component, peer request, kernel and boot image are unchanged. This is a new preflight directory; the two job3419 boot directories remain.


#### Preflight job3420

Code4c0ef091f0, trial1796214498845835963, worker returncode0,2boots. Per-boot and per-operation numbers are in [preflight-3420/results.csv](../../experiments/case1-per-process-config/wine-20261202/preflight-3420/results.csv). Both boot records name the retained Native image,4vCPU and2048MiB. Machine readbacks before/after the application are8388608/8388608 in both boots; application and peer UIDs are65534. Both seed exit statuses and both seed wineserver wait statuses are0.

| Arm | Archive/test/extract exit statuses | Output checks | Extracted bytes | Extracted byte match | Peer mapped/errno | Published/restored entries | Actual verified/trusted programs |
|---|---|---|---:|---:|---|---|---|
| machine-off | 24/24/24 | 0/0/0 | 0 | 0 | 0/1 | 0/0 | 0/0 |
| process-on | 0/0/0 | 1/1/1 | 90112 | 1 | 0/1 | 1/1 | 0/1 |

Machine-arm stderr (71bytes for each of the3commands) is preserved as emitted:

```text
wine: failed to create main module for L"Z:\\7za.exe", status c0000018
```

Scoped archive and test stdout both contain `Everything is Ok`; the archive is250bytes, its input90112bytes. Extraction stdout is90112bytes and equals every byte of the source pattern. All3scoped stderr streams contain0bytes. The peer requests4194304 in both boots. Its start/finish timestamps lie between the selected wrapper's start/finish timestamps in both records; the peer acknowledgment precedes wrapper exit and restoration.

The scoped publication receipt records returncode0, publication_error0, restoration_error0, linked_entries1 and restored_entries1. Its loaded_programs is verified0/trusted1, and the loaded copy records execution_tier=trusted. The receipt also retains the separate function label tier=verified and function_counts.verified=1. The table reports the actual execution/load tier; the verifier log includes `trusted kernel tier: safety proof skipped` and processed0instructions. These observations do not establish a normal-verifier proof.

The original program stdout/stderr, QEMU arguments and full publication receipt are retained alongside each arm's wine-results.json in preflight-3420. The2job3419 boot records remain beside these2new boot records. The cohort command keeps the same application, input, machine setting, component and image, with7boots per arm and a new raw directory.


#### Cohort job3421

Job3421, trial1796215000685235966, submitted commit00bed7f9d64f852774cebcdbc4d435d593326f90, worker returncode0. The single cohort contains14boots:7machine-off and7process-on. [cohort-3421/results.csv](../../experiments/case1-per-process-config/wine-20261202/cohort-3421/results.csv) records every boot with job/trial/run_commit, command statuses, output checks, mapping result/errno, publication/restoration counts, actual tiers and raw paths. [cohort-3421/job.json](../../experiments/case1-per-process-config/wine-20261202/cohort-3421/job.json) retains the submitted command. Each arm/boot directory retains its original Windows stdout/stderr, wine-results.json and QEMU arguments; the scoped directories also retain publication.json.gz.

All14QEMU argument records select the retained Native image, enable KVM, use4vCPU and2048MiB. The14machine readbacks before/after remain8388608/8388608. The14selected and14peer UIDs are65534. All14seed exits,14seed server-wait exits and14selected server-wait exits are0. The Windows input is90112bytes per boot. The peer requests4194304 in all14boots.

| Arm | Boot | Archive/test/extract exits | Output checks | Extracted bytes | Peer mapped/errno | Published/restored entries | Actual verified/trusted |
|---|---|---|---|---:|---|---|---|
| machine-off | boot-00 | 24/24/24 | 0/0/0 | 0 | 0/1 | 0/0 | —/— |
| machine-off | boot-01 | 24/24/24 | 0/0/0 | 0 | 0/1 | 0/0 | —/— |
| machine-off | boot-02 | 24/24/24 | 0/0/0 | 0 | 0/1 | 0/0 | —/— |
| machine-off | boot-03 | 24/24/24 | 0/0/0 | 0 | 0/1 | 0/0 | —/— |
| machine-off | boot-04 | 24/24/24 | 0/0/0 | 0 | 0/1 | 0/0 | —/— |
| machine-off | boot-05 | 24/24/24 | 0/0/0 | 0 | 0/1 | 0/0 | —/— |
| machine-off | boot-06 | 24/24/24 | 0/0/0 | 0 | 0/1 | 0/0 | —/— |
| process-on | boot-00 | 0/0/0 | 1/1/1 | 90112 | 0/1 | 1/1 | 0/1 |
| process-on | boot-01 | 0/0/0 | 1/1/1 | 90112 | 0/1 | 1/1 | 0/1 |
| process-on | boot-02 | 0/0/0 | 1/1/1 | 90112 | 0/1 | 1/1 | 0/1 |
| process-on | boot-03 | 0/0/0 | 1/1/1 | 90112 | 0/1 | 1/1 | 0/1 |
| process-on | boot-04 | 0/0/0 | 1/1/1 | 90112 | 0/1 | 1/1 | 0/1 |
| process-on | boot-05 | 0/0/0 | 1/1/1 | 90112 | 0/1 | 1/1 | 0/1 |
| process-on | boot-06 | 0/0/0 | 1/1/1 | 90112 | 0/1 | 1/1 | 0/1 |

The machine arm does not invoke publication; its0/0entry counts are the unbound control, and its tier fields remain empty in the CSV. The21machine-arm commands return24 and their output checks are0. The21scoped commands return0 and their output checks are1. Each of the7scoped extraction streams contains90112bytes equal to the complete input pattern, totaling630784extracted bytes. All42command statuses agree between the boot CSV and guest JSON; the raw output checks are retained for all42commands.

Machine-arm stderr is retained without rewriting. The first boot/first command emits:

```text
wine: failed to create main module for L"Z:\\7za.exe", status c0000018
```

All14peer mappings return mapped0/errno1. The14peer start/finish intervals lie within their selected wrappers' intervals. Each scoped peer acknowledgment occurs before wrapper exit; the loader restores after wrapper exit. Each of7scoped receipts records publication_returncode0, publication_error0, restoration_error0, linked_entries1, restored_entries1 and loaded_programs verified0/trusted1. Across the7scoped boots:7entry publications,7entry restorations,0verified and7trusted program loads. Each loaded copy records execution_tier=trusted; the receipt's separate function label remains tier=verified. The verifier log records safety proof skipped and processed0instructions. These are trusted execution counts, not normal-verifier proof counts.

The job3419 and3420records remain. This is one14boot cohort with no rerun. The recorded machine setting is8388608 and the Windows ImageBase4194304; these observations do not cover the default4096setting, page zero or DOS/Win16. No throughput or performance ratio is reported.

The14selected_boot_image observations are identical: Native path /workspaces/store/trees/edit-loop-native/inputs/native.bzImage,5006336bytes,mtime_ns1795538530625405583. [Result reconciliation](../../experiments/case1-per-process-config/wine-20261202/cohort-3421/result-review.md) records14/14boot rows,42/42command statuses compared,0omitted boots and0artifact byte differences. The recorded CSV also retains the boot image size and mtime per boot.

**Records.** [analysis](../../experiments/case1-per-process-config/wine-20261202/analysis.md), [jobs.csv](../../experiments/case1-per-process-config/wine-20261202/jobs.csv), [preflight 3419](../../experiments/case1-per-process-config/wine-20261202/preflight-3419/results.csv), [preflight 3420](../../experiments/case1-per-process-config/wine-20261202/preflight-3420/results.csv), [cohort 3421](../../experiments/case1-per-process-config/wine-20261202/cohort-3421/results.csv), [configuration](../../experiments/case1-per-process-config/wine-20261202/config.json).

**Reproduce.** The preflight command is reproduced above; the cohort job records this command, using the same scope runner:

```sh
python3 -m tools.eval.scopes.runner --tree /workspaces/store/trees/edit-loop-native --raw /workspaces/repository/results/case1-wine-20261202-cohort --image native --arms machine-off,process-on --boots 7 --wine-data-disk /workspaces/store/apps/wine-20261202/workload-data.ext4 --wine-config experiments/case1-per-process-config/wine-20261202/config.json wine
```

## Group B. Several services at once with different versions

A stock kernel gives every process on the machine the same ext4, slab allocator, scheduler and wake-up code. In this group several services run in one guest at the same time and each one is given its own version of one kernel function, or the machine receives one version, or nothing is published; the windows are listed side by side. All guests boot the frozen Native image (kernel `c6426300d8`).

### B1. PostgreSQL, Redis and nginx on ext4 files, four windows (job 3399)

**Problem.** Three services keep their files on the same ext4 file system; a stock kernel can only run one ext4 for all of them.

**Change and scope.** An ext4 package of 772 trusted programs (730 entries linked and restored) published machine-wide (window b), selected for the nginx cgroup only (window c), and not published (windows a and d, image function).

**Setup.** One boot, 4 vCPUs, 2048 MiB, host CPUs 0-3, canonical ext4 data disk; PostgreSQL TPC-B-like prepared, 16 clients 4 threads (`/data/pg`); nginx `wrk -t4 -c32` (`/data/nginx`); Redis with AOF everysec, `redis-benchmark` 32 clients (`/data/redis`); 5 s warm-up and 40 s per window, all three clients at once; runner `ext4_together.py` at commit `726d014731`. Earlier runs of the same runner: jobs 3379, 3383 and 3388 (raw folders `compose-ext4-preflight`, `-preflight2`, `-preflight3`).

| Window | Service | requests/s | p50 ms | p99 ms | completed | errors | CAL/request | RES/request |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| a image | postgres SELECT | 404.34 | 29.797 | 171.389 | 16174 | 0 | 28.854210 | 0.002102 |
| a image | nginx HTTP | 18542.69 | 1.630 | 6.960 | 743397 | 0 | 0.628133 | 0.000046 |
| a image | redis SET | 4369.57 | 6.414 | 15.963 | 90000 | 0 | 5.198256 | 0.000411 |
| a image | redis GET | 4595.59 | 6.019 | 15.827 | 90000 | 0 | 5.198256 | 0.000411 |
| b global | postgres SELECT | 408.28 | 28.299 | 180.077 | 16324 | 0 | 26.653455 | 0.001286 |
| b global | nginx HTTP | 18820.55 | 1.590 | 6.510 | 754525 | 0 | 0.576991 | 0.000028 |
| b global | redis SET | 3705.76 | 7.602 | 18.004 | 80000 | 0 | 5.456437 | 0.000287 |
| b global | redis GET | 4304.31 | 6.526 | 16.571 | 80000 | 0 | 5.456437 | 0.000287 |
| c scoped to nginx cgroup | postgres SELECT | 409.53 | 29.195 | 171.792 | 16384 | 0 | 28.232422 | 0.001709 |
| c scoped to nginx cgroup | nginx HTTP | 18464.97 | 1.650 | 6.450 | 740350 | 0 | 0.625320 | 0.000038 |
| c scoped to nginx cgroup | redis SET | 4800.77 | 5.688 | 15.197 | 100000 | 0 | 4.668150 | 0.000330 |
| c scoped to nginx cgroup | redis GET | 5042.61 | 5.387 | 14.199 | 100000 | 0 | 4.668150 | 0.000330 |
| d image | postgres SELECT | 445.45 | 26.628 | 156.996 | 17821 | 0 | 27.402671 | 0.001347 |
| d image | nginx HTTP | 20366.95 | 1.460 | 6.350 | 816170 | 0 | 0.598473 | 0.000031 |
| d image | redis SET | 4799.16 | 5.651 | 15.229 | 100000 | 0 | 4.917850 | 0.000320 |
| d image | redis GET | 5043.12 | 5.215 | 14.839 | 100000 | 0 | 4.917850 | 0.000320 |

Per window host and integrity values:

| Window | host load1 max | vCPU run-queue wait ms | steal-free guest seconds | nginx page cmp rc | Redis sampled / STRLEN not 256 | Redis DBSIZE | pg_amcheck rc | window launch rc |
|---|---:|---:|---:|---:|---|---:|---:|---:|
| a | 6.06 | 45.20803 | 520.02-560.49 | 0 | 50 / 0 | 63158 | 0 | 0 |
| b | 12.01 | 215.15214 | 590.32-630.72 | 0 | 50 / 0 | 63158 | 0 | 0 |
| c | 12.89 | 367.6142 | 660.04-700.91 | 0 | 50 / 0 | 63158 | 0 | 0 |
| d | 10.64 | 89.71765 | 729.55-770.44 | 0 | 50 / 0 | 63158 | 0 | 0 |

**Records.** [ext4-together.md](../../experiments/usecases/pg-point-read/ext4-together.md), [ext4-together.csv](../../experiments/usecases/pg-point-read/ext4-together.csv).

**Reproduce.** Committed: `experiments/usecases/pg-point-read/ext4_together.py` (runner), `together.py` (shared multi-service window runner). Runner commit `726d014731`; the package is built from the 842-entry ext4 package with `live_entries.py` (the record lists 614 text targets, 70 refused, 544 accepted, and the 772 package rows). The job is submitted through the Workspace queue as `python3 -m tools.jobs submit --kvm --task <TASK> -- python3 experiments/usecases/pg-point-read/ext4_together.py ...`; the exact arguments are in the raw output folder `raw/compose-ext4-cohort`, which is outside Git.

### B2. Per-service slab free zeroing (job 3073)

**Problem.** The slab free path zeroes freed objects for every service on the machine; a stock kernel cannot give the zeroing to one service only.

**Change and scope.** A changed `slab_free` definition (entries `kmem_cache_free` and `kfree`), published for the whole machine (`global`) and for the PostgreSQL cgroup only (`PG-only`), against the image function.

**Setup.** One boot, 8 vCPUs, 4 GiB, host CPUs 0-15; 256 PostgreSQL clients, 8 threads, simple-update prepared; three requested 30 s windows in the order image, global, PG-only; HTTP and Redis neighbours.

| Service | Image req/s (PG TPS) | Global | PG-only | Image p99 ms | Global | PG-only |
|---|---:|---:|---:|---:|---:|---:|
|postgres/selected|9584.812200|11203.873633|10842.923945|214.726|56.698|58.683|
|http/selected|1363.687695|1464.478916|1383.721965|10.370968|7.933472|8.391143|
|http/peer|1259.292952|1422.924227|1334.461104|12.517008|8.243239|8.71702|
|redis/selected|1271.468436|1457.304006|1363.459575|25.139937|12.765993|14.181655|
|redis-get/selected|1274.846798|1452.387864|1366.083720|25.331222|12.939177|14.37196|

| Service | Global/image throughput % | PG-only/image throughput % | PG-only/global throughput % | PG-only/global p99 delta ms |
|---|---:|---:|---:|---:|
|postgres/selected|+16.891947|+13.126097|-3.221651|+1.985000|
|http/selected|+7.391078|+1.469125|-5.514381|+0.457671|
|http/peer|+12.993901|+5.969076|-6.216995|+0.473781|
|redis/selected|+14.615823|+7.235031|-6.439592|+1.415662|
|redis-get/selected|+13.926463|+7.156697|-5.942224|+1.432783|

All rows of `results.csv` with a measured value or a non-zero return code:

| job | stage | returncode | application | segment | throughput | p99_ms | note |
|---|---|---|---|---|---|---|---|
| 3072 | finite-preflight | 0 | http/selected | 0 | 1226.9407785123826 | 14.34077 | image;3seconds setup observation |
| 3072 | finite-preflight | 0 | http/peer | 0 | 999.659374650873 | 20.992274 | image;3seconds setup observation |
| 3072 | finite-preflight | 0 | redis/selected | 0 | 1064.055772411634 | 26.698715 | image;3seconds setup observation |
| 3072 | finite-preflight | 0 | redis-get/selected | 0 | 1106.4816344657825 | 26.491261 | image;3seconds setup observation |
| 3072 | finite-preflight | 0 | http/selected | 1 | 1375.7420851329355 | 8.490255 | global;3seconds setup observation |
| 3072 | finite-preflight | 0 | http/peer | 1 | 1347.4859793566657 | 8.898936 | global;3seconds setup observation |
| 3072 | finite-preflight | 0 | redis/selected | 1 | 1270.0569102814325 | 12.794985 | global;3seconds setup observation |
| 3072 | finite-preflight | 0 | redis-get/selected | 1 | 1276.6622337096512 | 13.077101 | global;3seconds setup observation |
| 3072 | finite-preflight | 0 | http/selected | 2 | 1463.1617528147156 | 8.129847 | scoped;3seconds setup observation |
| 3072 | finite-preflight | 0 | http/peer | 2 | 1320.0833432665538 | 9.14583 | scoped;3seconds setup observation |
| 3072 | finite-preflight | 0 | redis/selected | 2 | 1356.1613042948618 | 13.634545 | scoped;3seconds setup observation |
| 3072 | finite-preflight | 0 | redis-get/selected | 2 | 1354.619511088524 | 13.916741 | scoped;3seconds setup observation |
| 3072 | finite-preflight | 0 | postgres/selected | 0 | 8711.714242896891 | 184.083 | image;3seconds setup observation |
| 3072 | finite-preflight | 0 | postgres/selected | 1 | 10135.909661965778 | 96.242 | global;3seconds setup observation |
| 3072 | finite-preflight | 0 | postgres/selected | 2 | 9078.159861085569 | 123.816 | scoped;3seconds setup observation |
| 3073 | formal-window | 0 | http/selected | 0 | 1363.6876950521594 | 10.370968 | image;seconds=29.896141285076737;vcpuwaitms=646.71416 |
| 3073 | formal-window | 0 | http/peer | 0 | 1259.292951588798 | 12.517008 | image;seconds=29.896141285076737;vcpuwaitms=646.71416 |
| 3073 | formal-window | 0 | redis/selected | 0 | 1271.4684359273635 | 25.139937 | image;seconds=29.896141285076737;vcpuwaitms=646.71416 |
| 3073 | formal-window | 0 | redis-get/selected | 0 | 1274.8467983399876 | 25.331222 | image;seconds=29.896141285076737;vcpuwaitms=646.71416 |
| 3073 | formal-window | 0 | http/selected | 1 | 1464.4789162122472 | 7.933472 | global;seconds=30.104905923828483;vcpuwaitms=295.61612 |
| 3073 | formal-window | 0 | http/peer | 1 | 1422.9242273131927 | 8.243239 | global;seconds=30.104905923828483;vcpuwaitms=295.61612 |
| 3073 | formal-window | 0 | redis/selected | 1 | 1457.3040058987415 | 12.765993 | global;seconds=30.104905923828483;vcpuwaitms=295.61612 |
| 3073 | formal-window | 0 | redis-get/selected | 1 | 1452.3878636468949 | 12.939177 | global;seconds=30.104905923828483;vcpuwaitms=295.61612 |
| 3073 | formal-window | 0 | http/selected | 2 | 1383.7219651563485 | 8.391143 | scoped;seconds=30.105036307126284;vcpuwaitms=410.40658 |
| 3073 | formal-window | 0 | http/peer | 2 | 1334.4611044528206 | 8.71702 | scoped;seconds=30.105036307126284;vcpuwaitms=410.40658 |
| 3073 | formal-window | 0 | redis/selected | 2 | 1363.4595747118765 | 14.181655 | scoped;seconds=30.105036307126284;vcpuwaitms=410.40658 |
| 3073 | formal-window | 0 | redis-get/selected | 2 | 1366.0837203596031 | 14.37196 | scoped;seconds=30.105036307126284;vcpuwaitms=410.40658 |
| 3073 | formal-window | 0 | postgres/selected | 0 | 9584.812199843509 | 214.726 | image;seconds=30.020932492;vcpuwaitms=646.71416 |
| 3073 | formal-window | 0 | postgres/selected | 1 | 11203.873633197465 | 56.698 | global;seconds=30.005782911;vcpuwaitms=295.61612 |
| 3073 | formal-window | 0 | postgres/selected | 2 | 10842.923944856548 | 58.683 | scoped;seconds=30.000302654;vcpuwaitms=410.40658 |
(30 rows listed; 8 rows with returncode 0 and no measured value are in the CSV)

**Records.** [analysis](../../experiments/usecases/uc1-specialized/slab-free-zeroing-20261130/analysis.md), [results.csv](../../experiments/usecases/uc1-specialized/slab-free-zeroing-20261130/results.csv), [config.json](../../experiments/usecases/uc1-specialized/slab-free-zeroing-20261130/config.json), [slab_free.c](../../experiments/usecases/uc1-specialized/slab-free-zeroing-20261130/slab_free.c).

**Reproduce.** Component source `slab_free.c` (committed) packaged with `tools/eval/composition/source.py` against `mm/slub.c`; package path in `config.json`; raw output `raw/driver-upgrade/slab-free-zeroing-20261130`. Docs figure data: `docs/paper-1201/figures/slab_zeroing.csv`.

### B3. Upstream EEVDF bookkeeping repair (job 3106)

**Problem.** Two upstream commits (`9a8bc9bb4c`, `51b0e68cfa`) change the scheduler's augmented-tree bookkeeping; a stock kernel gets them only by replacing the kernel for every service.

**Change and scope.** Three functions of `kernel/sched/fair.c` (`__enqueue_entity`, `__dequeue_entity`, `min_vruntime_cb_rotate`) replaced by the upstream versions for the database cgroup, one boot Native, selected component, Native.

**Setup.** One boot, 8 vCPUs, 4 GiB, host CPUs 0-15; 256 PostgreSQL clients, 8 threads; 30 s segments, 2 switches; HTTP and Redis neighbours.

|Application|Native before rate / p99ms|Selected repair rate / p99ms|Native after rate / p99ms|Repair rate vs before / after|
|---|---:|---:|---:|---:|
|PostgreSQL TPS|11442.516359 / 49.264000|11748.730687 / 53.030000|11637.755094 / 57.941000|+2.676110% / +0.953582%|
|HTTP selected req/s|1094.688742 / 11.274303|1133.054724 / 10.991617|1099.795264 / 11.572028|+3.504739% / +3.024150%|
|HTTP peer req/s|1078.308533 / 11.617712|1159.163369 / 10.811011|1116.665535 / 11.257521|+7.498303% / +3.805780%|
|Redis SET req/s|1155.268991 / 14.365178|1147.973950 / 14.946621|1119.360785 / 15.312927|-0.631458% / +2.556206%|
|Redis GET req/s|1147.178361 / 14.254317|1152.274988 / 14.856589|1131.539324 / 15.250346|+0.444275% / +1.832518%|

| job | stage | returncode | application | segment | throughput | p99_ms | note |
|---|---|---|---|---|---|---|---|
| 3104 | finite-kvm | 0 | http-selected | 0-image | 1024.4974365138778 | 10.915066 | diagnostic;actual_seconds=2.698884254321456;requests=2765;vcpu_wait_ms=238.852219 |
| 3104 | finite-kvm | 0 | http-peer | 0-image | 951.1337864488695 | 13.201614 | diagnostic;actual_seconds=2.698884254321456;requests=2567;vcpu_wait_ms=238.852219 |
| 3104 | finite-kvm | 0 | redis-selected | 0-image | 1074.14758352757 | 12.872135 | diagnostic;actual_seconds=2.698884254321456;requests=2899;vcpu_wait_ms=238.852219 |
| 3104 | finite-kvm | 0 | redis-get-selected | 0-image | 1065.2550198833267 | 14.176629 | diagnostic;actual_seconds=2.698884254321456;requests=2875;vcpu_wait_ms=238.852219 |
| 3104 | finite-kvm | 0 | http-selected | 1-upstream | 1145.0320971769613 | 10.809943 | diagnostic;actual_seconds=3.2741440255194902;requests=3749;vcpu_wait_ms=281.83352 |
| 3104 | finite-kvm | 0 | http-peer | 1-upstream | 1107.465026504044 | 10.548857 | diagnostic;actual_seconds=3.2741440255194902;requests=3626;vcpu_wait_ms=281.83352 |
| 3104 | finite-kvm | 0 | redis-selected | 1-upstream | 1265.0634693270135 | 13.347447 | diagnostic;actual_seconds=3.2741440255194902;requests=4142;vcpu_wait_ms=281.83352 |
| 3104 | finite-kvm | 0 | redis-get-selected | 1-upstream | 1278.5020962343983 | 12.66897 | diagnostic;actual_seconds=3.2741440255194902;requests=4186;vcpu_wait_ms=281.83352 |
| 3104 | finite-kvm | 0 | http-selected | 2-image | 1189.6363048540202 | 11.530471 | diagnostic;actual_seconds=2.713434338569641;requests=3228;vcpu_wait_ms=573.05246 |
| 3104 | finite-kvm | 0 | http-peer | 2-image | 1115.928974937414 | 12.008543 | diagnostic;actual_seconds=2.713434338569641;requests=3028;vcpu_wait_ms=573.05246 |
| 3104 | finite-kvm | 0 | redis-selected | 2-image | 907.3372312734193 | 32.847899 | diagnostic;actual_seconds=2.713434338569641;requests=2462;vcpu_wait_ms=573.05246 |
| 3104 | finite-kvm | 0 | redis-get-selected | 2-image | 908.4428412221683 | 32.454769 | diagnostic;actual_seconds=2.713434338569641;requests=2465;vcpu_wait_ms=573.05246 |
| 3104 | finite-kvm | 0 | postgres-selected | 0-image | 9675.323760321675 | 338.135 | diagnostic;actual_seconds=3.005170754;requests=29076;vcpu_wait_ms=238.852219 |
| 3104 | finite-kvm | 0 | postgres-selected | 1-upstream | 13022.38823085047 | 46.628 | diagnostic;actual_seconds=3.002751823;requests=39103;vcpu_wait_ms=281.83352 |
| 3104 | finite-kvm | 0 | postgres-selected | 2-image | 9720.08675912038 | 117.561 | diagnostic;actual_seconds=3.00501433;requests=29209;vcpu_wait_ms=573.05246 |
| 3106 | cohort-kvm | 0 | http-selected | 0-image | 1094.6887420878463 | 11.274303 | actual_seconds=30.15834431350231;requests=33014;vcpu_wait_ms=3141.90468 |
| 3106 | cohort-kvm | 0 | http-peer | 0-image | 1078.308532522468 | 11.617712 | actual_seconds=30.15834431350231;requests=32520;vcpu_wait_ms=3141.90468 |
| 3106 | cohort-kvm | 0 | redis-selected | 0-image | 1155.268990824579 | 14.365178 | actual_seconds=30.15834431350231;requests=34841;vcpu_wait_ms=3141.90468 |
| 3106 | cohort-kvm | 0 | redis-get-selected | 0-image | 1147.1783609987647 | 14.254317 | actual_seconds=30.15834431350231;requests=34597;vcpu_wait_ms=3141.90468 |
| 3106 | cohort-kvm | 0 | http-selected | 1-upstream | 1133.0547237566323 | 10.991617 | actual_seconds=29.760257199406624;requests=33720;vcpu_wait_ms=2782.65216 |
| 3106 | cohort-kvm | 0 | http-peer | 1-upstream | 1159.1633690816295 | 10.811011 | actual_seconds=29.760257199406624;requests=34497;vcpu_wait_ms=2782.65216 |
| 3106 | cohort-kvm | 0 | redis-selected | 1-upstream | 1147.9739496566306 | 14.946621 | actual_seconds=29.760257199406624;requests=34164;vcpu_wait_ms=2782.65216 |
| 3106 | cohort-kvm | 0 | redis-get-selected | 1-upstream | 1152.2749877539275 | 14.856589 | actual_seconds=29.760257199406624;requests=34292;vcpu_wait_ms=2782.65216 |
| 3106 | cohort-kvm | 0 | http-selected | 2-image | 1099.7952639880543 | 11.572028 | actual_seconds=30.052866276353598;requests=33052;vcpu_wait_ms=3793.93496 |
| 3106 | cohort-kvm | 0 | http-peer | 2-image | 1116.6655350409994 | 11.257521 | actual_seconds=30.052866276353598;requests=33559;vcpu_wait_ms=3793.93496 |
| 3106 | cohort-kvm | 0 | redis-selected | 2-image | 1119.3607854459078 | 15.312927 | actual_seconds=30.052866276353598;requests=33640;vcpu_wait_ms=3793.93496 |
| 3106 | cohort-kvm | 0 | redis-get-selected | 2-image | 1131.539324312531 | 15.250346 | actual_seconds=30.052866276353598;requests=34006;vcpu_wait_ms=3793.93496 |
| 3106 | cohort-kvm | 0 | postgres-selected | 0-image | 11442.516358552484 | 49.264 | actual_seconds=30.007123367;requests=343357;vcpu_wait_ms=3141.90468 |
| 3106 | cohort-kvm | 0 | postgres-selected | 1-upstream | 11748.730686533574 | 53.03 | actual_seconds=30.010390859;requests=352584;vcpu_wait_ms=2782.65216 |
| 3106 | cohort-kvm | 0 | postgres-selected | 2-image | 11637.755094236516 | 57.941 | actual_seconds=30.008966263;requests=349237;vcpu_wait_ms=3793.93496 |
(30 rows listed; 5 rows with returncode 0 and no measured value are in the CSV)

**Records.** [analysis](../../experiments/usecases/uc1-specialized/eevdf-augmentation-20261130/analysis.md), [results.csv](../../experiments/usecases/uc1-specialized/eevdf-augmentation-20261130/results.csv), [config.json](../../experiments/usecases/uc1-specialized/eevdf-augmentation-20261130/config.json), [upstream-fair.patch](../../experiments/usecases/uc1-specialized/eevdf-augmentation-20261130/upstream-fair.patch).

**Reproduce.** From the record: `tools/eval/composition/source.py --source kernel/sched/fair.c --recipe kernel/sched/.fair.o.cmd --source-patch experiments/usecases/uc1-specialized/eevdf-augmentation-20261130/upstream-fair.patch --function __enqueue_entity --also-function __dequeue_entity --also-function min_vruntime_cb_rotate`, then `tools/eval/workloads/network.py --package <package>` (full lines in the analysis).

### B4. Live combinations: switching during a run and two Redis instances (jobs 2177, 2179, 2180)

**Problem.** A running service and a second instance of the same program on the same guest cannot get different kernel versions in a stock kernel.

**Change and scope.** The receive component is published at second 30 and withdrawn at second 60 while one client per service keeps running (nginx 2177, Redis 2179); in job 2180 two Redis instances run on ports 6379 and 6380 in the `redis` and `redis-stock` cgroups and only 6379 receives the component.

**Setup.** One client process per service of about 91 s, 90 windows per run; job 2180 has 180 one-second windows.

| 应用/作业 | 前段 req/s / p99 ms | 中段 req/s / p99 ms | 后段 req/s / p99 ms | 入口发布/撤回事务 ms |
|---|---:|---:|---:|---:|
| nginx2177 | 27437.886 / 6.371 | 216307.230 / 0.1775 | 31922.590 / 6.2515 | 38.692830 / 3.923440 |
| Redis2179 | 28535.866 / 3.847 | 19956.482 / 4.395 | 28854.650 / 3.731 | 24.115259 / 0.278576 |

| 实例 | 观察平均 GET/s | 每秒p99中位 ms | 回调证据 |
|---|---:|---:|---|
| 6379，已发布 | 24035.345 | 12.755 | 初始32条，当前条目命中和峰值1010278；第13秒起条目减少，末尾0 |
| 6380，未发布 | 5378.495 | 13.639 | 未选中作用域；以原生GET计数核对，原始callback字段0为作用域推断 |

**Records.** [analysis](../../experiments/usecases/uc1-specialized/live-combinations-20261128/analysis.md), [plan.md](../../experiments/usecases/uc1-specialized/live-combinations-20261128/plan.md), per-second series [nginx-2177](../../experiments/usecases/uc1-specialized/live-combinations-20261128/nginx-2177/seconds.csv), [redis-midrun-2179](../../experiments/usecases/uc1-specialized/live-combinations-20261128/redis-midrun-2179/seconds.csv), [redis-dual-2180](../../experiments/usecases/uc1-specialized/live-combinations-20261128/redis-dual-2180/seconds.csv).

**Reproduce.** Committed in the folder: `run.py`, `redis-run.py`, `guest.py`, `redis-guest.py`, `observer.py`, `redis-observer-layout.json`, `job-status.json`.

### B5. Wake-up versions per service and for three services together (jobs 3184-3186, 3234-3236, 3250, 3261)

**Problem.** The wake-up decision (`ttwu_queue_wakelist`, `select_task_rq_fair`) is one function for the machine; a stock kernel cannot give PostgreSQL direct queueing, Redis a placement change and nginx a restricted `wake_affine` at the same time.

**Change and scope.** Direct queueing (producer 3160) for the PostgreSQL cgroup, placement (producer 3151) for the Redis cgroup, restricted `wake_affine` (producer 3232) for the nginx cgroup, each published with `image-link --cgroup`, and for comparison machine-wide.

**Setup.** One boot per job, 4 vCPUs, 2048 MiB, host CPUs 0-3; PostgreSQL 16.4 `pgbench -S -M prepared` 16 clients/4 threads; Redis 4 io threads, 32 clients; nginx 4 workers `wrk -t4 -c32`. Job 3250 and 3261: windows a Native, b own version per cgroup, c direct queueing machine-wide, d placement machine-wide, 5 s warm-up and 40 s per window with the three clients at once; 3261 places the clients in their service cgroups in all four windows.

Per-service runs (each Native row belongs to the component row of the same job):

| job | case | arm | service | operation | requests | rate | p50_ms | p99_ms | errors | cal_per_request | res_per_request | loaded_verified | loaded_trusted | published | restored | publication_error | restoration_error | publish_ms | detach_ms | host_load1_max | host_wait_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 3184 | redis | native | redis | SET | 1000000 | 7710.58 | 1.783 | 21.007 | 0 | 0.320238 | 5e-06 | 0 | 1 | 1 | 1 | 0 | 0 | 17.114354 | 5.263285 | 33.29 | 759704.370444 |
| 3184 | redis | native | redis | GET | 1000000 | 11775.79 | 0.927 | 17.695 | 0 | 0.255646 | 5e-06 | 0 | 1 | 1 | 1 | 0 | 0 | 17.114354 | 5.263285 | 33.29 | 759704.370444 |
| 3184 | redis | component | redis | SET | 1000000 | 6622.78 | 3.463 | 23.679 | 0 | 0.167067 | 0.140673 | 0 | 1 | 1 | 1 | 0 | 0 | 17.114354 | 5.263285 | 33.29 | 759704.370444 |
| 3184 | redis | component | redis | GET | 1000000 | 6706.46 | 3.039 | 24.031 | 0 | 0.17318 | 0.066377 | 0 | 1 | 1 | 1 | 0 | 0 | 17.114354 | 5.263285 | 33.29 | 759704.370444 |
| 3185 | nginx | native | nginx | HTTP | 569433 | 18935.14 | 1.01 | 55.85 | 0 | 0.25720321793784345 | 7.024531419850974e-06 | 0 | 1 | 1 | 1 | 0 | 0 | 22.948394 | 0.039591 | 26.81 | 116238.631441 |
| 3185 | nginx | component | nginx | HTTP | 481298 | 16005.11 | 1.22 | 60.83 | 0 | 0.2353199057548546 | 8.310859384414646e-05 | 0 | 1 | 1 | 1 | 0 | 0 | 22.948394 | 0.039591 | 26.81 | 116238.631441 |
| 3186 | pg-neighbour | native | nginx | HTTP | 321115 | 10688.28 | 2.43 | 64.2 | 0 | 0.7718169503137505 | 6.851128100524735e-05 | 0 | 1 | 1 | 1 | 0 | 0 | 54.013691 | 0.183334 | 27.37 | 88370.910711 |
| 3186 | pg-neighbour | native | postgres | SELECT | 538314 | 18025.247682 | 0.207 | 10.483 | 0.0 | 0.460404150737302 | 4.0868340782517266e-05 | 0 | 1 | 1 | 1 | 0 | 0 | 54.013691 | 0.183334 | 27.37 | 88370.910711 |
| 3186 | pg-neighbour | component | nginx | HTTP | 356229 | 11834.93 | 2.11 | 82.27 | 0 | 0.7161994110530024 | 3.087901321902484e-05 | 0 | 1 | 1 | 1 | 0 | 0 | 54.013691 | 0.183334 | 27.37 | 88370.910711 |
| 3186 | pg-neighbour | component | postgres | SELECT | 591545 | 19778.202742 | 0.226 | 9.039 | 0.0 | 0.43129601298295145 | 1.85953731330668e-05 | 0 | 1 | 1 | 1 | 0 | 0 | 54.013691 | 0.183334 | 27.37 | 88370.910711 |
| 3201 | nginx | native | nginx | HTTP | 583614 | 19406.84 | 0.99 | 100.95 | 0 | 0.250310993224974 | 8.56730647311408e-06 | 0 | 1 | 1 | 1 | 0 | 0 | 37.101001 | 0.097182 | 28.14 | 118558.547004 |
| 3201 | nginx | component | nginx | HTTP | 457751 | 15209.62 | 1.14 | 130.14 | 0 | 0.24248554345047854 | 1.3107562845302358e-05 | 0 | 1 | 1 | 1 | 0 | 0 | 37.101001 | 0.097182 | 28.14 | 118558.547004 |
| 3202 | redis | native | redis | SET | 1000000 | 5358.54 | 5.167 | 21.023 | 0 | 0.308938 | 5e-06 | 0 | 1 | 1 | 1 | 0 | 0 | 25.008484 | 0.44467 | 25.25 | 401674.909731 |
| 3202 | redis | native | redis | GET | 1000000 | 17693.79 | 0.799 | 13.311 | 0 | 0.254969 | 6e-06 | 0 | 1 | 1 | 1 | 0 | 0 | 25.008484 | 0.44467 | 25.25 | 401674.909731 |
| 3202 | redis | component | redis | SET | 1000000 | 30969.34 | 0.887 | 2.767 | 0 | 0.324806 | 6e-06 | 0 | 1 | 1 | 1 | 0 | 0 | 25.008484 | 0.44467 | 25.25 | 401674.909731 |
| 3202 | redis | component | redis | GET | 1000000 | 33847.82 | 0.759 | 2.783 | 0 | 0.252644 | 6e-06 | 0 | 1 | 1 | 1 | 0 | 0 | 25.008484 | 0.44467 | 25.25 | 401674.909731 |
| 3234 | nginx | native | nginx | HTTP | 416241 | 13830.43 | 1.39 | 95.84 | 0 | 0.23644955686729563 | 1.4414726084167586e-05 | 0 | 1 | 1 | 1 | 0 | 0 | 42.212542 | 0.066771 | 26.28 | 146266.651444 |
| 3234 | nginx | component | nginx | HTTP | 492140 | 16352.55 | 1.14 | 47.79 | 0 | 0.2792396472548462 | 1.0159710651440647e-05 | 0 | 1 | 1 | 1 | 0 | 0 | 42.212542 | 0.066771 | 26.28 | 146266.651444 |
| 3235 | nginx | native | nginx | HTTP | 410775 | 13653.47 | 1.4 | 98.11 | 0 | 0.23847361694358224 | 1.2172113687541841e-05 | 0 | 1 | 1 | 1 | 0 | 0 | 61.097534 | 0.045761 | 26.28 | 141185.041929 |
| 3235 | nginx | component | nginx | HTTP | 563497 | 18764.3 | 1.06 | 42.06 | 0 | 0.291078745760847 | 1.4197058724358782e-05 | 0 | 1 | 1 | 1 | 0 | 0 | 61.097534 | 0.045761 | 26.28 | 141185.041929 |
| 3236 | nginx | native | nginx | HTTP | 1168000 | 38912.64 | 0.767 | 2.77 | 0 | 0.346285102739726 | 4.280821917808219e-06 | 0 | 1 | 1 | 1 | 0 | 0 | 19.857246 | 0.041371 | 20.73 | 234.21258 |
| 3236 | nginx | component | nginx | HTTP | 1161337 | 38693.2 | 0.773 | 2.64 | 0 | 0.33571220067904495 | 4.305382503097723e-06 | 0 | 1 | 1 | 1 | 0 | 0 | 19.857246 | 0.041371 | 20.73 | 234.21258 |
(22 rows)

| Service / request | Job | Version | Completed | Requests/s | p50 ms | p99 ms | Errors | CAL/request | RES/request | CAL+RES/request |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| PostgreSQL SELECT |3155|Native|1299336|43285.866225|0.089|4.039|0|0.082291263|0.000016162|0.082307425|
| PostgreSQL SELECT |3155|Placement|1368489|43282.422337|0.122|3.266|0|0.032526385|0.000019730|0.032546115|
| PostgreSQL SELECT |3161|Native|2096781|69906.080024|0.137|0.739|0|0.112232990|0.000012877|0.112245866|
| PostgreSQL SELECT |3161|Direct queueing|2419274|80782.934726|0.126|0.581|0|0.033593136|0.000012814|0.033605950|
| Redis SET |3202|Native|1000000|5358.54|5.167|21.023|0|0.308938|0.000005|0.308943|
| Redis SET |3202|Placement|1000000|30969.34|0.887|2.767|0|0.324806|0.000006|0.324812|
| Redis SET |3184|Native|1000000|7710.58|1.783|21.007|0|0.320238|0.000005|0.320243|
| Redis SET |3184|Direct queueing|1000000|6622.78|3.463|23.679|0|0.167067|0.140673|0.307740|
| Redis GET |3202|Native|1000000|17693.79|0.799|13.311|0|0.254969|0.000006|0.254975|
| Redis GET |3202|Placement|1000000|33847.82|0.759|2.783|0|0.252644|0.000006|0.252650|
| Redis GET |3184|Native|1000000|11775.79|0.927|17.695|0|0.255646|0.000005|0.255651|
| Redis GET |3184|Direct queueing|1000000|6706.46|3.039|24.031|0|0.173180|0.066377|0.239557|
| nginx HTTP |3201|Native|583614|19406.84|0.99|100.95|0|0.250310993|0.000008567|0.250319561|
| nginx HTTP |3201|Placement|457751|15209.62|1.14|130.14|0|0.242485543|0.000013108|0.242498651|
| nginx HTTP |3185|Native|569433|18935.14|1.01|55.85|0|0.257203218|0.000007025|0.257210242|
| nginx HTTP |3185|Direct queueing|481298|16005.11|1.22|60.83|0|0.235319906|0.000083109|0.235403014|
| nginx HTTP |3234|Native|416241|13830.43|1.39|95.84|0|0.236449557|0.000014415|0.236463972|
| nginx HTTP |3234|Idle previous CPU|492140|16352.55|1.14|47.79|0|0.279239647|0.000010160|0.279249807|
| nginx HTTP |3235|Native|410775|13653.47|1.4|98.11|0|0.238473617|0.000012172|0.238485789|
| nginx HTTP |3235|Restricted wake_affine|563497|18764.30|1.06|42.06|0|0.291078746|0.000014197|0.291092943|
| nginx HTTP |3236|Native|1168000|38912.64|0.767|2.77|0|0.346285103|0.000004281|0.346289384|
| nginx HTTP |3236|Idle search|1161337|38693.20|0.773|2.64|0|0.335712201|0.000004305|0.335716506|

Direct queueing across services and a neighbour:

| Case | Throughput /s | p50 ms | p99 ms | Completed requests | Errors |
|---|---:|---:|---:|---:|---:|
|3161 PostgreSQL alone|69906.080024 → 80782.934726|0.137 → 0.126|0.739 → 0.581|2096781 → 2419274|0 → 0|
|3184 Redis SET|7710.58 → 6622.78|1.783 → 3.463|21.007 → 23.679|1000000 → 1000000|0 → 0|
|3184 Redis GET|11775.79 → 6706.46|0.927 → 3.039|17.695 → 24.031|1000000 → 1000000|0 → 0|
|3185 nginx alone|18935.14 → 16005.11|1.01 → 1.22|55.85 → 60.83|569433 → 481298|0 → 0|
|3186 selected PostgreSQL|18025.247682 → 19778.202742|0.207 → 0.226|10.483 → 9.039|538314 → 591545|0 → 0|
|3186 unselected nginx|10688.28 → 11834.93|2.43 → 2.11|64.2 → 82.27|321115 → 356229|0 → 0|

| Case | CAL / request | RES / request | CAL+RES / request |
|---|---:|---:|---:|
|3161 PostgreSQL alone|0.112232989521 → 0.033593135792|1.28768812766e-05 → 1.28137614838e-05|0.112245866402 → 0.0336059495535|
|3184 Redis SET|0.320238 → 0.167067|5e-06 → 0.140673|0.320243 → 0.30774|
|3184 Redis GET|0.255646 → 0.17318|5e-06 → 0.066377|0.255651 → 0.239557|
|3185 nginx alone|0.257203217938 → 0.235319905755|7.02453141985e-06 → 8.31085938441e-05|0.257210242469 → 0.235403014349|
|3186 selected PostgreSQL|0.460404150737 → 0.431296012983|4.08683407825e-05 → 1.85953731331e-05|0.460445019078 → 0.431314608356|
|3186 unselected nginx|0.771816950314 → 0.716199411053|6.85112810052e-05 → 3.0879013219e-05|0.771885461595 → 0.716230290066|

Three services at once, job 3250:

| Service / request | metric | a Native | b own version per cgroup | c direct queueing machine-wide | d placement machine-wide |
|---|---|---:|---:|---:|---:|
| PostgreSQL SELECT | requests/s | 12699.86 | 13438.74 (+5.82%) | 23450.58 (+84.65%) | 14370.86 (+13.16%) |
| PostgreSQL SELECT | p50 ms | 0.282 | 0.215 (-23.76%) | 0.174 (-38.30%) | 0.222 (-21.28%) |
| PostgreSQL SELECT | p99 ms | 14.510 | 14.229 (-1.94%) | 7.623 (-47.46%) | 12.861 (-11.36%) |
| PostgreSQL SELECT | completed | 507956 | 536902 | 941366 | 573574 |
| PostgreSQL SELECT | errors | 0 | 0 | 0 | 0 |
| PostgreSQL SELECT | CAL/request | 0.611862 | 0.481563 | 0.000960 | 0.521567 |
| PostgreSQL SELECT | RES/request | 0.000035 | 0.000035 | 0.000335 | 0.000028 |
| Redis SET | requests/s | 1482.51 | 1359.00 (-8.33%) | 1267.81 (-14.48%) | 1357.65 (-8.42%) |
| Redis SET | p50 ms | 17.706 | 16.738 (-5.47%) | 17.756 (+0.29%) | 16.983 (-4.08%) |
| Redis SET | p99 ms | 65.759 | 101.119 (+53.77%) | 117.236 (+78.28%) | 119.103 (+81.12%) |
| Redis SET | completed | 30000 | 30000 | 30000 | 30000 |
| Redis SET | errors | 0 | 0 | 0 | 0 |
| Redis SET | CAL/request | 10.399833 | 8.773400 | 0.071000 | 10.108300 |
| Redis SET | RES/request | 0.000700 | 0.000833 | 0.069267 | 0.000767 |
| Redis GET | requests/s | 1465.84 | 1485.45 (+1.34%) | 1571.91 (+7.24%) | 1426.33 (-2.70%) |
| Redis GET | p50 ms | 14.986 | 16.015 (+6.87%) | 14.698 (-1.92%) | 18.124 (+20.94%) |
| Redis GET | p99 ms | 95.930 | 83.615 (-12.84%) | 112.148 (+16.91%) | 79.615 (-17.01%) |
| Redis GET | completed | 30000 | 30000 | 30000 | 30000 |
| Redis GET | errors | 0 | 0 | 0 | 0 |
| Redis GET | CAL/request | 10.399833 | 8.773400 | 0.071000 | 10.108300 |
| Redis GET | RES/request | 0.000700 | 0.000833 | 0.069267 | 0.000767 |
| nginx HTTP | requests/s | 9136.21 | 8897.24 (-2.62%) | 11925.88 (+30.53%) | 9027.93 (-1.19%) |
| nginx HTTP | p50 ms | 3.010 | 3.010 (+0.00%) | 2.260 (-24.92%) | 3.140 (+4.32%) |
| nginx HTTP | p99 ms | 79.410 | 506.450 (+537.77%) | 337.470 (+324.97%) | 76.260 (-3.97%) |
| nginx HTTP | completed | 366385 | 356686 | 478746 | 361973 |
| nginx HTTP | errors | 0 | 0 | 0 | 0 |
| nginx HTTP | CAL/request | 0.848695 | 0.725543 | 0.001867 | 0.827382 |
| nginx HTTP | RES/request | 0.000052 | 0.000056 | 0.000658 | 0.000044 |

| Window | CAL | RES | Requests (all services) | (CAL+RES)/request |
|---|---:|---:|---:|---:|
| a Native | 311995 | 21 | 934341 | 0.333942 |
| b own versions | 263202 | 25 | 953588 | 0.276038 |
| c direct queueing, machine-wide | 2130 | 2078 | 1480112 | 0.002843 |
| d placement, machine-wide | 303249 | 23 | 995547 | 0.304629 |

| Window | Guest seconds (start to last service) | Host load1 max | Aggregate vCPU runqueue wait ms |
|---|---:|---:|---:|
| a | 13.92 - 54.81 | 13.74 | 44087.202049 |
| b | 105.20 - 147.85 | 21.10 | 49584.268878 |
| c | 183.79 - 226.83 | 22.07 | 49075.862212 |
| d | 265.93 - 309.28 | 22.26 | 47489.970904 |

Clients in the root cgroup versus service cgroups (old 3250 and new 3261):

| Service / request | Version | Metric | Old: Native -> component (change) | New: Native -> component -> Native after (change vs Native / vs Native after) |
|---|---|---|---|---|
| PostgreSQL SELECT | direct queueing | requests/s | 3161: 69906.08 -> 80782.93 (+15.56%) | 3254: 30554.63 -> 20872.64 -> 20628.83 (-31.69% / +1.18%) |
| PostgreSQL SELECT | direct queueing | p50 ms | 3161: 0.137 -> 0.126 (-8.03%) | 3254: 0.055 -> 0.060 -> 0.058 (+9.09% / +3.45%) |
| PostgreSQL SELECT | direct queueing | p99 ms | 3161: 0.739 -> 0.581 (-21.38%) | 3254: 9.355 -> 11.787 -> 11.072 (+26.00% / +6.46%) |
| PostgreSQL SELECT | placement | requests/s | 3155: 43285.87 -> 43282.42 (-0.01%) | 3255: 26878.55 -> 22540.99 -> 21466.63 (-16.14% / +5.00%) |
| PostgreSQL SELECT | placement | p50 ms | 3155: 0.089 -> 0.122 (+37.08%) | 3255: 0.054 -> 0.063 -> 0.061 (+16.67% / +3.28%) |
| PostgreSQL SELECT | placement | p99 ms | 3155: 4.039 -> 3.266 (-19.14%) | 3255: 9.497 -> 11.267 -> 10.794 (+18.64% / +4.38%) |
| Redis SET | placement | requests/s | 3202: 5358.54 -> 30969.34 (+477.94%) | 3259: 4913.91 -> 2105.93 -> 1847.46 (-57.14% / +13.99%) |
| Redis SET | placement | p50 ms | 3202: 5.167 -> 0.887 (-82.83%) | 3259: 4.863 -> 11.735 -> 12.023 (+141.31% / -2.40%) |
| Redis SET | placement | p99 ms | 3202: 21.023 -> 2.767 (-86.84%) | 3259: 28.559 -> 71.103 -> 90.943 (+148.97% / -21.82%) |
| Redis GET | placement | requests/s | 3202: 17693.79 -> 33847.82 (+91.30%) | 3259: 2991.10 -> 1715.78 -> 3194.62 (-42.64% / -46.29%) |
| Redis GET | placement | p50 ms | 3202: 0.799 -> 0.759 (-5.01%) | 3259: 8.415 -> 12.695 -> 9.887 (+50.86% / +28.40%) |
| Redis GET | placement | p99 ms | 3202: 13.311 -> 2.783 (-79.09%) | 3259: 44.959 -> 94.719 -> 25.391 (+110.68% / +273.04%) |
| Redis SET | direct queueing | requests/s | 3184: 7710.58 -> 6622.78 (-14.11%) | 3260: 2760.69 -> 1682.53 -> 4592.00 (-39.05% / -63.36%) |
| Redis SET | direct queueing | p50 ms | 3184: 1.783 -> 3.463 (+94.22%) | 3260: 9.711 -> 12.927 -> 6.087 (+33.12% / +112.37%) |
| Redis SET | direct queueing | p99 ms | 3184: 21.007 -> 23.679 (+12.72%) | 3260: 49.823 -> 99.199 -> 23.983 (+99.10% / +313.62%) |
| Redis GET | direct queueing | requests/s | 3184: 11775.79 -> 6706.46 (-43.05%) | 3260: 2058.93 -> 1984.44 -> 26427.06 (-3.62% / -92.49%) |
| Redis GET | direct queueing | p50 ms | 3184: 0.927 -> 3.039 (+227.83%) | 3260: 11.831 -> 11.879 -> 0.807 (+0.41% / +1372.00%) |
| Redis GET | direct queueing | p99 ms | 3184: 17.695 -> 24.031 (+35.81%) | 3260: 72.511 -> 87.807 -> 6.751 (+21.09% / +1200.65%) |
| nginx HTTP | placement | requests/s | 3201: 19406.84 -> 15209.62 (-21.63%) | 3257: 9727.45 -> 9812.13 -> 10633.83 (+0.87% / -7.73%) |
| nginx HTTP | placement | p50 ms | 3201: 0.990 -> 1.140 (+15.15%) | 3257: 2.290 -> 2.380 -> 2.120 (+3.93% / +12.26%) |
| nginx HTTP | placement | p99 ms | 3201: 100.950 -> 130.140 (+28.92%) | 3257: 132.120 -> 127.920 -> 214.270 (-3.18% / -40.30%) |
| nginx HTTP | direct queueing | requests/s | 3185: 18935.14 -> 16005.11 (-15.47%) | 3258: 6924.88 -> 7428.57 -> 8270.73 (+7.27% / -10.18%) |
| nginx HTTP | direct queueing | p50 ms | 3185: 1.010 -> 1.220 (+20.79%) | 3258: 3.790 -> 3.600 -> 3.380 (-5.01% / +6.51%) |
| nginx HTTP | direct queueing | p99 ms | 3185: 55.850 -> 60.830 (+8.92%) | 3258: 176.210 -> 153.910 -> 187.320 (-12.66% / -17.84%) |
| nginx HTTP | restricted wake_affine | requests/s | 3235: 13653.47 -> 18764.30 (+37.43%) | 3256: 9845.58 -> 9656.64 -> 8895.12 (-1.92% / +8.56%) |
| nginx HTTP | restricted wake_affine | p50 ms | 3235: 1.400 -> 1.060 (-24.29%) | 3256: 2.290 -> 2.390 -> 2.640 (+4.37% / -9.47%) |
| nginx HTTP | restricted wake_affine | p99 ms | 3235: 98.110 -> 42.060 (-57.13%) | 3256: 199.920 -> 250.680 -> 155.090 (+25.39% / +61.64%) |

| Service / request | Version | Job | Window | Completed | Errors | CAL/request | RES/request | Host load1 max | vCPU wait ms | Client cgroups sampled |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---|
| PostgreSQL SELECT | direct queueing | 3254 | Native | 916462 | 0 | 0.130654 | 0.000057 | 9.39 | 59045.6 | pgbench 0::/ |
| PostgreSQL SELECT | direct queueing | 3254 | component | 625386 | 0 | 0.086385 | 0.000038 | 18.78 | 67659.9 | pgbench 0::/ |
| PostgreSQL SELECT | direct queueing | 3254 | Native after | 617316 | 0 | 0.111534 | 0.000081 | 24.09 | 67976.9 | pgbench 0::/ |
| PostgreSQL SELECT | direct queueing | 3161 (old) | Native | 2096781 | 0 | 0.112233 | 0.000013 | 4.76 (whole job) | 50.2 (whole job) | not recorded |
| PostgreSQL SELECT | direct queueing | 3161 (old) | component | 2419274 | 0 | 0.033593 | 0.000013 | 4.76 (whole job) | 50.2 (whole job) | not recorded |
| PostgreSQL SELECT | placement | 3255 | Native | 806362 | 0 | 0.146099 | 0.000064 | 9.39 | 60745.9 | pgbench 0::/ |
| PostgreSQL SELECT | placement | 3255 | component | 675118 | 0 | 0.106119 | 0.000050 | 18.78 | 63668.9 | pgbench 0::/ |
| PostgreSQL SELECT | placement | 3255 | Native after | 642814 | 0 | 0.108450 | 0.000053 | 24.09 | 66659.8 | pgbench 0::/ |
| PostgreSQL SELECT | placement | 3155 (old) | Native | 1299336 | 0 | 0.082291 | 0.000016 | 14.21 (whole job) | 80145.6 (whole job) | not recorded |
| PostgreSQL SELECT | placement | 3155 (old) | component | 1368489 | 0 | 0.032526 | 0.000020 | 14.21 (whole job) | 80145.6 (whole job) | not recorded |
| Redis SET | placement | 3259 | Native | 1000000 | 0 | 0.300481 | 0.000007 | 36.18 | 1154757.0 | redis-benchmark 0::/ |
| Redis SET | placement | 3259 | component | 1000000 | 0 | 0.307791 | 0.000005 | 77.39 | 2741958.2 | redis-benchmark 0::/ |
| Redis SET | placement | 3259 | Native after | 1000000 | 0 | 0.308930 | 0.000007 | 71.18 | 2068581.5 | redis-benchmark 0::/ |
| Redis SET | placement | 3202 (old) | Native | 1000000 | 0 | 0.308938 | 0.000005 | 25.25 (whole job) | 401674.9 (whole job) | not recorded |
| Redis SET | placement | 3202 (old) | component | 1000000 | 0 | 0.324806 | 0.000006 | 25.25 (whole job) | 401674.9 (whole job) | not recorded |
| Redis GET | placement | 3259 | Native | 1000000 | 0 | 0.290853 | 0.000007 | 36.18 | 1154757.0 | redis-benchmark 0::/ |
| Redis GET | placement | 3259 | component | 1000000 | 0 | 0.307070 | 0.000005 | 77.39 | 2741958.2 | redis-benchmark 0::/ |
| Redis GET | placement | 3259 | Native after | 1000000 | 0 | 0.291363 | 0.000005 | 71.18 | 2068581.5 | redis-benchmark 0::/ |
| Redis GET | placement | 3202 (old) | Native | 1000000 | 0 | 0.254969 | 0.000006 | 25.25 (whole job) | 401674.9 (whole job) | not recorded |
| Redis GET | placement | 3202 (old) | component | 1000000 | 0 | 0.252644 | 0.000006 | 25.25 (whole job) | 401674.9 (whole job) | not recorded |
| Redis SET | direct queueing | 3260 | Native | 1000000 | 0 | 0.304359 | 0.000005 | 54.52 | 2086667.1 | redis-benchmark 0::/ |
| Redis SET | direct queueing | 3260 | component | 1000000 | 0 | 0.261243 | 0.049576 | 77.39 | 2887124.2 | redis-benchmark 0::/ |
| Redis SET | direct queueing | 3260 | Native after | 1000000 | 0 | 0.312650 | 0.000005 | 46.4 | 429808.5 | redis-benchmark 0::/ |
| Redis SET | direct queueing | 3184 (old) | Native | 1000000 | 0 | 0.320238 | 0.000005 | 33.29 (whole job) | 759704.4 (whole job) | not recorded |
| Redis SET | direct queueing | 3184 (old) | component | 1000000 | 0 | 0.167067 | 0.140673 | 33.29 (whole job) | 759704.4 (whole job) | not recorded |
| Redis GET | direct queueing | 3260 | Native | 1000000 | 0 | 0.296772 | 0.000005 | 54.52 | 2086667.1 | redis-benchmark 0::/ |
| Redis GET | direct queueing | 3260 | component | 1000000 | 0 | 0.278919 | 0.037474 | 77.39 | 2887124.2 | redis-benchmark 0::/ |
| Redis GET | direct queueing | 3260 | Native after | 1000000 | 0 | 0.258279 | 0.000006 | 46.4 | 429808.5 | redis-benchmark 0::/ |
| Redis GET | direct queueing | 3184 (old) | Native | 1000000 | 0 | 0.255646 | 0.000005 | 33.29 (whole job) | 759704.4 (whole job) | not recorded |
| Redis GET | direct queueing | 3184 (old) | component | 1000000 | 0 | 0.173180 | 0.066377 | 33.29 (whole job) | 759704.4 (whole job) | not recorded |
| nginx HTTP | placement | 3257 | Native | 292366 | 0 | 0.202267 | 0.000212 | 26.74 | 69898.5 | wrk 0::/ |
| nginx HTTP | placement | 3257 | component | 295316 | 0 | 0.214096 | 0.000068 | 28.8 | 68847.1 | wrk 0::/ |
| nginx HTTP | placement | 3257 | Native after | 320048 | 0 | 0.207659 | 0.000078 | 31.97 | 72076.7 | wrk 0::/ |
| nginx HTTP | placement | 3201 (old) | Native | 583614 | 0 | 0.250311 | 0.000009 | 28.14 (whole job) | 118558.5 (whole job) | not recorded |
| nginx HTTP | placement | 3201 (old) | component | 457751 | 0 | 0.242486 | 0.000013 | 28.14 (whole job) | 118558.5 (whole job) | not recorded |
| nginx HTTP | direct queueing | 3258 | Native | 208474 | 0 | 0.172175 | 0.000149 | 30.52 | 81593.7 | wrk 0::/ |
| nginx HTTP | direct queueing | 3258 | component | 223372 | 0 | 0.173827 | 0.000143 | 31.37 | 83139.1 | wrk 0::/ |
| nginx HTTP | direct queueing | 3258 | Native after | 248750 | 0 | 0.172933 | 0.000237 | 32.43 | 83120.8 | wrk 0::/ |
| nginx HTTP | direct queueing | 3185 (old) | Native | 569433 | 0 | 0.257203 | 0.000007 | 26.81 (whole job) | 116238.6 (whole job) | not recorded |
| nginx HTTP | direct queueing | 3185 (old) | component | 481298 | 0 | 0.235320 | 0.000083 | 26.81 (whole job) | 116238.6 (whole job) | not recorded |
| nginx HTTP | restricted wake_affine | 3256 | Native | 297336 | 0 | 0.206046 | 0.000114 | 25.93 | 69100.6 | wrk 0::/ |
| nginx HTTP | restricted wake_affine | 3256 | component | 290651 | 0 | 0.217212 | 0.000096 | 28.52 | 70468.4 | wrk 0::/ |
| nginx HTTP | restricted wake_affine | 3256 | Native after | 267604 | 0 | 0.201548 | 0.000097 | 31.62 | 74920.5 | wrk 0::/ |
| nginx HTTP | restricted wake_affine | 3235 (old) | Native | 410775 | 0 | 0.238474 | 0.000012 | 26.28 (whole job) | 141185.0 (whole job) | not recorded |
| nginx HTTP | restricted wake_affine | 3235 (old) | component | 563497 | 0 | 0.291079 | 0.000014 | 26.28 (whole job) | 141185.0 (whole job) | not recorded |

| Service / request | Metric | Run | a Native | b own version per cgroup | c direct queueing machine-wide | d placement machine-wide |
|---|---|---|---:|---:|---:|---:|
| PostgreSQL SELECT | requests/s | 3250 (old) | 12699.86 | 13438.74 (+5.82%) | 23450.58 (+84.65%) | 14370.86 (+13.16%) |
| PostgreSQL SELECT | requests/s | 3261 (new) | 20846.67 | 14432.48 (-30.77%) | 32136.03 (+54.15%) | 24305.62 (+16.59%) |
| PostgreSQL SELECT | p50 ms | 3250 (old) | 0.282 | 0.215 (-23.76%) | 0.174 (-38.30%) | 0.222 (-21.28%) |
| PostgreSQL SELECT | p50 ms | 3261 (new) | 0.261 | 0.280 (+7.28%) | 0.168 (-35.63%) | 0.313 (+19.92%) |
| PostgreSQL SELECT | p99 ms | 3250 (old) | 14.510 | 14.229 (-1.94%) | 7.623 (-47.46%) | 12.861 (-11.36%) |
| PostgreSQL SELECT | p99 ms | 3261 (new) | 4.547 | 11.320 (+148.96%) | 4.007 (-11.88%) | 3.961 (-12.89%) |
| PostgreSQL SELECT | completed | 3250 (old) | 507956 | 536902 | 941366 | 573574 |
| PostgreSQL SELECT | completed | 3261 (new) | 800114 | 576943 | 1285754 | 971367 |
| PostgreSQL SELECT | errors | 3250 (old) | 0 | 0 | 0 | 0 |
| PostgreSQL SELECT | errors | 3261 (new) | 0 | 0 | 0 | 0 |
| PostgreSQL SELECT | CAL/request | 3250 (old) | 0.611862 | 0.481563 | 0.000960 | 0.521567 |
| PostgreSQL SELECT | CAL/request | 3261 (new) | 0.552316 | 0.575677 | 0.000590 | 0.460782 |
| PostgreSQL SELECT | RES/request | 3250 (old) | 0.000035 | 0.000035 | 0.000335 | 0.000028 |
| PostgreSQL SELECT | RES/request | 3261 (new) | 0.000022 | 0.000040 | 0.000051 | 0.000022 |
| Redis SET | requests/s | 3250 (old) | 1482.51 | 1359.00 (-8.33%) | 1267.81 (-14.48%) | 1357.65 (-8.42%) |
| Redis SET | requests/s | 3261 (new) | 2608.38 | 1790.51 (-31.36%) | 1468.86 (-43.69%) | 2256.93 (-13.47%) |
| Redis SET | p50 ms | 3250 (old) | 17.706 | 16.738 (-5.47%) | 17.756 (+0.29%) | 16.983 (-4.08%) |
| Redis SET | p50 ms | 3261 (new) | 8.823 | 12.423 (+40.80%) | 18.314 (+107.57%) | 12.420 (+40.77%) |
| Redis SET | p99 ms | 3250 (old) | 65.759 | 101.119 (+53.77%) | 117.236 (+78.28%) | 119.103 (+81.12%) |
| Redis SET | p99 ms | 3261 (new) | 43.292 | 89.386 (+106.47%) | 72.159 (+66.68%) | 35.989 (-16.87%) |
| Redis SET | completed | 3250 (old) | 30000 | 30000 | 30000 | 30000 |
| Redis SET | completed | 3261 (new) | 50000 | 30000 | 30000 | 50000 |
| Redis SET | errors | 3250 (old) | 0 | 0 | 0 | 0 |
| Redis SET | errors | 3261 (new) | 0 | 0 | 0 | 0 |
| Redis SET | CAL/request | 3250 (old) | 10.399833 | 8.773400 | 0.071000 | 10.108300 |
| Redis SET | CAL/request | 3261 (new) | 8.938940 | 11.081467 | 0.031833 | 8.993400 |
| Redis SET | RES/request | 3250 (old) | 0.000700 | 0.000833 | 0.069267 | 0.000767 |
| Redis SET | RES/request | 3261 (new) | 0.000500 | 0.000833 | 0.008367 | 0.000480 |
| Redis GET | requests/s | 3250 (old) | 1465.84 | 1485.45 (+1.34%) | 1571.91 (+7.24%) | 1426.33 (-2.70%) |
| Redis GET | requests/s | 3261 (new) | 2315.03 | 1313.43 (-43.27%) | 1541.31 (-33.42%) | 2795.95 (+20.77%) |
| Redis GET | p50 ms | 3250 (old) | 14.986 | 16.015 (+6.87%) | 14.698 (-1.92%) | 18.124 (+20.94%) |
| Redis GET | p50 ms | 3261 (new) | 11.562 | 14.255 (+23.29%) | 15.516 (+34.20%) | 8.868 (-23.30%) |
| Redis GET | p99 ms | 3250 (old) | 95.930 | 83.615 (-12.84%) | 112.148 (+16.91%) | 79.615 (-17.01%) |
| Redis GET | p99 ms | 3261 (new) | 47.309 | 162.495 (+243.47%) | 113.514 (+139.94%) | 45.964 (-2.84%) |
| Redis GET | completed | 3250 (old) | 30000 | 30000 | 30000 | 30000 |
| Redis GET | completed | 3261 (new) | 50000 | 30000 | 30000 | 50000 |
| Redis GET | errors | 3250 (old) | 0 | 0 | 0 | 0 |
| Redis GET | errors | 3261 (new) | 0 | 0 | 0 | 0 |
| Redis GET | CAL/request | 3250 (old) | 10.399833 | 8.773400 | 0.071000 | 10.108300 |
| Redis GET | CAL/request | 3261 (new) | 8.938940 | 11.081467 | 0.031833 | 8.993400 |
| Redis GET | RES/request | 3250 (old) | 0.000700 | 0.000833 | 0.069267 | 0.000767 |
| Redis GET | RES/request | 3261 (new) | 0.000500 | 0.000833 | 0.008367 | 0.000480 |
| nginx HTTP | requests/s | 3250 (old) | 9136.21 | 8897.24 (-2.62%) | 11925.88 (+30.53%) | 9027.93 (-1.19%) |
| nginx HTTP | requests/s | 3261 (new) | 11483.82 | 7981.39 (-30.50%) | 15392.75 (+34.04%) | 12003.12 (+4.52%) |
| nginx HTTP | p50 ms | 3250 (old) | 3.010 | 3.010 (+0.00%) | 2.260 (-24.92%) | 3.140 (+4.32%) |
| nginx HTTP | p50 ms | 3261 (new) | 2.600 | 3.440 (+32.31%) | 1.870 (-28.08%) | 2.640 (+1.54%) |
| nginx HTTP | p99 ms | 3250 (old) | 79.410 | 506.450 (+537.77%) | 337.470 (+324.97%) | 76.260 (-3.97%) |
| nginx HTTP | p99 ms | 3261 (new) | 511.950 | 92.490 (-81.93%) | 69.980 (-86.33%) | 21.460 (-95.81%) |
| nginx HTTP | completed | 3250 (old) | 366385 | 356686 | 478746 | 361973 |
| nginx HTTP | completed | 3261 (new) | 460249 | 319903 | 617604 | 481307 |
| nginx HTTP | errors | 3250 (old) | 0 | 0 | 0 | 0 |
| nginx HTTP | errors | 3261 (new) | 0 | 0 | 0 | 0 |
| nginx HTTP | CAL/request | 3250 (old) | 0.848695 | 0.725543 | 0.001867 | 0.827382 |
| nginx HTTP | CAL/request | 3261 (new) | 0.960958 | 1.039062 | 0.001279 | 0.930643 |
| nginx HTTP | RES/request | 3250 (old) | 0.000052 | 0.000056 | 0.000658 | 0.000044 |
| nginx HTTP | RES/request | 3261 (new) | 0.000041 | 0.000072 | 0.000117 | 0.000046 |

| Run | Window | Joint CAL | Joint RES | Requests (all services) | (CAL+RES)/request | Host load1 max | vCPU wait ms | Redis rounds | Client cgroups sampled | Publications linked/restored (errors) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| 3250 (old) | a | 311995 | 21 | 934341 | 0.333942 | 13.74 | 44087.2 | 3 | 0::/nginx-wakeup/0::/postgres-point-read/0::/redis-wakeup (recorded per service, in the service cgroups) | none |
| 3250 (old) | b | 263202 | 25 | 953588 | 0.276038 | 21.1 | 49584.3 | 3 | 0::/nginx-wakeup/0::/postgres-point-read/0::/redis-wakeup (recorded per service, in the service cgroups) | dq 1/1 (0,0), pl 1/1 (0,0), af 1/1 (0,0) |
| 3250 (old) | c | 2130 | 2078 | 1480112 | 0.002843 | 22.07 | 49075.9 | 3 | 0::/nginx-wakeup/0::/postgres-point-read/0::/redis-wakeup (recorded per service, in the service cgroups) | dq 1/1 (0,0) |
| 3250 (old) | d | 303249 | 23 | 995547 | 0.304629 | 22.26 | 47490.0 | 3 | 0::/nginx-wakeup/0::/postgres-point-read/0::/redis-wakeup (recorded per service, in the service cgroups) | pl 1/1 (0,0) |
| 3261 (new) | a | 446947 | 25 | 1360363 | 0.328568 | 47.93 | 10460.0 | 5 | wrk 0::/; pgbench 0::/; redis-benchmark 0::/ | none |
| 3261 (new) | b | 332444 | 25 | 956846 | 0.347463 | 51.8 | 35974.2 | 3 | pgbench 0::/; wrk 0::/; redis-benchmark 0::/ | dq 1/1 (0,0), pl 1/1 (0,0), af 1/1 (0,0) |
| 3261 (new) | c | 955 | 251 | 1963358 | 0.000614 | 52.72 | 21444.8 | 3 | wrk 0::/; pgbench 0::/; redis-benchmark 0::/ | dq 1/1 (0,0) |
| 3261 (new) | d | 449670 | 24 | 1552674 | 0.289626 | 44.88 | 3479.1 | 5 | pgbench 0::/; wrk 0::/; redis-benchmark 0::/ | pl 1/1 (0,0) |

**Records.** [per-service-table.md](../../experiments/usecases/pg-point-read/per-service-table.md), [services-analysis.md](../../experiments/usecases/pg-point-read/services-analysis.md), [concurrent-analysis.md](../../experiments/usecases/pg-point-read/concurrent-analysis.md), [corrected-analysis.md](../../experiments/usecases/pg-point-read/corrected-analysis.md), [services.csv](../../experiments/usecases/pg-point-read/services.csv), [concurrent.csv](../../experiments/usecases/pg-point-read/concurrent.csv), [root-clients/](../../experiments/usecases/pg-point-read/root-clients/), [plan.md](../../experiments/usecases/pg-point-read/plan.md), [result-review.md](../../experiments/usecases/pg-point-read/result-review.md).

**Reproduce.** Committed in `experiments/usecases/pg-point-read/`: `run.py`, `together.py`, `corrected_tables.py`, patches `placement.patch`, `nginx-affine.patch`, `nginx-idleprev.patch`, `nginx-idlesearch.patch`, source `ttwu_queue_wakelist.c`, `receipt-3161.json`. Jobs and producers are named in the tables above.

### B6. PostgreSQL point read: Native profile and scoped placement (jobs 3139, 3155)

**Problem.** A stock kernel applies one wake-up and placement behaviour to PostgreSQL point reads and to every other service on the machine.

**Change and scope.** Native profile (job 3139), then a scoped placement component for the PostgreSQL cgroup in cohort 3155 (Native then component).

**Setup.** PostgreSQL 16.4, scale 1, seed 42, prepared SELECT, 16 clients, 4 threads, TCP loopback, 5 s warm-up; runner `experiments/usecases/uc1-specialized/postgres-point-read-20261201/point_read.py` (commit `213c89395b`).

| Observation | Native profile |
|---|---:|
| Transactions | 1753085 |
| TPS | 54756.885438 |
| Mean latency (ms) | 0.292 |
| p50 latency (ms) | 0.157 |
| p99 latency (ms) | 0.895 |
| Failed transactions | 0 |
| Successful latency rows | 1753085 |
| Malformed latency rows | 0 |
| Benchmark / launch returncode | 0 / 0 |
| RIP snapshots | 8532 |
| Snapshots in definition census | 4273 |
| Other image text snapshots | 396 |
| No text symbol snapshots | 3863 |
| Host load1 maximum | 18.04 |
| Aggregate vCPU runqueue wait (ms) | 243.85288 |

| Function | Snapshots | Snapshots/transaction | All snapshots (%) |
|---|---:|---:|---:|
| __default_send_IPI_dest_field | 855 | 0.000487712 | 10.0211 |
| native_apic_mem_eoi | 466 | 0.000265817 | 5.4618 |
| ___slab_alloc | 256 | 0.000146028 | 3.0005 |
| clockevents_program_event | 181 | 0.000103247 | 2.1214 |
| default_idle | 172 | 0.000098113 | 2.0159 |
| queued_spin_lock_slowpath | 114 | 0.000065028 | 1.3361 |
| _raw_spin_lock_irqsave | 108 | 0.000061606 | 1.2658 |
| tcp_ack | 59 | 0.000033655 | 0.6915 |
| tcp_sendmsg_locked | 35 | 0.000019965 | 0.4102 |
| tcp_recvmsg_locked | 28 | 0.000015972 | 0.3282 |
| __wake_up_common | 22 | 0.000012549 | 0.2579 |

Cohort 3155:

| Metric | Native | Native + scoped placement |
|---|---:|---:|
| TPS | 43285.866225 | 43282.422337 |
| Completed transactions / latency rows | 1299336 / 1299336 | 1368489 / 1368489 |
| Failed transactions | 0 | 0 |
| Mean latency (ms) | 0.370 | 0.370 |
| p50 latency (ms) | 0.089 | 0.122 |
| p99 latency (ms) | 4.039 | 3.266 |
| CAL before / after | 71164 / 178088 | 210428 / 254940 |
| CAL delta | 106924 | 44512 |
| RES before / after | 127 / 148 | 175 / 202 |
| RES delta | 21 | 27 |
| CAL / transaction | 0.08229126261413522 | 0.03252638493988626 |
| RES / transaction | 0.000016162101257873253 | 0.000019729789570833232 |
| CAL+RES delta | 106945 | 44539 |
| CAL+RES / transaction | 0.0823074247153931 | 0.032546114729457086 |
| Initial connection (ms) | 19.593 | 51.170 |
| Warmup transactions / failures | 243004 / 0 | 142438 / 0 |
| Warmup TPS | 48718.562509 | 28685.177767 |
| Guest uptime measurement bounds (s) | 8.63..38.69 | 48.17..79.85 |
| Guest uptime span (s) | 30.06 | 31.68 |

**Records.** [analysis](../../experiments/usecases/pg-point-read/analysis.md), [config.json](../../experiments/usecases/pg-point-read/config.json), [results.csv](../../experiments/usecases/pg-point-read/results.csv), [cohort.csv](../../experiments/usecases/pg-point-read/cohort.csv), [profile.csv](../../experiments/usecases/pg-point-read/profile.csv), [trace-summary.csv](../../experiments/usecases/pg-point-read/trace-summary.csv).

**Reproduce.** `experiments/usecases/uc1-specialized/postgres-point-read-20261201/point_read.py`, `experiments/usecases/pg-point-read/run.py`, `placement.patch`.

### B7. Composition with the allocator (compose-alloc)

No record folder, result or job named compose-alloc exists in the repository at commit `8ed2c3db6c` (searched `experiments/` and `docs/` for `compose-alloc`).

### B8. One scoped-zeroing guest and two Native guests

**Problem.** Using separate virtual machines to give PostgreSQL another kernel setting also separates it from nginx and Redis, with guest memory, startup and setting-change costs.

**Change and scope.** Arm A uses one Native guest plus the two-entry slab-free-zeroing component (`kmem_cache_free` and `kfree`) for `/sys/fs/cgroup/database`. Arm B uses two Native guests: PostgreSQL with init_on_free=1, and nginx/Redis with init_on_free=0. Native init_on_free covers additional paths beyond the two component entries.

**Setup.** Kernel `c6426300d8`; A has 8 vCPUs/4096 MiB and B has two 4-vCPU/2048-MiB guests. Three A/B pairs in A,B,A,B,A,B order, requested 30-second windows and 5-second PostgreSQL warmup. PostgreSQL uses scale 1, seed 42, prepared simple-update, 256 clients and 8 threads. The network clients use four workers per HTTP side, four Redis writers and four readers, and 1000 keys per worker. The same frozen ext4 workload input backs writable snapshots. B restarts its PostgreSQL guest from init_on_free=0 to 1.

**Recorded runs.** Jobs 3426 and 3429 retain the original window and continuation, all six planned windows and all 14 boot observations:

#### Job 3426 checkpoint

Job 3426, trial 1796220283995561279, submitted commit 5d869bb3cd7f925d3bf304806eba4faacd31cd20, worker returncode 1. The first A window and three B boot attempts remain in results-3426.csv and the tree raw directory. The cohort has six planned application windows; A0 has five application rows. B0, A1, B1, A2 and B2 have no application measurements in job 3426.

| A0 application | requests | throughput /s (PG TPS) | p50 ms | p99 ms | maximum ms |
|---|---:|---:|---:|---:|---:|
| PostgreSQL | 276803 | 9087.544193 | 21.017 | 105.029 | 1534.308 |
| nginx selected | 38592 | 1284.921330 | 2.571894 | 9.729583 | 1190.324891 |
| nginx peer | 35198 | 1171.918040 | 2.858865 | 11.788336 | 270.369202 |
| Redis SET | 35227 | 1172.883595 | 2.380370 | 18.287811 | 243.711665 |
| Redis GET | 35419 | 1179.276239 | 2.354199 | 18.196920 | 239.280832 |

A0 host network window 30.034523584 s; PostgreSQL guest-realtime window 30.459604281 s. A0 loading/publication-to-child-ready 0.353165685 s. QEMU startup to host-received service-ready 13.138882102 s; guest service marker 8.617310599 s. Window QEMU RSS mean 981304.945455 KiB, sampled maximum 1037724 KiB, 55 samples. Lifetime sampled RSS maximum 1037996 KiB, 111 samples. These are QEMU-only RSS values, not the wrapper group's RSS.

A0 pgbench/amcheck returncodes 0/0; 8000 Redis keys compared, mismatches 0, client errors 0, HTTP continuity errors 0, replication full/partial increments 0/0/0. Actual loaded-program receipt: 0 verified, 2 trusted; 2 entries published and 2 restored; publication/restoration errors 0/0. The separate descriptive function_counts field prints verified=2. Both receipt fields are retained. Guest launch.rc is 1: cleanup's Python subprocess could not find the standalone su executable. The benchmark and publication rows remain as recorded.

B0 disabled PG boot has ready recorded at guest 8.718655154 s and a service-ready line at guest 8.606782598 s prefixed by terminal control bytes; no host service-ready timestamp was parsed. Its cleanup also records missing su. The enabled PG boot records init_on_free=1 and heap free:on, then initdb returns the message that /data/pg/data exists and is not empty; launch.rc is 1 and no service-ready event is recorded. B0's setting-change time remains unrecorded. The neighbour boot's host/guest service-ready times are 6.605061434/3.679689574 s. Individual lifetime QEMU RSS maxima are 353412 KiB (PG off, 22 samples), 2165464 KiB (PG on, 90 samples), and 228688 KiB (neighbours, 371 samples). Full series and host loadavg are retained.

The continuation keeps A0 and all boot outputs, skips the existing A0 window and proceeds only through the five unmeasured application windows. It uses the existing B0 data snapshot, records its next enabled boot separately and leaves the first setting-change endpoint absent. PostgreSQL cleanup calls /bin/busybox su explicitly, initialized-cluster detection uses PG_VERSION, the prepared marker is synced, and serial marker parsing handles the recorded prefix. No measured window is repeated. The original CSV, queue request, receipt and A0 loader/returncode files remain alongside the current results CSV. Host shell/payload dry run is recorded before continuation submission.

Raw: /workspaces/store/trees/edit-loop-native/raw/vm-compare-20261202/cohort. Kernel and images remain c6426300d8 and the retained tree inputs. The Native boot knob covers more paths than the two-entry component. The continuation observations are listed below.


#### Recorded A/B windows (jobs 3426 and 3429)

Job 3426 submitted/executed 5d869bb3cd7f925d3bf304806eba4faacd31cd20, trial 1796220283995561279, returncode 1. Job 3429 submitted/executed 597e0c884848d0a41e2f5126b2d6c91be1a918ce, trial 1796221513346581775, returncode 1. A0 belongs to 3426; all other planned windows belong to 3429. Five windows have 25 application rows. B2 records ConnectionRefusedError(111, 'Connection refused') before an application window. Its five planned application rows remain blank, not zero. No new run was submitted. All 14 boot observations and the original 3426 results remain.

Throughput/s (PostgreSQL TPS) / p99 ms; per-request p50/max/counts and exact window durations are in applications.csv.

| Window | Job | PostgreSQL | nginx selected | nginx peer | Redis SET | Redis GET |
| --- | --- | --- | --- | --- | --- | --- |
| 0-A | 3426 | 9087.54 / 105.029 | 1284.92 / 9.730 | 1171.92 / 11.788 | 1172.88 / 18.288 | 1179.28 / 18.197 |
| 0-B | 3429 | 5852.50 / 354.068 | 1185.21 / 10.060 | 1168.49 / 10.405 | 1407.72 / 10.137 | 1410.29 / 10.215 |
| 1-A | 3429 | 7419.38 / 96.539 | 1074.38 / 13.410 | 973.27 / 17.661 | 1029.78 / 21.229 | 1034.07 / 20.867 |
| 1-B | 3429 | 3922.43 / 264.745 | 1019.68 / 11.715 | 1017.25 / 11.743 | 1196.94 / 12.082 | 1194.77 / 12.114 |
| 2-A | 3429 | 3457.12 / 412.913 | 790.27 / 23.688 | 568.71 / 28.957 | 440.01 / 50.940 | 443.51 / 50.767 |
| 2-B | 3429 | — / — | — / — | — / — | — / — | — / — |

Window QEMU RSS means in MiB, host QEMU-start to service-ready seconds, PostgreSQL setting-change seconds:

| Window | Job | Individual RSS mean MiB | Simultaneous total mean MiB | Boot to service-ready s | Setting change s |
| --- | --- | --- | --- | --- | --- |
| 0-A | 3426 | all: 958.31 | 958.31 | all: 13.139 | 0.353 |
| 0-B | 3429 | neighbours-continuation: 228.99; postgres-on-continuation: 2118.23 | 2347.21 | neighbours-continuation: 5.633; postgres-on-continuation: 50.655 | — |
| 1-A | 3429 | all: 934.71 | 934.71 | all: 14.138 | 0.303 |
| 1-B | 3429 | neighbours: 236.24; postgres-on: 2116.36 | 2352.60 | neighbours: 8.115; postgres-on: 66.789 | 71.288 |
| 2-A | 3429 | all: 879.38 | 879.38 | all: 38.655 | 1.028 |
| 2-B | 3429 | — | — | neighbours: 11.078; postgres-on: 167.157 | 170.592 |

Every recorded boot, including preliminary, initial and continuation boots. Host service-ready and the serial marker use their recorded distinct clocks; a blank host endpoint stays blank. Lifetime RSS is the maximum sampled individual QEMU RSS, not a sum of separate peaks.

| Window | Guest | Job | Host ready s | Serial guest ready s | Lifetime RSS max MiB | Launch rc | PG rc | amcheck rc |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0-A | all | 3426 | 13.139 | 8.617 | 1013.67 | 1 | 0 | 0 |
| 0-B | neighbours | 3426 | 6.605 | 3.680 | 223.33 | — | — | — |
| 0-B | neighbours-continuation | 3429 | 5.633 | 2.981 | 232.91 | 0 | — | — |
| 0-B | postgres-off | 3426 | — | 8.607 | 345.13 | 1 | — | — |
| 0-B | postgres-on | 3426 | — | — | 2114.71 | 1 | — | — |
| 0-B | postgres-on-continuation | 3429 | 50.655 | 5.480 | 2121.92 | 0 | 0 | 0 |
| 1-A | all | 3429 | 14.138 | 8.581 | 1003.54 | 0 | 0 | 0 |
| 1-B | neighbours | 3429 | 8.115 | 4.292 | 236.77 | 0 | — | — |
| 1-B | postgres-off | 3429 | 22.174 | 18.470 | 325.89 | 0 | — | — |
| 1-B | postgres-on | 3429 | 66.789 | 6.269 | 2124.68 | 0 | 0 | 0 |
| 2-A | all | 3429 | 38.655 | 19.274 | 923.41 | 0 | 0 | 0 |
| 2-B | neighbours | 3429 | 11.078 | 5.105 | 232.09 | — | — | — |
| 2-B | postgres-off | 3429 | 28.304 | 16.931 | 333.52 | 0 | — | — |
| 2-B | postgres-on | 3429 | 167.157 | 10.255 | 2116.65 | 0 | — | — |

A uses one 8-vCPU/4096-MiB Native guest plus the two-entry slab-zeroing component scoped to PostgreSQL. B uses two Native 4-vCPU/2048-MiB guests, PG init_on_free=1 and neighbours init_on_free=0. Native and images remain frozen. Full init_on_free covers additional paths beyond the component. A's interval includes component load/publication and child startup; B's interval includes shutdown, evidence export, payload preparation, QEMU relaunch and service startup. UART polling is 0.5 seconds. B0's original setting-change endpoint is absent and is not reconstructed from continuation boot time. B2's 170.59221022948623-second setting-change interval remains despite its absent application window.

A0's window-RSS raw summary rows carry 597e0c8848 because 3429 recomputed those summaries from the retained time series; the measurement itself belongs to job 3426 / 5d869bb3cd. window-resources.csv preserves the original_summary_run_commit and records the measurement job separately. results.csv and results-3429.csv retain every original summary value and run_commit string. The committed CSV copies normalize line endings; the original raw CSV remains in the tree. qemu-rss.jsonl.gz retains the full sample series.

A0/A1/A2 each record 2 trusted and 0 verified loaded programs, 2 published/restored entries, publication/restoration error 0/0. Arena compat isolation is not verification. The descriptive function_counts.verified=2 is retained separately. The five measured windows each record pgbench/amcheck 0/0, 8000 Redis keys, mismatches 0, client/HTTP errors 0/0, replication increments 0/0/0. A0 cleanup launch.rc=1 and the B0 initial boot errors remain in the checkpoint above and guest-observations.json. B2 neighbours' serial transcript records console inactivity for 180s; the client controller records connection refusal. No execution condition is inferred from those records.

The 6-window tables contain all planned rows, 5 application windows and the B2 missing measurements. Receipts, requests and worker logs for both jobs and both run records are committed alongside the tables. Large transaction/request logs remain at the raw path above.

#### applications.csv at recorded CSV precision

| job | window | application | side | requests | throughput | median_ms | p99_ms | max_ms | seconds | requested_seconds | completions_after_end | observation |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3426 | 0-A | postgres | selected | 276803 | 9087.544192839805 | 21.017 | 105.029 | 1534.308 | 30.459604281 | 30.0 |  | recorded |
| 3426 | 0-A | http | selected | 38592 | 1284.9213303528068 | 2.5718935 | 9.729583 | 1190.324891 | 30.034523583948612 | 30.0 | 4 | recorded |
| 3426 | 0-A | http | peer | 35198 | 1171.918039639254 | 2.8588645 | 11.788336 | 270.369202 | 30.034523583948612 | 30.0 | 4 | recorded |
| 3426 | 0-A | redis | selected | 35227 | 1172.8835951580204 | 2.38037 | 18.287811 | 243.711665 | 30.034523583948612 | 30.0 | 4 | recorded |
| 3426 | 0-A | redis-get | selected | 35419 | 1179.2762385926114 | 2.354199 | 18.19692 | 239.280832 | 30.034523583948612 | 30.0 | 4 | recorded |
| 3429 | 0-B | postgres | selected | 176334 | 5852.495869693739 | 30.607 | 354.068 | 1650.876 | 30.129709431 | 30.0 |  | recorded |
| 3429 | 0-B | http | selected | 36002 | 1185.2094132484006 | 2.89683 | 10.059626 | 26.236659 | 30.37606653943658 | 30.0 | 4 | recorded |
| 3429 | 0-B | http | peer | 35494 | 1168.4857206221523 | 2.9287605 | 10.404983 | 31.221951 | 30.37606653943658 | 30.0 | 4 | recorded |
| 3429 | 0-B | redis | selected | 42761 | 1407.7201188799193 | 2.25703 | 10.137327 | 21.060852 | 30.37606653943658 | 30.0 | 4 | recorded |
| 3429 | 0-B | redis-get | selected | 42839 | 1410.2879299524534 | 2.24524 | 10.214859 | 22.76885 | 30.37606653943658 | 30.0 | 4 | recorded |
| 3429 | 1-A | postgres | selected | 224807 | 7419.3785304767125 | 21.4 | 96.539 | 5504.673 | 30.299977158 | 30.0 |  | recorded |
| 3429 | 1-A | http | selected | 32570 | 1074.3752592914989 | 2.7930375 | 13.410039 | 1162.65597 | 30.31529227644205 | 30.0 | 4 | recorded |
| 3429 | 1-A | http | peer | 29505 | 973.2711705678745 | 2.990547 | 17.660953 | 1109.01581 | 30.31529227644205 | 30.0 | 4 | recorded |
| 3429 | 1-A | redis | selected | 31218 | 1029.7773056359229 | 2.489905 | 21.229313 | 537.654848 | 30.31529227644205 | 30.0 | 4 | recorded |
| 3429 | 1-A | redis-get | selected | 31348 | 1034.0655704104975 | 2.4557795 | 20.867334 | 696.839022 | 30.31529227644205 | 30.0 | 4 | recorded |
| 3429 | 1-B | postgres | selected | 119395 | 3922.4317758544953 | 49.296 | 264.745 | 1016.907 | 30.439025284 | 30.0 |  | recorded |
| 3429 | 1-B | http | selected | 30995 | 1019.6829499023403 | 3.372264 | 11.714738 | 48.340331 | 30.396703213453293 | 30.0 | 4 | recorded |
| 3429 | 1-B | http | peer | 30921 | 1017.2484753647448 | 3.398594 | 11.742768 | 29.532498 | 30.396703213453293 | 30.0 | 4 | recorded |
| 3429 | 1-B | redis | selected | 36383 | 1196.9390148829439 | 2.666769 | 12.082476 | 62.294448 | 30.396703213453293 | 30.0 | 4 | recorded |
| 3429 | 1-B | redis-get | selected | 36317 | 1194.767726781845 | 2.661649 | 12.113826 | 60.806305 | 30.396703213453293 | 30.0 | 4 | recorded |
| 3429 | 2-A | postgres | selected | 104129 | 3457.1161041335204 | 38.36 | 412.913 | 3461.119 | 30.120191762 | 30.0 |  | recorded |
| 3429 | 2-A | http | selected | 23941 | 790.2679774852429 | 3.289662 | 23.688216 | 1842.508635 | 30.294786935672164 | 30.0 | 4 | recorded |
| 3429 | 2-A | http | peer | 17229 | 568.7117072842926 | 5.008789 | 28.956543 | 1840.87006 | 30.294786935672164 | 30.0 | 4 | recorded |
| 3429 | 2-A | redis | selected | 13330 | 440.0096963317442 | 4.620501 | 50.94024 | 1743.858472 | 30.294786935672164 | 30.0 | 4 | recorded |
| 3429 | 2-A | redis-get | selected | 13436 | 443.5086481555375 | 4.5200735 | 50.766567 | 1743.119676 | 30.294786935672164 | 30.0 | 4 | recorded |
| 3429 | 2-B | postgres | selected |  |  |  |  |  |  |  |  | no application window; client-control.json records ConnectionRefusedError(111, 'Connection refused') |
| 3429 | 2-B | http | selected |  |  |  |  |  |  |  |  | no application window; client-control.json records ConnectionRefusedError(111, 'Connection refused') |
| 3429 | 2-B | http | peer |  |  |  |  |  |  |  |  | no application window; client-control.json records ConnectionRefusedError(111, 'Connection refused') |
| 3429 | 2-B | redis | selected |  |  |  |  |  |  |  |  | no application window; client-control.json records ConnectionRefusedError(111, 'Connection refused') |
| 3429 | 2-B | redis-get | selected |  |  |  |  |  |  |  |  | no application window; client-control.json records ConnectionRefusedError(111, 'Connection refused') |

#### setting-changes.csv at recorded CSV precision

| job | window | seconds | interval | observation | begin_host_monotonic | end_host_monotonic |
| --- | --- | --- | --- | --- | --- | --- |
| 3426 | 0-A | 0.353165685 | image-link start to published child ready |  |  |  |
| 3429 | 0-B |  | shutdown request through export/relaunch to service-ready | first setting-change attempt has no service-ready endpoint; continuation records boot time separately |  |  |
| 3429 | 1-A | 0.302612875 | image-link start to published child ready |  |  |  |
| 3429 | 1-B | 71.28818975016475 | shutdown request through export/relaunch to service-ready |  | 10697096.030488018 | 10697167.318677768 |
| 3429 | 2-A | 1.02788647 | image-link start to published child ready |  |  |  |
| 3429 | 2-B | 170.59221022948623 | shutdown request through export/relaunch to service-ready |  | 10697352.204443326 | 10697522.796653556 |

#### window-resources.csv at recorded CSV precision

| job | window | mean_rss_kib | peak_rss_kib | samples | original_summary_run_commit | observation |
| --- | --- | --- | --- | --- | --- | --- |
| 3426 | 0-A | 981304.9454545454 | 1037724 | 55 | 597e0c884848d0a41e2f5126b2d6c91be1a918ce | recorded window |
| 3429 | 0-B | 2403546.588235294 | 2407600 | 51 | 597e0c884848d0a41e2f5126b2d6c91be1a918ce | recorded window |
| 3429 | 1-A | 957142.1428571428 | 1023424 | 56 | 597e0c884848d0a41e2f5126b2d6c91be1a918ce | recorded window |
| 3429 | 1-B | 2409059.5102040814 | 2409636 | 49 | 597e0c884848d0a41e2f5126b2d6c91be1a918ce | recorded window |
| 3429 | 2-A | 900481.220338983 | 944496 | 59 | 597e0c884848d0a41e2f5126b2d6c91be1a918ce | recorded window |
| 3429 | 2-B |  |  |  |  | no application window |

#### boots.csv at recorded CSV precision

| job | window | boot | host_boot_to_service_seconds | guest_service_seconds | serial_service_seconds | lifetime_mean_rss_kib | lifetime_peak_rss_kib | lifetime_samples | window_mean_rss_kib | window_peak_rss_kib | window_samples | launch_rc | pgbench_rc | amcheck_rc |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3426 | 0-A | all | 13.138882102444768 | 8.617310599 | 8.617310599 | 797089.2252252252 | 1037996 | 111 | 981304.9454545454 | 1037724 | 55 | 1 | 0 | 0 |
| 3426 | 0-B | neighbours | 6.605061434209347 | 3.679689574 | 3.679689574 | 226391.7088948787 | 228688 | 371 |  |  |  |  |  |  |
| 3429 | 0-B | neighbours-continuation | 5.633306549862027 | 2.980608285 | 2.980608285 | 226179.08379888267 | 238504 | 179 | 234482.27450980392 | 238504 | 51 | 0 |  |  |
| 3426 | 0-B | postgres-off |  |  | 8.606782598 | 224959.45454545456 | 353412 | 22 |  |  |  | 1 |  |  |
| 3426 | 0-B | postgres-on |  |  |  | 1198467.822222222 | 2165464 | 90 |  |  |  | 1 |  |  |
| 3429 | 0-B | postgres-on-continuation | 50.654795311391354 | 5.479811776 | 5.479811776 | 1684343.005780347 | 2172844 | 173 | 2169064.31372549 | 2169096 | 51 | 0 | 0 | 0 |
| 3429 | 1-A | all | 14.138192426413298 | 8.5814591 | 8.5814591 | 767925.6896551724 | 1027624 | 116 | 957142.1428571428 | 1023424 | 56 | 0 | 0 | 0 |
| 3429 | 1-B | neighbours | 8.115014839917421 | 4.291729001 | 4.291729001 | 233654.05323193915 | 242448 | 263 | 241905.6326530612 | 242448 | 49 | 0 |  |  |
| 3429 | 1-B | postgres-off | 22.174163796007633 | 18.469887575 | 18.469887575 | 259737.36170212767 | 333708 | 47 |  |  |  | 0 |  |  |
| 3429 | 1-B | postgres-on | 66.78868106752634 | 6.268833083 | 6.268833083 | 1649428.5953488373 | 2175672 | 215 | 2167153.8775510206 | 2167188 | 49 | 0 | 0 | 0 |
| 3429 | 2-A | all | 38.65517674945295 | 19.273534025 | 19.273534025 | 617231.6774193548 | 945568 | 186 | 900481.220338983 | 944496 | 59 | 0 | 0 | 0 |
| 3429 | 2-B | neighbours | 11.078144613653421 | 5.104907838 | 5.104907838 | 232959.34564643799 | 237664 | 379 |  |  |  |  |  |  |
| 3429 | 2-B | postgres-off | 28.303869012743235 | 16.930806248 | 16.930806248 | 204793.40350877194 | 341524 | 57 |  |  |  | 0 |  |  |
| 3429 | 2-B | postgres-on | 167.15665628574789 | 10.254558746 | 10.254558746 | 1267889.5857988165 | 2167448 | 338 |  |  |  | 0 |  |  |

**Records.** [analysis.md](../../experiments/final-real-applications/vm-compare-20261202/analysis.md), [plan.md](../../experiments/final-real-applications/vm-compare-20261202/plan.md), [result-review.md](../../experiments/final-real-applications/vm-compare-20261202/result-review.md), [applications.csv](../../experiments/final-real-applications/vm-compare-20261202/applications.csv), [boots.csv](../../experiments/final-real-applications/vm-compare-20261202/boots.csv), [setting-changes.csv](../../experiments/final-real-applications/vm-compare-20261202/setting-changes.csv), [window-resources.csv](../../experiments/final-real-applications/vm-compare-20261202/window-resources.csv), [results-3426.csv](../../experiments/final-real-applications/vm-compare-20261202/results-3426.csv), [results-3429.csv](../../experiments/final-real-applications/vm-compare-20261202/results-3429.csv), [guest-observations.json](../../experiments/final-real-applications/vm-compare-20261202/guest-observations.json), [request-3426.json](../../experiments/final-real-applications/vm-compare-20261202/request-3426.json), [receipt-3426.json](../../experiments/final-real-applications/vm-compare-20261202/receipt-3426.json), [request-3429.json](../../experiments/final-real-applications/vm-compare-20261202/request-3429.json), [receipt-3429.json](../../experiments/final-real-applications/vm-compare-20261202/receipt-3429.json).

**Reproduce.** The plan's host preview and the two recorded request commands (3429 resumes only the unmeasured windows):

```sh
python3 experiments/final-real-applications/vm-compare-20261202/run.py --dry-run
python3 experiments/final-real-applications/vm-compare-20261202/run.py --run-commit 5d869bb3cd7f925d3bf304806eba4faacd31cd20
python3 experiments/final-real-applications/vm-compare-20261202/run.py --run-commit 597e0c884848d0a41e2f5126b2d6c91be1a918ce
```

The runner uses `experiments/final-real-applications/vm-compare-20261202/guest.py`; `record.py` copies the retained observations into the linked records.

### B9. Fair-class switches under PostgreSQL, Redis and nginx load

**Problem.** Application latency, throughput and memory during a live kernel-component switch require observations while the applications keep running; switch-control timings alone do not record application pauses.

**Change and scope.** Machine-wide selection/restoration of the complete fair v7.2 component from job 3417, alongside the existing M10 A/B check for nginx's cgroup. M10 observes `filemap_splice_read` and `splice_folio_into_pipe`; it does not observe every scheduler operation.

**Setup.** Frozen Native kernel `c6426300d8` in both arms, 4 vCPUs and 6144 MiB per boot, one Native memory boot and one Native-plus-component cohort. PostgreSQL runs the default TPC-B-like transaction; nginx serves the existing 4096-byte page with sendfile; Redis SET/GET use separate clients. Both measured windows are 410 seconds. The component arm schedules 200 alternating fair updates at 2-second deadlines and 4000 M10 updates in their recorded interval. Near/away request groups use actual update brackets expanded by 100 ms. The component remains resident during its Native-selection periods.

**Recorded runs.** Job 3424 returned 0, client compilation returncodes 0/0, component preparation 64 records/62 text entries/64 IR inputs, reported source commit `08f0b24c4a01bff9a5eb672794f2339190437ada`. That preparation used an AOT binding. The recorded guest cohort uses the existing Native package. Host-only preparations:

| Host invocation | Python syntax rc | Redis make -n rc | wrk make -n rc | component entries | text entries | retained IR files | guest boots |
|---|---:|---:|---:|---:|---:|---:|---:|
| 14-dry.sh | 0 | 0 | 0 | 64 | 62 | 64 | 0 |
| 15-dry.sh | 0 | 0 | 0 | 64 | 62 | 64 | 0 |
| 16-record.sh | 0 | 0 | 0 | 64 | 62 | 64 | 0 |

| Host invocation | Arm | Files | Shell rc | vCPUs | MiB | Planned seconds | Guest boots |
|---|---|---:|---:|---:|---:|---:|---:|
| 27-native.sh | native | 1541 | 0 | 4 | 6144 | 410 | 0 |
| 27-native.sh | native-component | 1547 | 0 | 4 | 6144 | 410 | 0 |
| 29-read.sh | native | 1541 | 0 | 4 | 6144 | 410 | 0 |
| 29-read.sh | native-component | 1547 | 0 | 4 | 6144 | 410 | 0 |

Job 3430 returned 0. Source guest job 3431 used `f9ef488cd6e49641e606fbe43fa0672255238e7c` and returned 1 after both arms exported their output; summarize.py raised `AttributeError: 'int' object has no attribute 'startswith'` at the inner gzip reader. The original serial matcher selected 5/38 lines; the subsequent scan selected 1/1 Redis warning lines. The gzip prefix check read 3 lines from each of 14 files, 42 lines total. The original traceback and matcher output remain in job-3431/. These prefix counts are not request counts.

| Exported observation | native | native-component |
|---|---:|---:|
| Scheduled measurement seconds | 410 | 410 |
| Launch / driver returncode | 0 / 0 | 0 / 0 |
| PostgreSQL / nginx / Redis SET / Redis GET returncode | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |
| Client gzip returncode, nginx / Redis SET / Redis GET | 0 / 0 / 0 | 0 / 0 / 0 |
| Main publication / restoration records | 0 / 0 | 100 / 100 |
| Main update returncode 0 | 0 | 200 |
| M10 controller transitions / returncode | absent | 4000 / 0 |
| Memory records | 203 | 406 |
| Request/transaction series files | 7 | 7 |
| Series stored bytes | 59165300 | 64769375 |
| pg_amcheck / nginx byte-check returncode | 0 / 0 | 0 / 0 |
| Redis checked / bad lengths | 50 / 0 | 50 / 0 |
| Redis DBSIZE | 99986 | 99996 |
| Original serial matcher selected lines | 5 | 38 |

采集作业3431，代码 f9ef488cd6e49641e606fbe43fa0672255238e7c；离线汇总作业3433，代码 e1dfac805325fd24ebfb7e566e247b72f5f1ae5a。3431作业返回1，两个guest的driver返回0；3433作业返回0，M10子读器返回1（ModuleNotFoundError: No module named runtime）。原始输出分别保存在job-3431/、job-3433/，完整receipt、traceback和旧筛选输出保留。

每臂四vCPU、配置内存6144 MiB，计划窗口410 s。两臂使用冻结Native内核c6426300d83284b1a41d6fc039ca20944912e017。组件臂使用job 3417的完整fair v7.2包，并采集nginx cgroup的原M10两函数A/B检查。

#### 延迟和吞吐

near按请求完成时间落入实际更新syscall bracket前后各100 ms的并集归类；并集40.134311695 s，away 369.865688305 s。near含发布与恢复；away同时含组件选中和恢复阶段。Native是独立boot的完整410 s，没有实际切换。吞吐为该组请求数除以该组时长。百分位沿用3433的nearest-rank值，单位ms。Redis延迟为原客户端首次读事件延迟，完成时间另记；PG完成时间使用wall/monotonic插值，采样括号最大宽度Native/组件为908021/199194 ns。

| 臂 | 客户端 | 窗口 | 请求数 | 请求/s | p50 ms | p95 ms | p99 ms | p99.9 ms | 已解析错误计数 |
|---|---|---|---|---|---|---|---|---|---|
| Native | PostgreSQL | 整体 | 121456 | 296.234146 | 35.909 | 153.448 | 280.758 | 623.664 | 0 |
| Native | nginx | 整体 | 6127625 | 14945.426829 | 1.139 | 6.117 | 12.931 | 29.987 | 165 |
| Native | Redis SET | 整体 | 885497 | 2159.748780 | 11.68 | 33.17 | 57.053 | 187.204 | 0 |
| Native | Redis GET | 整体 | 885792 | 2160.468293 | 11.668 | 33.182 | 57.166 | 195.137 | 0 |
| Native＋组件 | PostgreSQL | near | 13571 | 338.139597 | 33.831 | 133.32 | 217.815 | 394.278 | 0 |
| Native＋组件 | PostgreSQL | away | 127102 | 343.643663 | 33.291 | 127.055 | 218.22 | 433.229 | 0 |
| Native＋组件 | nginx | near | 631465 | 15733.794186 | 1.372 | 5.71 | 8.553 | 16.41 | 16 |
| Native＋组件 | nginx | away | 5907637 | 15972.384535 | 1.358 | 5.628 | 8.25 | 14.162 | 183 |
| Native＋组件 | Redis SET | near | 99565 | 2480.795005 | 11.789 | 22.255 | 34.246 | 68.514 | 0 |
| Native＋组件 | Redis SET | away | 935641 | 2529.677744 | 11.559 | 21.602 | 32.972 | 76.668 | 0 |
| Native＋组件 | Redis GET | near | 99959 | 2490.612042 | 11.738 | 22.117 | 33.747 | 70.357 | 0 |
| Native＋组件 | Redis GET | away | 937398 | 2534.428117 | 11.532 | 21.533 | 32.641 | 72.689 | 0 |

NGINX最后一列为CSV解析所得状态值≥400的计数；原wrk输出单独列出。未为解析失败的行填补延迟。Native/组件的NGINX CSV原始记录数为6161414/6575912；原wrk完成数为6161414/6575910。

#### 客户端记录和错误输出

| 臂 | 客户端 | 原始记录 | 测量区间请求 | 解析失败行 | 区间前 | 区间后 | 已解析错误 | 客户端rc |
|---|---|---|---|---|---|---|---|---|
| Native | PostgreSQL | 121584 | 121456 | 0 | 0 | 128 | 0 | 0 |
| Native | nginx | 6161414 | 6127625 | 19242 | 6276 | 8271 | 165 | 0 |
| Native | Redis SET | 886137 | 885497 | 0 | 0 | 640 | 0 | 0 |
| Native | Redis GET | 886461 | 885792 | 0 | 0 | 669 | 0 | 0 |
| Native＋组件 | PostgreSQL | 140807 | 140673 | 0 | 0 | 134 | 0 | 0 |
| Native＋组件 | nginx | 6575912 | 6539102 | 21048 | 6661 | 9101 | 199 | 0 |
| Native＋组件 | Redis SET | 1035852 | 1035206 | 0 | 0 | 646 | 0 | 0 |
| Native＋组件 | Redis GET | 1037862 | 1037357 | 0 | 0 | 505 | 0 | 0 |

| 原客户端输出 | Native | Native＋组件 |
|---|---|---|
| pgbench failed transactions | 0 | 0 |
| wrk socket connect/read/write/timeout | 0 / 0 / 0 / 32 | 未打印该字段 |
| nginx/SET/GET gzip rc | 0 / 0 / 0 | 0 / 0 / 0 |
| Redis SET issued/finished/outstanding | 886167 / 886137 / 30 | 1035883 / 1035852 / 31 |
| Redis GET issued/finished/outstanding | 886490 / 886461 / 29 | 1037891 / 1037862 / 29 |
| pg_amcheck rc | 0 | 0 |
| nginx字节检查rc | 0 | 0 |
| Redis sampled/bad lengths | 50 / 0 | 50 / 0 |
| Redis DBSIZE | 99986 | 99996 |

#### 发布与恢复时间

| 动作 | 记录数 | 非零返回码 | p50 ms | p95 ms | p99 ms | p99.9 ms |
|---|---|---|---|---|---|---|
| 发布 | 100 | 0 | 0.210485 | 4.303398 | 5.745438 | 12.2386 |
| 恢复 | 100 | 0 | 0.214744 | 2.070132 | 2.647454 | 14.498446 |

这200条时间是驻留图上的策略更新syscall bracket；初始加载见原始fair transaction receipt。它们不是全CPU quiescent pause。所有时间戳、deadline和迟到量见job-3433/native-component/transitions.csv。

| 加载输出 | verified | trusted | 发布入口 | 恢复入口 | 发布错误 | 恢复错误 |
|---|---|---|---|---|---|---|
| fair | 0 | 64 | 62 | 62 | 0 | 0 |
| A | 0 | 2 | 2 | 2 | 0 | 0 |
| B | 0 | 2 | 2 | 2 | 0 | 0 |

这里的trusted/compat执行提供隔离，不提供静态验证；零个verified程序不改写为静态验证通过。

#### 内存

MemTotal、MemAvailable、Slab、VmallocUsed单位均为KiB。全部203/406条快照保存在两个臂的memory.csv，下面保留加载、第一次发布/恢复和末次恢复的阶段。第一次策略发布之前fair图已驻留。不同boot或不同加载阶段的MemAvailable差值不单独归因为fair组件。

| 臂 | 事件 | 序号 | 选择 | MemTotal | MemAvailable | Slab | VmallocUsed |
|---|---|---|---|---|---|---|---|
| Native | applications-warm-before-component-load | — | — | 6093064 | 5639260 | 12272 | 1072 |
| Native | measured-start | — | — | 6093064 | 5614964 | 12316 | 1072 |
| Native | native-boundary | 1 | — | 6093064 | 5581084 | 14192 | 1072 |
| Native | native-boundary | 2 | — | 6093064 | 5579340 | 14312 | 1072 |
| Native | native-boundary | 200 | — | 6093064 | 5474824 | 17376 | 1072 |
| Native | applications-completed | — | — | 6093064 | 5551264 | 15900 | 1072 |
| Native＋组件 | applications-warm-before-component-load | — | — | 6093064 | 5489380 | 14820 | 5228 |
| Native＋组件 | m10-loaded-before-fair-load | — | — | 6093064 | 5482616 | 15252 | 5436 |
| Native＋组件 | measured-start | — | — | 6093064 | 5416920 | 20332 | 6092 |
| Native＋组件 | loaded-before-first-publication | — | 0 | 6093064 | 5416920 | 20332 | 6092 |
| Native＋组件 | before-update | 1 | 0 | 6093064 | 5368684 | 22272 | 6092 |
| Native＋组件 | after-update | 1 | 1 | 6093064 | 5368684 | 22272 | 6092 |
| Native＋组件 | before-update | 2 | 1 | 6093064 | 5347068 | 23000 | 6092 |
| Native＋组件 | after-update | 2 | 0 | 6093064 | 5347068 | 22696 | 6092 |
| Native＋组件 | before-update | 200 | 1 | 6093064 | 4875824 | 27348 | 6100 |
| Native＋组件 | after-update | 200 | 0 | 6093064 | 4875824 | 27348 | 6100 |
| Native＋组件 | measured-end | — | 0 | 6093064 | 4860860 | 27072 | 6100 |
| Native＋组件 | applications-completed | — | — | 6093064 | 4943124 | 25580 | 6096 |

| fair运行时字段 | Native | Native＋组件 |
|---|---|---|
| JIT代码bytes | 未记录fair载入 | 121702 |
| 逻辑map键值容量bytes | 未记录fair载入 | 731 |
| 程序memlock bytes | 未记录fair载入 | 294912 |
| map memlock bytes | 未记录fair载入 | 7712 |

| ELF输入包 | 对象数 | SHF_ALLOC代码bytes | SHF_ALLOC数据bytes |
|---|---|---|---|
| fair | 64 | 76248 | 895 |
| m10-A | 2 | 10040 | 217 |
| m10-B | 2 | 10040 | 217 |
| map-create | 1 | 8640 | 136 |

ELF段、JIT代码、map逻辑容量和memlock是独立字段；未将其加总成物理驻留内存。上述ELF表是输入包；Native臂未发布这些实验组件。

#### 串口WARNING / BUG / Oops

| 臂 | WARNING行 | BUG行 | Oops行 | Kernel panic行 |
|---|---|---|---|---|
| native | 1 | 0 | 0 | 0 |
| native-component | 1 | 0 | 0 | 0 |

native：

> 141:C 02 Dec 2026 14:31:28.911 # WARNING Memory overcommit must be enabled! Without it, a background save or replication may fail under low memory condition. To fix this issue add 'vm.overcommit_memory = 1' to /etc/sysctl.conf and then reboot or run the command 'sysctl vm.overcommit_memory=1' for this to take effect.

native-component：

> 142:C 02 Dec 2026 14:58:56.858 # WARNING Memory overcommit must be enabled! Without it, a background save or replication may fail under low memory condition. To fix this issue add 'vm.overcommit_memory = 1' to /etc/sysctl.conf and then reboot or run the command 'sysctl vm.overcommit_memory=1' for this to take effect.

筛选范围为保存的UART文本；主机附加的归档编码块按显式framing排除，其前一版本筛选输出仍保存在job-3431/。这些行中WARNING来自Redis进程输出。

#### M10版本一致性计数

3433的原M10子读器返回1和traceback保持原样。离线解码作业3434返回0，读器调用代码8ee0877ae61a12e37284ea5d46da898e7ad27eac；输入仍为3431采集的同一四CPU trace，没有新的guest、客户端或切换。

| 3434计数字段 | 值 |
|---|---|
| cancelled_selected_work | 43820 |
| orphan_work_end | 1 |
| replaced_pending_work | 2567895 |
| orphan_outer_exit | 1 |
| entry_events | 2446254 |
| other_scope_entries | 0 |
| unknown_scope_entries | 0 |
| unfinished_operations | 0 |
| unfinished_transitions | 0 |
| unfinished_work | 0 |
| unfinished_selected_work | 0 |
| closed_operations | 1223127 |
| paired_selected_operations | 1223127 |
| mixed_selected_operations | 0 |
| closed_without_inner | 0 |
| transitions | 4000 |
| successful_transitions | 4000 |
| failed_transitions | 0 |
| operations_spanning_transition | 218 |
| deferred_completed_after_switch | 3519 |
| operation_owned_deferred_after_switch | 162 |
| completed_origin_work | 135068 |

| 完整选中操作的版本集合 | 操作数 |
|---|---|
| (2,) | 612483 |
| (1,) | 610644 |

| 捕获字段 | 值 |
|---|---|
| CPU快照数 | 4 |
| 丢失计数合计 | 0 |
| coverage原字段 | open |
| open_reasons原字段 | orphan_outer_exit:1 |

| M10策略选择 | 记录数 | median ms | p95 ms | p99 ms | max ms |
|---|---|---|---|---|---|
| 1 | 2000 | 0.23 | 1.518 | 3.722 | 15.665 |
| 2 | 2000 | 0.228 | 1.31 | 2.954 | 24.238 |

这些操作只覆盖nginx cgroup中filemap_splice_read和splice_folio_into_pipe。M10窗口和200次fair切换记录分别保留。M10选择1/2不是主fair的发布/恢复。解析器未观测全CPU quiescent pause或回调的版本继承决定；相应原字段均为open。以上有限记录不等同于全部scheduler操作的一致性保证。

#### 表项及文件

每客户端每臂100 ms表均4100行；八张表合计32800行，其请求数之和与各自measured_requests相同。组件臂四张单次切换表各200行，共800行。内存203＋406＝609行。near＋away时长为410秒。

完整应用百分位、吞吐、错误、原客户端输出、内存和串口文本位于job-3433/；原3431输出位于job-3431/；M10全部计数和捕获丢失字段位于job-3434/。244836339 bytes的逐操作记录、83319606 bytes的完成工作记录及其余原始解码数据保留在job-3434/raw-outputs.json所列持久路径。所有原有作业和输出保留，未重跑cohort。

**Records.** [analysis.md](../../experiments/final-real-applications/switch-under-load-20261202/analysis.md), [results-3431-3433.md](../../experiments/final-real-applications/switch-under-load-20261202/results-3431-3433.md), [config.json](../../experiments/final-real-applications/switch-under-load-20261202/config.json), [preparation-3424.json](../../experiments/final-real-applications/switch-under-load-20261202/preparation-3424.json), [job-3431/windows.csv](../../experiments/final-real-applications/switch-under-load-20261202/job-3431/windows.csv), [job-3431/series.csv](../../experiments/final-real-applications/switch-under-load-20261202/job-3431/series.csv), [job-3431/native-component-transitions.csv](../../experiments/final-real-applications/switch-under-load-20261202/job-3431/native-component-transitions.csv), [job-3433/latency-throughput.csv](../../experiments/final-real-applications/switch-under-load-20261202/job-3433/latency-throughput.csv), [job-3433/client-records.csv](../../experiments/final-real-applications/switch-under-load-20261202/job-3433/client-records.csv), [job-3433/result.json](../../experiments/final-real-applications/switch-under-load-20261202/job-3433/result.json), [job-3434/counts.csv](../../experiments/final-real-applications/switch-under-load-20261202/job-3434/counts.csv), [job-3434/summary.json](../../experiments/final-real-applications/switch-under-load-20261202/job-3434/summary.json), [job-3434/version-counts.json](../../experiments/final-real-applications/switch-under-load-20261202/job-3434/version-counts.json), [job-3434/raw-outputs.json](../../experiments/final-real-applications/switch-under-load-20261202/job-3434/raw-outputs.json). The full 100 ms, per-switch and memory tables are retained at the paths in result.json and the raw-output record.

**Reproduce.** Recorded preparation, guest and offline-reader commands; guest.py supplies the client barrier and switch schedule, and request_log.h the client records:

```sh
python3 experiments/final-real-applications/switch-under-load-20261202/prepare.py
python3 experiments/final-real-applications/switch-under-load-20261202/run.py
python3 experiments/final-real-applications/switch-under-load-20261202/summarize.py --out /workspaces/store/trees/edit-loop-native/raw/switch-under-load-20261202/postprocessing-gzip-mode-20261202
python3 -m verifier.tools.componentizer.effects.switch_records --input /workspaces/store/trees/edit-loop-native/raw/switch-under-load-20261202/cohort/native-component/run/witness.trace-parts.json.gz --trace-stats /workspaces/store/trees/edit-loop-native/raw/switch-under-load-20261202/cohort/native-component/run/trace-stats/after --expected-cpus 4 --out /workspaces/store/trees/edit-loop-native/raw/switch-under-load-20261202/postprocessing-m10-module-20261202
```

## Group C. Per-service fast paths

A stock kernel runs every request of a service through the same socket, accept and receive code that every other process on the machine uses. In this group eBPFOS publishes one component, for one service's cgroup, on those paths; the other services on the guest keep the frozen image function. All runs below are Native against Native plus the component (alternating pairs unless a row says otherwise), on kernel `c6426300d8`.

### C1. nginx: hot static GET answered on the TCP receive path

**Problem.** In a stock kernel a hot static GET reaches the nginx worker through the socket wake-up, the worker parse and the send path, even when the answer is the same 4096-byte file every time.

**Change and scope.** A component bound to the nginx cgroup (roots `inet_accept` and `tcp_close`) answers the retained request on the receive path and leaves every other request, and every other cgroup, on the image function.

**Setup.** One guest, 4 vCPUs, 2 GiB, host CPUs 0-3; wrk 4 threads, 32 connections, 30 s per arm; five alternating control/candidate pairs, cohort 2159 (continuation 2162 recorded in the same folder).

| pair | arm | valid | requests_per_second | p99_ms | completed_requests | kernel_replies | kernel_reply_bytes | kernel_replies_per_completed_request | integrity_mismatches | shutdown_processes | shutdown_socket_entries | trusted | verified | published | restored | publication_error | restoration_error | host_load1_max | host_vcpu_runqueue_wait_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | control | True | 11261.1 | 63.88 | 338752 | 0 | 0 | 0.0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10.29 | 75014.627705 |
| 0 | candidate | True | 65451.61 | 51.24 | 1968036 | 1966060 | 8524836160 | 0.9989959533260571 | 0 | 0 | 0 | 2 | 0 | 2 | 2 | 0 | 0 | 11.12 | 74297.207893 |
| 1 | candidate | True | 62828.28 | 55.47 | 1890964 | 1889995 | 8195018320 | 0.9994875629573065 | 0 | 0 | 0 | 2 | 0 | 2 | 2 | 0 | 0 | 10.97 | 75497.871354 |
| 1 | control | True | 11285.88 | 64.61 | 339883 | 0 | 0 | 0.0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10.54 | 72368.434705 |
| 2 | control | True | 39919.39 | 2.49 | 1198362 | 0 | 0 | 0.0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 6.34 | 16.88259 |
| 2 | candidate | True | 100019.24 | 52.39 | 3010893 | 3009910 | 13050969760 | 0.9996735187866191 | 0 | 0 | 0 | 2 | 0 | 2 | 2 | 0 | 0 | 20.54 | 60760.889835 |
| 3 | candidate | True | 181857.57 | 3.73 | 5471512 | 5471544 | 23724614784 | 1.000005848474791 | 0 | 0 | 0 | 2 | 0 | 2 | 2 | 0 | 0 | 17.24 | 22271.032948 |
| 3 | control | True | 31725.21 | 7.49 | 954493 | 0 | 0 | 0.0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 11.76 | 17147.887967 |
| 4 | control | True | 38382.06 | 5.71 | 1155290 | 0 | 0 | 0.0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 12.0 | 3397.496689 |
| 4 | candidate | True | 241545.83 | 0.168 | 7270502 | 7269531 | 31520686416 | 0.9998664466360094 | 0 | 0 | 0 | 2 | 0 | 2 | 2 | 0 | 0 | 9.78 | 16.21431 |
(10 rows)

**Records.** [analysis](../../experiments/usecases/uc1-specialized/nginx-http-20261128/analysis.md), [arms.csv](../../experiments/usecases/uc1-specialized/nginx-http-20261128/arms.csv), [pairs.csv](../../experiments/usecases/uc1-specialized/nginx-http-20261128/pairs.csv), [build.md](../../experiments/usecases/uc1-specialized/nginx-http-20261128/build.md), [cohort-2159](../../experiments/usecases/uc1-specialized/nginx-http-20261128/cohort-2159/).

**Reproduce.** Committed in the record folder `experiments/usecases/uc1-specialized/nginx-http-20261128/`: `guest-run.py`, `guest-http.py`, `inet_accept.c`, `build.md` (component build steps) and `cohort-2159/pair-*/launch.sh` (one launch script per arm, as run). The same component package is the input of the Apache run (C2).

### C2. Apache: the nginx receive component applied to a second web server

**Problem.** The same per-request wake-up and parse cost exists in Apache's event MPM; a stock kernel has no way to give it a fast path for only that service.

**Change and scope.** The nginx component package, bound to the `apache` cgroup; an nginx process on port 8081 stays Native as the neighbour.

**Setup.** Guest 4 vCPUs, 2048 MiB, host CPUs 0-3; wrk 4.2.0 `--latency -t4 -c32 -d30s` per service; content 4096 zero bytes, 40-byte GET; five alternating pairs; 5 s warm-up. Rows come from jobs 2927 to 3246 (preparation, preflights, normal-tier job 3088, the three normal-check jobs 3176/3188/3198 and the verified-tier cohort 3246).

| job | stage | returncode | pair | arm | application | rps | p99_ms | note |
|---|---|---|---|---|---|---|---|---|
| 2929 | finite-preflight | 1 |  | candidate | apache |  |  | template oracle ConnectionReset104;2trusted roots published2/restored2;shutdown0/sockets0 |
| 2929 | native-warmup | 0 |  | before-publication | apache | 0.2 | 0 | 1request/5.01s;39readerrors;1timeout;zero-latency empty distribution is not a latency result |
| 2931 | native-runtime-diagnostic | 1 |  | control | apache | 0 |  | 0requests/5.01s;81readerrors;31getpwuid errors/31abort notices/31missinglibgcc unwind messages;shutdown0 |
| 2935 | native-warmup | 0 |  | before-publication | apache | 13340.72 | 13.92 | 68029requests/5.10s;diagnostic warmup not timed-cohort result |
| 2937 | timed-arm | 0 | 0 | control | apache | 8461.94 | 50.47 | Apache /apache;neighbour root;pair-00-control |
| 2937 | timed-arm | 0 | 0 | control | nginx-neighbour | 9860.68 | 47.94 | Apache /apache;neighbour root;pair-00-control |
| 2937 | timed-arm | 0 | 0 | candidate | apache | 99101.37 | 2.85 | Apache /apache;neighbour root;pair-00-candidate |
| 2937 | timed-arm | 0 | 0 | candidate | nginx-neighbour | 23723.41 | 4.84 | Apache /apache;neighbour root;pair-00-candidate |
| 2937 | timed-arm | 0 | 1 | candidate | apache | 97071.03 | 2.57 | Apache /apache;neighbour root;pair-01-candidate |
| 2937 | timed-arm | 0 | 1 | candidate | nginx-neighbour | 23049.7 | 4.74 | Apache /apache;neighbour root;pair-01-candidate |
| 2937 | timed-arm | 0 | 1 | control | apache | 13562.92 | 8.71 | Apache /apache;neighbour root;pair-01-control |
| 2937 | timed-arm | 0 | 1 | control | nginx-neighbour | 11941.39 | 9.35 | Apache /apache;neighbour root;pair-01-control |
| 2937 | timed-arm | 0 | 2 | control | apache | 13799.46 | 9.27 | Apache /apache;neighbour root;pair-02-control |
| 2937 | timed-arm | 0 | 2 | control | nginx-neighbour | 12155.98 | 9.68 | Apache /apache;neighbour root;pair-02-control |
| 2937 | timed-arm | 0 | 2 | candidate | apache | 99647.87 | 3.08 | Apache /apache;neighbour root;pair-02-candidate |
| 2937 | timed-arm | 0 | 2 | candidate | nginx-neighbour | 24034.06 | 5.06 | Apache /apache;neighbour root;pair-02-candidate |
| 2937 | timed-arm | 0 | 3 | candidate | apache | 95879.72 | 2.35 | Apache /apache;neighbour root;pair-03-candidate |
| 2937 | timed-arm | 0 | 3 | candidate | nginx-neighbour | 22869.68 | 4.89 | Apache /apache;neighbour root;pair-03-candidate |
| 2937 | timed-arm | 0 | 3 | control | apache | 14158.94 | 9.11 | Apache /apache;neighbour root;pair-03-control |
| 2937 | timed-arm | 0 | 3 | control | nginx-neighbour | 11099.02 | 10.35 | Apache /apache;neighbour root;pair-03-control |
| 2937 | timed-arm | 0 | 4 | control | apache | 10851.66 | 17.88 | Apache /apache;neighbour root;pair-04-control |
| 2937 | timed-arm | 0 | 4 | control | nginx-neighbour | 16761.05 | 6.91 | Apache /apache;neighbour root;pair-04-control |
| 2937 | timed-arm | 0 | 4 | candidate | apache | 96899.32 | 2.28 | Apache /apache;neighbour root;pair-04-candidate |
| 2937 | timed-arm | 0 | 4 | candidate | nginx-neighbour | 22828.63 | 4.99 | Apache /apache;neighbour root;pair-04-candidate |
| 2937 | paired-difference | 0 | 0 | candidate-minus-control | apache | 90639.43 | -47.62 | rps_percent=1071.142433059;p99_percent=-94.353081038 |
| 2937 | paired-difference | 0 | 1 | candidate-minus-control | apache | 83508.11 | -6.140000000000001 | rps_percent=615.708932885;p99_percent=-70.493685419 |
| 2937 | paired-difference | 0 | 2 | candidate-minus-control | apache | 85848.41 | -6.1899999999999995 | rps_percent=622.114271138;p99_percent=-66.774541532 |
| 2937 | paired-difference | 0 | 3 | candidate-minus-control | apache | 81720.78 | -6.76 | rps_percent=577.167358573;p99_percent=-74.204171240 |
| 2937 | paired-difference | 0 | 4 | candidate-minus-control | apache | 86047.66 | -15.6 | rps_percent=792.944673902;p99_percent=-87.248322148 |
| 2937 | paired-difference | 0 | 0 | candidate-minus-control | nginx-neighbour | 13862.73 | -43.099999999999994 | rps_percent=140.585943363;p99_percent=-89.904046725 |
| 2937 | paired-difference | 0 | 1 | candidate-minus-control | nginx-neighbour | 11108.310000000001 | -4.609999999999999 | rps_percent=93.023592731;p99_percent=-49.304812834 |
| 2937 | paired-difference | 0 | 2 | candidate-minus-control | nginx-neighbour | 11878.080000000002 | -4.62 | rps_percent=97.713882385;p99_percent=-47.727272727 |
| 2937 | paired-difference | 0 | 3 | candidate-minus-control | nginx-neighbour | 11770.66 | -5.46 | rps_percent=106.051345074;p99_percent=-52.753623188 |
| 2937 | paired-difference | 0 | 4 | candidate-minus-control | nginx-neighbour | 6067.580000000002 | -1.92 | rps_percent=36.200476700;p99_percent=-27.785817656 |
| 3088 | normal-tier-candidate | 0 |  | candidate | apache | 55699.48 | 14.91 | actual verified1/trusted1;tcp_close verified,inet_accept trusted;linked/restored2/2;publication/restoration errors0/0;integrity mismatches0;socket entries0;host load1max7.3;runqueue_ms57432.698796 |
| 3088 | normal-tier-candidate | 0 |  | candidate | nginx-peer | 11527.73 | 31.54 | actual verified1/trusted1;tcp_close verified,inet_accept trusted;linked/restored2/2;publication/restoration errors0/0;integrity mismatches0;socket entries0;host load1max7.3;runqueue_ms57432.698796 |
(36 rows listed; 23 rows with returncode 0 and no measured value are in the CSV)

Verified-tier cohort 3246 (per-arm rows):

| job | pair | arm | primary_rate | p99_ms | peer_rate | peer_p50_ms | peer_p99_ms | requests | fast_path_share | integrity_mismatches | published_restored | tiers_verified_trusted | pub_restore_errors | refused | host_load1_max | vcpu_runqueue_wait_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 3246 | 0 | candidate | 53354.19 | 28.86 | 10581.78 | 2.35 | 56.52 | 1605810 | 1.0000161912056844 | 0 | 2/2 | 2/0 | 0/0 | 0 | 19.6 | 60359.725339 |
| 3246 | 0 | control | 4834.73 | 76.77 | 8508.9 | 3.77 | 59.61 | 145405 | 0.0 | 0 |  |  |  |  | 18.42 | 57736.113557 |
| 3246 | 1 | candidate | 52479.85 | 33.36 | 10582.61 | 2.48 | 59.81 | 1579035 | 0.9951521023916506 | 0 | 2/2 | 2/0 | 0/0 | 0 | 21.05 | 58792.339315 |
| 3246 | 1 | control | 5487.8 | 51.58 | 8595.83 | 3.75 | 42.98 | 165005 | 0.0 | 0 |  |  |  |  | 21.49 | 56628.446251 |
| 3246 | 2 | candidate | 59250.28 | 22.34 | 12669.13 | 1.99 | 40.16 | 1782302 | 1.000017954308529 | 0 | 2/2 | 2/0 | 0/0 | 0 | 21.12 | 49856.689368 |
| 3246 | 2 | control | 5439.67 | 68.88 | 9211.82 | 3.29 | 38.59 | 163687 | 0.0 | 0 |  |  |  |  | 20.23 | 53082.095209 |
| 3246 | 3 | candidate | 60954.43 | 28.96 | 12214.09 | 2.13 | 50.16 | 1834710 | 0.9946743627058228 | 0 | 2/2 | 2/0 | 0/0 | 0 | 21.68 | 48068.312989 |
| 3246 | 3 | control | 5336.4 | 53.86 | 9692.82 | 3.01 | 37.51 | 160791 | 0.0 | 0 |  |  |  |  | 21.89 | 49249.139662 |
| 3246 | 4 | candidate | 76924.99 | 12.71 | 16575.24 | 1.64 | 24.0 | 2315028 | 1.0000099350850185 | 0 | 2/2 | 2/0 | 0/0 | 0 | 21.24 | 24729.402936 |
| 3246 | 4 | control | 5638.04 | 52.38 | 10550.88 | 2.65 | 36.65 | 169614 | 0.0 | 0 |  |  |  |  | 22.4 | 46282.884122 |
(10 rows)

**Records.** [analysis](../../experiments/usecases/uc1-specialized/nginx-http-20261128/apache-20261130/analysis.md), [results.csv](../../experiments/usecases/uc1-specialized/nginx-http-20261128/apache-20261130/results.csv), [verified-cohort.csv](../../experiments/usecases/uc1-specialized/nginx-http-20261128/apache-20261130/verified-cohort.csv), [config.json](../../experiments/usecases/uc1-specialized/nginx-http-20261128/apache-20261130/config.json), checks [3198](../../experiments/usecases/uc1-specialized/nginx-http-20261128/apache-20261130/check-3198/analysis.md), [3213](../../experiments/usecases/uc1-specialized/nginx-http-20261128/apache-20261130/check-3213/analysis.md), [3224](../../experiments/usecases/uc1-specialized/nginx-http-20261128/apache-20261130/check-3224/analysis.md), [3243](../../experiments/usecases/uc1-specialized/nginx-http-20261128/apache-20261130/check-3243/analysis.md).

**Reproduce.** Command line from the record (`config.json` holds the same parameters):

```sh
python3 tools/eval/workloads/nginx.py --tree /workspaces/store/trees/edit-loop-native --package /workspaces/store/trees/edit-loop-native/raw/nginx-http-component-20261128/package --out /workspaces/store/trees/edit-loop-native/raw/apache-http-20261130/cohort --server apache --cohort
```

`--preflight` runs the finite correctness comparison and `--prepare-only` prepares a launch without starting a guest. The README of `experiments/usecases/` gives the single-candidate example with the retained image and packages.

### C3. Memcached: immutable-key GET answered on the receive path

**Problem.** A stock kernel hands every memcached ASCII GET to the user-space server even when the key and its 256-byte value never change.

**Change and scope.** The `inet_accept`/`tcp_close` receive component, bound to the memcached cgroup (port 11211), answers one immutable key; non-matching or fragmented requests permanently delegate that socket to memcached.

**Setup.** Guest 4 vCPUs, 2 GiB; memcached 1.6.24 and memtier_benchmark 2.6.1 (ASCII, read-only ratio 0:1, key `key:1`, pipeline 1, 4 threads, 8 clients each, 30 s, 5 s warm-up); root nginx on 8081 under wrk 4 threads/32 connections; five alternating pairs. Rows are jobs 2969 to 3246.

| job | stage | returncode | pair | arm | application | rps | p99_ms | note |
|---|---|---|---|---|---|---|---|---|
| host | client-runtime-diagnostic | 127 |  |  | memtier |  |  | libevent core/extra/pthreads/openssl shared libraries missing before guest;package staging extended |
| host | client-runtime-diagnostic | 127 |  |  | memtier |  |  | remaining missinglibevent-core-2.1.so.7;no guest run |
| 2982 | candidate-preflight | 0 |  |  | memcached | 234931.97 | 0.551 | 234986GET misses0;2fastGET564B;2trusted pubrestore2/2 errors0;integrity0;drain0.101455s pids0 sockets0;leaderwakeups0 |
| 2984 | cohort | 0 | 0 | control | memcached | 48294.28 | 2.927 | requests=1448850;queued=0;bytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.8777299529999993;pids=0;sockets=0;host_load1max=3.3;host_vcpu_wait_ms=15.05695 |
| 2984 | cohort | 0 | 0 | control | nginx-original-neighbour | 20407.12 | 6.59 | root cgroup;concurrent wrk4threads32connections30s |
| 2984 | cohort | 0 | 0 | candidate | memcached | 103950.31 | 2.511 | requests=3118576;queued=3118576;bytes=879438432;misses_per_s=0.0;integrity=0;pub=2;restore=2;trusted=2;verified=0;drain_s=0.5868288709999945;pids=0;sockets=0;host_load1max=4.91;host_vcpu_wait_ms=23.47488 |
| 2984 | cohort | 0 | 0 | candidate | nginx-original-neighbour | 22605.75 | 5.91 | root cgroup;concurrent wrk4threads32connections30s |
| 2984 | cohort | 0 | 1 | candidate | memcached | 103903.68 | 2.511 | requests=3117126;queued=3117126;bytes=879029532;misses_per_s=0.0;integrity=0;pub=2;restore=2;trusted=2;verified=0;drain_s=0.8264750319999976;pids=0;sockets=0;host_load1max=4.76;host_vcpu_wait_ms=21.05047 |
| 2984 | cohort | 0 | 1 | candidate | nginx-original-neighbour | 22603.58 | 4.8 | root cgroup;concurrent wrk4threads32connections30s |
| 2984 | cohort | 0 | 1 | control | memcached | 48314.52 | 2.879 | requests=1449482;queued=0;bytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.20300645100000025;pids=0;sockets=0;host_load1max=4.71;host_vcpu_wait_ms=15.265 |
| 2984 | cohort | 0 | 1 | control | nginx-original-neighbour | 20593.87 | 6.19 | root cgroup;concurrent wrk4threads32connections30s |
| 2984 | cohort | 0 | 2 | control | memcached | 47941.14 | 2.927 | requests=1438266;queued=0;bytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.5541912469999986;pids=0;sockets=0;host_load1max=5.0;host_vcpu_wait_ms=18.29729 |
| 2984 | cohort | 0 | 2 | control | nginx-original-neighbour | 20116.76 | 5.9 | root cgroup;concurrent wrk4threads32connections30s |
| 2984 | cohort | 0 | 2 | candidate | memcached | 106210.02 | 2.623 | requests=3186335;queued=3186335;bytes=898546470;misses_per_s=0.0;integrity=0;pub=2;restore=2;trusted=2;verified=0;drain_s=0.8330776630000045;pids=0;sockets=0;host_load1max=5.06;host_vcpu_wait_ms=21.17243 |
| 2984 | cohort | 0 | 2 | candidate | nginx-original-neighbour | 23166.28 | 5.04 | root cgroup;concurrent wrk4threads32connections30s |
| 2984 | cohort | 0 | 3 | candidate | memcached | 100561.12 | 2.639 | requests=3016899;queued=3016899;bytes=850765518;misses_per_s=0.0;integrity=0;pub=2;restore=2;trusted=2;verified=0;drain_s=0.8939345249999988;pids=0;sockets=0;host_load1max=4.89;host_vcpu_wait_ms=14.75672 |
| 2984 | cohort | 0 | 3 | candidate | nginx-original-neighbour | 23208.69 | 4.85 | root cgroup;concurrent wrk4threads32connections30s |
| 2984 | cohort | 0 | 3 | control | memcached | 46776.17 | 2.975 | requests=1403298;queued=0;bytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.05263319200000183;pids=0;sockets=0;host_load1max=4.96;host_vcpu_wait_ms=17.61927 |
| 2984 | cohort | 0 | 3 | control | nginx-original-neighbour | 20534.57 | 5.92 | root cgroup;concurrent wrk4threads32connections30s |
| 2984 | cohort | 0 | 4 | control | memcached | 49924.92 | 2.815 | requests=1497761;queued=0;bytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.30351350499999796;pids=0;sockets=0;host_load1max=6.26;host_vcpu_wait_ms=18.89214 |
| 2984 | cohort | 0 | 4 | control | nginx-original-neighbour | 20602.11 | 5.92 | root cgroup;concurrent wrk4threads32connections30s |
| 2984 | cohort | 0 | 4 | candidate | memcached | 104234.26 | 2.431 | requests=3127042;queued=3127042;bytes=881825844;misses_per_s=0.0;integrity=0;pub=2;restore=2;trusted=2;verified=0;drain_s=0.7089832999999999;pids=0;sockets=0;host_load1max=6.11;host_vcpu_wait_ms=28.43456 |
| 2984 | cohort | 0 | 4 | candidate | nginx-original-neighbour | 22982.76 | 4.86 | root cgroup;concurrent wrk4threads32connections30s |
| 2984 | paired-median | 0 | all5 | candidate-control | memcached | 55589.159999999996 | -0.3679999999999999 | throughput_pct=115.05684005553611 |
| 2984 | paired-median | 0 | all5 | candidate-control | nginx-original-neighbour | 2380.649999999998 | -1.0599999999999996 | throughput_pct=11.555369814062733 |
| 3089 | normal-tier-candidate | 0 |  | candidate | memcached | 64157.31 | 9.343 | actual verified1/trusted1;tcp_close verified,inet_accept trusted;linked/restored2/2;publication/restoration errors0/0;integrity mismatches0;socket entries0;host load1max7.3;runqueue_ms53478.906724 |
| 3089 | normal-tier-candidate | 0 |  | candidate | nginx-peer | 12263.48 | 31.6 | actual verified1/trusted1;tcp_close verified,inet_accept trusted;linked/restored2/2;publication/restoration errors0/0;integrity mismatches0;socket entries0;host load1max7.3;runqueue_ms53478.906724 |
(27 rows listed; 7 rows with returncode 0 and no measured value are in the CSV)

Verified-tier cohort (per-arm rows):

| job | pair | arm | primary_rate | p99_ms | peer_rate | peer_p50_ms | peer_p99_ms | requests | fast_path_share | integrity_mismatches | published_restored | tiers_verified_trusted | pub_restore_errors | refused | host_load1_max | vcpu_runqueue_wait_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 3247 | 0 | candidate | 100283.56 | 2.879 | 21372.83 | 1.34 | 12.56 | 3008517 | 1.0 | 0 | 2/2 | 2/0 | 0/0 | 0 | 18.16 | 6168.097278 |
| 3247 | 0 | control | 20228.55 | 19.839 | 10346.31 | 2.59 | 52.58 | 606862 | 0.0 | 0 |  |  |  |  | 18.42 | 60057.042753 |
| 3247 | 1 | candidate | 55842.88 | 10.687 | 10148.24 | 2.54 | 49.8 | 1675354 | 1.0 | 0 | 2/2 | 2/0 | 0/0 | 0 | 19.6 | 61622.282809 |
| 3247 | 1 | control | 22990.59 | 18.047 | 11272.25 | 2.25 | 50.74 | 689732 | 0.0 | 0 |  |  |  |  | 21.05 | 58106.674625 |
| 3247 | 2 | candidate | 78988.09 | 7.263 | 12271.42 | 2.11 | 46.14 | 2369689 | 1.0 | 0 | 2/2 | 2/0 | 0/0 | 0 | 20.49 | 46105.387668 |
| 3247 | 2 | control | 20621.66 | 19.967 | 11010.84 | 2.38 | 44.88 | 618672 | 0.0 | 0 |  |  |  |  | 21.49 | 59667.038669 |
| 3247 | 3 | candidate | 75591.32 | 6.879 | 13864.6 | 1.85 | 36.2 | 2267757 | 1.0 | 0 | 2/2 | 2/0 | 0/0 | 0 | 21.18 | 39300.534816 |
| 3247 | 3 | control | 26138.61 | 14.719 | 13373.26 | 1.93 | 32.17 | 784177 | 0.0 | 0 |  |  |  |  | 22.03 | 41729.490525 |
| 3247 | 4 | candidate | 70781.93 | 8.191 | 14122.24 | 1.78 | 49.91 | 2123484 | 1.0 | 0 | 2/2 | 2/0 | 0/0 | 0 | 22.39 | 40754.268602 |
| 3247 | 4 | control | 27180.11 | 14.719 | 12857.81 | 1.94 | 40.21 | 815472 | 0.0 | 0 |  |  |  |  | 23.43 | 36514.894158 |
(10 rows)

**Records.** [analysis](../../experiments/usecases/uc1-specialized/memcached-tcp-20261130/analysis.md), [results.csv](../../experiments/usecases/uc1-specialized/memcached-tcp-20261130/results.csv), [verified-cohort.csv](../../experiments/usecases/uc1-specialized/memcached-tcp-20261130/verified-cohort.csv), [config.json](../../experiments/usecases/uc1-specialized/memcached-tcp-20261130/config.json), checks [3197](../../experiments/usecases/uc1-specialized/memcached-tcp-20261130/check-3197/analysis.md), [3214](../../experiments/usecases/uc1-specialized/memcached-tcp-20261130/check-3214/analysis.md), [3225](../../experiments/usecases/uc1-specialized/memcached-tcp-20261130/check-3225/analysis.md), [3244](../../experiments/usecases/uc1-specialized/memcached-tcp-20261130/check-3244/analysis.md).

**Reproduce.** Same driver as C2 with `--server memcached`; the producer is the receive-component producer (`tools/eval/composition/source.py`, roots `inet_accept` and `tcp_close`, `receive.h`). Parameters are in `config.json`; the 1.6.24 and 2.6.1 Ubuntu packages were staged by job 2969 (see the first rows above).

### C4. Memcached: SET invalidates the fixed copy

**Problem.** The fast path of C3 serves a fixed copy of the value; a SET has to reach memcached and the copy must stop being served.

**Change and scope.** The component additionally contains the complete `tcp_recvmsg`; when native bytes are delivered on port 11211 it sets the config's pad word to invalid before returning to user space. After an invalidation the requests go to memcached while the component stays installed, with no refill inside an arm.

**Setup.** Guest 4 vCPUs, 2 GiB; memtier SET:GET mixes 1:99, 1:9 and 1:1; five pairs per mix, 30 s; root nginx neighbour on 8081. Row groups: `cohort` (per arm and per application line), `paired-delta`, `paired-median`.

| job | stage | returncode | mix | pair | arm | application | ops_per_s | p99_ms | note |
|---|---|---|---|---|---|---|---|---|---|
| host | candidate-preparation-before-product | 1 | 1:9 |  | candidate | memcached |  |  | package/files.json absent whileproducer3019queued;candidate dryrun deferred until realproduct |
| 3021 | candidate-finite-preflight | 0 | 1:9 |  | candidate | memcached | 86880.58 | 1.079 | 278comparisons/0mismatch;2fastGET564B;pad0beforeSET/1afterACK;3trusted0verified;pubrestore3/3/errors0;clientrequests=86942;misses_per_s=0.0;drain_s=0.10455861600000027;pids0/sockets0 |
| 3022 | cohort | 0 | 1:99 | 0 | control | Totals | 21171.22 | 16.639 | count=635217;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.700690717999997;pids=0;sockets=0;hostloadmax=6.02;vcpuwait_ms=59483.316746;missingfinalvcpu=0 |
| 3022 | cohort | 0 | 1:99 | 0 | control | Gets | 20958.98 | 16.639 | count=628849;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.700690717999997;pids=0;sockets=0;hostloadmax=6.02;vcpuwait_ms=59483.316746;missingfinalvcpu=0 |
| 3022 | cohort | 0 | 1:99 | 0 | control | Sets | 212.24 | 15.807 | count=6368;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.700690717999997;pids=0;sockets=0;hostloadmax=6.02;vcpuwait_ms=59483.316746;missingfinalvcpu=0 |
| 3022 | cohort | 0 | 1:99 | 0 | control | nginx-original | 11031.26 | 30.29 | count=332007;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.700690717999997;pids=0;sockets=0;hostloadmax=6.02;vcpuwait_ms=59483.316746;missingfinalvcpu=0 |
| 3022 | cohort | 0 | 1:99 | 0 | candidate | Totals | 21313.43 | 15.679 | count=639472;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=1.0244940709999995;pids=0;sockets=0;hostloadmax=6.94;vcpuwait_ms=51346.566367;missingfinalvcpu=0 |
| 3022 | cohort | 0 | 1:99 | 0 | candidate | Gets | 21099.82 | 15.679 | count=633063;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=1.0244940709999995;pids=0;sockets=0;hostloadmax=6.94;vcpuwait_ms=51346.566367;missingfinalvcpu=0 |
| 3022 | cohort | 0 | 1:99 | 0 | candidate | Sets | 213.61 | 14.719 | count=6409;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=1.0244940709999995;pids=0;sockets=0;hostloadmax=6.94;vcpuwait_ms=51346.566367;missingfinalvcpu=0 |
| 3022 | cohort | 0 | 1:99 | 0 | candidate | nginx-original | 11497.44 | 24.12 | count=345917;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=1.0244940709999995;pids=0;sockets=0;hostloadmax=6.94;vcpuwait_ms=51346.566367;missingfinalvcpu=0 |
| 3022 | cohort | 0 | 1:99 | 1 | candidate | Totals | 24560.54 | 13.503 | count=736962;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.6436415419999975;pids=0;sockets=0;hostloadmax=7.27;vcpuwait_ms=40640.868945;missingfinalvcpu=0 |
| 3022 | cohort | 0 | 1:99 | 1 | candidate | Gets | 24314.33 | 13.503 | count=729574;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.6436415419999975;pids=0;sockets=0;hostloadmax=7.27;vcpuwait_ms=40640.868945;missingfinalvcpu=0 |
| 3022 | cohort | 0 | 1:99 | 1 | candidate | Sets | 246.22 | 13.759 | count=7388;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.6436415419999975;pids=0;sockets=0;hostloadmax=7.27;vcpuwait_ms=40640.868945;missingfinalvcpu=0 |
| 3022 | cohort | 0 | 1:99 | 1 | candidate | nginx-original | 12700.0 | 22.72 | count=382063;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.6436415419999975;pids=0;sockets=0;hostloadmax=7.27;vcpuwait_ms=40640.868945;missingfinalvcpu=0 |
| 3022 | cohort | 0 | 1:99 | 1 | control | Totals | 29099.63 | 11.903 | count=873091;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.10120817999999332;pids=0;sockets=0;hostloadmax=7.71;vcpuwait_ms=35252.458814;missingfinalvcpu=4 |
| 3022 | cohort | 0 | 1:99 | 1 | control | Gets | 28808.13 | 11.903 | count=864345;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.10120817999999332;pids=0;sockets=0;hostloadmax=7.71;vcpuwait_ms=35252.458814;missingfinalvcpu=4 |
| 3022 | cohort | 0 | 1:99 | 1 | control | Sets | 291.5 | 11.903 | count=8746;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.10120817999999332;pids=0;sockets=0;hostloadmax=7.71;vcpuwait_ms=35252.458814;missingfinalvcpu=4 |
| 3022 | cohort | 0 | 1:99 | 1 | control | nginx-original | 13426.66 | 21.22 | count=403853;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.10120817999999332;pids=0;sockets=0;hostloadmax=7.71;vcpuwait_ms=35252.458814;missingfinalvcpu=4 |
| 3022 | cohort | 0 | 1:99 | 2 | control | Totals | 28834.47 | 12.607 | count=865075;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.36457523400000014;pids=0;sockets=0;hostloadmax=8.21;vcpuwait_ms=40524.621882;missingfinalvcpu=0 |
| 3022 | cohort | 0 | 1:99 | 2 | control | Gets | 28545.55 | 12.543 | count=856407;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.36457523400000014;pids=0;sockets=0;hostloadmax=8.21;vcpuwait_ms=40524.621882;missingfinalvcpu=0 |
| 3022 | cohort | 0 | 1:99 | 2 | control | Sets | 288.92 | 13.823 | count=8668;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.36457523400000014;pids=0;sockets=0;hostloadmax=8.21;vcpuwait_ms=40524.621882;missingfinalvcpu=0 |
| 3022 | cohort | 0 | 1:99 | 2 | control | nginx-original | 14529.13 | 25.49 | count=437262;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.36457523400000014;pids=0;sockets=0;hostloadmax=8.21;vcpuwait_ms=40524.621882;missingfinalvcpu=0 |
| 3022 | cohort | 0 | 1:99 | 2 | candidate | Totals | 26256.42 | 12.479 | count=787733;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.10641350299999885;pids=0;sockets=0;hostloadmax=8.56;vcpuwait_ms=39720.280996;missingfinalvcpu=0 |
| 3022 | cohort | 0 | 1:99 | 2 | candidate | Gets | 25993.26 | 12.479 | count=779838;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.10641350299999885;pids=0;sockets=0;hostloadmax=8.56;vcpuwait_ms=39720.280996;missingfinalvcpu=0 |
| 3022 | cohort | 0 | 1:99 | 2 | candidate | Sets | 263.15 | 12.415 | count=7895;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.10641350299999885;pids=0;sockets=0;hostloadmax=8.56;vcpuwait_ms=39720.280996;missingfinalvcpu=0 |
| 3022 | cohort | 0 | 1:99 | 2 | candidate | nginx-original | 13682.63 | 22.77 | count=411475;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.10641350299999885;pids=0;sockets=0;hostloadmax=8.56;vcpuwait_ms=39720.280996;missingfinalvcpu=0 |
| 3022 | cohort | 0 | 1:99 | 3 | candidate | Totals | 24612.99 | 13.247 | count=738416;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.2696566990000022;pids=0;sockets=0;hostloadmax=8.24;vcpuwait_ms=42473.241252;missingfinalvcpu=4 |
| 3022 | cohort | 0 | 1:99 | 3 | candidate | Gets | 24366.36 | 13.247 | count=731017;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.2696566990000022;pids=0;sockets=0;hostloadmax=8.24;vcpuwait_ms=42473.241252;missingfinalvcpu=4 |
| 3022 | cohort | 0 | 1:99 | 3 | candidate | Sets | 246.62 | 12.671 | count=7399;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.2696566990000022;pids=0;sockets=0;hostloadmax=8.24;vcpuwait_ms=42473.241252;missingfinalvcpu=4 |
| 3022 | cohort | 0 | 1:99 | 3 | candidate | nginx-original | 12318.78 | 22.77 | count=370571;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.2696566990000022;pids=0;sockets=0;hostloadmax=8.24;vcpuwait_ms=42473.241252;missingfinalvcpu=4 |
| 3022 | cohort | 0 | 1:99 | 3 | control | Totals | 25535.45 | 14.143 | count=766100;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.6069575690000022;pids=0;sockets=0;hostloadmax=8.45;vcpuwait_ms=49623.162749;missingfinalvcpu=0 |
| 3022 | cohort | 0 | 1:99 | 3 | control | Gets | 25279.5 | 14.143 | count=758421;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.6069575690000022;pids=0;sockets=0;hostloadmax=8.45;vcpuwait_ms=49623.162749;missingfinalvcpu=0 |
| 3022 | cohort | 0 | 1:99 | 3 | control | Sets | 255.95 | 14.079 | count=7679;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.6069575690000022;pids=0;sockets=0;hostloadmax=8.45;vcpuwait_ms=49623.162749;missingfinalvcpu=0 |
| 3022 | cohort | 0 | 1:99 | 3 | control | nginx-original | 12386.26 | 31.55 | count=372558;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.6069575690000022;pids=0;sockets=0;hostloadmax=8.45;vcpuwait_ms=49623.162749;missingfinalvcpu=0 |
| 3022 | cohort | 0 | 1:99 | 4 | control | Totals | 24881.43 | 14.271 | count=746485;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.8437103029999946;pids=0;sockets=0;hostloadmax=8.68;vcpuwait_ms=44936.528175;missingfinalvcpu=0 |
| 3022 | cohort | 0 | 1:99 | 4 | control | Gets | 24632.18 | 14.271 | count=739007;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.8437103029999946;pids=0;sockets=0;hostloadmax=8.68;vcpuwait_ms=44936.528175;missingfinalvcpu=0 |
| 3022 | cohort | 0 | 1:99 | 4 | control | Sets | 249.25 | 14.527 | count=7478;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.8437103029999946;pids=0;sockets=0;hostloadmax=8.68;vcpuwait_ms=44936.528175;missingfinalvcpu=0 |
| 3022 | cohort | 0 | 1:99 | 4 | control | nginx-original | 12535.6 | 22.81 | count=376772;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.8437103029999946;pids=0;sockets=0;hostloadmax=8.68;vcpuwait_ms=44936.528175;missingfinalvcpu=0 |
| 3022 | cohort | 0 | 1:99 | 4 | candidate | Totals | 25038.45 | 14.143 | count=751321;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.7790302460000049;pids=0;sockets=0;hostloadmax=8.28;vcpuwait_ms=46028.700501;missingfinalvcpu=0 |
| 3022 | cohort | 0 | 1:99 | 4 | candidate | Gets | 24787.5 | 14.143 | count=743791;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.7790302460000049;pids=0;sockets=0;hostloadmax=8.28;vcpuwait_ms=46028.700501;missingfinalvcpu=0 |
| 3022 | cohort | 0 | 1:99 | 4 | candidate | Sets | 250.94 | 15.551 | count=7530;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.7790302460000049;pids=0;sockets=0;hostloadmax=8.28;vcpuwait_ms=46028.700501;missingfinalvcpu=0 |
| 3022 | cohort | 0 | 1:99 | 4 | candidate | nginx-original | 12063.8 | 26.41 | count=362645;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.7790302460000049;pids=0;sockets=0;hostloadmax=8.28;vcpuwait_ms=46028.700501;missingfinalvcpu=0 |
| 3022 | paired-delta | 0 | 1:99 | 0 | candidate-control | Totals | 142.20999999999913 | -0.9599999999999991 | ops_pct=0.671713769919724 |
| 3022 | paired-delta | 0 | 1:99 | 1 | candidate-control | Totals | -4539.09 | 1.5999999999999996 | ops_pct=-15.598445753433976 |
| 3022 | paired-delta | 0 | 1:99 | 2 | candidate-control | Totals | -2578.050000000003 | -0.1280000000000001 | ops_pct=-8.940861406504098 |
| 3022 | paired-delta | 0 | 1:99 | 3 | candidate-control | Totals | -922.4599999999991 | -0.8960000000000008 | ops_pct=-3.6124681570130934 |
| 3022 | paired-delta | 0 | 1:99 | 4 | candidate-control | Totals | 157.02000000000044 | -0.1280000000000001 | ops_pct=0.6310730532770759 |
| 3022 | paired-median | 0 | 1:99 | all5 | candidate-control | Totals | -922.4599999999991 | -0.1280000000000001 | median_paired_ops_pct=-3.6124681570130934 |
| 3022 | paired-delta | 0 | 1:99 | 0 | candidate-control | Gets | 140.84000000000015 | -0.9599999999999991 | ops_pct=0.671979266166578 |
| 3022 | paired-delta | 0 | 1:99 | 1 | candidate-control | Gets | -4493.799999999999 | 1.5999999999999996 | ops_pct=-15.599068735110533 |
| 3022 | paired-delta | 0 | 1:99 | 2 | candidate-control | Gets | -2552.290000000001 | -0.06400000000000006 | ops_pct=-8.941113413474255 |
| 3022 | paired-delta | 0 | 1:99 | 3 | candidate-control | Gets | -913.1399999999994 | -0.8960000000000008 | ops_pct=-3.6121758737316823 |
| 3022 | paired-delta | 0 | 1:99 | 4 | candidate-control | Gets | 155.3199999999997 | -0.1280000000000001 | ops_pct=0.6305572628975575 |
| 3022 | paired-median | 0 | 1:99 | all5 | candidate-control | Gets | -913.1399999999994 | -0.1280000000000001 | median_paired_ops_pct=-3.6121758737316823 |
| 3022 | paired-delta | 0 | 1:99 | 0 | candidate-control | Sets | 1.3700000000000045 | -1.088000000000001 | ops_pct=0.6454956652845789 |
| 3022 | paired-delta | 0 | 1:99 | 1 | candidate-control | Sets | -45.28 | 1.8559999999999999 | ops_pct=-15.533447684391078 |
| 3022 | paired-delta | 0 | 1:99 | 2 | candidate-control | Sets | -25.77000000000004 | -1.4080000000000013 | ops_pct=-8.919424062024106 |
| 3022 | paired-delta | 0 | 1:99 | 3 | candidate-control | Sets | -9.329999999999984 | -1.4080000000000013 | ops_pct=-3.6452432115647526 |
| 3022 | paired-delta | 0 | 1:99 | 4 | candidate-control | Sets | 1.6899999999999977 | 1.024000000000001 | ops_pct=0.6780341023069125 |
| 3022 | paired-median | 0 | 1:99 | all5 | candidate-control | Sets | -9.329999999999984 | -1.088000000000001 | median_paired_ops_pct=-3.6452432115647526 |
| 3022 | paired-delta | 0 | 1:99 | 0 | candidate-control | nginx-original | 466.1800000000003 | -6.169999999999998 | ops_pct=4.225990503351396 |
| 3022 | paired-delta | 0 | 1:99 | 1 | candidate-control | nginx-original | -726.6599999999999 | 1.5 | ops_pct=-5.4120682284350625 |
| 3022 | paired-delta | 0 | 1:99 | 2 | candidate-control | nginx-original | -846.5 | -2.719999999999999 | ops_pct=-5.826226346656682 |
| 3022 | paired-delta | 0 | 1:99 | 3 | candidate-control | nginx-original | -67.47999999999956 | -8.780000000000001 | ops_pct=-0.5447972188537875 |
| 3022 | paired-delta | 0 | 1:99 | 4 | candidate-control | nginx-original | -471.8000000000011 | 3.6000000000000014 | ops_pct=-3.7636810364083173 |
| 3022 | paired-median | 0 | 1:99 | all5 | candidate-control | nginx-original | -471.8000000000011 | -2.719999999999999 | median_paired_ops_pct=-3.7636810364083173 |
| 3023 | cohort | 0 | 1:9 | 0 | control | Totals | 23275.92 | 15.743 | count=698286;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=1.037615412000001;pids=0;sockets=0;hostloadmax=6.02;vcpuwait_ms=54310.953464;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 0 | control | Gets | 20947.88 | 15.743 | count=628444;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=1.037615412000001;pids=0;sockets=0;hostloadmax=6.02;vcpuwait_ms=54310.953464;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 0 | control | Sets | 2328.04 | 15.807 | count=69842;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=1.037615412000001;pids=0;sockets=0;hostloadmax=6.02;vcpuwait_ms=54310.953464;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 0 | control | nginx-original | 11983.05 | 38.65 | count=360039;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=1.037615412000001;pids=0;sockets=0;hostloadmax=6.02;vcpuwait_ms=54310.953464;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 0 | candidate | Totals | 24404.59 | 14.463 | count=732223;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.26413618800000194;pids=0;sockets=0;hostloadmax=7.04;vcpuwait_ms=44489.033936;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 0 | candidate | Gets | 21963.58 | 14.463 | count=658984;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.26413618800000194;pids=0;sockets=0;hostloadmax=7.04;vcpuwait_ms=44489.033936;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 0 | candidate | Sets | 2441.02 | 14.463 | count=73239;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.26413618800000194;pids=0;sockets=0;hostloadmax=7.04;vcpuwait_ms=44489.033936;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 0 | candidate | nginx-original | 12329.01 | 22.14 | count=370642;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.26413618800000194;pids=0;sockets=0;hostloadmax=7.04;vcpuwait_ms=44489.033936;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 1 | candidate | Totals | 24618.44 | 14.591 | count=738615;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.974885031999996;pids=0;sockets=0;hostloadmax=7.45;vcpuwait_ms=43470.902495;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 1 | candidate | Gets | 22156.01 | 14.527 | count=664736;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.974885031999996;pids=0;sockets=0;hostloadmax=7.45;vcpuwait_ms=43470.902495;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 1 | candidate | Sets | 2462.43 | 15.103 | count=73879;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.974885031999996;pids=0;sockets=0;hostloadmax=7.45;vcpuwait_ms=43470.902495;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 1 | candidate | nginx-original | 12556.93 | 25.55 | count=377833;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.974885031999996;pids=0;sockets=0;hostloadmax=7.45;vcpuwait_ms=43470.902495;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 1 | control | Totals | 29415.41 | 12.031 | count=882958;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.5821452429999994;pids=0;sockets=0;hostloadmax=8.21;vcpuwait_ms=40458.844306;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 1 | control | Gets | 26473.4 | 12.031 | count=794648;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.5821452429999994;pids=0;sockets=0;hostloadmax=8.21;vcpuwait_ms=40458.844306;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 1 | control | Sets | 2942.01 | 12.095 | count=88310;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.5821452429999994;pids=0;sockets=0;hostloadmax=8.21;vcpuwait_ms=40458.844306;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 1 | control | nginx-original | 14065.88 | 19.62 | count=422502;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.5821452429999994;pids=0;sockets=0;hostloadmax=8.21;vcpuwait_ms=40458.844306;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 2 | control | Totals | 25896.18 | 13.567 | count=776955;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.6292852600000032;pids=0;sockets=0;hostloadmax=8.56;vcpuwait_ms=46342.520391;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 2 | control | Gets | 23306.01 | 13.567 | count=699243;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.6292852600000032;pids=0;sockets=0;hostloadmax=8.56;vcpuwait_ms=46342.520391;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 2 | control | Sets | 2590.17 | 13.823 | count=77712;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.6292852600000032;pids=0;sockets=0;hostloadmax=8.56;vcpuwait_ms=46342.520391;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 2 | control | nginx-original | 12453.84 | 25.08 | count=374618;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.6292852600000032;pids=0;sockets=0;hostloadmax=8.56;vcpuwait_ms=46342.520391;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 2 | candidate | Totals | 21255.83 | 15.615 | count=637733;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.3851037020000021;pids=0;sockets=0;hostloadmax=8.24;vcpuwait_ms=53365.373027;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 2 | candidate | Gets | 19129.85 | 15.551 | count=573948;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.3851037020000021;pids=0;sockets=0;hostloadmax=8.24;vcpuwait_ms=53365.373027;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 2 | candidate | Sets | 2125.97 | 15.807 | count=63785;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.3851037020000021;pids=0;sockets=0;hostloadmax=8.24;vcpuwait_ms=53365.373027;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 2 | candidate | nginx-original | 11017.44 | 26.12 | count=331461;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.3851037020000021;pids=0;sockets=0;hostloadmax=8.24;vcpuwait_ms=53365.373027;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 3 | candidate | Totals | 20244.95 | 15.999 | count=607385;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.43796758499999555;pids=0;sockets=0;hostloadmax=8.45;vcpuwait_ms=56949.750674;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 3 | candidate | Gets | 18220.01 | 15.999 | count=546633;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.43796758499999555;pids=0;sockets=0;hostloadmax=8.45;vcpuwait_ms=56949.750674;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 3 | candidate | Sets | 2024.95 | 15.999 | count=60752;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.43796758499999555;pids=0;sockets=0;hostloadmax=8.45;vcpuwait_ms=56949.750674;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 3 | candidate | nginx-original | 10911.17 | 27.01 | count=328167;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.43796758499999555;pids=0;sockets=0;hostloadmax=8.45;vcpuwait_ms=56949.750674;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 3 | control | Totals | 24361.55 | 14.207 | count=730918;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.32116583700000234;pids=0;sockets=0;hostloadmax=8.68;vcpuwait_ms=50048.734295;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 3 | control | Gets | 21924.83 | 14.079 | count=657809;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.32116583700000234;pids=0;sockets=0;hostloadmax=8.68;vcpuwait_ms=50048.734295;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 3 | control | Sets | 2436.73 | 14.719 | count=73109;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.32116583700000234;pids=0;sockets=0;hostloadmax=8.68;vcpuwait_ms=50048.734295;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 3 | control | nginx-original | 12092.58 | 21.74 | count=363884;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.32116583700000234;pids=0;sockets=0;hostloadmax=8.68;vcpuwait_ms=50048.734295;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 4 | control | Totals | 26809.71 | 12.671 | count=804493;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.1052192269999992;pids=0;sockets=0;hostloadmax=8.23;vcpuwait_ms=40182.702742;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 4 | control | Gets | 24128.18 | 12.607 | count=724027;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.1052192269999992;pids=0;sockets=0;hostloadmax=8.23;vcpuwait_ms=40182.702742;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 4 | control | Sets | 2681.53 | 12.927 | count=80466;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.1052192269999992;pids=0;sockets=0;hostloadmax=8.23;vcpuwait_ms=40182.702742;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 4 | control | nginx-original | 13050.31 | 22.26 | count=392689;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.1052192269999992;pids=0;sockets=0;hostloadmax=8.23;vcpuwait_ms=40182.702742;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 4 | candidate | Totals | 27002.05 | 12.479 | count=810113;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.851366364999997;pids=0;sockets=0;hostloadmax=8.28;vcpuwait_ms=38192.060606;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 4 | candidate | Gets | 24301.45 | 12.479 | count=729090;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.851366364999997;pids=0;sockets=0;hostloadmax=8.28;vcpuwait_ms=38192.060606;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 4 | candidate | Sets | 2700.59 | 12.863 | count=81023;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.851366364999997;pids=0;sockets=0;hostloadmax=8.28;vcpuwait_ms=38192.060606;missingfinalvcpu=0 |
| 3023 | cohort | 0 | 1:9 | 4 | candidate | nginx-original | 13511.4 | 22.49 | count=406437;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.851366364999997;pids=0;sockets=0;hostloadmax=8.28;vcpuwait_ms=38192.060606;missingfinalvcpu=0 |
| 3023 | paired-delta | 0 | 1:9 | 0 | candidate-control | Totals | 1128.670000000002 | -1.2800000000000011 | ops_pct=4.849088671897839 |
| 3023 | paired-delta | 0 | 1:9 | 1 | candidate-control | Totals | -4796.970000000001 | 2.5599999999999987 | ops_pct=-16.307676826534124 |
| 3023 | paired-delta | 0 | 1:9 | 2 | candidate-control | Totals | -4640.3499999999985 | 2.048 | ops_pct=-17.91905215363809 |
| 3023 | paired-delta | 0 | 1:9 | 3 | candidate-control | Totals | -4116.5999999999985 | 1.7919999999999998 | ops_pct=-16.897939581020083 |
| 3023 | paired-delta | 0 | 1:9 | 4 | candidate-control | Totals | 192.34000000000015 | -0.19200000000000017 | ops_pct=0.717426633857654 |
| 3023 | paired-median | 0 | 1:9 | all5 | candidate-control | Totals | -4116.5999999999985 | 1.7919999999999998 | median_paired_ops_pct=-16.307676826534124 |
| 3023 | paired-delta | 0 | 1:9 | 0 | candidate-control | Gets | 1015.7000000000007 | -1.2800000000000011 | ops_pct=4.848700679973339 |
| 3023 | paired-delta | 0 | 1:9 | 1 | candidate-control | Gets | -4317.390000000003 | 2.4959999999999987 | ops_pct=-16.308407684694835 |
| 3023 | paired-delta | 0 | 1:9 | 2 | candidate-control | Gets | -4176.16 | 1.984 | ops_pct=-17.91881149969472 |
| 3023 | paired-delta | 0 | 1:9 | 3 | candidate-control | Gets | -3704.8200000000033 | 1.92 | ops_pct=-16.897827714057545 |
| 3023 | paired-delta | 0 | 1:9 | 4 | candidate-control | Gets | 173.27000000000044 | -0.1280000000000001 | ops_pct=0.7181229583002047 |
| 3023 | paired-median | 0 | 1:9 | all5 | candidate-control | Gets | -3704.8200000000033 | 1.92 | median_paired_ops_pct=-16.308407684694835 |
| 3023 | paired-delta | 0 | 1:9 | 0 | candidate-control | Sets | 112.98000000000002 | -1.3440000000000012 | ops_pct=4.853009398463937 |
| 3023 | paired-delta | 0 | 1:9 | 1 | candidate-control | Sets | -479.5800000000004 | 3.007999999999999 | ops_pct=-16.30110026818401 |
| 3023 | paired-delta | 0 | 1:9 | 2 | candidate-control | Sets | -464.2000000000003 | 1.984 | ops_pct=-17.921603601308036 |
| 3023 | paired-delta | 0 | 1:9 | 3 | candidate-control | Sets | -411.78 | 1.2800000000000011 | ops_pct=-16.89887677338072 |
| 3023 | paired-delta | 0 | 1:9 | 4 | candidate-control | Sets | 19.059999999999945 | -0.06400000000000006 | ops_pct=0.7107882440248625 |
| 3023 | paired-median | 0 | 1:9 | all5 | candidate-control | Sets | -411.78 | 1.2800000000000011 | median_paired_ops_pct=-16.30110026818401 |
| 3023 | paired-delta | 0 | 1:9 | 0 | candidate-control | nginx-original | 345.96000000000095 | -16.509999999999998 | ops_pct=2.8870779976717165 |
| 3023 | paired-delta | 0 | 1:9 | 1 | candidate-control | nginx-original | -1508.949999999999 | 5.93 | ops_pct=-10.72773264097233 |
| 3023 | paired-delta | 0 | 1:9 | 2 | candidate-control | nginx-original | -1436.3999999999996 | 1.0400000000000027 | ops_pct=-11.53379198704978 |
| 3023 | paired-delta | 0 | 1:9 | 3 | candidate-control | nginx-original | -1181.4099999999999 | 5.270000000000003 | ops_pct=-9.769710020524979 |
| 3023 | paired-delta | 0 | 1:9 | 4 | candidate-control | nginx-original | 461.09000000000015 | 0.22999999999999687 | ops_pct=3.533172775206106 |
| 3023 | paired-median | 0 | 1:9 | all5 | candidate-control | nginx-original | -1181.4099999999999 | 1.0400000000000027 | median_paired_ops_pct=-9.769710020524979 |
| 3024 | cohort | 0 | 1:1 | 0 | control | Totals | 42629.02 | 4.927 | count=1278880;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.15212784599999907;pids=0;sockets=0;hostloadmax=7.95;vcpuwait_ms=12089.127186;missingfinalvcpu=4 |
| 3024 | cohort | 0 | 1:1 | 0 | control | Gets | 21314.27 | 4.895 | count=639433;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.15212784599999907;pids=0;sockets=0;hostloadmax=7.95;vcpuwait_ms=12089.127186;missingfinalvcpu=4 |
| 3024 | cohort | 0 | 1:1 | 0 | control | Sets | 21314.74 | 4.927 | count=639447;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.15212784599999907;pids=0;sockets=0;hostloadmax=7.95;vcpuwait_ms=12089.127186;missingfinalvcpu=4 |
| 3024 | cohort | 0 | 1:1 | 0 | control | nginx-original | 17797.14 | 14.23 | count=534696;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.15212784599999907;pids=0;sockets=0;hostloadmax=7.95;vcpuwait_ms=12089.127186;missingfinalvcpu=4 |
| 3024 | cohort | 0 | 1:1 | 0 | candidate | Totals | 46042.44 | 2.975 | count=1381304;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.36716723400000006;pids=0;sockets=0;hostloadmax=5.87;vcpuwait_ms=16.39343;missingfinalvcpu=0 |
| 3024 | cohort | 0 | 1:1 | 0 | candidate | Gets | 23020.95 | 2.959 | count=690644;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.36716723400000006;pids=0;sockets=0;hostloadmax=5.87;vcpuwait_ms=16.39343;missingfinalvcpu=0 |
| 3024 | cohort | 0 | 1:1 | 0 | candidate | Sets | 23021.49 | 2.991 | count=690660;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.36716723400000006;pids=0;sockets=0;hostloadmax=5.87;vcpuwait_ms=16.39343;missingfinalvcpu=0 |
| 3024 | cohort | 0 | 1:1 | 0 | candidate | nginx-original | 19554.14 | 5.7 | count=587527;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.36716723400000006;pids=0;sockets=0;hostloadmax=5.87;vcpuwait_ms=16.39343;missingfinalvcpu=0 |
| 3024 | cohort | 0 | 1:1 | 1 | candidate | Totals | 45613.4 | 2.991 | count=1368450;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.41730503699999844;pids=0;sockets=0;hostloadmax=5.94;vcpuwait_ms=14.62825;missingfinalvcpu=0 |
| 3024 | cohort | 0 | 1:1 | 1 | candidate | Gets | 22806.37 | 2.991 | count=684215;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.41730503699999844;pids=0;sockets=0;hostloadmax=5.94;vcpuwait_ms=14.62825;missingfinalvcpu=0 |
| 3024 | cohort | 0 | 1:1 | 1 | candidate | Sets | 22807.04 | 3.007 | count=684235;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.41730503699999844;pids=0;sockets=0;hostloadmax=5.94;vcpuwait_ms=14.62825;missingfinalvcpu=0 |
| 3024 | cohort | 0 | 1:1 | 1 | candidate | nginx-original | 19362.61 | 5.93 | count=581952;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.41730503699999844;pids=0;sockets=0;hostloadmax=5.94;vcpuwait_ms=14.62825;missingfinalvcpu=0 |
| 3024 | cohort | 0 | 1:1 | 1 | control | Totals | 49237.72 | 2.911 | count=1477165;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.5739650310000002;pids=0;sockets=0;hostloadmax=6.3;vcpuwait_ms=26.00786;missingfinalvcpu=0 |
| 3024 | cohort | 0 | 1:1 | 1 | control | Gets | 24618.51 | 2.911 | count=738572;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.5739650310000002;pids=0;sockets=0;hostloadmax=6.3;vcpuwait_ms=26.00786;missingfinalvcpu=0 |
| 3024 | cohort | 0 | 1:1 | 1 | control | Sets | 24619.21 | 2.927 | count=738593;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.5739650310000002;pids=0;sockets=0;hostloadmax=6.3;vcpuwait_ms=26.00786;missingfinalvcpu=0 |
| 3024 | cohort | 0 | 1:1 | 1 | control | nginx-original | 20145.63 | 5.66 | count=604967;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.5739650310000002;pids=0;sockets=0;hostloadmax=6.3;vcpuwait_ms=26.00786;missingfinalvcpu=0 |
| 3024 | cohort | 0 | 1:1 | 2 | control | Totals | 48478.59 | 2.847 | count=1454383;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.5664447329999973;pids=0;sockets=0;hostloadmax=6.07;vcpuwait_ms=18.20636;missingfinalvcpu=0 |
| 3024 | cohort | 0 | 1:1 | 2 | control | Gets | 24239.01 | 2.831 | count=727183;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.5664447329999973;pids=0;sockets=0;hostloadmax=6.07;vcpuwait_ms=18.20636;missingfinalvcpu=0 |
| 3024 | cohort | 0 | 1:1 | 2 | control | Sets | 24239.58 | 2.847 | count=727200;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.5664447329999973;pids=0;sockets=0;hostloadmax=6.07;vcpuwait_ms=18.20636;missingfinalvcpu=0 |
| 3024 | cohort | 0 | 1:1 | 2 | control | nginx-original | 20311.03 | 5.64 | count=610102;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.5664447329999973;pids=0;sockets=0;hostloadmax=6.07;vcpuwait_ms=18.20636;missingfinalvcpu=0 |
| 3024 | cohort | 0 | 1:1 | 2 | candidate | Totals | 45789.74 | 2.927 | count=1373711;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.36848326599999837;pids=0;sockets=0;hostloadmax=6.4;vcpuwait_ms=16.07291;missingfinalvcpu=0 |
| 3024 | cohort | 0 | 1:1 | 2 | candidate | Gets | 22894.65 | 2.927 | count=686849;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.36848326599999837;pids=0;sockets=0;hostloadmax=6.4;vcpuwait_ms=16.07291;missingfinalvcpu=0 |
| 3024 | cohort | 0 | 1:1 | 2 | candidate | Sets | 22895.09 | 2.943 | count=686862;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.36848326599999837;pids=0;sockets=0;hostloadmax=6.4;vcpuwait_ms=16.07291;missingfinalvcpu=0 |
| 3024 | cohort | 0 | 1:1 | 2 | candidate | nginx-original | 19587.08 | 5.71 | count=588411;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.36848326599999837;pids=0;sockets=0;hostloadmax=6.4;vcpuwait_ms=16.07291;missingfinalvcpu=0 |
| 3024 | cohort | 0 | 1:1 | 3 | candidate | Totals | 44825.04 | 3.119 | count=1344765;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.3257619610000049;pids=0;sockets=0;hostloadmax=6.75;vcpuwait_ms=17.39389;missingfinalvcpu=0 |
| 3024 | cohort | 0 | 1:1 | 3 | candidate | Gets | 22412.24 | 3.119 | count=672374;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.3257619610000049;pids=0;sockets=0;hostloadmax=6.75;vcpuwait_ms=17.39389;missingfinalvcpu=0 |
| 3024 | cohort | 0 | 1:1 | 3 | candidate | Sets | 22412.8 | 3.119 | count=672391;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.3257619610000049;pids=0;sockets=0;hostloadmax=6.75;vcpuwait_ms=17.39389;missingfinalvcpu=0 |
| 3024 | cohort | 0 | 1:1 | 3 | candidate | nginx-original | 19084.44 | 6.27 | count=573524;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.3257619610000049;pids=0;sockets=0;hostloadmax=6.75;vcpuwait_ms=17.39389;missingfinalvcpu=0 |
| 3024 | cohort | 0 | 1:1 | 3 | control | Totals | 49570.17 | 2.943 | count=1487133;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.15634001299999767;pids=0;sockets=0;hostloadmax=6.17;vcpuwait_ms=47.15407;missingfinalvcpu=4 |
| 3024 | cohort | 0 | 1:1 | 3 | control | Gets | 24784.8 | 2.943 | count=743558;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.15634001299999767;pids=0;sockets=0;hostloadmax=6.17;vcpuwait_ms=47.15407;missingfinalvcpu=4 |
| 3024 | cohort | 0 | 1:1 | 3 | control | Sets | 24785.37 | 2.943 | count=743575;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.15634001299999767;pids=0;sockets=0;hostloadmax=6.17;vcpuwait_ms=47.15407;missingfinalvcpu=4 |
| 3024 | cohort | 0 | 1:1 | 3 | control | nginx-original | 19816.46 | 6.19 | count=595343;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.15634001299999767;pids=0;sockets=0;hostloadmax=6.17;vcpuwait_ms=47.15407;missingfinalvcpu=4 |
| 3024 | cohort | 0 | 1:1 | 4 | control | Totals | 49406.82 | 2.975 | count=1482239;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.05136706999999774;pids=0;sockets=0;hostloadmax=6.14;vcpuwait_ms=33.23753;missingfinalvcpu=4 |
| 3024 | cohort | 0 | 1:1 | 4 | control | Gets | 24703.13 | 2.975 | count=741111;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.05136706999999774;pids=0;sockets=0;hostloadmax=6.14;vcpuwait_ms=33.23753;missingfinalvcpu=4 |
| 3024 | cohort | 0 | 1:1 | 4 | control | Sets | 24703.7 | 2.991 | count=741128;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.05136706999999774;pids=0;sockets=0;hostloadmax=6.14;vcpuwait_ms=33.23753;missingfinalvcpu=4 |
| 3024 | cohort | 0 | 1:1 | 4 | control | nginx-original | 20340.36 | 6.16 | count=611056;invalid=None;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=0;restore=0;trusted=0;verified=0;drain_s=0.05136706999999774;pids=0;sockets=0;hostloadmax=6.14;vcpuwait_ms=33.23753;missingfinalvcpu=4 |
| 3024 | cohort | 0 | 1:1 | 4 | candidate | Totals | 46511.11 | 3.023 | count=1395364;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.8285663639999967;pids=0;sockets=0;hostloadmax=5.16;vcpuwait_ms=16.34624;missingfinalvcpu=0 |
| 3024 | cohort | 0 | 1:1 | 4 | candidate | Gets | 23255.29 | 3.007 | count=697674;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.8285663639999967;pids=0;sockets=0;hostloadmax=5.16;vcpuwait_ms=16.34624;missingfinalvcpu=0 |
| 3024 | cohort | 0 | 1:1 | 4 | candidate | Sets | 23255.82 | 3.023 | count=697690;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.8285663639999967;pids=0;sockets=0;hostloadmax=5.16;vcpuwait_ms=16.34624;missingfinalvcpu=0 |
| 3024 | cohort | 0 | 1:1 | 4 | candidate | nginx-original | 19711.22 | 6.2 | count=592175;invalid=1;kernelhits=0;kernelbytes=0;misses_per_s=0.0;integrity=0;pub=3;restore=3;trusted=3;verified=0;drain_s=0.8285663639999967;pids=0;sockets=0;hostloadmax=5.16;vcpuwait_ms=16.34624;missingfinalvcpu=0 |
| 3024 | paired-delta | 0 | 1:1 | 0 | candidate-control | Totals | 3413.4200000000055 | -1.9519999999999995 | ops_pct=8.00726828812861 |
| 3024 | paired-delta | 0 | 1:1 | 1 | candidate-control | Totals | -3624.3199999999997 | 0.08000000000000007 | ops_pct=-7.360860738474484 |
| 3024 | paired-delta | 0 | 1:1 | 2 | candidate-control | Totals | -2688.8499999999985 | 0.08000000000000007 | ops_pct=-5.546469070160665 |
| 3024 | paired-delta | 0 | 1:1 | 3 | candidate-control | Totals | -4745.129999999997 | 0.17600000000000016 | ops_pct=-9.572551395325046 |
| 3024 | paired-delta | 0 | 1:1 | 4 | candidate-control | Totals | -2895.709999999999 | 0.04800000000000004 | ops_pct=-5.860951990028907 |
| 3024 | paired-median | 0 | 1:1 | all5 | candidate-control | Totals | -2895.709999999999 | 0.08000000000000007 | median_paired_ops_pct=-5.860951990028907 |
| 3024 | paired-delta | 0 | 1:1 | 0 | candidate-control | Gets | 1706.6800000000003 | -1.9359999999999995 | ops_pct=8.007217699691328 |
| 3024 | paired-delta | 0 | 1:1 | 1 | candidate-control | Gets | -1812.1399999999994 | 0.08000000000000007 | ops_pct=-7.360884147740865 |
| 3024 | paired-delta | 0 | 1:1 | 2 | candidate-control | Gets | -1344.359999999997 | 0.09600000000000009 | ops_pct=-5.546266122254984 |
| 3024 | paired-delta | 0 | 1:1 | 3 | candidate-control | Gets | -2372.5599999999977 | 0.17600000000000016 | ops_pct=-9.57264129627835 |
| 3024 | paired-delta | 0 | 1:1 | 4 | candidate-control | Gets | -1447.8400000000001 | 0.03200000000000003 | ops_pct=-5.860957700501923 |
| 3024 | paired-median | 0 | 1:1 | all5 | candidate-control | Gets | -1447.8400000000001 | 0.08000000000000007 | median_paired_ops_pct=-5.860957700501923 |
| 3024 | paired-delta | 0 | 1:1 | 0 | candidate-control | Sets | 1706.75 | -1.9359999999999995 | ops_pct=8.007369548021703 |
| 3024 | paired-delta | 0 | 1:1 | 1 | candidate-control | Sets | -1812.1699999999983 | 0.08000000000000007 | ops_pct=-7.36079671118609 |
| 3024 | paired-delta | 0 | 1:1 | 2 | candidate-control | Sets | -1344.4900000000016 | 0.09600000000000009 | ops_pct=-5.546672013293962 |
| 3024 | paired-delta | 0 | 1:1 | 3 | candidate-control | Sets | -2372.5699999999997 | 0.17600000000000016 | ops_pct=-9.572461496439233 |
| 3024 | paired-delta | 0 | 1:1 | 4 | candidate-control | Sets | -1447.880000000001 | 0.03200000000000003 | ops_pct=-5.860984386954183 |
| 3024 | paired-median | 0 | 1:1 | all5 | candidate-control | Sets | -1447.880000000001 | 0.08000000000000007 | median_paired_ops_pct=-5.860984386954183 |
| 3024 | paired-delta | 0 | 1:1 | 0 | candidate-control | nginx-original | 1757.0 | -8.530000000000001 | ops_pct=9.87237275202646 |
| 3024 | paired-delta | 0 | 1:1 | 1 | candidate-control | nginx-original | -783.0200000000004 | 0.2699999999999996 | ops_pct=-3.886798278336301 |
| 3024 | paired-delta | 0 | 1:1 | 2 | candidate-control | nginx-original | -723.9499999999971 | 0.07000000000000028 | ops_pct=-3.564319485520906 |
| 3024 | paired-delta | 0 | 1:1 | 3 | candidate-control | nginx-original | -732.0200000000004 | 0.07999999999999918 | ops_pct=-3.693999836499562 |
| 3024 | paired-delta | 0 | 1:1 | 4 | candidate-control | nginx-original | -629.1399999999994 | 0.040000000000000036 | ops_pct=-3.093062266351232 |
| 3024 | paired-median | 0 | 1:1 | all5 | candidate-control | nginx-original | -723.9499999999971 | 0.07000000000000028 | median_paired_ops_pct=-3.564319485520906 |
(194 rows listed; 4 rows with returncode 0 and no measured value are in the CSV)

**Records.** [analysis](../../experiments/usecases/uc1-specialized/memcached-mutable-20261130/analysis.md), [results.csv](../../experiments/usecases/uc1-specialized/memcached-mutable-20261130/results.csv), [config.json](../../experiments/usecases/uc1-specialized/memcached-mutable-20261130/config.json).

In the `note` column, `invalid=1` and `invalid=None` are fields of the record; `config.json` names the policy as the template being permanently invalidated before the native receive, with no refill inside an arm.

**Reproduce.** The parameters are in `experiments/usecases/uc1-specialized/memcached-mutable-20261130/config.json` (mixes 1:99, 1:9, 1:1, five pairs per mix, 4 threads, 8 clients per thread, pipeline 1, `component_roots` `inet_accept`, `tcp_close`, `tcp_recvmsg`, neighbour root nginx on 8081). Driver: `tools/eval/workloads/nginx.py --server memcached` with the C3 package extended by `tcp_recvmsg`.

### C5. Redis: GET answered on the receive path

**Problem.** Every Redis GET of a hot key still crosses the Redis event loop in a stock kernel.

**Change and scope.** `tcp_recvmsg`, `tcp_sendmsg` and `tcp_close` component bound to the Redis cgroup (producer job 1937, 3 entries), answering GET from kernel memory.

**Setup.** Guest 4 vCPUs, 2 GiB; Redis GET; five alternating pairs per cohort; cohorts 2097, 2134, 2144 and the r28 cohorts are recorded in the folder.

Cohort arms (per arm):

| pair | arm | get_rps | get_p99_ms | kernel_get_replies | integrity_mismatches | verified | trusted | published | restored | publication_error | restoration_error | host_load1_max | host_vcpu_runqueue_wait_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | control | 34140.18 | 2.703 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4.83 | 35.07578 |
| 0 | candidate | 35350.68 | 2.631 | 633732 | 0 | 0 | 2 | 2 | 2 | 0 | 0 | 7.94 | 300.3418 |
| 1 | candidate | 36306.87 | 2.799 | 636160 | 0 | 0 | 2 | 2 | 2 | 0 | 0 | 11.48 | 622.89302 |
| 1 | control | 32204.04 | 2.775 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 12.38 | 10038.336236 |
| 2 | control | 34431.71 | 2.647 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 8.46 | 45.75926 |
| 2 | candidate | 37332.94 | 2.639 | 650056 | 0 | 0 | 2 | 2 | 2 | 0 | 0 | 11.44 | 585.22138 |
| 3 | candidate | 36648.83 | 2.639 | 650046 | 0 | 0 | 2 | 2 | 2 | 0 | 0 | 11.1 | 610.36827 |
| 3 | control | 33848.96 | 2.727 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 8.29 | 86.49744 |
| 4 | control | 33001.12 | 2.743 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 9.15 | 97.89974 |
| 4 | candidate | 36318.73 | 2.607 | 619210 | 0 | 0 | 2 | 2 | 2 | 0 | 0 | 6.75 | 115.70774 |
(10 rows)

Cohort pairs:

| pair | valid | throughput_delta | p99_delta_ms | throughput_delta_percent |
|---|---|---|---|---|
| 0 | True | 1210.5 | -0.07200000000000006 | 3.545675506104537 |
| 1 | True | 4102.830000000002 | 0.02400000000000002 | 12.74010962599724 |
| 2 | True | 2901.230000000003 | -0.008000000000000007 | 8.426040995349936 |
| 3 | True | 2799.8700000000026 | -0.08800000000000008 | 8.271657386223985 |
| 4 | True | 3317.6100000000006 | -0.13599999999999968 | 10.053022442874667 |
(5 rows)

r28 cohort arms and corrective pairs:

| pair | arm | get_rps | get_p99_ms | job | package | kernel_get_replies | fast_path_share_percent | redis_get_delta | snapshot_entries | integrity_mismatches | remaining_socket_entries | shutdown_running_pids | verified | trusted | published | restored | publication_error | restoration_error | host_load1_max | host_vcpu_runqueue_wait_ms | host_window_seconds |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | control | 33278.98 | 2.743 | 2125 |  | 0 | 0.0 | 1000000 | 100001 | 0 |  |  | 0 | 0 | 0 | 0 | 0 | 0 | 6.02 | 24.73535 | 30.066809979 |
| 0 | candidate | 7353.21 | 59.871 | 2134 | /workspaces/store/trees/edit-loop-native/raw/redis-tcp-receive-r28-r3-20261127/package | 1000000 | 100.0 | 0 | 100001 | 0 | 0 | 0 | 0 | 2 | 2 | 2 | 0 | 0 | 14.96 | 416495.207579 | 136.298384523 |
| 1 | candidate | 14159.89 | 24.927 | 2134 | /workspaces/store/trees/edit-loop-native/raw/redis-tcp-receive-r28-r3-20261127/package | 980611 | 98.0611 | 19389 | 100001 | 0 | 0 | 0 | 0 | 2 | 2 | 2 | 0 | 0 | 10.86 | 193427.517661 | 70.65547228 |
| 1 | control | 4525.26 | 21.759 | 2134 |  | 0 | 0.0 | 1000000 | 100001 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 15.53 | 535757.100644 | 221.044963506 |
| 2 | control | 3982.37 | 28.495 | 2134 |  | 0 | 0.0 | 1000000 | 100001 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 14.78 | 622512.641061 | 251.097724471 |
| 2 | candidate | 18858.67 | 14.799 | 2134 | /workspaces/store/trees/edit-loop-native/raw/redis-tcp-receive-r28-r3-20261127/package | 1000000 | 100.0 | 0 | 100001 | 0 | 0 | 0 | 0 | 2 | 2 | 2 | 0 | 0 | 13.78 | 123370.57945 | 53.129574762 |
| 3 | candidate | 18753.99 | 12.391 | 2134 | /workspaces/store/trees/edit-loop-native/raw/redis-tcp-receive-r28-r3-20261127/package | 1000000 | 100.0 | 0 | 100001 | 0 | 0 | 0 | 0 | 2 | 2 | 2 | 0 | 0 | 13.3 | 137237.941048 | 53.122424569 |
| 3 | control | 4975.84 | 26.463 | 2134 |  | 0 | 0.0 | 1000000 | 100001 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 14.47 | 445659.670027 | 200.954033779 |
| 4 | control | 4213.4 | 25.439 | 2134 |  | 0 | 0.0 | 1000000 | 100001 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 13.77 | 596209.502294 | 237.508607187 |
| 4 | candidate | 8889.13 | 46.591 | 2134 | /workspaces/store/trees/edit-loop-native/raw/redis-tcp-receive-r28-r3-20261127/package | 1000000 | 100.0 | 0 | 100001 | 0 | 0 | 0 | 0 | 2 | 2 | 2 | 0 | 0 | 13.57 | 327141.784588 | 112.739283372 |
(10 rows)

| pair | valid | control_rps | candidate_rps | throughput_delta | throughput_delta_percent | control_p99_ms | candidate_p99_ms | p99_delta_ms | candidate_fast_path_share_percent | control_host_load1_max | candidate_host_load1_max | control_runqueue_wait_ms | candidate_runqueue_wait_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | True | 34728.25 | 85055.71 | 50327.46000000001 | 144.9179270478645 | 2.695 | 0.615 | -2.08 | 100.0 | 3.2 | 3.85 | 63.08869 | 10.13926 |
| 1 | True | 36644.8 | 85055.71 | 48410.91 | 132.10853927433087 | 2.543 | 0.599 | -1.9440000000000002 | 100.0 | 4.06 | 3.93 | 13.80304 | 8.55119 |
| 2 | True | 35980.29 | 83284.75 | 47304.46 | 131.47325938729233 | 2.623 | 0.607 | -2.016 | 100.0 | 4.25 | 4.21 | 12.92914 | 6.35313 |
| 3 | True | 35341.93 | 86896.07 | 51554.14000000001 | 145.87245235333782 | 2.655 | 0.599 | -2.056 | 100.0 | 4.47 | 3.96 | 17.93529 | 15.65924 |
| 4 | True | 35667.15 | 88833.62 | 53166.469999999994 | 149.0628491483059 | 2.599 | 0.583 | -2.016 | 100.0 | 4.51 | 4.28 | 14.37454 | 10.2348 |
(5 rows)

Verified-tier cohort:

| job | pair | arm | primary_rate | primary_p50_ms | primary_p99_ms | failures | peer_rate | peer_p99_ms | host_load1_max | vcpu_runqueue_wait_ms | tiers_verified_trusted | integrity_mismatches | remaining_socket_entries | execution_error |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 3294 | 0 | candidate | 90859.53 |  | 0.575 |  |  |  | 4.88 | 15.77907 | 2/0 | 0 | 0 |  |
| 3294 | 0 | control | 34136.68 |  | 2.655 |  |  |  | 4.4 | 15.65675 |  | 0 | 0 |  |
| 3294 | 1 | candidate | 86903.62 |  | 0.599 |  |  |  | 5.07 | 9.22072 | 2/0 | 0 | 0 |  |
| 3294 | 1 | control | 35980.29 |  | 2.639 |  |  |  | 4.91 | 26.61601 |  | 0 | 0 |  |
| 3294 | 2 | candidate | 88809.95 |  | 0.591 |  |  |  | 5.45 | 26.87959 | 2/0 | 0 | 0 |  |
| 3294 | 2 | control | 35986.76 |  | 2.615 |  |  |  | 5.28 | 17.87999 |  | 0 | 0 |  |
| 3294 | 3 | candidate | 85026.79 |  | 0.671 |  |  |  | 16.64 | 29.03283 | 2/0 | 0 | 0 |  |
| 3294 | 3 | control | 34434.07 |  | 2.759 |  |  |  | 14.84 | 27.97527 |  | 0 | 0 |  |
| 3294 | 4 | candidate | 81546.12 |  | 0.847 |  |  |  | 8.48 | 180.56514 | 2/0 | 0 | 0 |  |
| 3294 | 4 | control | 33280.09 |  | 2.887 |  |  |  | 11.31 | 32.62394 |  | 0 | 0 |  |
(10 rows)

**Records.** [analysis](../../experiments/usecases/uc1-specialized/redis-tcp-20261127/analysis.md), [cohort-arms.csv](../../experiments/usecases/uc1-specialized/redis-tcp-20261127/cohort-arms.csv), [cohort-pairs.csv](../../experiments/usecases/uc1-specialized/redis-tcp-20261127/cohort-pairs.csv), [r28-cohort-arms.csv](../../experiments/usecases/uc1-specialized/redis-tcp-20261127/r28-cohort-arms.csv), [r28-corrective-pairs.csv](../../experiments/usecases/uc1-specialized/redis-tcp-20261127/r28-corrective-pairs.csv), [verified-cohort.csv](../../experiments/usecases/uc1-specialized/redis-tcp-20261127/verified-cohort.csv), [live takeover (jobs 2187, 2188)](../../experiments/usecases/uc1-specialized/redis-tcp-20261127/live-takeover/analysis.md), [per-second series](../../experiments/usecases/uc1-specialized/redis-tcp-20261127/live-takeover/midrun-2187/seconds.csv).

**Reproduce.** Committed in the folder: `guest-get.py`, `integrity.c`, `live-takeover/{inet_accept.c,tcp_close.c,receive.h,state.h,preamble.h,prepare.py}`, `site-config.json`. The site analysis command recorded in the 2097 config is `python3 -m verifier.tools.componentizer.effects.sites replay --config experiments/usecases/uc1-specialized/redis-tcp-20261127/site-config.json --tree /workspaces/store/trees/edit-loop-native --out <out>`.

### C6. Redis: read/write syscall shortcut

**Problem.** Each Redis GET and SET costs two system calls, `read` and `write`, through the full syscall path.

**Change and scope.** Components for `ksys_read` and `ksys_write` bound to the Redis cgroup.

**Setup.** Guest 4 vCPUs, 2 GiB; Redis GET and SET; cohort 2107, five alternating pairs.

| pair | valid | get_rps_delta | get_p99_ms_delta | set_rps_delta | set_p99_ms_delta | get_rps_delta_percent | set_rps_delta_percent |
|---|---|---|---|---|---|---|---|
| 0 | True | -563.1500000000015 | 0.06400000000000006 | -5.930000000000291 | 0.008000000000000007 | -1.6639955276149727 | -0.018856806877997387 |
| 1 | True | -1814.8900000000067 | 0.1120000000000001 | -1128.7099999999991 | 0.03200000000000003 | -5.089858984131596 | -3.7021693923471 |
| 2 | True | 1822.1299999999974 | 0.0 | -509.4300000000003 | 0.1200000000000001 | 5.384758143496217 | -1.594260998391751 |
| 3 | True | 301.3099999999977 | -0.03200000000000003 | 2890.3600000000006 | -0.1200000000000001 | 0.8751849867041873 | 9.335863500189765 |
| 4 | True | 4.740000000005239 | -0.040000000000000036 | -505.34000000000015 | 0.0 | 0.013769227171638759 | -1.5816637923749375 |
(5 rows)

**Records.** [analysis](../../experiments/usecases/uc1-specialized/redis-syscall-shortcut-20261127/analysis.md), [cohort-arms.csv](../../experiments/usecases/uc1-specialized/redis-syscall-shortcut-20261127/cohort-arms.csv), [cohort-pairs.csv](../../experiments/usecases/uc1-specialized/redis-syscall-shortcut-20261127/cohort-pairs.csv), [build.json](../../experiments/usecases/uc1-specialized/redis-syscall-shortcut-20261127/build.json).

**Reproduce.** Committed: `run.py`, `guest-shortcut.py`, `ksys_read.c`, `ksys_write.c`, `preamble.h`, `build.json`.

### C7. Unbound DNS over TCP

**Problem.** A stock kernel delivers every DNS-over-TCP query of a local authoritative record to the user-space resolver for parsing and answering.

**Change and scope.** The `inet_accept`/`tcp_close` receive component with a DNS wire adapter (changing transaction IDs, Native fallback for any other form) bound to the unbound cgroup.

**Setup.** Guest 4 vCPUs, 2 GiB, host CPUs 0-3; Unbound 1.19.2, DNSperf 2.14.0 (`-m tcp -T4 -c4 -q4`, port 5353, one A record `benchmark.test.`), 30 s per arm, five alternating pairs, root nginx neighbour (wrk 4 threads, 32 connections).

| job | stage | returncode | arm | pair | queries_per_second | latency_mean_ms | note |
|---|---|---|---|---|---|---|---|
| 3077 | finite-preflight-1 | 1 | candidate |  |  |  | 7.684671s;Unboundmissinglibprotobuf-c.so.1;beforepublication/metrics;payloadmappingbug |
| 3078 | finite-preflight-2 | 0 | candidate |  | 7403.788222 | 0.085 | 7410completed0lostNOERROR7410;2fastGET100bytes;10fullresponsecomparisons0mismatch;2trusted0verified/pubrestore2/2;drain.108930322s/noPIDs/sockets |
| 3078 | native-warmup | 0 | setup |  | 7430.389467 | 0.126 | 5seconds37157queries0lost;setupnotcohort |
| 3079 | formal-DNS | 0 | control | 0 | 1005.738908 | 0.221 | completed=30173;lost=0.0;NOERROR 30173 (100.00%);fast=0;host_wait_ms=9219.661477;peer_p99_ms=11.06 |
| 3079 | formal-HTTP-peer | 0 | control | 0 | 34885.05 |  | p99_ms=11.06;root image path |
| 3079 | formal-DNS | 0 | candidate | 0 | 9790.01399 | 0.063 | completed=293706;lost=1.0;NOERROR 293706 (100.00%);fast=293706;host_wait_ms=8946.728949;peer_p99_ms=9.13 |
| 3079 | formal-HTTP-peer | 0 | candidate | 0 | 33630.36 |  | p99_ms=9.13;root image path |
| 3079 | formal-DNS | 0 | candidate | 1 | 8821.636967 | 0.08 | completed=264650;lost=0.0;NOERROR 264650 (100.00%);fast=264650;host_wait_ms=26811.237088;peer_p99_ms=36.01 |
| 3079 | formal-HTTP-peer | 0 | candidate | 1 | 25823.46 |  | p99_ms=36.01;root image path |
| 3079 | formal-DNS | 0 | control | 1 | 1286.177878 | 0.308 | completed=38586;lost=0.0;NOERROR 38586 (100.00%);fast=0;host_wait_ms=8974.917268;peer_p99_ms=11.76 |
| 3079 | formal-HTTP-peer | 0 | control | 1 | 35380.58 |  | p99_ms=11.76;root image path |
| 3079 | formal-DNS | 0 | control | 2 | 861.25783 | 0.27599999999999997 | completed=25840;lost=0.0;NOERROR 25840 (100.00%);fast=0;host_wait_ms=16710.373687;peer_p99_ms=10.65 |
| 3079 | formal-HTTP-peer | 0 | control | 2 | 28230.8 |  | p99_ms=10.65;root image path |
| 3079 | formal-DNS | 0 | candidate | 2 | 8990.371899 | 0.060000000000000005 | completed=269713;lost=0.0;NOERROR 269713 (100.00%);fast=269713;host_wait_ms=5885.145898;peer_p99_ms=10.44 |
| 3079 | formal-HTTP-peer | 0 | candidate | 2 | 34045.66 |  | p99_ms=10.44;root image path |
| 3079 | formal-DNS | 0 | candidate | 3 | 8232.616851 | 0.08600000000000001 | completed=246981;lost=0.0;NOERROR 246981 (100.00%);fast=246981;host_wait_ms=4698.96165;peer_p99_ms=35.46 |
| 3079 | formal-HTTP-peer | 0 | candidate | 3 | 33513.08 |  | p99_ms=35.46;root image path |
| 3079 | formal-DNS | 0 | control | 3 | 1367.542233 | 0.32 | completed=41027;lost=0.0;NOERROR 41027 (100.00%);fast=0;host_wait_ms=5812.879819;peer_p99_ms=219.03 |
| 3079 | formal-HTTP-peer | 0 | control | 3 | 34467.53 |  | p99_ms=219.03;root image path |
| 3079 | formal-DNS | 0 | control | 4 | 1114.682983 | 0.229 | completed=33441;lost=0.0;NOERROR 33441 (100.00%);fast=0;host_wait_ms=9802.820649;peer_p99_ms=8.97 |
| 3079 | formal-HTTP-peer | 0 | control | 4 | 36028.18 |  | p99_ms=8.97;root image path |
| 3079 | formal-DNS | 0 | candidate | 4 | 8930.923727 | 0.102 | completed=267971;lost=0.0;NOERROR 267971 (100.00%);fast=267971;host_wait_ms=24743.662959;peer_p99_ms=60.02 |
| 3079 | formal-HTTP-peer | 0 | candidate | 4 | 22923.41 |  | p99_ms=60.02;root image path |
(23 rows listed; 7 rows with returncode 0 and no measured value are in the CSV)

Verified-tier cohort:

| job | pair | arm | primary_rate | p99_ms | peer_rate | peer_p50_ms | peer_p99_ms | requests | fast_path_share | integrity_mismatches | published_restored | tiers_verified_trusted | pub_restore_errors | refused | host_load1_max | vcpu_runqueue_wait_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 3248 | 0 | candidate | 9471.282424 |  | 30993.61 | 0.84 | 8.41 | 284143 | 1.0 | 0 | 2/2 | 2/0 | 0/0 | 0 | 19.92 | 9774.368649 |
| 3248 | 0 | control | 893.618678 |  | 32622.09 | 0.8180000000000001 | 11.25 | 26809 | 0.0 | 0 |  |  |  |  | 21.44 | 11135.341048 |
| 3248 | 1 | candidate | 8850.584042 |  | 32381.62 | 0.795 | 10.32 | 265525 | 1.0 | 0 | 2/2 | 2/0 | 0/0 | 0 | 18.81 | 11801.176079 |
| 3248 | 1 | control | 764.61689 |  | 33332.52 | 0.794 | 13.06 | 22940 | 0.0 | 0 |  |  |  |  | 19.75 | 10762.049498 |
| 3248 | 2 | candidate | 7933.51773 |  | 32154.79 | 0.801 | 9.34 | 238027 | 1.0 | 0 | 2/2 | 2/0 | 0/0 | 0 | 17.8 | 9488.945099 |
| 3248 | 2 | control | 595.158017 |  | 34109.19 | 0.789 | 10.23 | 17855 | 0.0 | 0 |  |  |  |  | 18.82 | 9071.677528 |
| 3248 | 3 | candidate | 8883.388111 |  | 31595.67 | 0.807 | 11.4 | 266507 | 1.0 | 0 | 2/2 | 2/0 | 0/0 | 0 | 17.89 | 11423.191866 |
| 3248 | 3 | control | 591.425546 |  | 36483.82 | 0.752 | 9.26 | 17743 | 0.0 | 0 |  |  |  |  | 17.95 | 8267.361589 |
| 3248 | 4 | candidate | 9376.732138 |  | 30693.42 | 0.8200000000000001 | 12.33 | 281310 | 1.0 | 0 | 2/2 | 2/0 | 0/0 | 0 | 18.76 | 12877.857327 |
| 3248 | 4 | control | 1063.899714 |  | 33950.92 | 0.799 | 8.18 | 31918 | 0.0 | 0 |  |  |  |  | 18.19 | 8526.13333 |
(10 rows)

**Records.** [analysis](../../experiments/usecases/uc1-specialized/dns-tcp-20261130/analysis.md), [results.csv](../../experiments/usecases/uc1-specialized/dns-tcp-20261130/results.csv), [verified-cohort.csv](../../experiments/usecases/uc1-specialized/dns-tcp-20261130/verified-cohort.csv), [config.json](../../experiments/usecases/uc1-specialized/dns-tcp-20261130/config.json), checks [3196](../../experiments/usecases/uc1-specialized/dns-tcp-20261130/check-3196/analysis.md), [3215](../../experiments/usecases/uc1-specialized/dns-tcp-20261130/check-3215/analysis.md), [3227](../../experiments/usecases/uc1-specialized/dns-tcp-20261130/check-3227/analysis.md), [3245](../../experiments/usecases/uc1-specialized/dns-tcp-20261130/check-3245/analysis.md).

**Reproduce.**

```sh
python3 tools/eval/workloads/nginx.py --tree /workspaces/store/trees/edit-loop-native --package /workspaces/store/trees/edit-loop-native/raw/dns-tcp-20261130/component/package --out <out> --server unbound --preflight
```

The producer prepares the two roots with `--protocol dns-tcp`; `--cohort` runs the five pairs and `--prepare-only` checks the launch on the host.

### C8. BIND DNS over TCP

**Problem.** Same as C7 for BIND 9.18.39 (4 worker threads).

**Change and scope.** The C7 component package with a BIND wire template, bound to the bind cgroup.

**Setup.** Guest 4 vCPUs, 2 GiB; DNSperf 2.14.0 `-m tcp -T4 -c4 -q4`, 5 s warm-up, 30 s, five alternating pairs, nginx neighbour; job 3152 is the first cohort; the later 12-01 cohorts are in C9 and C11.

| job | stage | returncode | application | arm | throughput | p50_ms | p99_ms | failures | note |
|---|---|---|---|---|---|---|---|---|---|
| 3149 | finite-candidate | 0 | bind | candidate | 5631.139381 | [0.088, 0.089] | [0.244, 0.247] | lost=0;NOERROR=5634;interrupted_line_omitted | 1s diagnostic;5634completed;10wirecomparisons0mismatch;twofast/100B;not speedup |
| 3152 | cohort | 0 | bind | control | 954.639682 | [0.168, 0.171] | [2.112, 2.175] | lost=0;NOERROR=28640;interrupted_line_omitted | pair=0;order=1;completed=28640;histogram_n=28640;official printed bucket bounds |
| 3152 | cohort | 0 | nginx-neighbour | control | 35937.65 | 0.821 | 2.94 | connect=0;read=0;write=0;timeout=0;http_status=0 | pair=0;order=1;wrk percentiles |
| 3152 | cohort | 0 | bind | candidate | 8709.841246 | [0.009, 0.009] | [1.44, 1.471] | lost=0;NOERROR=261331;interrupted_line_omitted | pair=0;order=2;completed=261331;histogram_n=261331;official printed bucket bounds |
| 3152 | cohort | 0 | nginx-neighbour | candidate | 25398.24 | 0.95 | 12.71 | connect=0;read=0;write=0;timeout=0;http_status=0 | pair=0;order=2;wrk percentiles |
| 3152 | cohort | 0 | bind | candidate | 7263.228414 | [0.009, 0.009] | [3.136, 3.199] | lost=1;NOERROR=217898;interrupted_line_omitted | pair=1;order=3;completed=217898;histogram_n=217898;official printed bucket bounds |
| 3152 | cohort | 0 | nginx-neighbour | candidate | 18273.58 | 1.22 | 20.93 | connect=0;read=0;write=0;timeout=0;http_status=0 | pair=1;order=3;wrk percentiles |
| 3152 | cohort | 0 | bind | control | 536.990835 | [0.136, 0.139] | [8.448, 8.703] | lost=0;NOERROR=16110;interrupted_line_omitted | pair=1;order=4;completed=16110;histogram_n=16110;official printed bucket bounds |
| 3152 | cohort | 0 | nginx-neighbour | control | 22779.96 | 1.03 | 14.31 | connect=0;read=0;write=0;timeout=0;http_status=0 | pair=1;order=4;wrk percentiles |
| 3152 | cohort | 0 | bind | control | 489.625707 | [0.16, 0.163] | [5.376, 5.503] | lost=0;NOERROR=14691;interrupted_line_omitted | pair=2;order=5;completed=14691;histogram_n=14691;official printed bucket bounds |
| 3152 | cohort | 0 | nginx-neighbour | control | 26037.9 | 1 | 9.88 | connect=0;read=0;write=0;timeout=0;http_status=0 | pair=2;order=5;wrk percentiles |
| 3152 | cohort | 0 | bind | candidate | 9808.535591 | [0.012, 0.012] | [0.768, 0.783] | lost=0;NOERROR=294258;interrupted_line_omitted | pair=2;order=6;completed=294258;histogram_n=294258;official printed bucket bounds |
| 3152 | cohort | 0 | nginx-neighbour | candidate | 35134.28 | 0.786 | 3.97 | connect=0;read=0;write=0;timeout=0;http_status=0 | pair=2;order=6;wrk percentiles |
| 3152 | cohort | 0 | bind | candidate | 9664.411562 | [0.01, 0.01] | [0.752, 0.767] | lost=0;NOERROR=289936;interrupted_line_omitted | pair=3;order=7;completed=289936;histogram_n=289936;official printed bucket bounds |
| 3152 | cohort | 0 | nginx-neighbour | candidate | 34509.56 | 0.793 | 5.11 | connect=0;read=0;write=0;timeout=0;http_status=0 | pair=3;order=7;wrk percentiles |
| 3152 | cohort | 0 | bind | control | 884.59525 | [0.07, 0.071] | [9.472, 9.727] | lost=0;NOERROR=26540;interrupted_line_omitted | pair=3;order=8;completed=26540;histogram_n=26540;official printed bucket bounds |
| 3152 | cohort | 0 | nginx-neighbour | control | 14724.8 | 1.3 | 47.4 | connect=0;read=0;write=0;timeout=0;http_status=0 | pair=3;order=8;wrk percentiles |
| 3152 | cohort | 0 | bind | control | 847.143991 | [0.2, 0.203] | [2.112, 2.175] | lost=0;NOERROR=25415;interrupted_line_omitted | pair=4;order=9;completed=25415;histogram_n=25415;official printed bucket bounds |
| 3152 | cohort | 0 | nginx-neighbour | control | 37031.06 | 0.792 | 2.94 | connect=0;read=0;write=0;timeout=0;http_status=0 | pair=4;order=9;wrk percentiles |
| 3152 | cohort | 0 | bind | candidate | 9419.631915 | [0.012, 0.012] | [0.768, 0.783] | lost=0;NOERROR=282592;interrupted_line_omitted | pair=4;order=10;completed=282592;histogram_n=282592;official printed bucket bounds |
| 3152 | cohort | 0 | nginx-neighbour | candidate | 33209.53 | 0.84 | 4.36 | connect=0;read=0;write=0;timeout=0;http_status=0 | pair=4;order=10;wrk percentiles |
(21 rows listed; 2 rows with returncode 0 and no measured value are in the CSV)

Verified-tier cohort:

| job | pair | arm | primary_rate | primary_p50_ms | primary_p99_ms | failures | peer_rate | peer_p99_ms | host_load1_max | vcpu_runqueue_wait_ms | tiers_verified_trusted | integrity_mismatches | remaining_socket_entries | execution_error |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 3283 | 0 | candidate | 8193.101956 | 0.016 | 0.9430000000000001 |  | 34100.81 | 3.83 | 10.58 | 655.01427 | 2/0 | 0 | 0 |  |
| 3283 | 0 | control | 469.530688 | 0.13899999999999998 | 2.047 |  | 39468.44 | 2.71 | 8.02 | 63.68612 |  | 0 | 0 |  |
| 3283 | 1 | candidate | 8511.976019 | 0.01 | 0.8310000000000001 |  | 31417.11 | 53.22 | 18.59 | 6639.81974 | 2/0 | 0 | 0 |  |
| 3283 | 1 | control | 364.66364 | 0.14300000000000002 | 2.431 |  | 37802.26 | 4.4 | 25.59 | 1460.53307 |  | 0 | 0 |  |
| 3283 | 2 | candidate | 10478.427 | 0.011 | 0.767 |  | 34866.23 | 4.01 | 12.46 | 20.21247 | 2/0 | 0 | 0 |  |
| 3283 | 2 | control | 883.456772 | 0.191 | 2.2390000000000003 |  | 37039.88 | 3.31 | 24.24 | 665.722809 |  | 0 | 0 |  |
| 3283 | 3 | candidate | 9060.029219 | 0.013 | 0.9430000000000001 |  | 32149.7 | 4.5 | 8.61 | 27.2874 | 2/0 | 0 | 0 |  |
| 3283 | 3 | control | 725.110594 | 0.203 | 2.2390000000000003 |  | 38684.64 | 2.84 | 7.33 | 19.7477 |  | 0 | 0 |  |
| 3283 | 4 | candidate | 8963.946264 | 0.008 | 2.559 |  | 19563.98 | 25.62 | 8.1 | 42909.026317 | 2/0 | 0 | 0 |  |
| 3283 | 4 | control | 641.489156 | 0.207 | 2.175 |  | 37661.98 | 3.84 | 5.99 | 1450.06035 |  | 0 | 0 |  |
(10 rows)

**Records.** [analysis](../../experiments/usecases/uc1-specialized/bind-tcp-20261201/analysis.md), [results.csv](../../experiments/usecases/uc1-specialized/bind-tcp-20261201/results.csv), [verified-cohort.csv](../../experiments/usecases/uc1-specialized/bind-tcp-20261201/verified-cohort.csv), [config.json](../../experiments/usecases/uc1-specialized/bind-tcp-20261201/config.json).

**Reproduce.** `python3 tools/eval/workloads/nginx.py --tree <T> --package <T>/raw/dns-tcp-20261130/component/package --out <T>/raw/bind-tcp-20261201/preflight --server bind --preflight` (T is `/workspaces/store/trees/edit-loop-native`); `--cohort` for the five pairs.

### C9. DNS fast path: baseline and connection-visibility cohorts (12-01)

**Problem.** The cohorts of C7 and C8 ran DNSperf with 4 connections beside a concurrent wrk load in the guest; the question recorded for these jobs is how Native and Native plus component behave with 16 connections and no concurrent load.

**Change and scope.** The same component package; a later change to connection visibility (code in the commits named in the record) is measured in jobs 3369 and 3370.

**Setup.** Guest 4 vCPUs, 2048 MiB, host CPUs 0-3; DNSperf in the guest, loopback TCP 5353, one A record; Unbound 4 threads, BIND 4 workers.

Host dry run of client concurrency:

| DNSperf options | q/s | lost | mean latency (ms) | client CPU user+sys (s) |
|---|---:|---:|---:|---:|
| -T4 -c4 -q4 | 28,128 | 0 | 0.091 | 1.13+6.42 |
| -T4 -c16 -q16 | 75,174 | 0 | 0.127 | 1.51+10.51 |
| -T4 -c64 -q64 | 39,551 | 13 | 1.213 | 5.79+21.28 (ran 10 s) |
| -T4 -c256 -q256 | 237 | 8 | 840.9 | 7.84+23.56 (ran 8.9 s) |
| -T8 -c64 -q64 | 158,476 | 24 | 0.191 | 2.59+19.71 |
| -T4 -c64 -q256 | 104,217 | 44 | 1.080 | 3.48+21.38 |
| -T4 -c4 -q4 (repeat) | 32,589 | 0 | 0.079 | 1.10+6.42 |

Corrected cohort, Unbound, job 3302:

| Pair | Arm | q/s | p50 | p99 | Lost | Client CPU | Load1 | vCPU wait | Fast share | Conn. | Idle jiffies |
|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|
|0|control|22,020.53|0.155|0.687|0|2.2+28.6|5.65|226 ms|0|16|6,515|
|0|candidate|4,899.34|0.006|0.099|1|2.1+5.6|4.98|1,175 ms|1.000|29|13,150|
|1|candidate|19,413.44|0.019|0.391|2|3.4+22.6|6.21|1,095 ms|0.851|34|11,063|
|1|control|21,617.56|0.139|0.575|0|2.0+26.5|5.29|158 ms|0|16|6,900|
|2|control|21,705.20|0.147|0.655|0|2.0+27.2|4.61|96 ms|0|16|6,791|
|2|candidate|18,069.62|0.019|0.143|3|3.2+20.7|4.30|810 ms|0.9998|33|11,506|
|3|candidate|7,601.94|0.011|0.135|1|0.7+5.3|4.24|2,864 ms|0.998|31|11,212|
|3|control|10,013.24|0.203|4.607|0|1.3+16.3|6.17|27,783 ms|0|16|7,427|
|4|control|10,253.99|0.207|4.735|0|1.3+16.9|9.65|27,203 ms|0|16|7,284|
|4|candidate|3,352.25|0.006|0.163|2|0.4+2.1|10.85|8,356 ms|0.999|30|11,126|

Corrected cohort, BIND, job 3303:

| Pair | Arm | q/s | p50 | p99 | Lost | Client CPU | Load1 | vCPU wait | Fast share | Conn. | Idle jiffies |
|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|
|0|control|8,462.99|0.239|4.991|0|1.4+13.3|11.12|34,615 ms|0|16|7,209|
|0|candidate|5,235.92|0.007|1.535|2|3.2+10.7|10.97|17,270 ms|0.9994|32|11,598|
|1|candidate|3,794.55|0.008|1.375|0|0.4+2.8|9.98|10,745 ms|1.000|16|10,980|
|1|control|8,395.94|0.207|4.351|0|1.2+11.8|10.81|33,039 ms|0|16|7,432|
|2|control|18,013.86|0.167|3.583|0|1.8+18.8|11.95|17,461 ms|0|16|6,653|
|2|candidate|9,190.12|0.012|0.123|2|2.4+10.9|10.83|4,332 ms|1.000|29|12,440|
|3|candidate|4,292.30|0.005|0.151|2|2.1+4.9|9.11|2,785 ms|0.995|29|13,131|
|3|control|26,083.45|0.163|0.815|0|2.5+27.0|6.99|269 ms|0|16|5,745|
|4|control|24,906.96|0.163|0.767|0|2.5+28.0|7.79|243 ms|0|16|5,642|
|4|candidate|9,324.97|0.012|0.119|0|0.9+6.8|8.18|1,018 ms|1.000|16|11,094|

Diagnostic runs:

| Job | Service | Arm | Window | q/s | Lost | Conn. attempts | Fast share | Guest idle jiffies | Option |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| 3360 | Unbound | candidate | 20 s | 3,774 | 0 | 16 | 1.000 | 7,469 | `--trace poll` |
| 3361 | Unbound | control | 20 s | 14,622 | 0 | 16 | 0 | 4,683 | `--trace poll` |
| 3362 | Unbound | candidate | 20 s | 196,992 | 2 | 21 | 1.000 | 1,251 | `--trace reset --batch` (TCP OutRsts 1, EstabResets 1, TCPLossProbes 1) |
| 3364 | BIND | candidate | 40 s | 10,403 | 0 | 32 | 0.716 | 13,466 | `--trace reset` (OutRsts 1) |

Correctness checks (package of job 3365):

| Job | Service | Window | q/s | Sent | Lost | Mismatches | Conn. attempts | Fast share | Reply bytes before/after window vs service's own | Tiers verified/trusted/native | Loaded programs verified/trusted |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|---|
| 3366 | Unbound | 30 s | 19,433 | 583,252 | 0 | 0 | 18 | 0.6795 | equal / equal | 2/0/0 | 0/2 |
| 3367 | BIND | 40 s | 23,852 | 955,072 | 0 | 0 | 16 | 0.6049 | equal / equal | 2/0/0 | 0/2 |
| 3368 | Unbound | 20 s | 22,900 | 458,706 | 0 | 0 | 16 | 0.8876 | equal / equal | 2/0/0 | 0/2 |

Cohorts with the changed component, Unbound job 3369 and BIND job 3370:

| Pair | Arm | q/s | p50 | p99 | Lost | Client CPU | Load1 | vCPU wait | Fast share | Conn. | Idle jiffies |
|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|
|0|candidate|14,062.04|0.043|2.495|0|1.7+15.8|7.45|11,361 ms|0.8158|16|9,463|
|0|control|11,326.19|0.243|3.135|0|1.6+19.7|6.75|18,411 ms|0|16|8,072|
|1|candidate|17,635.59|0.043|2.015|0|2.1+21.2|7.19|9,112 ms|0.8117|16|9,054|
|1|control|14,315.48|0.187|2.879|0|1.7+21.8|9.33|13,197 ms|0|16|7,569|
|2|candidate|14,412.43|0.059|1.471|0|1.9+19.0|11.89|11,879 ms|0.7535|16|9,168|
|2|control|13,244.47|0.171|2.239|0|1.5+19.2|10.59|13,994 ms|0|16|8,101|
|3|candidate|14,732.63|0.048|1.343|0|1.7+17.6|9.41|10,448 ms|0.761|16|9,378|
|3|control|12,840.37|0.183|2.367|0|1.3+18.4|8.45|12,921 ms|0|16|8,162|
|4|candidate|16,683.42|0.065|1.599|0|2.0+22.2|7.70|13,047 ms|0.6831|16|8,956|
|4|control|13,124.68|0.195|1.983|0|1.5+20.5|7.30|14,193 ms|0|16|8,034|

| Pair | Arm | q/s | p50 | p99 | Lost | Client CPU | Load1 | vCPU wait | Fast share | Conn. | Idle jiffies |
|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|
|0|candidate|14,272.83|0.020|1.247|0|1.7+13.3|6.88|9,470 ms|0.832|16|9,962|
|0|control|14,319.69|0.207|2.879|0|1.7+19.8|7.58|16,269 ms|0|16|7,127|
|1|candidate|15,686.60|0.055|2.623|0|2.2+17.9|9.33|16,625 ms|0.7094|16|8,850|
|1|control|11,883.93|0.227|3.199|0|1.7+18.0|9.46|18,083 ms|0|16|7,741|
|2|candidate|16,839.90|0.089|2.239|0|2.0+21.3|9.91|12,643 ms|0.5898|16|8,187|
|2|control|13,791.73|0.211|3.007|0|1.9+19.7|11.89|15,621 ms|0|16|7,331|
|3|candidate|15,356.15|0.091|2.751|0|2.0+21.1|8.45|16,403 ms|0.6247|16|8,427|
|3|control|10,954.13|0.223|2.623|0|1.6+17.2|7.37|17,532 ms|0|16|7,872|
|4|candidate|28,055.20|0.062|0.559|0|2.6+29.8|8.61|426 ms|0.6436|16|7,585|
|4|control|11,590.38|0.251|3.135|0|1.8+17.4|7.70|16,294 ms|0|16|7,612|

Re-check of the fast paths (Apache, Unbound, BIND and others), arms, pairs and connection sweep:

| service | condition | pair | arm | connections | peer | rps | p50_ms | p99_ms | errors | client_cpu_s | guest_idle_fraction | host_load1_max | host_vcpu_wait_ms | peer_rps | fast_path_share |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| apache | cohort | 0 | control | 16 | False | 16884.23 | 0.837 | 4.76 | 0 | 13.507458 | 0.10403947478464498 | 9.54 | 530.71147 |  | 0.0 |
| apache | cohort | 0 | candidate | 16 | False | 142823.25 | 0.041 | 12.7 | 0 | 119.041669 | 0.001205347359193513 | 13.24 | 46482.556003 |  | 1.0000025590756805 |
| apache | cohort | 1 | candidate | 16 | False | 171148.51 | 0.041 | 8.62 | 0 | 118.59997100000001 | 0.002192326856003986 | 11.92 | 30273.784456 |  | 1.0000029128990744 |
| apache | cohort | 1 | control | 16 | False | 15328.96 | 0.88 | 12.03 | 0 | 14.291153 | 0.09894628630172192 | 13.99 | 6082.359109 |  | 0.0 |
| apache | cohort | 2 | control | 16 | False | 15640.62 | 0.89 | 5.6 | 0 | 13.682476 | 0.11113886113886114 | 14.66 | 152.4594 |  | 0.0 |
| apache | cohort | 2 | candidate | 16 | False | 243895.05 | 0.037 | 0.28500000000000003 | 0 | 118.992208 | 0.0024056408129406884 | 11.76 | 29.67133 |  | 1.0000013621790178 |
| apache | cohort | 3 | candidate | 16 | False | 238411.47 | 0.037 | 0.47900000000000004 | 0 | 119.04109199999999 | 0.0024160626510039158 | 19.06 | 623.98381 |  | 1.0000022295559128 |
| apache | cohort | 3 | control | 16 | False | 13368.79 | 1.03 | 6.62 | 0 | 11.588191 | 0.16275931860347445 | 22.68 | 3020.405569 |  | 0.0 |
| apache | cohort | 4 | control | 16 | False | 8872.26 | 1.48 | 15.57 | 0 | 9.806175999999999 | 0.255 | 25.71 | 46606.876152 |  | 0.0 |
| apache | cohort | 4 | candidate | 16 | False | 132528.01 | 0.039 | 9.04 | 0 | 118.592764 | 0.0022670325736785586 | 26.22 | 55984.846456 |  | 1.0000032644123806 |
| apache | peer | 0 | control | 32 | True | 5107.76 | 5.55 | 73.82 | 0 | 7.658989 | 0.04341317365269461 | 9.74 | 54344.564064 | 8043.31 | 0.0 |
| apache | peer | 0 | candidate | 32 | True | 50396.7 | 0.081 | 24.47 | 0 | 50.913813 | 0.0038211692777990066 | 11.9 | 57024.731163 | 10347.21 | 1.0000125358095295 |
| memcached | cohort | 0 | control | 256 | False | 62749.57 | 2.319 | 23.679 | 0 | 72.996658 | 0.07191513121161362 | 23.45 | 56665.67488 |  | 0.0 |
| memcached | cohort | 0 | candidate | 256 | False | 133310.47 | 1.039 | 12.351 | 0 | 119.70448400000001 | 0.05531868372143872 | 17.18 | 49255.37503 |  | 1.0 |
| memcached | cohort | 1 | candidate | 256 | False | 133904.88 | 1.071 | 10.879 | 0 | 119.658084 | 0.07997737556561085 | 18.36 | 40840.78271 |  | 1.0 |
| memcached | cohort | 1 | control | 256 | False | 84007.77 | 1.775 | 19.455 | 0 | 73.528036 | 0.056568392540889675 | 17.17 | 34959.897612 |  | 0.0 |
| memcached | cohort | 2 | control | 256 | False | 136951.43 | 1.695 | 5.055 | 0 | 72.192404 | 0.05671711655484475 | 16.11 | 34.31091 |  | 0.0 |
| memcached | cohort | 2 | candidate | 256 | False | 211934.81 | 0.919 | 5.535 | 0 | 119.04408 | 0.041098241098241096 | 5.06 | 9553.14119 |  | 1.0 |
| memcached | cohort | 3 | candidate | 256 | False | 157232.92 | 1.103 | 8.255 | 0 | 121.89928699999999 | 0.11152248510023478 | 8.45 | 35460.582347 |  | 1.0 |
| memcached | cohort | 3 | control | 256 | False | 73439.73 | 2.015 | 22.655 | 0 | 74.014025 | 0.0897597977243995 | 9.31 | 32148.711206 |  | 0.0 |
| memcached | cohort | 4 | control | 256 | False | 91739.49 | 1.959 | 13.311 | 0 | 76.415947 | 0.11275446614042377 | 10.38 | 29372.990498 |  | 0.0 |
| memcached | cohort | 4 | candidate | 256 | False | 117699.74 | 1.263 | 11.455 | 0 | 119.820999 | 0.04905736874113116 | 12.27 | 33805.830882 |  | 1.0 |
| memcached | peer | 0 | control | 32 | True | 49068.98 | 0.455 | 2.943 | 0 | 41.126372999999994 | 0.001498252039287498 | 8.5 | 21.30232 | 20494.16 | 0.0 |
| memcached | peer | 0 | candidate | 32 | True | 104797.46 | 0.119 | 2.591 | 0 | 51.949763 | 0.0005812022583859183 | 8.28 | 25.08728 | 22541.88 | 1.0 |
| redis | cohort | 0 | control | 256 | False | 53154.73 | 4.095 | 9.967 | 0 | 18.581653 | 0.06256585879873551 | 9.9 | 61.96427 |  |  |
| redis | cohort | 0 | candidate | 256 | False | 120452.9 | 0.855 | 3.975 | 0 | 29.644078999999998 | 0.12141280353200883 | 9.89 | 32.79124 |  | 1.0 |
| redis | cohort | 1 | candidate | 256 | False | 88183.42 | 1.063 | 6.223 | 0 | 38.413803 | 0.14986376021798364 | 24.63 | 13105.105359 |  | 1.0 |
| redis | cohort | 1 | control | 256 | False | 54635.86 | 4.135 | 8.823 | 0 | 18.276243 | 0.06320907617504051 | 22.1 | 18.53427 |  |  |
| redis | cohort | 2 | control | 256 | False | 53885.12 | 4.215 | 8.759 | 0 | 18.984401 | 0.06389479277364506 | 22.83 | 22.98414 |  |  |
| redis | cohort | 2 | candidate | 256 | False | 116441.54 | 0.999 | 3.743 | 0 | 31.59868 | 0.1021566401816118 | 21.89 | 8.24457 |  | 1.0 |
| redis | cohort | 3 | candidate | 256 | False | 113147.77 | 1.055 | 3.103 | 0 | 32.421467 | 0.09490676315057055 | 21.67 | 346.78987 |  | 1.0 |
| redis | cohort | 3 | control | 256 | False | 52457.64 | 4.175 | 12.543 | 0 | 18.435438 | 0.06472491909385113 | 19.06 | 1606.8134 |  |  |
| redis | cohort | 4 | control | 256 | False | 54611.98 | 4.151 | 8.615 | 0 | 18.496408 | 0.06624563289438323 | 17.27 | 45.65991 |  |  |
| redis | cohort | 4 | candidate | 256 | False | 124502.0 | 0.999 | 2.431 | 0 | 29.363502 | 0.10480480480480481 | 18.24 | 6.42239 |  | 1.0 |
| redis | before | 0 | control | 32 | False | 33566.06 | 0.767 | 2.863 | 0 | 22.189608999999997 | 0.055174146014735435 | 9.33 | 106.95822 |  |  |
| redis | before | 0 | candidate | 32 | False | 85019.55 | 0.151 | 0.663 | 0 | 34.579401000000004 | 0.2736886632825719 | 10.58 | 22.32014 |  | 1.0 |
| haproxy | cohort | 0 | control | 512 | False | 27688.16 | 16.91 | 73.6 | 0 | 19.283565 | 0.006485455412494039 | 20.28 | 18565.017748 |  |  |
| haproxy | cohort | 0 | candidate | 512 | False | 18876.95 | 24.12 | 82.99 | 0 | 27.271371 | 0.005249562536455295 | 24.85 | 698.5219 |  |  |
| haproxy | cohort | 1 | candidate | 512 | False | 16791.69 | 27.99 | 128.28 | 0 | 27.741173 | 0.00416489587760306 | 29.57 | 2646.431999 |  |  |
| haproxy | cohort | 1 | control | 512 | False | 36245.81 | 13.31 | 54.22 | 0 | 18.1745 | 0.004699958036088963 | 26.28 | 515.73076 |  |  |
| haproxy | peer | 0 | control | 32 | True | 16764.63 | 1.69 | 12.24 | 0 | 10.923639999999999 | 0.004745649820997419 | 12.3 | 23.4606 | 18012.62 |  |
| haproxy | peer | 0 | candidate | 32 | True | 10629.22 | 2.82 | 10.97 | 0 | 15.51758 | 0.0009142287234042553 | 13.14 | 22.48197 | 17252.1 |  |
(42 rows)

| service | condition | pair | control_rps | candidate_rps | ratio |
|---|---|---|---|---|---|
| apache | cohort | 0 | 16884.23 | 142823.25 | 8.458973254924862 |
| apache | cohort | 1 | 15328.96 | 171148.51 | 11.165043812496087 |
| apache | cohort | 2 | 15640.62 | 243895.05 | 15.59369449548675 |
| apache | cohort | 3 | 13368.79 | 238411.47 | 17.833436683499404 |
| apache | cohort | 4 | 8872.26 | 132528.01 | 14.937345163464553 |
| apache | peer | 0 | 5107.76 | 50396.7 | 9.866693031779096 |
| memcached | cohort | 0 | 62749.57 | 133310.47 | 2.124484199652683 |
| memcached | cohort | 1 | 84007.77 | 133904.88 | 1.5939582731454482 |
| memcached | cohort | 2 | 136951.43 | 211934.81 | 1.547518050742515 |
| memcached | cohort | 3 | 73439.73 | 157232.92 | 2.1409790041439427 |
| memcached | cohort | 4 | 91739.49 | 117699.74 | 1.2829779193235105 |
| memcached | peer | 0 | 49068.98 | 104797.46 | 2.135717106815752 |
| redis | cohort | 0 | 53154.73 | 120452.9 | 2.2660805538848563 |
| redis | cohort | 1 | 54635.86 | 88183.42 | 1.614020901290837 |
| redis | cohort | 2 | 53885.12 | 116441.54 | 2.160921976233884 |
| redis | cohort | 3 | 52457.64 | 113147.77 | 2.156935958232204 |
| redis | cohort | 4 | 54611.98 | 124502.0 | 2.279756200013257 |
| redis | before | 0 | 33566.06 | 85019.55 | 2.5329022828416563 |
| haproxy | cohort | 0 | 27688.16 | 18876.95 | 0.6817697528474265 |
| haproxy | cohort | 1 | 36245.81 | 16791.69 | 0.46327258240331776 |
| haproxy | peer | 0 | 16764.63 | 10629.22 | 0.6340265189270505 |
(21 rows)

| service | connections | rps_pass0 | rps_pass1 | p50_ms | p99_ms | client_cpu_s | guest_idle_fraction | errors |
|---|---|---|---|---|---|---|---|---|
| apache | 16 | 19489.05 | 17445.66 | 0.754 | 4.675 | 4.406274 | 0.10380407320969545 | 0 |
| apache | 32 | 16003.13 | 18134.04 | 1.5499999999999998 | 14.18 | 4.120984999999999 | 0.0627964203306669 | 0 |
| apache | 64 | 17166.19 | 4693.05 | 6.965 | 157.335 | 3.159249 | 0.08330982477283208 | 0 |
| apache | 128 | 16601.32 | 6224.52 | 12.93 | 149.565 | 3.1796435 | 0.06488808156568615 | 1 |
| apache | 256 | 17403.27 | 7359.96 | 21.095 | 180.525 | 3.4804174999999997 | 0.04420168997520934 | 2 |
| apache | 512 | 12527.49 | 4901.21 | 40.375 | 310.5 | 5.1744975 | 0.033767931778863086 | 2 |
| memcached | 16 | 70612.05 | 69124.65 | 0.199 | 0.7949999999999999 | 29.5771545 | 0.005350774288806222 | 0 |
| memcached | 32 | 88301.98 | 90744.76 | 0.307 | 1.275 | 28.556637 | 0.04961425860128639 | 0 |
| memcached | 64 | 114402.96 | 104509.73 | 0.483 | 2.303 | 27.633202500000003 | 0.047568271841428866 | 0 |
| memcached | 128 | 125995.17 | 116198.07 | 0.923 | 3.303 | 26.274755499999998 | 0.05897895735096921 | 0 |
| memcached | 256 | 121924.1 | 136098.32 | 1.815 | 5.183 | 24.514919 | 0.1213507292862685 | 0 |
| memcached | 512 | 118727.88 | 143676.22 | 3.447 | 14.335 | 24.778637500000002 | 0.13409111561486312 | 0 |
| redis | 16 | 27238.06 | 29970.03 | 0.451 | 2.347 | 6.531594499999999 | 0.06469270457537336 | 0 |
| redis | 32 | 34230.95 | 32369.45 | 0.775 | 2.775 | 6.9306744999999985 | 0.056118852501890734 | 0 |
| redis | 64 | 41293.88 | 41276.83 | 1.315 | 3.567 | 5.6294345 | 0.05415212855044086 | 0 |
| redis | 128 | 44352.45 | 44300.06 | 2.383 | 5.659000000000001 | 7.013693000000002 | 0.04106277563240195 | 0 |
| redis | 256 | 54328.14 | 47831.63 | 4.395 | 9.343 | 5.7792245000000015 | 0.08009046882000594 | 0 |
| redis | 512 | 49809.07 | 49767.75 | 8.607 | 17.991 | 6.0770515000000005 | 0.11609740948859773 | 0 |
| haproxy | 16 | 10213.32 | 25742.91 | 0.8245 | 11.135 | 5.102797 | 0.19492585267758472 | 0 |
| haproxy | 32 | 12388.17 | 31194.86 | 1.4 | 12.815 | 5.7060515 | 0.07813011057465474 | 0 |
| haproxy | 64 | 13839.18 | 34362.81 | 3.195 | 16.165 | 6.035385 | 0.021975214520539035 | 0 |
| haproxy | 128 | 14279.0 | 37257.53 | 5.4 | 26.765 | 6.1938925000000005 | 0.014170224322974363 | 0 |
| haproxy | 256 | 17593.85 | 41503.28 | 9.29 | 36.955 | 6.417353 | 0.01069905016599041 | 0 |
| haproxy | 512 | 34269.24 | 40334.91 | 12.9 | 144.995 | 6.0705485 | 0.005723756903260769 | 0 |
(24 rows)

**Records.** [dns-baseline-20261201.md](../../experiments/usecases/uc1-specialized/dns-baseline-20261201.md), [dns-heartbeat-20261201.md](../../experiments/usecases/uc1-specialized/dns-heartbeat-20261201.md), [dns-stall-20261201/stall_trace.py](../../experiments/usecases/uc1-specialized/dns-stall-20261201/stall_trace.py), [fastpath-recheck-20261201](../../experiments/usecases/uc1-specialized/fastpath-recheck-20261201/) (`arms.csv`, `pairs.csv`, `sweep.csv`, `summarize.py`), [release-examples-fastpath-20261201](../../experiments/release-examples-fastpath-20261201/analysis.md).

**Reproduce.** Code commit named in the record: `7a1c57e6aa` (`--trace poll|reset`, `--batch`). Drivers: `tools/eval/workloads/nginx.py` (options as in C7), `dns-stall-20261201/stall_trace.py`, `fastpath-recheck-20261201/summarize.py`; the example run is `run.py` of job 3297 (see `dns-baseline-20261201.md`).

### C10. HAProxy TCP forwarding through SOCKMAP

**Problem.** HAProxy relays each byte of a raw TCP connection through user space (recv then send); a stock kernel offers SOCKMAP, but a service cannot opt into it without changing HAProxy.

**Change and scope.** A component from frozen `net/ipv4/tcp.c` (`tcp_recvmsg`, `tcp_sendmsg`, `tcp_close`, `tcp_bpf_recvmsg_parser`) bound to the haproxy cgroup; it records the front-side read, matches the backend send and hands the steady relay to SOCKMAP.

**Setup.** Guest 4 vCPUs, 2 GiB, host CPUs 0-3; HAProxy 2.8.30, raw TCP 8080 to a 4096-byte nginx backend on 18080, root nginx peer on 8081; wrk 4 threads, 32 connections, 30 s; five alternating pairs.

| job | stage | returncode | application | arm | throughput | p50_ms | p99_ms | failures | note |
|---|---|---|---|---|---|---|---|---|---|
| 3129 | finite-native-control | 1 | haproxy | control |  |  |  | startup_exit=1;query_metrics_unknown | 15.940010s;startup libgcc_s.so.1 missing;no metrics/publication;raw preflight-control retained |
| 3130 | finite-native-control | 0 | haproxy | control | 3474.73 | 6.44 | 76.96 | socket=0;http=0 | 1s diagnostic only;40byte comparisons/41responses/32simultaneous streams;0mismatch/errors;no component |
| 3130 | finite-native-control | 0 | nginx-peer | control | 13313.53 | 1.51 | 72.56 | socket=0;http=0 | 1s diagnostic only;40byte comparisons/41responses/32simultaneous streams;0mismatch/errors;no component |
| 3141 | finite-candidate | 0 | haproxy | candidate | 9172.65 | 3.25 | 7.53 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | 1s diagnostic;3trusted roots+1ordinary verified verdict;40byte comparisons0mismatch;no speedup inference |
| 3141 | finite-candidate | 0 | nginx-peer | candidate | 19609.56 | 1.45 | 6.16 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | 1s diagnostic;3trusted roots+1ordinary verified verdict;40byte comparisons0mismatch;no speedup inference |
| 3145 | cohort | 0 | haproxy | 0-control | 15933.46 | 1.79 | 441.91 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | official completed requests=478523;all arms retained;not lossless-proxy evidence |
| 3145 | cohort | 0 | nginx-peer | 0-control | 16897.46 | 1.73 | 385.99 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | official completed requests=507490;all arms retained;not lossless-proxy evidence |
| 3145 | cohort | 1 | haproxy | 0-candidate | 10054.07 | 2.96 | 7.94 | {"connect":0,"read":142,"write":0,"timeout":0,"http_status":0} | official completed requests=302462;all arms retained;not lossless-proxy evidence |
| 3145 | cohort | 1 | nginx-peer | 0-candidate | 15360.23 | 2.01 | 7.33 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | official completed requests=461495;all arms retained;not lossless-proxy evidence |
| 3145 | cohort | 1 | haproxy | 1-candidate | 9750.27 | 3.08 | 10.32 | {"connect":0,"read":124,"write":0,"timeout":0,"http_status":0} | official completed requests=293360;all arms retained;not lossless-proxy evidence |
| 3145 | cohort | 1 | nginx-peer | 1-candidate | 15169.6 | 2.05 | 7.95 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | official completed requests=455873;all arms retained;not lossless-proxy evidence |
| 3145 | cohort | 0 | haproxy | 1-control | 15949.56 | 1.84 | 7.43 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | official completed requests=479199;all arms retained;not lossless-proxy evidence |
| 3145 | cohort | 0 | nginx-peer | 1-control | 17123.07 | 1.75 | 8.11 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | official completed requests=514235;all arms retained;not lossless-proxy evidence |
| 3145 | cohort | 0 | haproxy | 2-control | 15682.84 | 1.88 | 6.34 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | official completed requests=471502;all arms retained;not lossless-proxy evidence |
| 3145 | cohort | 0 | nginx-peer | 2-control | 16692.43 | 1.83 | 6.85 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | official completed requests=501926;all arms retained;not lossless-proxy evidence |
| 3145 | cohort | 1 | haproxy | 2-candidate | 8190.5 | 3.36 | 19.38 | {"connect":0,"read":105,"write":0,"timeout":0,"http_status":0} | official completed requests=246543;all arms retained;not lossless-proxy evidence |
| 3145 | cohort | 1 | nginx-peer | 2-candidate | 12238.85 | 2.25 | 17.25 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | official completed requests=368311;all arms retained;not lossless-proxy evidence |
| 3145 | cohort | 1 | haproxy | 3-candidate | 8066.34 | 3.18 | 33.38 | {"connect":0,"read":91,"write":0,"timeout":0,"http_status":0} | official completed requests=242310;all arms retained;not lossless-proxy evidence |
| 3145 | cohort | 1 | nginx-peer | 3-candidate | 11198.81 | 2.36 | 30.05 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | official completed requests=336623;all arms retained;not lossless-proxy evidence |
| 3145 | cohort | 0 | haproxy | 3-control | 13329.28 | 2.0 | 21.66 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | official completed requests=401112;all arms retained;not lossless-proxy evidence |
| 3145 | cohort | 0 | nginx-peer | 3-control | 16131.88 | 1.77 | 16.51 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | official completed requests=484688;all arms retained;not lossless-proxy evidence |
| 3145 | cohort | 0 | haproxy | 4-control | 11065.62 | 2.24 | 32.08 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | official completed requests=332676;all arms retained;not lossless-proxy evidence |
| 3145 | cohort | 0 | nginx-peer | 4-control | 12641.75 | 2.15 | 31.44 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | official completed requests=380222;all arms retained;not lossless-proxy evidence |
| 3145 | cohort | 1 | haproxy | 4-candidate | 10049.62 | 3.03 | 7.58 | {"connect":0,"read":145,"write":0,"timeout":0,"http_status":0} | official completed requests=302006;all arms retained;not lossless-proxy evidence |
| 3145 | cohort | 1 | nginx-peer | 4-candidate | 16602.19 | 1.85 | 6.65 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | official completed requests=498750;all arms retained;not lossless-proxy evidence |
| 3168 | repair-finite-candidate | 0 | haproxy | candidate | 10613.39 | 2.76 | 6.24 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | 1s diagnostic;8000persistent responses+40original checks byteequal;8cleanEOF;54controlskbs/direction;not speedup |
| 3168 | repair-finite-candidate | 0 | nginx-peer | candidate | 18385.89 | 1.42 | 8.78 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | 1s diagnostic;8000persistent responses+40original checks byteequal;8cleanEOF;54controlskbs/direction;not speedup |
| 3170 | repair-cohort | 0 | haproxy | 0-control | 16437.73 | 1.78 | 6.96 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | zero-control fix106ad24def;all arms retained;primary completed=494130;read-error goal not met |
| 3170 | repair-cohort | 0 | nginx-peer | 0-control | 17425.28 | 1.74 | 7.45 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | zero-control fix106ad24def;all arms retained;primary completed=494130;read-error goal not met |
| 3170 | repair-cohort | 1 | haproxy | 0-candidate | 10393.5 | 2.9 | 7.36 | {"connect":0,"read":154,"write":0,"timeout":0,"http_status":0} | zero-control fix106ad24def;all arms retained;primary completed=312387;read-error goal not met |
| 3170 | repair-cohort | 1 | nginx-peer | 0-candidate | 16456.11 | 1.9 | 6.26 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | zero-control fix106ad24def;all arms retained;primary completed=312387;read-error goal not met |
| 3170 | repair-cohort | 1 | haproxy | 1-candidate | 10441.08 | 2.85 | 8.65 | {"connect":0,"read":152,"write":0,"timeout":0,"http_status":0} | zero-control fix106ad24def;all arms retained;primary completed=314111;read-error goal not met |
| 3170 | repair-cohort | 1 | nginx-peer | 1-candidate | 16849.32 | 1.8 | 7.2 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | zero-control fix106ad24def;all arms retained;primary completed=314111;read-error goal not met |
| 3170 | repair-cohort | 0 | haproxy | 1-control | 16235.32 | 1.77 | 496.94 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | zero-control fix106ad24def;all arms retained;primary completed=488102;read-error goal not met |
| 3170 | repair-cohort | 0 | nginx-peer | 1-control | 16884.01 | 1.8 | 183.92 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | zero-control fix106ad24def;all arms retained;primary completed=488102;read-error goal not met |
| 3170 | repair-cohort | 0 | haproxy | 2-control | 16701.15 | 1.73 | 6.71 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | zero-control fix106ad24def;all arms retained;primary completed=502706;read-error goal not met |
| 3170 | repair-cohort | 0 | nginx-peer | 2-control | 16669.22 | 1.83 | 7.17 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | zero-control fix106ad24def;all arms retained;primary completed=502706;read-error goal not met |
| 3170 | repair-cohort | 1 | haproxy | 2-candidate | 10363.62 | 2.9 | 7.19 | {"connect":0,"read":168,"write":0,"timeout":0,"http_status":0} | zero-control fix106ad24def;all arms retained;primary completed=311507;read-error goal not met |
| 3170 | repair-cohort | 1 | nginx-peer | 2-candidate | 15761.88 | 1.99 | 6.33 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | zero-control fix106ad24def;all arms retained;primary completed=311507;read-error goal not met |
| 3170 | repair-cohort | 1 | haproxy | 3-candidate | 10264.88 | 2.94 | 8.32 | {"connect":0,"read":160,"write":0,"timeout":0,"http_status":0} | zero-control fix106ad24def;all arms retained;primary completed=308773;read-error goal not met |
| 3170 | repair-cohort | 1 | nginx-peer | 3-candidate | 16200.0 | 1.9 | 6.45 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | zero-control fix106ad24def;all arms retained;primary completed=308773;read-error goal not met |
| 3170 | repair-cohort | 0 | haproxy | 3-control | 15766.73 | 1.86 | 10.69 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | zero-control fix106ad24def;all arms retained;primary completed=474511;read-error goal not met |
| 3170 | repair-cohort | 0 | nginx-peer | 3-control | 16243.07 | 1.88 | 7.75 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | zero-control fix106ad24def;all arms retained;primary completed=474511;read-error goal not met |
| 3170 | repair-cohort | 0 | haproxy | 4-control | 15900.8 | 1.85 | 7.29 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | zero-control fix106ad24def;all arms retained;primary completed=478021;read-error goal not met |
| 3170 | repair-cohort | 0 | nginx-peer | 4-control | 15973.16 | 1.9 | 7.62 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | zero-control fix106ad24def;all arms retained;primary completed=478021;read-error goal not met |
| 3170 | repair-cohort | 1 | haproxy | 4-candidate | 10582.17 | 2.82 | 7.89 | {"connect":0,"read":142,"write":0,"timeout":0,"http_status":0} | zero-control fix106ad24def;all arms retained;primary completed=318209;read-error goal not met |
| 3170 | repair-cohort | 1 | nginx-peer | 4-candidate | 16393.83 | 1.9 | 6.41 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | zero-control fix106ad24def;all arms retained;primary completed=318209;read-error goal not met |
| 3187 | eof-repair-preflight | 1 | haproxy | candidate |  |  |  | boundary_connections=4;wrk_read_events=unmeasured | trial1796093294538430162;--preflight not --cohort;31996/32000 byteequal responses;28/32 clean proxy EOF;138734516 complete-response bytes;metrics absent before wrk;3trusted/0verified source;publish/restore3/3 errors0;52.096739ms drain;raw haproxy-tcp-20261201-fin/preflight-eof |
| 3187 | eof-repair-preflight | 1 | nginx-peer | candidate |  |  |  | unmeasured | wrk not reached;req/s p50 p99 and socket/HTTP errors unavailable;do not infer zero |
| 3187 | eof-finite-connection | 1 | haproxy | candidate-3 |  |  |  | RuntimeError('EOF before HTTP status') | responses=999;bytes=4331664;request=1000;native_eof=True;proxy_eof=unrecorded;native_local=['127.0.0.1', 42516];proxy_local=['127.0.0.1', 39898] |
| 3187 | eof-finite-connection | 1 | haproxy | candidate-19 |  |  |  | RuntimeError('short HTTP body') | responses=999;bytes=4331664;request=1000;native_eof=True;proxy_eof=unrecorded;native_local=['127.0.0.1', 42628];proxy_local=['127.0.0.1', 39970] |
| 3187 | eof-finite-connection | 1 | haproxy | candidate-20 |  |  |  | RuntimeError('EOF before HTTP status') | responses=999;bytes=4331664;request=1000;native_eof=True;proxy_eof=unrecorded;native_local=['127.0.0.1', 42640];proxy_local=['127.0.0.1', 39908] |
| 3187 | eof-finite-connection | 1 | haproxy | candidate-31 |  |  |  | RuntimeError('EOF before HTTP status') | responses=999;bytes=4331664;request=1000;native_eof=True;proxy_eof=unrecorded;native_local=['127.0.0.1', 42766];proxy_local=['127.0.0.1', 39922] |
| 3226 | parser-eof-preflight | 0 | haproxy | candidate | 6209.98 | 4.87 | 43.64 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | 4s diagnostic only;32000/32000 byteequal;32/32 Native and proxy EOF;138751840 response bytes;4trusted/0verified source;publish/restore4/4 errors0;drain11.247450ms;no matched performance claim |
| 3226 | parser-eof-preflight | 0 | nginx-peer | candidate | 13124.03 | 1.92 | 38.05 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | 4s diagnostic only;32000/32000 byteequal;32/32 Native and proxy EOF;138751840 response bytes;4trusted/0verified source;publish/restore4/4 errors0;drain11.247450ms;no matched performance claim |
| 3230 | cohort-parser | 0 | haproxy | 0-candidate | 7484.96 | 3.35 | 123.64 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | cohort3230 EOF-parser repair;all arms retained;primary completed=225067;peer completed=268889;host load1 max 27.14;vcpu runqueue wait 40387 ms;entries 4/4 published/restored;trusted 4 verified 0;pub/restore err 0/0;refused 0;eof [226, 226];pending_eof [0, 70];residual_eof [0, 0];captured/promoted/refused 243/243/0;helper_errors [0, 0];drain 12.671ms |
| 3230 | cohort-parser | 0 | nginx-peer | 0-candidate | 8934.26 | 2.91 | 117.71 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | neighbour Native;completed=268889 |
| 3230 | cohort-parser | 0 | haproxy | 0-control | 4082.02 | 6.4 | 371.14 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | cohort3230 EOF-parser repair;all arms retained;primary completed=122696;peer completed=234813;host load1 max 26.67;vcpu runqueue wait 69496 ms |
| 3230 | cohort-parser | 0 | nginx-peer | 0-control | 7811.52 | 3.26 | 348.08 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | neighbour Native;completed=234813 |
| 3230 | cohort-parser | 0 | haproxy | 1-candidate | 7376.16 | 3.43 | 118.6 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | cohort3230 EOF-parser repair;all arms retained;primary completed=221906;peer completed=295374;host load1 max 27.27;vcpu runqueue wait 36256 ms;entries 4/4 published/restored;trusted 4 verified 0;pub/restore err 0/0;refused 0;eof [219, 219];pending_eof [0, 84];residual_eof [0, 0];captured/promoted/refused 242/242/0;helper_errors [0, 0];drain 5.747ms |
| 3230 | cohort-parser | 0 | nginx-peer | 1-candidate | 9817.33 | 2.71 | 115.35 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | neighbour Native;completed=295374 |
| 3230 | cohort-parser | 0 | haproxy | 1-control | 4359.58 | 5.95 | 251.11 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | cohort3230 EOF-parser repair;all arms retained;primary completed=131517;peer completed=244104;host load1 max 28.80;vcpu runqueue wait 62100 ms |
| 3230 | cohort-parser | 0 | nginx-peer | 1-control | 8110.23 | 2.89 | 258.76 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | neighbour Native;completed=244104 |
| 3230 | cohort-parser | 0 | haproxy | 2-candidate | 6696.65 | 3.71 | 141.45 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | cohort3230 EOF-parser repair;all arms retained;primary completed=201525;peer completed=312357;host load1 max 24.41;vcpu runqueue wait 50509 ms;entries 4/4 published/restored;trusted 4 verified 0;pub/restore err 0/0;refused 0;eof [190, 190];pending_eof [0, 73];residual_eof [0, 0];captured/promoted/refused 217/217/0;helper_errors [0, 0];drain 6.570ms |
| 3230 | cohort-parser | 0 | nginx-peer | 2-candidate | 10380.78 | 2.36 | 142.31 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | neighbour Native;completed=312357 |
| 3230 | cohort-parser | 0 | haproxy | 2-control | 4635.88 | 5.44 | 683.33 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | cohort3230 EOF-parser repair;all arms retained;primary completed=139413;peer completed=241599;host load1 max 30.35;vcpu runqueue wait 57157 ms |
| 3230 | cohort-parser | 0 | nginx-peer | 2-control | 8036.17 | 3.16 | 469.7 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | neighbour Native;completed=241599 |
| 3230 | cohort-parser | 0 | haproxy | 3-candidate | 6610.58 | 3.86 | 99.85 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | cohort3230 EOF-parser repair;all arms retained;primary completed=198748;peer completed=305797;host load1 max 26.51;vcpu runqueue wait 41457 ms;entries 4/4 published/restored;trusted 4 verified 0;pub/restore err 0/0;refused 0;eof [195, 194];pending_eof [0, 63];residual_eof [0, 0];captured/promoted/refused 214/214/0;helper_errors [0, 0];drain 70.104ms |
| 3230 | cohort-parser | 0 | nginx-peer | 3-candidate | 10159.31 | 2.49 | 99.9 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | neighbour Native;completed=305797 |
| 3230 | cohort-parser | 0 | haproxy | 3-control | 6028.75 | 4.35 | 150.13 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | cohort3230 EOF-parser repair;all arms retained;primary completed=181437;peer completed=315883;host load1 max 27.57;vcpu runqueue wait 51332 ms |
| 3230 | cohort-parser | 0 | nginx-peer | 3-control | 10494.31 | 2.22 | 128.65 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | neighbour Native;completed=315883 |
| 3230 | cohort-parser | 0 | haproxy | 4-candidate | 6255.7 | 3.92 | 142.0 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | cohort3230 EOF-parser repair;all arms retained;primary completed=188263;peer completed=267437;host load1 max 33.50;vcpu runqueue wait 42607 ms;entries 4/4 published/restored;trusted 4 verified 0;pub/restore err 0/0;refused 0;eof [180, 180];pending_eof [0, 59];residual_eof [0, 0];captured/promoted/refused 207/207/0;helper_errors [0, 0];drain 75.187ms |
| 3230 | cohort-parser | 0 | nginx-peer | 4-candidate | 8890.8 | 2.8 | 130.79 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | neighbour Native;completed=267437 |
| 3230 | cohort-parser | 0 | haproxy | 4-control | 5493.15 | 4.7 | 184.18 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | cohort3230 EOF-parser repair;all arms retained;primary completed=165275;peer completed=268504;host load1 max 30.15;vcpu runqueue wait 54461 ms |
| 3230 | cohort-parser | 0 | nginx-peer | 4-control | 8924.96 | 2.72 | 155.31 | {"connect":0,"read":0,"write":0,"timeout":0,"http_status":0} | neighbour Native;completed=268504 |
(75 rows listed; 63 rows with returncode 0 and no measured value are in the CSV)

Cohort after the fault fix:

| job | pair | arm | primary_rate | primary_p50_ms | primary_p99_ms | failures | peer_rate | host_load1_max | vcpu_runqueue_wait_ms | tiers_verified_trusted | execution_error |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 3304 | 0 | candidate | 8657.67 | 3.31 | 19.56 | {"connect": 0, "read": 0, "write": 0, "timeout": 0, "http_status": 0} | 13346.56 | 8.28 | 20173.067056 | 5/0 |  |
| 3304 | 0 | control | 9515.54 | 3.06 | 18.14 | {"connect": 0, "read": 0, "write": 0, "timeout": 0, "http_status": 0} | 11709.4 | 6.17 | 33002.139125 |  |  |
| 3304 | 1 | candidate | 8294.75 | 3.36 | 17.77 | {"connect": 0, "read": 0, "write": 0, "timeout": 0, "http_status": 0} | 12761.91 | 10.4 | 25403.229684 | 5/0 |  |
| 3304 | 1 | control | 16275.36 | 1.74 | 10.75 | {"connect": 0, "read": 0, "write": 0, "timeout": 0, "http_status": 0} | 15638.22 | 11.15 | 7354.421759 |  |  |
| 3304 | 2 | candidate |  |  |  | null |  |  |  |  |  |
| 3304 | 2 | control | 11040.1 | 2.52 | 15.89 | {"connect": 0, "read": 0, "write": 0, "timeout": 0, "http_status": 0} | 13018.45 | 11.12 | 30346.642093 |  |  |
| 3304 | 3 | candidate | 9011.46 | 3.13 | 18.12 | {"connect": 0, "read": 0, "write": 0, "timeout": 0, "http_status": 0} | 15541.6 | 10.97 | 14475.587155 | 5/0 |  |
| 3304 | 3 | control | 15116.38 | 1.93 | 9.95 | {"connect": 0, "read": 0, "write": 0, "timeout": 0, "http_status": 0} | 15880.5 | 9.92 | 7005.144247 |  |  |
| 3304 | 4 | candidate | 7723.2 | 3.79 | 17.22 | {"connect": 0, "read": 0, "write": 0, "timeout": 0, "http_status": 0} | 12036.33 | 11.95 | 31327.562838 | 5/0 |  |
| 3304 | 4 | control | 9401.25 | 3.12 | 15.86 | {"connect": 0, "read": 0, "write": 0, "timeout": 0, "http_status": 0} | 11496.72 | 10.81 | 33497.984419 |  |  |
(10 rows)

Verified-tier cohort:

| job | pair | arm | primary_rate | primary_p50_ms | primary_p99_ms | failures | peer_rate | peer_p99_ms | host_load1_max | vcpu_runqueue_wait_ms | tiers_verified_trusted | integrity_mismatches | remaining_socket_entries | execution_error |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 3292 | 0 | candidate | 9714.82 | 2.89 | 21.2 | {"connect": 0, "read": 0, "write": 0, "timeout": 0, "http_status": 0} | 15490.21 | 16.75 | 8.1 | 11036.96128 | 4/0 | 0 | 0 |  |
| 3292 | 0 | control | 9635.05 | 2.85 | 26.78 | {"connect": 0, "read": 0, "write": 0, "timeout": 0, "http_status": 0} | 13541.94 | 23.48 | 6.14 | 33731.760824 |  | 0 | 0 |  |
| 3292 | 1 | candidate |  |  |  |  |  |  |  |  |  |  |  |  |
| 3292 | 1 | control | 18320.59 | 1.6 | 4.96 | {"connect": 0, "read": 0, "write": 0, "timeout": 0, "http_status": 0} | 17495.55 | 6.83 | 6.59 | 21.96438 |  | 0 | 0 |  |
| 3292 | 2 | candidate | 10809.23 | 2.84 | 7.01 | {"connect": 0, "read": 0, "write": 0, "timeout": 0, "http_status": 0} | 17058.5 | 6.43 | 7.95 | 19.59503 | 4/0 | 0 | 0 |  |
| 3292 | 2 | control | 17994.14 | 1.63 | 4.91 | {"connect": 0, "read": 0, "write": 0, "timeout": 0, "http_status": 0} | 17098.47 | 6.68 | 7.94 | 26.84488 |  | 0 | 0 |  |
| 3292 | 3 | candidate | 10933.03 | 2.73 | 7.88 | {"connect": 0, "read": 0, "write": 0, "timeout": 0, "http_status": 0} | 17876.18 | 6.71 | 7.91 | 19.44203 | 4/0 | 0 | 0 |  |
| 3292 | 3 | control | 17694.41 | 1.65 | 6.1 | {"connect": 0, "read": 0, "write": 0, "timeout": 0, "http_status": 0} | 18433.69 | 6.68 | 7.13 | 20.67605 |  | 0 | 0 |  |
| 3292 | 4 | candidate | 10846.3 | 2.74 | 14.39 | {"connect": 0, "read": 0, "write": 0, "timeout": 0, "http_status": 0} | 17110.42 | 10.99 | 6.88 | 25.38174 | 4/0 | 0 | 0 |  |
| 3292 | 4 | control | 17511.5 | 1.64 | 131.45 | {"connect": 0, "read": 0, "write": 0, "timeout": 0, "http_status": 0} | 18055.68 | 68.49 | 6.88 | 21.02201 |  | 0 | 0 |  |
(10 rows)

**Records.** [analysis](../../experiments/usecases/uc1-specialized/haproxy-tcp-20261130/analysis.md), [results.csv](../../experiments/usecases/uc1-specialized/haproxy-tcp-20261130/results.csv), [oops-fix-cohort.csv](../../experiments/usecases/uc1-specialized/haproxy-tcp-20261130/oops-fix-cohort.csv), [verified-cohort.csv](../../experiments/usecases/uc1-specialized/haproxy-tcp-20261130/verified-cohort.csv), [config.json](../../experiments/usecases/uc1-specialized/haproxy-tcp-20261130/config.json), [verifier table](../../experiments/usecases/uc1-specialized/verifytier2-20261201.md).

**Reproduce.**

```sh
python3 tools/eval/workloads/nginx.py --tree /workspaces/store/trees/edit-loop-native --package /workspaces/store/trees/edit-loop-native/raw/haproxy-tcp-20261130/component/package --out /workspaces/store/trees/edit-loop-native/raw/haproxy-tcp-20261130/preflight --server haproxy --preflight
```

Committed in the folder: `haproxy_guest.py`, `perf_guest.py`, `diag_guest.py`, `diag_decision.py`, `diag_perf.py`, `ebpfos_ptview_mm_retain.c`, `ebpfos_rule_bind_view.c`, `lease-swap-lock.patch`.

### C11. Verified-tier versions of C2, C3, C5, C7, C8 and C10 (12-01)

**Problem.** The earlier cohorts of this group loaded trusted programs; the record below lists the same services with every program accepted by the normal verifier load (0 trusted programs).

**Change and scope.** Same components with the source repairs listed in the record (component source only); one cohort per service, Native against Native plus the component, five alternating 30 s pairs; the Native kernel `c6426300d8`.

Verify-only checks:

| Service | Program | Check job | Result | Insns | Class / fix |
|---|---|---|---|---:|---|
| BIND (TCP 5353, DNS-TCP component) | inet_accept | 3245 | accepted | 203364 processed | same package as Unbound, no separate check |
| BIND | tcp_close | 3245 | accepted | 55 processed | |
| HAProxy | tcp_sendmsg | 3265 | refused | 294 | other: bpf_map_delete_elem refused on SOCKMAP; fix: sock_map_delete_elem on the sockmaps |
| HAProxy | tcp_bpf_recvmsg_parser | 3277 | refused | 444 | offset_bounds: route direction indexes ctrl->eof[]; fix: direction masked to 0/1 |
| HAProxy | tcp_bpf_recvmsg_parser | 3277 (r2) | refused | 242 | pointer_provenance: sk_psock_peek_msg may be NULL; fix: px_next_msg_fin checks it |
| HAProxy | tcp_bpf_recvmsg_parser | r3 (3280) | refused | 201 | pointer_provenance: sk_wq may be NULL in the wait-queue flag update; fix: px_msg_wait_data |
| HAProxy | tcp_sendmsg, tcp_recvmsg, tcp_close, tcp_bpf_recvmsg_parser | 3285 | all 4 accepted | | recorded as verified in every candidate arm |
| Redis GET | inet_accept | 3270 chain (producer 3269 failed on include path) / 3282 | refused | 5 | pointer_provenance: sock->sk and sk_prot unchecked; fix: check where read, callback body reachable from inet_accept |
| Redis GET | inet_accept | 3287 | refused | 324 | pointer_provenance: sk_stream_memory_free reads sk_prot; fix: explicit sk_prot check and wmem predicate as in the nginx receive path |
| Redis GET | inet_accept, tcp_close | 3291 | both accepted | | |

Results:

| Service | Job | Native (median) | Native plus component (median) | Per-pair ratios | Notes |
|---|---|---:|---:|---|---|
| BIND DNS-TCP | 3283 | 641.49 q/s | 8,963.95 q/s | 17.45, 23.34, 11.86, 12.49, 13.97 (median 13.97x) | 0 lost queries, NOERROR 100%, fast-path share 1.0, integrity mismatches 0, tiers 2 verified / 0 trusted; p50 0.139-0.207 vs 0.008-0.016 ms, p99 2.0-2.4 vs 0.77-2.56 ms (DNSperf histogram) |
| HAProxy | 3292 | 17,602.96 req/s (pairs 0,2,3,4) | 10,827.77 req/s | 1.01, 0.60, 0.62, 0.62 | pair 1 candidate guest crashed (see below), cohort complete=false; 4 verified / 0 trusted in the four valid candidates; http failures 0 in all valid arms |
| Redis GET | 3294 | 34,434.07 GET/s | 86,903.62 GET/s | 2.66, 2.42, 2.47, 2.47, 2.45 (median 2.47x) | p99 2.6-2.9 vs 0.58-0.85 ms, tiers 2 verified / 0 trusted, 5/5 pairs valid, integrity mismatches 0, socket entries 0 |
| Redis GET (driver fault, trusted tier) | 3293 | 34,428.15 (pair 0), medians per csv in the raw folder | 93,606.67 (pair 0) | median paired difference +59,178.52 GET/s | candidates loaded 0 verified / 2 trusted; not a verified-tier measurement |

**Records.** [verifytier2-20261201.md](../../experiments/usecases/uc1-specialized/verifytier2-20261201.md); per-arm numbers are in the `verified-cohort.csv` files linked in C2, C3, C5, C7, C8 and C10.

**Reproduce.** Verify-only check jobs and cohort commands are named in the record's tables; the driver is `tools/eval/workloads/nginx.py --server <service> --cohort` with the package built from the repaired component source.

### C12. Request-boundary selection of an HTTP service

**Problem.** A stock kernel selects behaviour per machine or per process; an HTTP worker serving different files cannot get a different kernel function per request.

**Change and scope.** A threaded cgroup move at application request boundaries selects the component for requests that read the 4096-byte files and leaves requests for the 8192-byte files on the image function.

**Setup.** Guest 4 vCPUs, 2048 MiB; 4 client threads, 32 connections, 5 s warm-up, 30 s phases; Native and AOT images; timing jobs 2112 (Native) and 2113 (AOT), witness jobs 2117 and 2118.

| image | phase | selected | requests | byte_mismatches | duration_seconds | requests_per_second | workers | http_ns_median | http_ns_p99 | request_ns_median | request_ns_p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| native | baseline | False | 69045 | 0 | 30.001495126 | 2301.385304633168 | 90 91 92 93 | 306839 | 3060219 | 541947 | 5050345 |
| native | baseline | True | 69045 | 0 | 30.001495126 | 2301.385304633168 | 90 91 92 93 | 282699 | 3009386 | 480302 | 5011682 |
| native | generic | False | 57821 | 0 | 30.001805196 | 1927.2506978249764 | 90 91 92 93 | 279434 | 2893052 | 509969 | 5756598 |
| native | generic | True | 57821 | 0 | 30.001805196 | 1927.2506978249764 | 90 91 92 93 | 250399 | 2699715 | 729092 | 6190777 |
| native | specialized | False | 58273 | 0 | 30.001342135 | 1942.3464369621609 | 90 91 92 93 | 304152 | 2676337 | 488815 | 5151294 |
| native | specialized | True | 58274 | 0 | 30.001342135 | 1942.3797688042998 | 90 91 92 93 | 274483.0 | 2274212 | 803053.5 | 5948131 |
| native | rollback | False | 69363 | 0 | 30.001462574 | 2311.9872849169583 | 90 91 92 93 | 326943 | 2618395 | 573050 | 4602801 |
| native | rollback | True | 69363 | 0 | 30.001462574 | 2311.9872849169583 | 90 91 92 93 | 296775 | 2291376 | 515789 | 4385530 |
| aot | baseline | False | 64419 | 0 | 30.002498361 | 2147.1211905385094 | 89 90 91 92 | 329785 | 3380154 | 569466 | 5342304 |
| aot | baseline | True | 64419 | 0 | 30.002498361 | 2147.1211905385094 | 89 90 91 92 | 300906 | 3147780 | 536900 | 5252840 |
| aot | generic | False | 54404 | 0 | 30.003660453 | 1813.2454233450128 | 89 90 91 92 | 305975.5 | 3050889 | 515088.5 | 5731414 |
| aot | generic | True | 54404 | 0 | 30.003660453 | 1813.2454233450128 | 89 90 91 92 | 275672.0 | 2859957 | 833425.5 | 6664167 |
| aot | specialized | False | 56453 | 0 | 30.006274301 | 1881.3731899437653 | 89 90 91 92 | 316825 | 2816942 | 542577 | 5106838 |
| aot | specialized | True | 56453 | 0 | 30.006274301 | 1881.3731899437653 | 89 90 91 92 | 287277 | 2399894 | 836801 | 5739036 |
| aot | rollback | False | 67657 | 0 | 30.001805122 | 2255.0976424544488 | 89 90 91 92 | 354705 | 2867745 | 581838 | 4641892 |
| aot | rollback | True | 67658 | 0 | 30.001805122 | 2255.1309737822116 | 89 90 91 92 | 321708.0 | 2610454 | 546428.5 | 4523273 |
(16 rows)

Cohort 2303 pairs:

| pair | valid | throughput_delta | p99_delta_ms | other_throughput_delta | other_p99_delta_ms |
|---|---|---|---|---|---|
| 0 | True | 56131.56 | -1.0000000000000002 | 12352.45 | -0.06999999999999984 |
| 1 | True | 58616.100000000006 | -2.1099999999999994 | 12649.650000000001 | 1.3300000000000005 |
| 2 | True | 55126.5 | -0.8200000000000001 | 12645.91 | -0.23999999999999977 |
| 3 | True | 61094.520000000004 | -1.11 | 11752.869999999999 | 0.10000000000000009 |
| 4 | True | 62212.32 | -0.9600000000000002 | 12766.21 | -0.48 |
(5 rows)

**Records.** [analysis](../../experiments/usecases/uc1-specialized/request-http-20261123/analysis.md), [cohort-2303](../../experiments/usecases/uc1-specialized/request-http-20261123/cohort-2303/analysis.md), [results.csv](../../experiments/usecases/uc1-specialized/request-http-20261123/results.csv), [config.json](../../experiments/usecases/uc1-specialized/request-http-20261123/config.json), [witness.csv](../../experiments/usecases/uc1-specialized/request-http-20261123/witness.csv).

**Reproduce.** The runs named in `config.json`: `20261123-request-http-ordered-native`, `20261123-request-http-ordered-aot`, `20261123-request-http-witness-native`, `20261123-request-http-witness-aot`. Driver `tools/eval/workloads/request_choices.py` (committed).

## Group D. Mechanism and cost

Studies of the mechanism itself: live replacement, the cost of compiled (AOT) kernel code on real applications, the release examples and the whole-image bytecode publication. Each is measured Native against Native plus the component or compiled image, as named.

### D1. Cost of the compiled image on real applications (RQ4)

**Problem.** Running the kernel as compiled eBPF components costs something relative to the Native kernel; the question is the cost on nginx, PostgreSQL, Redis, a build and agent workloads.

**Change and scope.** Whole image (AOT) against Native; no scope.

**Setup.** Final isolation image, 4 vCPUs; nginx (job 1950), PostgreSQL (1951), Redis (1952): ten alternating Native/AOT pairs, 5 s warm-up, 30 s, 1,000,000 Redis requests; compilation job 2094; agent workloads (Linux kernel, LLVM, npm); rule cost (2026-11-22) and retention (2026-11-23).

nginx 1950:

| mode | pairs | unit | request_error_pairs | cost_ratio_median | cost_ratio_min | cost_ratio_max |
|---|---|---|---|---|---|---|
| nginx.p99 | 10 | ms | 0 | 0.8765810209226238 | 0.4361932227829849 | 2.443742824339839 |
| nginx.requests | 10 | requests/s | 0 | 1.1424121275458832 | 1.0311718608045297 | 1.2113442039077569 |
(2 rows)

PostgreSQL 1951:

| mode | pairs | unit | request_error_pairs | cost_ratio_median | cost_ratio_min | cost_ratio_max |
|---|---|---|---|---|---|---|
| postgres.latency | 10 | ms | 0 | 1.058199667212978 | 0.8845243729294842 | 1.2327913279132792 |
| postgres.p99 | 10 | ms | 0 | 1.0162960165952888 | 0.8547137578959915 | 1.1287423585349288 |
| postgres.transactions | 10 | transactions/s | 0 | 1.0582012058017904 | 0.8845357123746033 | 1.232845905314566 |
(3 rows)

Redis 1952:

| mode | pairs | unit | request_error_pairs | cost_ratio_median | cost_ratio_min | cost_ratio_max |
|---|---|---|---|---|---|---|
| redis.get | 10 | requests/s | 0 | 1.013542691843634 | 0.49203311121344945 | 1.1114440878592677 |
| redis.get.p99 | 10 | ms | 0 | 0.9498481190936282 | 0.4816808114262057 | 1.1306789178152117 |
| redis.set | 10 | requests/s | 0 | 1.0671458283451352 | 0.7208609622075894 | 1.2244422478045827 |
| redis.set.p99 | 10 | ms | 0 | 1.219431662564575 | 0.8049067136770971 | 2.5499495459132193 |
(4 rows)

Compilation 2094:

| cycle | image | wall_seconds | returncode | library_bytes | elf_returncode | child_user_seconds | child_system_seconds | maximum_child_rss_kib | host_load1_max | host_samples | vcpu_wait_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | aot | 5.09069911 | 0 | 1975704 | 0 | 11.167373 | 1.052256 | 145352 | 6.78 | 6 | 458.884033 |
| 0 | native | 5.547707248 | 0 | 1975704 | 0 | 10.374432 | 0.5901959999999999 | 145508 | 6.53 | 6 | 271.282427 |
| 1 | aot | 5.440698606 | 0 | 1975704 | 0 | 10.401801 | 0.8531719999999999 | 145280 | 8.3 | 6 | 298.815448 |
| 1 | native | 4.741538989 | 0 | 1975704 | 0 | 9.971748999999999 | 0.584542 | 145572 | 8.26 | 6 | 324.510537 |
| 2 | aot | 4.42104362 | 0 | 1975704 | 0 | 9.433929 | 0.500962 | 145444 | 8.05 | 5 | 135.45012 |
| 2 | native | 4.523572582 | 0 | 1975704 | 0 | 9.489068 | 0.451831 | 145456 | 8.16 | 6 | 105.31596 |
| 3 | aot | 4.469468507 | 0 | 1975704 | 0 | 9.366102 | 0.412045 | 145536 | 7.67 | 6 | 179.88036 |
| 3 | native | 4.362922135 | 0 | 1975704 | 0 | 9.260028 | 0.401452 | 145408 | 7.54 | 5 | 374.455187 |
| 4 | aot | 4.2590853 | 0 | 1975704 | 0 | 9.315655 | 0.420942 | 145336 | 7.91 | 5 | 109.967561 |
| 4 | native | 4.272354682 | 0 | 1975704 | 0 | 9.227395 | 0.37180599999999997 | 145000 | 7.6 | 6 | 156.280994 |
| 5 | aot | 4.360144027 | 0 | 1975704 | 0 | 9.265099 | 0.438974 | 145368 | 7.92 | 5 | 120.644112 |
| 5 | native | 4.207349483 | 0 | 1975704 | 0 | 9.132054 | 0.384036 | 145420 | 7.7 | 5 | 134.597084 |
| 6 | aot | 4.244615224 | 0 | 1975704 | 0 | 9.200005 | 0.444221 | 145016 | 7.47 | 5 | 110.095307 |
| 6 | native | 4.226846064 | 0 | 1975704 | 0 | 9.198463 | 0.350794 | 145428 | 7.52 | 5 | 198.382289 |
| 7 | aot | 4.369202097 | 0 | 1975704 | 0 | 9.296851 | 0.39994399999999997 | 145424 | 7.54 | 6 | 257.785487 |
| 7 | native | 4.210946862 | 0 | 1975704 | 0 | 9.17088 | 0.379407 | 145412 | 7.4 | 5 | 217.30262 |
| 8 | aot | 4.37908057 | 0 | 1975704 | 0 | 9.363418 | 0.435641 | 145400 | 7.29 | 6 | 154.222523 |
| 8 | native | 4.189085248 | 0 | 1975704 | 0 | 9.197631 | 0.34146699999999996 | 145096 | 7.53 | 5 | 127.782097 |
| 9 | aot | 4.424457074 | 0 | 1975704 | 0 | 9.424127 | 0.432604 | 145164 | 7.33 | 6 | 176.814155 |
| 9 | native | 4.256399231 | 0 | 1975704 | 0 | 9.155618 | 0.37238099999999996 | 145428 | 7.6 | 6 | 203.147536 |
(20 rows)

Rule cost and retention:

| image | requested_rules | passed | transactions | errors | mismatched_keys | keys_checked | host_load1_max | vcpu_runqueue_wait_ms |
|---|---|---|---|---|---|---|---|---|
| native | 0 | True | 0 | 0 | 0 | 4000 | 9.03 |  |
| native | 1 | True | 3 | 0 | 0 | 4000 | 8.25 |  |
| native | 16 | True | 48 | 0 | 0 | 4000 | 9.81 |  |
| aot | 0 | True | 0 | 0 | 0 | 4000 | 11.01 |  |
| aot | 1 | True | 3 | 0 | 0 | 4000 | 10.17 |  |
| aot | 16 | True | 48 | 0 | 0 | 4000 | 10.55 |  |
(6 rows)

| job | files | before_bytes | after_bytes | volume_available_before | volume_available_after |
|---|---|---|---|---|---|
| 2162 | 6690 | 24845467684 | 9973889875 | 55588978688 | 70466752512 |
| 2167 | 5210 | 28361209792 | 4795944308 | 67270369280 | 90838118400 |
| 2168 | 2605 | 4240702342 | 10540100684 | 90828652544 | 84525637632 |
| 2169 | 2605 | 10539299332 | 4240281494 | 84528594944 | 90803093504 |
| 2227 | 1236 | 7170609044 | 2844524405 | 68454854656 | 72781455360 |
| 2228 | 1236 | 9645268576 | 1622971056 | 72781414400 | 76793397248 |
| 2235 | 1567 | 11286309956 | 4436777803 | 52912779264 | 59763613696 |
| 2239 | 1384 | 12913246816 | 2161126172 | 58225717248 | 63603015680 |
| 2240 | 11027 | 2707532148 | 1364102808 | 63602823168 | 64617533440 |
| 2244 | 11028 | 2700083116 | 1363398179 | 64571162624 | 65557209088 |
(10 rows)

Agent workloads (Linux kernel native, LLVM AOT, LLVM native, npm native):

| cycle | image | wall_seconds | returncode | library_bytes | elf_returncode | child_user_seconds | child_system_seconds | maximum_child_rss_kib | host_load1_max | host_samples | vcpu_wait_ms | workload | validation_returncode |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | native | 0.391420322 | 0 | 568274 | 0 | 0.316276 | 0.11738499999999999 | 29044 | 8.55 | 2 | 683.865132 | linux | 0 |
(1 rows)

| cycle | image | wall_seconds | returncode | library_bytes | elf_returncode | child_user_seconds | child_system_seconds | maximum_child_rss_kib | host_load1_max | host_samples | vcpu_wait_ms | workload | validation_returncode |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | aot | 95.722860635 | 0 | 8960344 | 0 | 331.398947 | 19.68577 | 669672 | 10.19 | 88 | 1035.543475 | llvm | 0 |
(1 rows)

| cycle | image | wall_seconds | returncode | library_bytes | elf_returncode | child_user_seconds | child_system_seconds | maximum_child_rss_kib | host_load1_max | host_samples | vcpu_wait_ms | workload | validation_returncode |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | native | 110.133536306 | 0 | 8960344 | 0 | 370.710598 | 21.494016 | 669912 | 8.83 | 100 | 40169.549484 | llvm | 0 |
(1 rows)

| cycle | image | wall_seconds | returncode | library_bytes | elf_returncode | child_user_seconds | child_system_seconds | maximum_child_rss_kib | host_load1_max | host_samples | vcpu_wait_ms | workload | validation_returncode |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | native | 24.671748195 | 1 |  |  | 78.365424 | 5.240388 | 145132 | 6.99 | 24 | 3042.145073 | npm | 1 |
(1 rows)

nginx RIP-sample profile (job 3363, 2 alternating pairs):

| pair | order | nginx.requests Native | AOT | cost ratio | nginx.p99 ms Native | AOT | cost ratio |
|---|---|---:|---:|---:|---:|---:|---:|
| 0 | native-aot | 37484.77 | 30171.94 | 1.2424 | 4.81 | 5.24 | 1.0894 |
| 1 | aot-native | 38030.60 | 30836.00 | 1.2333 | 4.86 | 4.97 | 1.0226 |

**Records.** [final-real-applications README](../../experiments/final-real-applications/README.md), [nginx-1950](../../experiments/final-real-applications/nginx-1950/analysis.md), [postgres-1951](../../experiments/final-real-applications/postgres-1951/analysis.md), [redis-1952](../../experiments/final-real-applications/redis-1952/analysis.md), [compilation-2094](../../experiments/final-real-applications/compilation-2094/analysis.md), [agent-workloads-20261123](../../experiments/final-real-applications/agent-workloads-20261123/analysis.md), [rule-cost-20261122](../../experiments/final-real-applications/rule-cost-20261122/analysis.md), [retention-20261123](../../experiments/final-real-applications/retention-20261123/analysis.md), [aot-cost-20261201](../../experiments/aot-cost-20261201/README.md) (with `nginx-sample-by-function.csv`).

**Reproduce.** From the README:

```sh
python3 tools/eval/workloads/applications.py --tree /workspaces/store/trees/edit-loop-native --run final-nginx-example --applications /workspaces/store/apps/static --apps nginx --database postgres --pairs 10 --warmup 5 --duration 30 --redis-requests 1000000 --cpus 0-3 --pin-vcpus
```

AOT cost folder (committed): `prepare.sh`, `profile-nginx.sh` (commit `962e471eb0`, job 3363, `applications.py --sample --interval 0.1`), `run-apps.sh`, `run-syscalls.sh`, `run-ltp.sh`, `ltp-subset.py`, `symbolize.py`, `task_rule_resolve.c`.

### D2. Generic compiled-code cost attribution and read-path headroom

**Problem.** The record asks which generic costs (frame, addressing, memory lowering) the compiled kernel adds on file-path reads, and how much of a `pread` path a specialization could remove.

**Change and scope.** Process measurements and file-path profiles of Native against compiled images; whole-chain codegen experiments E1 (support) and E2 (whole chain).

**Setup.** Jobs 570 and later (headroom), codegen checkpoints in `codegen/`.

Headroom (amortized ns per read):

| job | configuration | image | iterations | calls_per_iteration | seconds | rip_observations | busy_observations | amortized_ns_per_read |
|---|---|---|---|---|---|---|---|---|
| 570 | 03-filesystems | native | 10000 | 1048576 | 1814.19 | 71504 | 18428 | 173.014640808 |
| 570 | 03-filesystems | aot | 10000 | 1048576 | 2225.27 | 87844 | 22601 | 212.218284607 |
(2 rows)

E1 support summary:

| workload | metric | arm | n | median | minimum | maximum | unit |
|---|---|---|---|---|---|---|---|
| busybox-batch256 | system | stock | 5 | 0.4 | 0.28 | 1.34 | s |
| busybox-batch256 | system | support-native | 5 | 0.94 | 0.21 | 1.6 | s |
| busybox-batch256 | user | stock | 5 | 0.98 | 0.96 | 1.2 | s |
| busybox-batch256 | user | support-native | 5 | 0.95 | 0.9 | 1.2 | s |
| busybox-batch256 | wall | stock | 5 | 1.05 | 0.93 | 1.74 | s |
| busybox-batch256 | wall | support-native | 5 | 1.57 | 0.83 | 1.95 | s |
| file-read | latency | stock | 5 | 149.78184700012207 | 148.30055332183838 | 203.96481132507324 | ns/op |
| file-read | latency | support-native | 5 | 155.91790962219238 | 152.20743656158447 | 164.67102813720703 | ns/op |
| file-stat | latency | stock | 5 | 323.8884105682373 | 299.7150821685791 | 459.6867341995239 | ns/op |
| file-stat | latency | support-native | 5 | 294.515905380249 | 293.6993408203125 | 305.31693935394287 | ns/op |
| file-write | latency | stock | 5 | 166.56921195983887 | 165.27044868469238 | 193.12219333648682 | ns/op |
| file-write | latency | support-native | 5 | 165.83035469055176 | 164.8393611907959 | 195.57975387573242 | ns/op |
| fork-syscall-cost | latency | stock | 5 | 278633.3466796875 | 106500.33984375 | 911622.619140625 | ns/op |
| fork-syscall-cost | latency | support-native | 5 | 288808.8642578125 | 149993.6787109375 | 801723.951171875 | ns/op |
| lmbench-exec | latency | stock | 5 | 865.3156 | 736.4424 | 1083.3026 | us/op |
| lmbench-exec | latency | support-native | 5 | 895.7447 | 746.554 | 1440.9332 | us/op |
| lmbench-exec | system | stock | 5 | 3.15 | 1.01 | 3.98 | s |
| lmbench-exec | system | support-native | 5 | 2.17 | 1.17 | 8.54 | s |
| lmbench-exec | user | stock | 5 | 17.02 | 4.57 | 46.02 | s |
| lmbench-exec | user | support-native | 5 | 8.87 | 4.74 | 41.13 | s |
| lmbench-exec | wall | stock | 5 | 18.58 | 5.55 | 49.75 | s |
| lmbench-exec | wall | support-native | 5 | 9.95 | 6.86 | 47.94 | s |
| lmbench-fork | latency | stock | 5 | 464.5582 | 226.8237 | 1352.2261 | us/op |
| lmbench-fork | latency | support-native | 5 | 329.9361 | 285.6209 | 1640.2239 | us/op |
| lmbench-fork | system | stock | 5 | 6.58 | 5.31 | 11.18 | s |
| lmbench-fork | system | support-native | 5 | 7.12 | 1.28 | 14.51 | s |
| lmbench-fork | user | stock | 5 | 11.43 | 3.43 | 38.11 | s |
| lmbench-fork | user | support-native | 5 | 7.12 | 1.4 | 39.28 | s |
| lmbench-fork | wall | stock | 5 | 15.65 | 12.12 | 44.99 | s |
| lmbench-fork | wall | support-native | 5 | 12.79 | 2.46 | 49.58 | s |
| syscall-cost | latency | stock | 5 | 54.31333351135254 | 54.28806209564209 | 54.86627197265625 | ns/op |
| syscall-cost | latency | support-native | 5 | 52.80594348907471 | 52.49431133270264 | 54.581491470336914 | ns/op |
(32 rows)

E2 whole-chain checks:

| check | stage | status | exit_code | evidence | limit |
|---|---|---|---|---|---|
| version-object | host-build | pass | 0 | results/uc1-specialized/codegen/e2-version-build-final.log | No BPF admission or kernel execution |
| original-fixture | native-execution | pass | 0 | chain.ll and e2-fixture-final.log | Host compiler fixture only |
| specialized-fixture | native-execution | pass | 0 | chain.ll and e2-fixture-final.log | Selected and peer checksum over signed inputs; host only |
| matched-pread-chain | LLVM-generation | pass | 0 | results/uc1-specialized/codegen/e2-matched-pread-opt.log | Normal LLVM cost model; no BPF emission claim |
| matched-pread-chain | IR-engagement | observed |  | results/uc1-specialized/codegen/e2-optimized-pread.ll | Direct private shmem_file_read_iter call; final BPF graph uninspected |
| forced-inline-development | LLVM-optimization | cancelled | 15 | results/uc1-specialized/codegen/e2-read-opt.log | About8GiB RSS; old Os/GUESS probe is not a candidate |
| source-compile | lowering | cancelled | 143 | results/uc1-specialized/codegen/e2-source-compile.log | Stopped at low node memory; not compiler refusal |
| source-compile-resume | setup | failed | 1 | results/uc1-specialized/codegen/e2-source-compile-resume.log | Missing source-control.so in retained profile; no BPF emission or admission |
| matched-pread-chain | normal-admission | rejected |  | admission.csv | Normal verifier refuses unreachable insn; trusted tier admitted and published |
| matched-pread-chain | workload-performance | measured | 0 | headline.md and pooled-pinned.json | Specialized/matched stock 1.0483 [1.0462 |
| nested-field-constructor | network-host-and-kvm | pass | 0 | /workspaces/store/trees/edit-loop-native/raw/specialization/control/20261113T120606Z | Fixture only; selected/peer/rebound-table/volatile behavior; no Linux method publication or admission |
| source-invariants-fixed-sample | network-kvm | pass | 0 | /workspaces/store/trees/edit-loop-native/raw/verified-source-controls-20261113T120527Z/receipt.json | 26 actual verdicts match expected; kernel ea190d02c; independent of UC1 normal admission |
| allocator-and-packaging-subset | parallel-host-units | pass | 0 | /workspaces/store/trees/edit-loop-native/raw/steps-usecase-publication-units-20261113/verified-loop-controls.log | 14 passed in97.18s; includes actual greedy/PBQP emission; no performance claim |
| read-method-backend-probe | network-prepared-input | failed | 2 | /workspaces/store/trees/edit-loop-native/raw/steps-usecase-publication-controls-repair-20261113/special-codegen-probe.log | Read only first preparation shard; repaired by existing read_tiers; re-execution queued578 |
| read-method-backend-probe | network-prepared-input | pass | 0 | read-method-results.csv | 579 emitted both upstream allocator variants; PBQP increases slots and frame accesses; default unchanged |
| scalar-read-adapter | network-source-construction | pass | 0 | /workspaces/store/trees/edit-loop-native/raw/specialization/read-method-backends/20261113T143410Z/adapter/results.json | 581 creates actual different method bodies from original Linux source; no execution claim |
| scalar-read-adapter | network-guest-transport | failed | 2 | /workspaces/store/trees/edit-loop-native/raw/steps-usecase-read-adapter-admission-20261113/special-codegen-probe.log | 582 stopped before guests on wrong launch keyword; repaired in aba0ecd631 |
| scalar-read-adapter-generic | network-normal-admission | rejected | -13 | /workspaces/store/trees/edit-loop-native/raw/specialization/read-method-backends/20261113T145151Z/adapter/generic/admission/run/verifier/0.gz | 585 normal component API only; option B reported; scalar read refused after49 instructions; kernel ea190d02c |
| scalar-read-adapter-specialized | network-normal-admission | rejected | -13 | /workspaces/store/trees/edit-loop-native/raw/specialization/read-method-backends/20261113T145151Z/adapter/specialized/admission/run/verifier/0.gz | 585 normal component API only; scalar read refused after13 instructions; kernel ea190d02c; no trusted retry or live publication |
| iterator-fused-adapter | network-source-construction | pass | 0 | read-method-results.csv | 587 composes the whole configured iterator implementation TU; root grows179 to377 slots and104 to112 frame bytes; no runtime claim |
| source-invariants-expanded-sample | network-host-fixture | failed | 2 | /workspaces/store/trees/edit-loop-native/raw/verified-source-controls-20261113T150037Z | 586 stops before KVM on new case26 metadata ownership; fixtures repaired in badc75c470 |
| source-invariants-expanded-sample | network-kvm | rejected |  | /workspaces/store/trees/edit-loop-native/raw/verified-source-controls-20261113T150729Z/receipt.json | 588 executes33 cases on kernel9cd6d3bb6;31 match; cases27 and32 expected verified but rejected; all negatives match; expected verdicts retained |
| iterator-fused-generic | network-normal-admission | rejected | -13 | /workspaces/store/trees/edit-loop-native/raw/specialization/read-method-backends/20261113T151040Z/adapter/generic/admission/run/verifier/0.gz | 590 kernel9cd6d3bb6; ordinary load refused after49 instructions; no trusted retry |
| iterator-fused-specialized | network-normal-admission | rejected | -13 | /workspaces/store/trees/edit-loop-native/raw/specialization/read-method-backends/20261113T151040Z/adapter/specialized/admission/run/verifier/0.gz | 590 kernel9cd6d3bb6; ordinary load refused after9 instructions; no trusted retry or live publication |
| iterator-fusion-size | network-codegen | unchanged |  | /workspaces/store/trees/edit-loop-native/raw/steps-usecase-read-size-fusion-20261113/special-codegen-probe.log | 592 O2 and Os both377slots112B; no speed claim |
| source-fixed-sample | network-kvm | pass | 0 | /workspaces/store/trees/edit-loop-native/raw/verified-source-controls-20261113T193712Z/receipt.json | 593 kernel6d231fed4;33/33 expected actual |
| protocol-state-coverage | network-kvm | pass | 0 | /workspaces/store/trees/edit-loop-native/raw/verified-source-controls-20261113T195715Z/receipt.json | 596 kernel9bb7e9627;38/38; prior33 retained; overall job fails later observer build |
| scalar-read-generic | network-live-per-file | pass | 0 | /workspaces/store/trees/edit-loop-native/raw/specialization/read-method-backends/20261113T200128Z/adapter/generic/admission/run/load.csv.gz | 597 verified tier0;12 checks; actual selectedJIT; publish detach retained and inheritedfile; no paired timing |
| scalar-read-specialized | network-normal-admission | rejected | -22 | /workspaces/store/trees/edit-loop-native/raw/specialization/read-method-backends/20261113T200128Z/adapter/specialized/admission/run/verifier/0.gz | 597 unknown#2608 retained lock BTS plus carry boolean; no execution or performance claim |
| opaque-native-pointer-result | network-verifier-trace | diagnostic | -28 | /workspaces/store/trees/edit-loop-native/raw/specialization/read-method-backends/20261113T201315Z/adapter/specialized/admission/run/verifier/0.gz | 598 R9 remains scalar after Native void-pointer return; atomic RMW type gate excludes it; detailed64KiB log fills; ordinary admission errno remains -22 from597 |
(30 rows)

**Records.** [headroom-analysis.md](../../experiments/usecases/uc1-specialized/headroom-analysis.md), [headroom-results.csv](../../experiments/usecases/uc1-specialized/headroom-results.csv), [codegen/analysis.md](../../experiments/usecases/uc1-specialized/codegen/analysis.md), [e1-support](../../experiments/usecases/uc1-specialized/codegen/e1-support/analysis.md), [e2-whole-chain](../../experiments/usecases/uc1-specialized/codegen/e2-whole-chain/analysis.md), [native-captures](../../experiments/usecases/uc1-specialized/codegen/native-captures/analysis.md), [transport](../../experiments/usecases/uc1-specialized/codegen/transport/analysis.md), [execution-analysis.md](../../experiments/usecases/uc1-specialized/execution-analysis.md), [stock-config.diff](../../experiments/usecases/uc1-specialized/stock-config.diff), [leveldb_integrity.cc](../../experiments/usecases/uc1-specialized/leveldb_integrity.cc).

**Reproduce.** `headroom-config.json`, `stock-build.json`, `stock.config`, `q1_nginx.py` in `experiments/usecases/uc1-specialized/`; per-checkpoint commands in the codegen analyses.

### D3. Live replacement and conditional publication (RQ2)

**Problem.** Replacing a kernel function in a running system must not leave a poisoned state; the record covers the allocator crash seen in the minimal configuration and conditional caller publication.

**Change and scope.** Machine-wide live replacement of the allocator path with controls.

**Setup.** Jobs 537, 542 and later on the minimal and network configurations.

| job | configuration | check | result | tier |
|---|---|---|---|---|
| 542 | 01-minimal | canonical-link-unit | passed |  |
| 542 | 01-minimal | native-entry-host-controls | 42 passed |  |
| 542 | 01-minimal | native-entry-kvm-controls | 42 passed; exit 0 |  |
| 542 | 01-minimal | isolated-folio-release | published and restored; Native output matched | trusted |
| 542 | 01-minimal | original-full-transaction | incomplete; 180-second console inactivity timeout |  |
| 542 | 01-minimal | overall-proof-target | failed; full transaction incomplete |  |
| 544 | 01-minimal | canonical-link-unit | passed |  |
| 544 | 01-minimal | native-entry-host-controls | 42 passed |  |
| 544 | 01-minimal | native-entry-kvm-controls | 42 passed; exit 0 |  |
| 544 | 01-minimal | isolated-folio-release | published and restored; Native output matched | trusted |
| 544 | 01-minimal | original-full-transaction | completed; publication error -34 (ERANGE); zero entries published |  |
| 544 | 01-minimal | overall-proof-target | failed; publication returned ERANGE |  |
| 568 | 03-filesystems | focused-host-units | 5 passed |  |
| 568 | 03-filesystems | native-entry-host-controls | 43 passed |  |
| 568 | 03-filesystems | native-entry-kvm-controls | 43 passed; exit 0 |  |
(15 rows)

**Records.** [analysis](../../experiments/usecases/uc1-specialized/live-crash/analysis.md), [results.csv](../../experiments/usecases/uc1-specialized/live-crash/results.csv), [minimal-file-switch-results-20261119.csv](../../experiments/usecases/uc1-specialized/minimal-file-switch-results-20261119.csv), [minimal-file-switch-20261119.json](../../experiments/usecases/uc1-specialized/minimal-file-switch-20261119.json), [switch-controls.csv](../../experiments/usecases/uc1-specialized/switch-controls.csv), [mixed-file-handles-20261117.csv](../../experiments/usecases/uc1-specialized/mixed-file-handles-20261117.csv).

**Reproduce.** Raw directories are named in each CSV row; `interruption.json`, `controls.csv`, `retirement.csv`, `preflight.csv` and `admission-retry.csv` in the same folder.

### D4. Release examples on the frozen bundle (12-01)

**Problem.** The release ships five examples; the record asks whether each runs on the frozen bundle kernels, selects only its intended behaviour and rolls back.

**Change and scope.** One component per example, published and rolled back inside the guest.

**Setup.** `config.json` in the record; job 3219 and later.

| job | example | phase | metric | value | unit |
|---|---|---|---|---|---|
| 3219 | hello | original | inside | 0 | return_value |
| 3219 | hello | original | outside | 0 | return_value |
| 3219 | hello | published | inside | 63001 | return_value |
| 3219 | hello | published | outside | 0 | return_value |
| 3219 | hello | rollback | inside | 0 | return_value |
| 3219 | hello | rollback | outside | 0 | return_value |
| 3219 | hello | complete | publications | 1 | count |
| 3219 | hello | complete | rollbacks | 1 | count |
| 3219 | hello | complete | command_rc | 0 | status |
| 3219 | mmap-min-addr | original | selected_mapped | 0 | boolean |
| 3219 | mmap-min-addr | original | selected_errno | 1 | errno |
| 3219 | mmap-min-addr | original | peer_mapped | 0 | boolean |
| 3219 | mmap-min-addr | original | peer_errno | 1 | errno |
| 3219 | mmap-min-addr | published | selected_mapped | 1 | boolean |
| 3219 | mmap-min-addr | published | selected_errno | 0 | errno |
| 3219 | mmap-min-addr | published | peer_mapped | 0 | boolean |
| 3219 | mmap-min-addr | published | peer_errno | 1 | errno |
| 3219 | mmap-min-addr | rollback | selected_mapped | 0 | boolean |
| 3219 | mmap-min-addr | rollback | selected_errno | 1 | errno |
| 3219 | mmap-min-addr | rollback | peer_mapped | 0 | boolean |
| 3219 | mmap-min-addr | rollback | peer_errno | 1 | errno |
| 3219 | mmap-min-addr | complete | machine_value | 4096 | bytes |
| 3219 | mmap-min-addr | complete | publications | 1 | count |
| 3219 | mmap-min-addr | complete | rollbacks | 1 | count |
| 3219 | mmap-min-addr | complete | command_rc | 0 | status |
| 3219 | redis-get | original | first_two_get_redis_calls | 2 | count |
| 3219 | redis-get | published | first_two_get_redis_calls | 0 | count |
| 3219 | redis-get | rollback | first_two_get_redis_calls | 2 | count |
| 3219 | redis-get | original | after_fallback_get_redis_calls | 4 | count |
| 3219 | redis-get | published | after_fallback_get_redis_calls | 2 | count |
| 3219 | redis-get | rollback | after_fallback_get_redis_calls | 4 | count |
| 3219 | redis-get | published | peer_get_calls | 2 | count |
| 3219 | redis-get | published | cache_hits | 2 | count |
| 3219 | redis-get | complete | binary_integrity | 1 | boolean |
| 3219 | redis-get | complete | unsupported_fallback | 1 | boolean |
| 3219 | redis-get | complete | fragment_fallback | 1 | boolean |
| 3219 | redis-get | complete | short_send_forced | 0 | boolean |
| 3219 | redis-get | complete | linked_entries | 2 | count |
| 3219 | redis-get | complete | restored_entries | 2 | count |
| 3219 | redis-get | complete | verified_programs | 0 | count |
| 3219 | redis-get | complete | trusted_programs | 2 | count |
| 3219 | redis-get | complete | command_rc | 0 | status |
| 3219 | bbr-local-port | original | port_8080 | cubic | algorithm |
| 3219 | bbr-local-port | original | port_8081 | cubic | algorithm |
| 3219 | bbr-local-port | published | port_8080 | bbr | algorithm |
| 3219 | bbr-local-port | published | port_8081 | cubic | algorithm |
| 3219 | bbr-local-port | rollback | port_8080 | cubic | algorithm |
| 3219 | bbr-local-port | rollback | port_8081 | cubic | algorithm |
| 3219 | bbr-local-port | complete | bytes_per_connection | 4096 | bytes |
| 3219 | bbr-local-port | complete | connections | 6 | count |
| 3219 | bbr-local-port | complete | linked_entries | 1 | count |
| 3219 | bbr-local-port | complete | restored_entries | 1 | count |
| 3219 | bbr-local-port | complete | linked_operations | 0 | count |
| 3219 | bbr-local-port | complete | restored_operations | 0 | count |
| 3219 | bbr-local-port | complete | verified_programs | 0 | count |
| 3219 | bbr-local-port | complete | trusted_programs | 10 | count |
| 3219 | bbr-local-port | complete | command_rc | 0 | status |
| 3219 | pg-wakeup | setup_failed | command_rc | 255 | status |
| 3228 | pg-wakeup | setup_failed | command_rc | 1 | status |
| 3229 | pg-wakeup | native | tps | 34113.827136 | transactions_per_second |
| 3229 | pg-wakeup | native | transactions | 1023404 | count |
| 3229 | pg-wakeup | native | failed | 0 | count |
| 3229 | pg-wakeup | native | latency_average | 0.469 | milliseconds |
| 3229 | pg-wakeup | component | tps | 40502.670693 | transactions_per_second |
| 3229 | pg-wakeup | component | transactions | 1213923 | count |
| 3229 | pg-wakeup | component | failed | 0 | count |
| 3229 | pg-wakeup | component | latency_average | 0.395 | milliseconds |
| 3229 | pg-wakeup | complete | publications | 1 | count |
| 3229 | pg-wakeup | complete | rollbacks | 1 | count |
| 3229 | pg-wakeup | complete | component_rc | 0 | status |
| 3229 | pg-wakeup | complete | command_rc | 0 | status |
(71 rows)

Fast-path examples:

| example | job | window | rate_per_second | count | p99_or_mean_latency_ms | errors | verified_programs | trusted_programs | linked | restored |
|---|---|---|---|---|---|---|---|---|---|---|
| apache-fastpath | 3295 | native | 18538.73 | 556619 | 7.75 p99 | 0 |  |  |  |  |
| apache-fastpath | 3295 | component | 249368.77 | 7506084 | 0.163 p99 | 0 | 2 | 0 | 2 | 2 |
| unbound-fastpath | 3297 | native | 7795.788189 | 233876 | 0.116 mean | 0 |  |  |  |  |
| unbound-fastpath | 3297 | component | 4665.055918 | 139960 | 0.040 mean | 0 | 2 | 0 | 2 | 2 |
(4 rows)

**Records.** [analysis](../../experiments/release-examples-20261201/analysis.md), [results.csv](../../experiments/release-examples-20261201/results.csv), [config.json](../../experiments/release-examples-20261201/config.json), [fastpath analysis](../../experiments/release-examples-fastpath-20261201/analysis.md), [fastpath results.csv](../../experiments/release-examples-fastpath-20261201/results.csv).

**Reproduce.** `config.json` holds the commands; the example `run.py` files are part of the release archive named in the analysis.

### D5. Whole-image bytecode publication (job 3309)

**Problem.** A stock kernel has one compiled image; the record publishes the whole image as eBPF bytecode objects in a running guest.

**Change and scope.** 29,725 objects in 19 shards loaded with `image-link --load-verified-tiers --keep-native`, one process per shard.

**Setup.** Job 3309, queue group kvm, 8 GiB, 4 vCPUs in the Native image, 2026-12-01 13:56:45 to 18:06:13 UTC, rc 0.

| quantity | value |
|---|---:|
| shards published (progress marks) | 19 in 14,728.6 s |
| loaded, verified tier | 7,612 |
| loaded, trusted tier | 4,195 |
| linked entries (sum of receipts) | 4,605 |
| restored entries (sum of receipts) | 953 |
| refused | 0 |
| pipeline_bugs (sum of receipts) | 17,918 |
| hello inside / outside | 63,001 / 0 (1 publication, 1 rollback) |
| Redis commands in 30 s | 1,953,569 |
| MemAvailable at boot / published / restored | 6,201,128 / 5,104,824 / 5,161,624 kB |
| out-of-memory kills of image-link in the guest kernel log | 16 |
| `BPF program is too large` lines in the shard logs | 115 |

| shard | definitions | objects started | objects finished | loaded verified | loaded trusted | pipeline_bugs | linked | restored | seconds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 000 | 1,846 | 736 | 735 | 480 | 255 | 1,111 | 0 | 0 | 831.5 |
| 001 | 1,878 | 230 | 229 | 153 | 76 | 1,649 | 0 | 0 | 283.1 |
| 002 | 1,889 | 1,889 | 1,889 | 1,271 | 618 | 0 | 1,858 | 0 | 2,708.5 |
| 003 | 1,842 | 500 | 499 | 341 | 158 | 1,343 | 0 | 0 | 776.6 |
| 004 | 1,848 | 440 | 439 | 295 | 144 | 1,409 | 0 | 0 | 468.7 |
| 005 | 1,867 | 158 | 157 | 104 | 53 | 1,710 | 0 | 0 | 176.3 |
| 006 | 1,883 | 1,220 | 1,219 | 810 | 409 | 664 | 0 | 0 | 722.5 |
| 007 | 1,841 | 1,841 | 1,841 | 1,212 | 629 | 0 | 1,794 | 0 | 2,866.2 |
| 008 | 1,850 | 167 | 166 | 97 | 69 | 1,684 | 0 | 0 | 234.2 |
| 009 | 1,845 | 309 | 308 | 211 | 97 | 1,537 | 0 | 0 | 573.5 |
| 010 | 1,557 | 454 | 453 | 261 | 192 | 1,104 | 0 | 0 | 683.7 |
| 011 | 1,946 | 122 | 121 | 68 | 53 | 1,825 | 0 | 0 | 389.1 |
| 012 | 1,930 | 75 | 74 | 48 | 26 | 1,856 | 0 | 0 | 237.6 |
| 013 | 1,948 | 734 | 733 | 433 | 300 | 1,215 | 0 | 0 | 1,930.6 |
| 014 | 1,134 | 736 | 735 | 489 | 246 | 399 | 0 | 0 | 893.2 |
| 015 | 693 | 693 | 693 | 465 | 228 | 0 | 683 | 683 | 601.9 |
| 016 | 1,615 | 1,204 | 1,203 | 779 | 424 | 412 | 0 | 0 | 157.0 |
| 017 | 74 | 74 | 74 | 50 | 24 | 0 | 69 | 69 | 41.1 |
| 018 | 239 | 239 | 239 | 45 | 194 | 0 | 201 | 201 | 119.7 |
| total | 29,725 | 11,821 | 11,807 | 7,612 | 4,195 | 17,918 | 4,605 | 953 | 14,728.6 |

**Records.** [README](../../experiments/bytecode-image-20261201/README.md), [summary-3309.tsv](../../experiments/bytecode-image-20261201/summary-3309.tsv).

**Reproduce.**

```sh
ebpfos --bundle BUNDLE vm --image native --memory 7168 --idle-timeout 3600 --out OUT --publish-image PLAN --command 'sh image-check.sh'
```

Committed: `publish-image.sh`, `mini-plan.py`, `run-mini.sh`, `summarize.py`, `swap-loader.py`, `check`; plan produced by `python3 -m tools.release.bytecode`.

### D6. BusyBox whole-image measurement and early prototypes

**Problem.** Whole-image admission needs own-body admission and complete call closures per function.

**Change and scope.** Compiler and verifier cohorts over the BusyBox kernel set (own-body admission, closure completeness); no application run is recorded in these folders.

**Setup.** Cohorts `162136`, `201109`, `222602` and earlier (`STATUS-*.csv`).

| Metric | Historical stock `162136` | L1 previous `201109` | L1 completed `222602` |
| --- | ---: | ---: | ---: |
| Original IR measured / compiled | 20,965 / 13,964 | 20,965 / 14,227 | 20,965 / 14,198 |
| Own-body admitted / closure-complete | 2910 / 2699 | 2947 / 2728 | 2958 / 2737 |
| Frozen CORE measured / compiled / admitted / closed | 1926 / 782 / 73 / 59 | 1926 / 796 / 73 / 59 | 1926 / 795 / 73 / 59 |

**Records.** [m2-busybox-set README](../../experiments/m2-busybox-set/README.md), [STATUS.md](../../experiments/m2-busybox-set/STATUS.md), [CORE.md](../../experiments/m2-busybox-set/CORE.md), [MILESTONE.md](../../experiments/m2-busybox-set/MILESTONE.md); prototypes under [experiments/proto](../../experiments/proto/README.md) (typed-global contexts, the ACPI argument-local prefix boundary, the boolean-dispatch study) record construction boundaries and execution oracles and carry no application result.

**Reproduce.** `python3 experiments/proto/archive/typed-memory/typed-global-call-contexts/report.py` (from the proto README); BusyBox reports are generated by the committed scripts named in `STATUS.md`.

### D7. LTP and kselftest on the final image

**Problem.** Final-image correctness needs paired Native/AOT item results, including differing results and every exit status.

**Change and scope.** Run the retained LTP and kselftest lists on the two frozen images; this is a whole-image comparison with no scoped component publication.

**Setup.** Kernel `c6426300d8`, rung `04-isolation`, 4 vCPUs and 2048 MiB; one Native and one AOT execution per suite. Per-item timeouts are 60 seconds for LTP and 40 seconds for kselftest.

**Recorded runs.**

| Suite | Job | Execution commit | Items | Native pass | Native fail | Native skip | AOT pass | AOT fail | AOT skip | Same | Different | Unpaired |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| kselftest | 3428 | 2c43bb60605d69288264cb75cb0a4c8a0ff1024c | 125 | 69 | 50 | 6 | 68 | 51 | 6 | 124 | 1 | 0 |
| LTP | 3427 | 7705edbe7da311bf3a828f4d68f80a0ab72ccb11 | 214 | 199 | 8 | 7 | 199 | 8 | 7 | 214 | 0 | 0 |

| Suite | Item | Job | Native status | Native rc | AOT status | AOT rc | Native verdict lines | AOT verdict lines |
| --- | --- | ---: | --- | ---: | --- | ---: | ---: | ---: |
| kselftest | x86__mov_ss_trap_64 | 3428 | pass | 0 | fail | 143 | 0 | 0 |

| Suite | rc | Native items | AOT items |
| --- | ---: | ---: | ---: |
| kselftest | 0 | 69 | 68 |
| kselftest | 1 | 37 | 37 |
| kselftest | 4 | 6 | 6 |
| kselftest | 134 | 1 | 1 |
| kselftest | 139 | 3 | 3 |
| kselftest | 143 | 9 | 10 |
| LTP | 0 | 199 | 199 |
| LTP | 1 | 1 | 1 |
| LTP | 2 | 6 | 6 |
| LTP | 32 | 7 | 7 |
| LTP | 139 | 1 | 1 |

| Suite | pass rc | skip rc | fail rc |
| --- | --- | --- | --- |
| kselftest | 0 | 4 | 1, 134, 139, 143 |
| LTP | 0 | 32 | 1, 2, 139 |

| Parameter | LTP | kselftest |
| --- | --- | --- |
| Kernel gitlink | c6426300d83284b1a41d6fc039ca20944912e017 | c6426300d83284b1a41d6fc039ca20944912e017 |
| Rung | 04-isolation | 04-isolation |
| Queue class | kvm | kvm |
| Trial | 1796220441256933439 | 1796220442334055795 |
| Native executions | 1 | 1 |
| AOT executions | 1 | 1 |
| QEMU RAM MiB | 2048 | 2048 |
| QEMU vCPUs | 4 | 4 |
| Per-item timeout seconds | 60 | 40 |
| Queue return code | 0 | 0 |
| Runner return code | 0 | 0 |
| Compared items | 214 | 125 |
| Archive return codes checked | 428 | 250 |
| Archive verdict lists checked | 428 | 250 |

| Image | Recorded bytes | Recorded mtime |
| --- | ---: | --- |
| Native | 5006336 | 2026-11-24T16:42:10+00:00 |
| AOT | 6685696 | 2026-11-21T07:14:55+00:00 |

| Suite | Per-item CSV | Differences CSV | Counts | Execution, queue receipts, commands, guest records |
| --- | --- | --- | --- | --- |
| kselftest | [125 items](../../experiments/correctness/final-image-ltp-kselftest-20261202/kselftest/results.csv) | [1 item](../../experiments/correctness/final-image-ltp-kselftest-20261202/kselftest/differences.csv) | [summary](../../experiments/correctness/final-image-ltp-kselftest-20261202/kselftest/summary.json) | [execution](../../experiments/correctness/final-image-ltp-kselftest-20261202/kselftest/execution.json) |
| LTP | [214 items](../../experiments/correctness/final-image-ltp-kselftest-20261202/ltp/results.csv) | [0 items](../../experiments/correctness/final-image-ltp-kselftest-20261202/ltp/differences.csv) | [summary](../../experiments/correctness/final-image-ltp-kselftest-20261202/ltp/summary.json) | [execution](../../experiments/correctness/final-image-ltp-kselftest-20261202/ltp/execution.json) |

| Suite | Raw directory | Native archive bytes | AOT archive bytes |
| --- | --- | ---: | ---: |
| kselftest | /workspaces/store/trees/edit-loop-native/raw/final-image-kselftest-20261202 | 50737 | 209158 |
| LTP | /workspaces/store/trees/edit-loop-native/raw/final-image-ltp-20261202 | 38923 | 38906 |

| Preparation job | Return code | LTP selected | kselftest selected | kselftest missing | LTP host dry-run rc | kselftest host dry-run rc |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 3423 | 1 | 214 | 92 | 33 | | |
| 3425 | 0 | 214 | 125 | 0 | 0 | 0 |

| Record | File |
| --- | --- |
| Aggregate counts | [summary.csv](../../experiments/correctness/final-image-ltp-kselftest-20261202/summary.csv) |
| All differing items | [differences.csv](../../experiments/correctness/final-image-ltp-kselftest-20261202/differences.csv) |
| Preparation | [preparation.json](../../experiments/correctness/final-image-ltp-kselftest-20261202/preparation.json) |
| Run submissions | [runs.json](../../experiments/correctness/final-image-ltp-kselftest-20261202/runs.json) |
| Parameters and test input preparation | [config.json](../../experiments/correctness/final-image-ltp-kselftest-20261202/config.json) |
| Original 214-item list | [ltp-items.txt](../../experiments/correctness/final-image-ltp-kselftest-20261202/ltp-items.txt) |
| Original 125-item list | [kselftest-items.txt](../../experiments/correctness/final-image-ltp-kselftest-20261202/kselftest-items.txt) |

#### x86__mov_ss_trap_64

| Job | Arm | rc | Output bytes | EFLAGS.RF=0 lines | EFLAGS.RF=1 lines | Output |
| ---: | --- | ---: | ---: | ---: | ---: | --- |
| 3428 | Native | 0 | 964 | 6 | 1 | [gzip](../../experiments/correctness/final-image-ltp-kselftest-20261202/movss-3428-native.out.gz) |
| 3428 | AOT | 143 | 53272678 | 1268383 | 0 | [gzip](../../experiments/correctness/final-image-ltp-kselftest-20261202/movss-3428-aot.out.gz) |

| Record | File |
| --- | --- |
| Definition/section/object mapping | [CSV](../../experiments/correctness/final-image-ltp-kselftest-20261202/movss-definitions.csv) |
| Native component preparation | [script](../../experiments/correctness/final-image-ltp-kselftest-20261202/movss-prepare.py) |
| Host dry run, guest executions 0 | [JSON](../../experiments/correctness/final-image-ltp-kselftest-20261202/movss-dry-run.json) |

| Source | Definition | Statement |
| --- | --- | --- |
| arch/x86/kernel/hw_breakpoint.c:563 | hw_breakpoint_handler | args->regs->flags \|= X86_EFLAGS_RF |
| arch/x86/kernel/hw_breakpoint.c:587 | hw_breakpoint_exceptions_notify | return hw_breakpoint_handler(data) |

**Records.** [analysis.md](../../experiments/correctness/final-image-ltp-kselftest-20261202/analysis.md), [summary.csv](../../experiments/correctness/final-image-ltp-kselftest-20261202/summary.csv), [differences.csv](../../experiments/correctness/final-image-ltp-kselftest-20261202/differences.csv), [runs.json](../../experiments/correctness/final-image-ltp-kselftest-20261202/runs.json), [preparation.json](../../experiments/correctness/final-image-ltp-kselftest-20261202/preparation.json), [config.json](../../experiments/correctness/final-image-ltp-kselftest-20261202/config.json).

**Reproduce.** Commands and script paths in the records:

```sh
python3 experiments/correctness/final-image-ltp-kselftest-20261202/prepare.py
python3 experiments/correctness/final-image-ltp-kselftest-20261202/prepare.py kselftest
python3 experiments/correctness/final-image-ltp-kselftest-20261202/run.py dry-run
python3 experiments/correctness/final-image-ltp-kselftest-20261202/run.py ltp
python3 experiments/correctness/final-image-ltp-kselftest-20261202/run.py kselftest
```

### D8. Verifier option A-E counts for isolation and file systems

**Problem.** The number of verified functions alone does not record which verifier options each function uses.

**Change and scope.** Count option-use notes in retained verbose verifier logs, separately for the loaded program and the entry. The frozen verifier emits A-E notes; option F is unrecorded.

**Setup.** The records cover the every-tenth samples of the 04-isolation and 03-filesystems censuses, log level 15. Census log-level-zero entries and complete, rejected, infrastructure and incomplete records remain separate.

**Recorded runs.**

Counts of verified functions per option, from retained logs only.

Command: `python3 experiments/verified-share-options/count_options.py [CSV_DIRECTORY]`

Logs read:

- `/workspaces/store/trees/edit-loop-native/raw/option-use-filesystems-log15-20261202/options/03-filesystems-1899/verified-01.csv` (job 3435; replay script commit `485660bfff`)
- `experiments/verifier/census-option-reliance-20261122/04-log15/verified-01.csv` (job 1971 verbose replay at log level 15 of the every-tenth sorted sample of census 1802; host reader 1977; raw `/workspaces/store/trees/edit-loop-native/raw/option-use-log15-20261122`)
- `experiments/verifier/census-option-reliance-20261122/{04-isolation-1802,03-filesystems-1899}/summary.json` (`verified_log_levels`)
- `/workspaces/store/trees/edit-loop-native/raw/verified-census-post1100-20261121T153927Z/entries.csv`

Stored log level of verified entries in the censuses:

| Configuration | Verified entries | Log level 0 | Entries with option notes |
|---|---:|---:|---:|
| 04-isolation census 1802 | 20,980 | 20,980 | 0 |
| 03-filesystems census 1899 | 20,539 | 20,539 | 0 |
| post1100 census (job 1101) | 22,099 | 22,099 | 0 |

Option records (verbose log, level 15) exist for 2,089 of the 20,980 verified entries of 04-isolation census 1802 (the every-tenth sample; 9 further sample entries ended with a full 16 MiB log and keep unknown option sets). The frozen verifier emits use notes for A-E only.

| Configuration | Sample | Complete | Exporter verified | Rejected | Load infrastructure | Incomplete | Jobs | Script commit |
|---|---:|---:|---:|---:|---:|---:|---|---|
| 04-isolation | 2,098 | 2,089 | 2,098 | 0 | 0 | 9 | 1971, 1977 | 5fea444705 |
| 03-filesystems | 2,054 | 1,985 | 1,991 | 24 | 37 | 8 | 3435 | 485660bfff |

Option counts among complete records (loaded program / entry):

| Configuration | A | B | C | D | E | none of A-E |
|---|---:|---:|---:|---:|---:|---:|
| 04-isolation | 306 / 291 | 829 / 797 | 1,529 / 1,484 | 1,529 / 1,484 | 247 / 187 | 370 / 402 |
| 03-filesystems | 322 / 303 | 767 / 736 | 1,444 / 1,391 | 1,444 / 1,391 | 215 / 170 | 370 / 408 |

F: unrecorded.

Number of A-E options per function (loaded program / entry):

| Configuration | 0 | 1 | 2 | 3 | 4 | 5 |
|---|---:|---:|---:|---:|---:|---:|
| 04-isolation | 370 / 402 | 144 / 155 | 814 / 814 | 451 / 469 | 235 / 192 | 75 / 57 |
| 03-filesystems | 370 / 408 | 125 / 137 | 765 / 759 | 428 / 438 | 232 / 193 | 65 / 50 |

**Records.** [README.md](../../experiments/verified-share-options/README.md), [count_options.py](../../experiments/verified-share-options/count_options.py), [prepare_filesystems.py](../../experiments/verified-share-options/prepare_filesystems.py), [replay_filesystems.sh](../../experiments/verified-share-options/replay_filesystems.sh).

**Reproduce.** Commands and script paths in the records:

```sh
python3 experiments/verified-share-options/count_options.py
python3 experiments/verified-share-options/count_options.py /workspaces/store/trees/edit-loop-native/raw/option-use-filesystems-log15-20261202/options/03-filesystems-1899
bash experiments/verified-share-options/replay_filesystems.sh
```

### D9. Registered BPF run statistics on Native and AOT images

**Problem.** An execution-coverage observation needs a stated counter interface and population; registered-program counters may leave total executed definitions unrecorded.

**Change and scope.** Enable kernel.bpf_stats_enabled and enumerate registered BPF programs on each frozen Native/AOT workload arm. Counter observations apply to registered programs; complete static-AOT/direct-call execution totals remain unknown.

**Setup.** Kernel `c6426300d8`, rung `04-isolation`, 4 vCPUs and 2048 MiB, one Native/AOT pair for nginx, PostgreSQL, Redis and LLVM. Job 3422 used commit `802d00d7122705dd8e1c5908a384b094ef7205c2`.

**Recorded runs.**

Job 3422; queue returncode 0. Submitted and recorded runtime commit: `802d00d7122705dd8e1c5908a384b094ef7205c2`.

Kernel `c6426300d8`; rung `04-isolation`; 2,048 MiB; 4 guest vCPUs; one Native/AOT pair per workload. Commands and parameters are in [plan.json](../../experiments/correctness/executed-bpfstats-20261202/plan.json) and [executions.json](../../experiments/correctness/executed-bpfstats-20261202/executions.json). Queue records are [request.json](../../experiments/correctness/executed-bpfstats-20261202/request.json) and [receipt.json](../../experiments/correctness/executed-bpfstats-20261202/receipt.json).

Census: 31,692 definitions. Running eBPF set: 31,691 names, from the census joined to `replacement=jit` in the frozen AOT ELF tier table. Each arm retains 42,236 program-to-function mapping rows from the export manifest.

`kernel.bpf_stats_enabled=1`; enumeration uses BPF_PROG_GET_NEXT_ID, BPF_PROG_GET_FD_BY_ID and BPF_OBJ_GET_INFO_BY_FD. Program names join to manifest program names truncated to 15 bytes; a unique candidate supplies the definition name. Cumulative counters reduce by maximum per program per guest. Definition counts and unions use distinct names; snapshots are not summed as independent execution counts.

| Workload | Image | Snapshots | Registered programs | run_cnt sum | run_time_ns sum | Definitions with run_cnt > 0 | Share of 31,691 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| nginx | native | 32 | 0 | 0 | 0 | 0 | 0.000% |
| nginx | aot | 31 | 0 | 0 | 0 | 0 | 0.000% |
| postgres | native | 39 | 0 | 0 | 0 | 0 | 0.000% |
| postgres | aot | 37 | 0 | 0 | 0 | 0 | 0.000% |
| redis | native | 69 | 0 | 0 | 0 | 0 | 0.000% |
| redis | aot | 74 | 0 | 0 | 0 | 0 | 0.000% |
| llvm | native | 227 | 0 | 0 | 0 | 0 | 0.000% |
| llvm | aot | 220 | 0 | 0 | 0 | 0 | 0.000% |
| union | native | 367 | 0 | 0 | 0 | 0 | 0.000% |
| union | aot | 362 | 0 | 0 | 0 | 0 | 0.000% |

All 8 arms: stats-enable rc 0; collector rc 0; enumeration errors 0; positive mapping ambiguities 0. Every retained snapshot has an empty registered-program array. Registered-program counter totals above are sums over these arrays. Complete executed-definition totals, including static AOT bodies and direct calls outside those counters, remain `null` (unknown). The 0.000% column is the share observed through this counter interface.

The service observation window includes setup, warmup, measurement and teardown. The LLVM window includes compilation setup and build. Raw snapshots, enable/collector status and per-program/definition CSVs are in each `<workload>-<image>/` directory; per-arm mapping tables are retained as gzip JSON. [results.csv](../../experiments/correctness/executed-bpfstats-20261202/results.csv), [results.json](../../experiments/correctness/executed-bpfstats-20261202/results.json), [union.json](../../experiments/correctness/executed-bpfstats-20261202/union.json) and [union-definitions.csv](../../experiments/correctness/executed-bpfstats-20261202/union-definitions.csv) retain the reductions.

| Workload metric | Unit | Native | AOT |
| --- | --- | ---: | ---: |
| nginx.requests | requests/s | 37460.98 | 30171.55 |
| nginx.p99 | ms | 12.23 | 8.52 |
| postgres.transactions | transactions/s | 1890.930373 | 1771.31118 |
| postgres.latency | ms | 8.461 | 9.033 |
| postgres.p99 | ms | 38.128 | 41.447 |
| redis.set | requests/s | 28519.28 | 26437.54 |
| redis.set.p99 | ms | 5.967 | 6.183 |
| redis.get | requests/s | 33271.23 | 30472.94 |
| redis.get.p99 | ms | 3.831 | 4.351 |
| llvm.wall_ns | ns | 253240680368 | 252514076794 |
| llvm.library_bytes | bytes | 9835288 | 9835288 |
| llvm.returncode | rc | 0 | 0 |
| llvm.elf_returncode | rc | 0 | 0 |
| llvm.validation_returncode | rc | 0 | 0 |

Nginx request error counters: 0 in both arms. LLVM target: `LLVMCore`, parallelism 4; library size 9,835,288 bytes in both arms. Service metrics and LLVM measurements remain in the copied per-arm metrics and workload result files. No cohort was rerun for this reduction.

**Records.** [analysis.md](../../experiments/correctness/executed-bpfstats-20261202/analysis.md), [plan.json](../../experiments/correctness/executed-bpfstats-20261202/plan.json), [executions.json](../../experiments/correctness/executed-bpfstats-20261202/executions.json), [request.json](../../experiments/correctness/executed-bpfstats-20261202/request.json), [receipt.json](../../experiments/correctness/executed-bpfstats-20261202/receipt.json), [results.csv](../../experiments/correctness/executed-bpfstats-20261202/results.csv), [results.json](../../experiments/correctness/executed-bpfstats-20261202/results.json), [union.json](../../experiments/correctness/executed-bpfstats-20261202/union.json), [llvm-results.csv](../../experiments/correctness/executed-bpfstats-20261202/llvm-results.csv).

**Reproduce.** Commands and script paths in the records:

```sh
python3 experiments/correctness/executed-bpfstats-20261202/run.py --dry-run
python3 experiments/correctness/executed-bpfstats-20261202/run.py --commit 802d00d7122705dd8e1c5908a384b094ef7205c2
python3 experiments/correctness/executed-bpfstats-20261202/run.py --report-only
```
