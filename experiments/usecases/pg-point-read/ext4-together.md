# PostgreSQL, Redis and nginx on ext4 files, four windows (job 3399)

Runner ext4_together.py at commit 726d014731, job 3399, raw output /workspaces/store/trees/edit-loop-native/raw/compose-ext4-cohort (in the same tree: ext4-result.json, ext4-metrics.csv copied here as ext4-together.csv). One boot, 4 vCPUs, 2048 MiB, host CPUs 0-3, canonical ext4 data disk (snapshot). PostgreSQL /data/pg TPC-B-like prepared, 16 clients 4 threads; nginx /data/nginx, wrk -t4 -c32; Redis /data/redis with append-only file (everysec), redis-benchmark 32 clients. 5 s warmup and 40 s measurement per window, all three clients at once, started at the controller begin marker (segment 75 s). Windows: a image (Native ext4), b upstream ext4 package machine-wide, c the same package selected for the cgroup /sys/fs/cgroup/nginx-wakeup only, d image. Clients run from the root cgroup.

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

| Window | host load1 max | vCPU run-queue wait ms | steal-free guest seconds | nginx page cmp rc | Redis sampled / STRLEN not 256 | Redis DBSIZE | pg_amcheck rc | window launch rc |
|---|---:|---:|---:|---:|---|---:|---:|---:|
| a | 6.06 | 45.20803 | 520.02-560.49 | 0 | 50 / 0 | 63158 | 0 | 0 |
| b | 12.01 | 215.15214 | 590.32-630.72 | 0 | 50 / 0 | 63158 | 0 | 0 |
| c | 12.89 | 367.6142 | 660.04-700.91 | 0 | 50 / 0 | 63158 | 0 | 0 |
| d | 10.64 | 89.71765 | 729.55-770.44 | 0 | 50 / 0 | 63158 | 0 | 0 |

Publication (image-link receipt): linked 730, restored 730, publication error 0, restoration error 0, loaded programs {'verified': 0, 'trusted': 772}, return code 0.
Controller: selections [(0, 'image', 0, 2), (1, 'global', 0, 3), (2, 'scoped', 0, 4), (3, 'image', 0, 5)]; transitions [(1, 1, 0, 1.183), (2, 2, 0, 0.045), (3, 0, 0, 0.132)]; detach return code 0; loader rc 0; scoped predicate cgroup {'cgroup': None, 'cgroup_id': None, 'scoped_predicate_cgroup': '/sys/fs/cgroup/nginx-wakeup', 'scoped_predicate_cgroup_id': 28, 'policy_sequence': ['image', 'global', 'scoped', 'image']}.
live_entries.py on the recorded 842-entry package (kernel image native.vmlinux): 614 text targets, 70 refused, 544 accepted; the 70 refused entries and their 70 objects were removed from image.tsv, 4178 rows from functions.tsv (0 from operations.tsv); the package run has 772 rows. The refused targets and reasons are in the raw folder live-entries.json.

Preceding runs of the same runner: job 3379 and 3383 (stopped at image-link ENOENT and at three segments, before the fixes in commits f2db840ce5 and d3f5dd681a) and job 3388 (3 s windows, four windows ran, checks as above); their raw folders are compose-ext4-preflight, -preflight2, -preflight3 in the same tree.
