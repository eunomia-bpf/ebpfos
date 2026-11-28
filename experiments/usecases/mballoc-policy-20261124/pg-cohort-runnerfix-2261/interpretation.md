# Complete per-file policy cohort2261

RQ2, following ../pg-cohort-plan.md, for case-study4 per-file allocation policy.

The repaired five-pair cohort is complete. Both prewritten application judgments are **WITHDRAW**: scan benefit (image minus r4) median **-93.107ms**, TPS benefit (r4 minus image) median **-18.032753TPS**. Paired relative medians are-4.676934% and-2.391107%. Original functional/publication outcomes pass. No first-pair selection, quiet-host gate, outlier exclusion or repeat. The observed per-file layout reduction is reported separately and is not promoted to an application KEEP.

2261 completed0,2026-11-28 11:13:26.056598681Z to12:11:40.674613526Z; reader2262 completed0. Same existing Native image,2GiB/fourvCPU host0-3, fresh copy of the marked8GiB template per arm. EXT4_NODUMP_FL marks relation files (policy class1) and EXT4_UNRM_FL marks WAL (class2). Relation windows round to16MiB units aligned to the filesystem stripe; WAL windows round to16MiB segment boundaries. Unmarked files retain the original window calculation. These are inheritable inode flags, not quota project IDs: r3 project-feature mounting failed on the frozen CONFIG_QUOTA=n kernel, and r4 uses the no-project-feature flag template. Both arms use the same marked data/WAL paths. Existing trusted r4 package is reused, no compilation. Scale200/20M accounts,heap2685902848B before timing exceeds MemTotal2088779776B in every arm; one aggregate scan before5s warmup, then seed42/prepared/c16j4/T60. Planner/cache/mount/device settings are unchanged. Default peer clients run once and servers remain through phase probes.

The old named faults and runner-only repairs are in ../pg-cohort-runner-repair-20261128.md: missing service hold, finite-client observation rejection, redirected-output silence without real progress, and end-of-guest mount cleanup for the host layout reader. Old failures stay intact. No kernel/image/compiler/verifier/JIT change or new gate.

## All five new pairs

| Pair | Image scan ms | r4 scan ms | Scan benefit ms | Image TPS | r4 TPS | TPS benefit |
|---|---:|---:|---:|---:|---:|---:|
| 00 | 2052.695000 | 1883.595000 | 169.100000 | 263.880210 | 750.722271 | 486.842061 |
| 01 | 1990.770000 | 2083.877000 | -93.107000 | 1039.715868 | 796.296921 | -243.418947 |
| 02 | 1881.735000 | 3891.425000 | -2009.690000 | 463.118312 | 993.734454 | 530.616142 |
| 03 | 1886.225000 | 1889.547000 | -3.322000 | 754.159245 | 736.126492 | -18.032753 |
| 04 | 1871.028000 | 2855.345000 | -984.317000 | 397.763202 | 343.566476 | -54.196726 |

Orders are image/r4 for00,02,04 and r4/image for01,03. Each arm boots once. The two metric decisions are independent under ../pg-cohort-plan.md; neither has a positive five-pair median.

## Original service tails and host context

| Pair/arm | PG p99 ms | HTTP p99 ms | SET p99 ms | GET p99 ms | Host max load | vCPU wait ms |
|---|---:|---:|---:|---:|---:|---:|
| 00/original | 1029.778000 | 67.430000 | 20.031000 | 12.951000 | 25.530000 | 76330.014735 |
| 00/r4 | 59.879000 | 8.090000 | 14.687000 | 6.959000 | 18.690000 | 3134.408540 |
| 01/original | 51.021000 | 7.140000 | 13.287000 | 4.671000 | 25.520000 | 964.520050 |
| 01/r4 | 296.327000 | 8.840000 | 14.167000 | 7.183000 | 20.980000 | 5301.091257 |
| 02/original | 659.957000 | 27.920000 | 16.911000 | 8.983000 | 11.320000 | 645.788170 |
| 02/r4 | 32.882000 | 7.770000 | 15.159000 | 5.183000 | 17.080000 | 430.374420 |
| 03/original | 331.365000 | 7.460000 | 13.519000 | 4.431000 | 19.240000 | 212.095720 |
| 03/r4 | 310.851000 | 6.800000 | 12.943000 | 4.783000 | 14.740000 | 234.336850 |
| 04/original | 606.871000 | 6.780000 | 12.023000 | 6.479000 | 15.010000 | 558.614350 |
| 04/r4 | 819.544000 | 19.740000 | 22.783000 | 8.647000 | 17.900000 | 157228.776976 |

The host recorder starts at client release after the scan; these are client-window contexts, not measured scan-window contention. Shared host load/queue variation is retained without changing the median decision. It does not establish a universal causal slowdown or significance. All original request-error fields are in service-request-errors.json, without adding a zero-request-error gate.

## Two retained historical pairs, separate

| Old pair | Image scan ms | r4 scan ms | Scan benefit ms | Image TPS | r4 TPS | TPS benefit |
|---|---:|---:|---:|---:|---:|---:|
| 00 | 1882.502 | 1978.911 | -96.409 | 390.726374 | 459.457596 | 68.731222 |
| 01 | 1907.081 | 1837.516 | 69.565 | 84.583208 | 271.546134 | 186.962926 |

These two old pairs are not pooled with2261. The old overlap/phase failures and five incomplete idle-stop guests remain in the original CSVs/archives. Their incomplete directory populations also do not establish comparable historical per-file extent gains.

## Per-file layout, all five new pairs

All10400 per-file measurements are in per-file-extents.csv. These are the existing read-only debugfs measurements after successful normal unmount in each arm. No journal repair or image recomputation is used. Two stable-size1GiB relation files give a bounded observed layout reduction: paired median2 fewer extents per file. This is descriptive and introduces no extent-only KEEP criterion.

| Pair | File16396 image/r4 extents | File16396.1 image/r4 extents | Paired total reduction over these2GiB |
|---|---:|---:|---:|
| 00 | 58/57 | 21/19 | 3 |
| 01 | 58/56 | 21/22 | 1 |
| 02 | 59/55 | 22/20 | 6 |
| 03 | 57/55 | 27/19 | 10 |
| 04 | 56/56 | 27/27 | 0 |

Per-file reductions are[1,2,4,2,0] and[2,-1,2,8,0]; both medians are2. The paired sum has median3, not the sum of separate medians. The second file worsens in pair01 and both tie in pair04; these observations are retained. Tail16396.2 has different sizes in every pair after the different transaction totals, so its counts are not equal-work comparisons. Some index paths are not common across all arms; missing matches are blank in matched-relation-files.csv, never zero. Full data includes the non-improved and unequal-size files. WAL also uses the separate EXT4_UNRM_FL16MiB segment-window rule; WAL observations are not attributed to the relation-file rule alone.

## Original outcomes and retained artifacts

All ten runner and extent-measure returncodes are0. All90 recorded launch/scan/pg_amcheck/client/worker codes and40 phase-integrity codes are0; all ten unmount codes0 are recorded separately. Every pgbench reports failed transactions0, and every recorded nginx connect/read/write/timeout/HTTP error field is0. These observations do not add a zero-request-error acceptance gate. Five final r4 receipts each load trusted1/verified0 and publish/restore1/1 entry with publication/restoration errors0. Existing ordinary-verifier rejection is retained and trusted execution does not establish static verification.

The actual path has startup publication in the database cgroup and a nested global publication during the client window. A final single receipt does not separately reconstruct both transactions. Finite client flags stay recorded; the service lifecycle keeps probes available through withdrawal. No persistent installation or object-retirement proof is claimed.

The139-item upstream live experiment is a separate completed record; this cohort contains ten closed arm archives(1950 original files) and33 cohort-metadata files:1983 original files in11 archives totaling20473102B. It also preserves all ten per-file CSVs,EXPLAIN/PG/service logs,host traces,source inputs and returncodes. Historical first-pair snapshots remain dated observations and do not override this complete five-pair result.

Parent2261 sampled peakRSS2403147776/PSS2381125632B,RSS-fallback field5,8GiB reference not exceeded,owned live0. Reader2262 peakRSS26562560/PSS19709952B,4GiB not exceeded,owned live0. Queue requests/receipts/memory records are alongside.

Ten8GiB images stay in Workspace as coordinator-managed lossless gzip files, excluded from every Git archive. COMPRESSED-latest.txt and storage-observed.json show the later storage snapshot; raw-manifest.json retains the earlier point-in-time raw/gzip observations. The coordinator compresses only measured closed unheld images, and compression may overlap later boots. That shared resource activity is context, not a quiet-host gate or rerun reason. No decompression was needed for reporting; gunzip before any future image-dependent operation.

The authorized named-defect rerun is complete. The two application benefits are withdrawn under the unchanged medians; the per-file extent observations remain visible. Old failed rows and old two pairs are preserved separately. No repeat for host variation, alternative timing, percentage thresholds, additional checks or paper edits.
