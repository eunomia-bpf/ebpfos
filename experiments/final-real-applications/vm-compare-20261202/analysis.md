# VM comparison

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
