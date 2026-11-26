# Async readahead timing cohort1792

Question: does the admitted page_cache_async_ra version reduce libbpf build time?
Setup: frozen c642 kernel/Native image,2048MiB4vCPU, original libbpfmake-j4
and nginx/Redis/PostgreSQL commands, five alternating pairs, single publisher
and matching build cgroups. Package1734 and report1735 reused. Candidate is
verified in the ordinary load; the item19 report is open because the original
was rejected (memory_bounds), so it is not a full proof. Witness1787 observed
one entry (make) in one full build; no per-arm count or effect-size claim.

| Pair | Control seconds | Candidate seconds | Delta seconds |
|---|---:|---:|---:|
| 0 | 90.083009267 | 92.149888253 | +2.066878986 |
| 1 | 65.801232691 | 84.277723366 | +18.476490675 |
| 2 | 64.712306519 | 63.426730343 | -1.285576176 |
| 3 | 81.438771216 | 98.383663395 | +16.944892179 |
| 4 | 43.395073306 | 36.656505751 | -6.738567555 |

All10 arms completed successfully. Only2/5 candidates were faster; median
paired delta is +2.066878986s (3.141% of median control 65.801232691s).
The original keep rule requires all5 faster and median delta at most -0.5%
of median control. Conclusion: withdraw; no kept gain or time to first gain.

All build/ELF, three service client/worker, five named byte snapshots and final
pg_amcheck return codes are0. All five candidates loaded verified1/trusted0,
published/restored1/1 with errors0. The after-withdraw byte snapshot occurs
inside the loader child before outer restoration; it is not post-restoration
integrity proof. Actual restoration is recorded separately in the receipts.

Nginx timeouts: control56, candidate24; retained despite clientrc0.
All other recorded nginx connect/read/write/HTTP errors are0. Service p99 values
below are per-arm milliseconds; client results and errors remain in result.json.

| Pair | Arm | nginx p99 | Redis SET p99 | Redis GET p99 | PostgreSQL p99 |
|---|---|---:|---:|---:|---:|
| 0 | image | 1200.0 | 86.015 | 67.839 | 1996.653 |
| 0 | upstream | 776.42 | 83.775 | 44.991 | 1559.974 |
| 1 | upstream | 1010.0 | 83.583 | 186.111 | 2644.861 |
| 1 | image | 759.99 | 62.975 | 47.871 | 1561.231 |
| 2 | image | 792.43 | 57.823 | 45.119 | 1136.488 |
| 2 | upstream | 751.34 | 61.023 | 45.023 | 1220.867 |
| 3 | upstream | 1360.0 | 60.159 | 44.959 | 2228.857 |
| 3 | image | 479.42 | 54.015 | 45.983 | 3546.468 |
| 4 | image | 553.91 | 39.295 | 23.983 | 625.655 |
| 4 | upstream | 52.47 | 42.335 | 34.975 | 277.059 |

Host load/runqueue wait are retained per arm in windows.csv, including load1
max112.9; no arm was excluded or repeated. Diagnostic INFO progress queries
are disclosed co-load, and there was no debugger in the timed arms. The varying
host context and single cohort limit attribution; these are the measured paired
observations, not an isolated effect estimate. All raw output remains at
`/workspaces/store/trees/edit-loop-native/raw/usecase-applications/20261126-will-next4-ra-async-build-r2`. No replacement cohort is submitted.
