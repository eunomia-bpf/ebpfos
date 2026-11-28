# Live upstream ext4 PostgreSQL result,2259

The question is whether the retained mixed upstream filesystem/page-cache graph improves PostgreSQL TPS while the same applications stay running. The complete first usable five-pair result is **WITHDRAW**, under the prewritten rule in ../plan.md: median upstream-minus-image TPS must exceed0 with original outcomes passing. Median is **-32.625146923TPS** (paired relative median-5.768078108%). The positive first pair is retained. No contention-based exclusion, tuning or repeat.

2259 completed0,10:48:14.359080170Z to11:13:25.119783229Z; reader2260 completed0. One existing Native boot,2GiB/fourvCPU pinned0-3, the existing4GiB ext4 data-disk snapshot, scale1/seed42/prepared/c16j4/shared_buffers128MB/warm5s. PG runs continuously before cold publication; native ALRM ends it after the controller. The printed T2147483647 is its upper horizon, not elapsed duration. No kernel/image/component/compiler rebuild. Same16 persistent HTTP/Redis host clients; no service restart. The candidate is the actual mixed per-file upstream selection, not a complete v7.2 kernel. Source effects and workload limits were read and recorded before guests in ../../upstream-diffs/commit-notes-20261128.md.

## Five disjoint pairs

| Pair | Image segment | Upstream segment | Image TPS | Upstream TPS | Difference TPS | Image p99 ms | Upstream p99 ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0 | 0 | 1 | 326.825566 | 560.855573 | 234.030007 | 425.479000 | 133.925000 |
| 1 | 2 | 3 | 565.615554 | 532.990407 | -32.625147 | 133.791000 | 149.543000 |
| 2 | 4 | 5 | 372.788163 | 272.795967 | -99.992196 | 332.304000 | 403.230000 |
| 3 | 6 | 7 | 292.795801 | 289.492421 | -3.303380 | 384.719000 | 405.385000 |
| 4 | 8 | 9 | 303.381376 | 267.756484 | -35.624892 | 358.363000 | 424.967000 |

PG p99 paired difference median is+20.666ms, descriptive only; primary judgment is TPS. B10 is the postrestore observation and is not a sixth pair. The eleven windows are one time-ordered boot, not independent boot replications.

## Every original window

Cells show throughput/p99ms; PG throughput isTPS, other streams requests/s. PG uses guest realtime completion windows; network streams retain the original host-received marker attribution. Host/guest durations and clocks are retained separately in segments.csv.

| Segment | Selection | PG | HTTP selected | HTTP peer | Redis SET | Redis GET | Host max load | Four-vCPU wait ms |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 0 | image | 326.826/425.479 | 715.741/19.724 | 718.932/19.696 | 693.013/26.279 | 696.532/25.989 | 12.81 | 21796.269 |
| 1 | upstream | 560.856/133.925 | 829.679/14.453 | 848.371/14.222 | 908.307/15.150 | 915.791/14.924 | 11.72 | 22575.128 |
| 2 | image | 565.616/133.791 | 832.211/14.527 | 827.015/14.409 | 912.921/14.962 | 912.854/14.836 | 9.81 | 22654.609 |
| 3 | upstream | 532.990/149.543 | 816.990/15.189 | 790.354/15.341 | 869.034/16.165 | 881.838/16.000 | 8.93 | 22789.918 |
| 4 | image | 372.788/332.304 | 824.847/15.624 | 922.940/14.992 | 724.067/22.264 | 728.829/22.436 | 11.64 | 37435.937 |
| 5 | upstream | 272.796/403.230 | 835.789/15.883 | 923.202/15.936 | 646.359/24.038 | 642.953/23.926 | 15.79 | 43310.549 |
| 6 | image | 292.796/384.719 | 846.176/18.783 | 882.930/16.872 | 600.068/27.334 | 600.971/26.953 | 17.67 | 45223.851 |
| 7 | upstream | 289.492/405.385 | 785.741/15.823 | 848.255/15.815 | 618.980/23.688 | 623.356/23.673 | 19.62 | 44602.109 |
| 8 | image | 303.381/358.363 | 819.273/16.675 | 888.397/15.441 | 621.302/25.137 | 620.791/25.065 | 19.82 | 43935.122 |
| 9 | upstream | 267.756/424.967 | 838.769/16.992 | 895.139/16.013 | 596.147/25.619 | 593.473/25.542 | 20.45 | 45672.265 |
| 10 | image | 271.724/416.418 | 877.583/16.835 | 902.583/16.167 | 593.145/27.423 | 602.752/27.010 | 21.12 | 46773.947 |

Host max-load range8.93–21.12 and runqueue wait21796.269–46773.947ms are retained, not used as gates. These shared-host observations do not establish a universal upstream Linux regression or statistical significance.

## Other streams, same five pairs

| Stream | Median throughput difference | Median paired percent | Median p99 difference ms |
|---|---:|---:|---:|
| postgres/selected | -32.625147 | -5.768078 | 20.666000 |
| http/selected | 10.941745 | 1.326518 | 0.259885 |
| http/peer | 0.261848 | 0.028371 | 0.572562 |
| redis/selected | -25.155726 | -4.048870 | 0.481830 |
| redis-get/selected | -27.317856 | -3.397749 | 0.476190 |

## Switch observations

The control-call wall is measured inside the guest. Marker spans include surrounding Python/observation work; host UART reception differs from guest timestamps. Network response gaps use received host brackets, PG uses guest realtime brackets. Neither an app response gap nor a marker span is an isolated all-CPU kernel pause.

| Update | Call wall ms | Guest marker ms | PG gap ms | HTTP selected gap ms | HTTP peer gap ms | SET gap ms | GET gap ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0.871327 | 5.305777 | 245.425000 | 10.042078 | 11.398146 | 10.904626 | 9.322554 |
| 2 | 0.244004 | 1.132283 | 152.967000 | 10.918206 | 14.854087 | 13.518260 | 12.002858 |
| 3 | 0.166613 | 1.443999 | 172.225000 | 13.054030 | 13.449939 | 16.914931 | 17.658886 |
| 4 | 0.372908 | 1.029561 | 243.060000 | 16.205996 | 12.304415 | 9.439596 | 10.783953 |
| 5 | 0.096762 | 0.862247 | 591.061000 | 9.220202 | 15.585463 | 21.980276 | 15.565573 |
| 6 | 0.326966 | 0.657423 | 337.419000 | 12.150772 | 13.108312 | 16.478902 | 16.905581 |
| 7 | 0.144483 | 5.487930 | 1115.719000 | 22.095328 | 29.083693 | 128.655859 | 128.554407 |
| 8 | 0.054031 | 0.298466 | 107.054000 | 29.922811 | 27.058071 | 24.801815 | 23.115070 |
| 9 | 0.259905 | 2.244385 | 923.614000 | 22.278342 | 9.426786 | 22.475407 | 25.371517 |
| 10 | 0.424038 | 0.435529 | 500.931000 | 16.479383 | 12.049870 | 16.774639 | 28.977382 |

Cold publication received bracket1034938.868012ms covers the whole cold loader, not an atomic switch. Network max completion gap1263.197665ms is retained; a PG cold bracket cannot be reconstructed without a guest-clock bootstrap-begin marker. Bootstrap restore guest span11.144213ms; prepared graph1024.672280ms. Final detach guest span21.994511ms, received span4.087324ms, maximal observed PG gap3451.279ms; the clock/scheduling distinctions are retained rather than equated.

## Original outcomes and resident cost

496458/496458 transaction-log rows match the final pgbench count; parser errors[] and failed transactions0. pgbench,pg_amcheck and loader return0. All8000 Redis keys and HTTP bytes/connection identities pass; client errors and mismatches are empty. Actual component loads trusted842/verified0, bootstrap entry bindings800/800 and operation maps36/36 published/restored with both errors0. The prepared graph has614 unique function members/36 maps; all ten policy updates and final detach0. The fixed map_create dependency separately loads trusted1 and publishes/restores1/1/errors0. None of these trusted loads establish static verification or alter the frozen census.

The same842 program references remain held through restored-image selection: JIT24425202B,reported memlock14872576B,holder RSS18972672B. These are separate fields, not an additive actual resident total; shared maps/BTF and allocator costs are outside that sum. released_programs0 is the in-run record. Holder release at VM shutdown is not proof of stored-object retirement; VERIFY owns2472 and no reclamation claim blocks this result.

Parent2259 peakRSS3485765632/PSS3474552832B,twoRSS-fallback observations,12GiB not exceeded,owned live0. Posthoc2260 peakRSS651456512/PSS644190208B,4GiB not exceeded,owned live0. Full original139 files are in five archives totaling133258518B, plus complete compressed source-result,55stream-window rows,25pair-stream rows,16network timestamp populations and16PG client populations. Resources and every original clock/latency record remain linked; no missing values were filled from another arm.

2238 and2244 remain incomplete failed exports with their original data preserved.2259 repairs the named completion/lifetime/native-stop adapter faults, with no repeated completed usable cohort. The only primary conclusion is WITHDRAW under the original median rule; no noise rerun is requested.
