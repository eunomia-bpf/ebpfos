# VM comparison

## Job 3426 checkpoint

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

Raw: /workspaces/store/trees/edit-loop-native/raw/vm-compare-20261202/cohort. Kernel and images remain c6426300d8 and the retained tree inputs. The Native boot knob covers more paths than the two-entry component. The remaining application, setting-change and RSS comparison rows await the continuation.


## Recorded A/B windows (jobs 3426 and 3429)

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
