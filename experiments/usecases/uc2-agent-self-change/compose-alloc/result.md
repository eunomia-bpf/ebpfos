# LLVM build and npm test at once, four windows in one boot (job 3404)

Job 3404, runner commit 549d71bade (`compose_alloc.py`, `compose-alloc-plan.json`), one cohort. Kernel c6426300d8, Native image, package `agent-next10-idmap-count1-20261126` (proposal 1875, `map_id_range_up`), guest 4 vCPUs and 12288 MiB. Raw: `/workspaces/store/trees/edit-loop-native/raw/usecase-applications/20261201-compose-alloc-llvm-npm`.

Windows: a original; b proposal 1875 machine-wide; c proposal 1875 published only to the cgroup `build-llvm`; d original. In each window the LLVM build (cmake configure and LLVMCore, `--parallel 4`, cgroup `build-llvm`, cgroup id 13) and the npm 9.2.0 suite (`--no-coverage --jobs=4`, cgroup `build-npm`, cgroup id 28) start together on fresh overlays.

live_entries.py on the package: target `map_id_range_up`, refused {}.

| Window | Publication | LLVM wall s | npm wall s | LLVM rc / validation / elf | npm rc / validation | libLLVMCore.a bytes | cmp with window a | published / restored | tiers (verified / trusted) |
|---|---|---|---|---|---|---|---|---|---|
| a | none | 355.701768619 | 128.203524485 | 0 / 0 / 0 | 1 / 1 | 9835288 | reference | | |
| b | machine | 242.925700498 | 91.42166122 | 0 / 0 / 0 | 1 / 1 | 9835288 | rc 0 | 1 / 1 (publication rc 0) | 0 / 1 |
| c | build cgroup | 266.194919706 | 88.52060383 | 0 / 0 / 0 | 1 / 1 | 9835288 | rc 0 | 1 / 1 (publication rc 0) | 0 / 1 |
| d | none | 244.301925073 | 89.522378293 | 0 / 0 / 0 | 1 / 1 | 9835288 | rc 0 | | |

Controller, wrapper and launch return codes are 0 in every window and workload. The npm summary lines in every window read: Suites 1 failed, 105 passed, 1 skip, 107 of 107; Asserts 1 failed, 4207 passed, 2 skip, of 4210 (the full per-window text is in `results.csv`).

Guest uptime brackets (start, end, seconds): LLVM a 4.38-361.58, b 363.95-607.09, c 607.40-873.70, d 874.05-1118.47; npm a 4.38-134.11, b 363.95-455.79, c 607.40-696.19, d 874.05-964.04.

Host and guest as recorded (contention.json, whole guest marker window of 1114.418 s): host_load1_max 18.56, 947 host samples, host vCPU run-queue wait total 13246.84 ms (vCPU 0 to 3: 4496.89, 3285.30, 2892.69, 2571.97 ms), guest steal ticks 0 on every CPU. Per-window host values are not recorded by this runner.

Files: `results.csv`, `metrics.json`, `contention.json`, `live-entries.json` in the raw folder; per-window child resource use (user and system seconds, maximum RSS) is in `metrics.json`.
