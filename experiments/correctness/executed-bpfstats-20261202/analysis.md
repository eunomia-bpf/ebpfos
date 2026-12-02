# Registered BPF program counters

Job 3422; queue returncode 0. Submitted and recorded runtime commit: `802d00d7122705dd8e1c5908a384b094ef7205c2`.

Kernel `c6426300d8`; rung `04-isolation`; 2,048 MiB; 4 guest vCPUs; one Native/AOT pair per workload. Commands and parameters are in [plan.json](plan.json) and [executions.json](executions.json). Queue records are [request.json](request.json) and [receipt.json](receipt.json).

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

The service observation window includes setup, warmup, measurement and teardown. The LLVM window includes compilation setup and build. Raw snapshots, enable/collector status and per-program/definition CSVs are in each `<workload>-<image>/` directory; per-arm mapping tables are retained as gzip JSON. [results.csv](results.csv), [results.json](results.json), [union.json](union.json) and [union-definitions.csv](union-definitions.csv) retain the reductions.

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
