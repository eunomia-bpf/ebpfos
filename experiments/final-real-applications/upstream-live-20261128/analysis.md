# Reviewer item1: live upstream component replacement

Virtio2235 completed with **KEEP** under the rule written in e5a9c66d75: five disjoint selected-interface HTTP p99 differences(upstream-baseline) have median **-0.482290ms**. The original application outcomes passed. This is a measured within-boot comparison; the bindings were restored at completion, with no persistent installation or kernel reclamation claim.

The unchanged101-entry upstream source package was reused from virtio-net-retained-runtime-20261124. [Source/commit/list evidence](../upstream-diffs/commit-notes-20261128.md) records the direction: the selected rc1 omits a later busy-poll callback fix present in the baseline. There is no author-stated ordinary HTTP/Redis speedup to infer. No image/kernel/Native/component/compiler/verifier/JIT build was run.

One Native boot used2GiB/4vCPU/host0-3, original16 persistent host clients and two real virtio NICs. Both NICs share the global driver version; peer is a second observed interface. Eleven requested30s windows alternate B/U/.../B. The five comparisons are(0,1),(2,3),(4,5),(6,7),(8,9); finalB10 observes continuing service. All per-request issue/completion timestamps and late completions remain. Older automatic adjacent-pair outputs are raw observations, not extra independent pairs.

Cells below are **req/s / p99ms**, using the existing request-issue attribution and host-received segment boundaries.

| Window | Version | HTTP selected | HTTP peer | Redis SET | Redis GET |
|---|---|---:|---:|---:|---:|
| 0 | baseline | 917.389 / 12.826979 | 811.911 / 13.628156 | 869.602 / 15.650428 | 871.269 / 15.332422 |
| 1 | upstream | 1062.827 / 11.845039 | 1000.997 / 12.070753 | 1040.959 / 13.997804 | 1046.990 / 13.826341 |
| 2 | baseline | 1118.877 / 10.465420 | 1138.067 / 10.255766 | 1303.241 / 10.501710 | 1296.912 / 10.527931 |
| 3 | upstream | 1167.628 / 9.983130 | 1164.119 / 10.062901 | 1336.776 / 10.433689 | 1341.623 / 10.218005 |
| 4 | baseline | 1164.923 / 10.048621 | 1153.803 / 10.230125 | 1315.949 / 10.339447 | 1336.325 / 10.342117 |
| 5 | upstream | 1008.229 / 15.527957 | 942.002 / 17.086919 | 944.445 / 21.049153 | 955.009 / 21.103824 |
| 6 | baseline | 1103.763 / 11.986052 | 1058.456 / 13.002763 | 1045.319 / 16.669521 | 1040.125 / 16.461566 |
| 7 | upstream | 1190.891 / 9.859297 | 1196.137 / 10.024731 | 1357.727 / 10.222985 | 1373.701 / 10.175064 |
| 8 | baseline | 1151.737 / 10.224585 | 1150.160 / 10.408839 | 1331.961 / 10.300137 | 1333.363 / 10.429619 |
| 9 | upstream | 1166.836 / 10.137714 | 1166.469 / 10.251486 | 1345.261 / 10.318537 | 1339.923 / 10.459600 |
| 10 | baseline | 1153.429 / 10.252915 | 1167.452 / 10.104203 | 1319.207 / 10.704505 | 1323.626 / 10.459850 |

| Stream | Median paired req/s difference | Median paired rate difference | Median paired p99 difference ms | Median paired p99 difference |
|---|---:|---:|---:|---:|
| HTTP selected | +48.750778 | +4.357115% | -0.482290 | -4.608415% |
| HTTP peer | +26.052154 | +2.289159% | -0.192865 | -1.880552% |
| Redis SET | +33.535035 | +2.573202% | -0.068021 | -0.647714% |
| Redis GET | +44.711024 | +3.447500% | -0.309926 | -2.943845% |

Primary p99 differences ms: -0.981940,-0.482290,+5.479336,-2.126755,-0.086871. Each percentage is computed within its pair before taking the median. No all-pairs, magnitude, confidence or quiet-host gate was added. The same boot and fixed B-before-U order retain drift/cache/in-flight-operation confounds; the result is not an isolated driver-mechanism or universal speedup claim.

| Transition | Update-call wall ms | Guest marker span ms | Received marker span ms | Max inter-response interval ms | Max in-flight request ms |
|---|---:|---:|---:|---:|---:|
| cold_publication 0 | N/A | N/A | 141238.470492 | 825.662420 | 825.659970 |
| update 1 | 0.261855 | 0.269555 | 25.655300 | 17.940096 | 17.937386 |
| update 2 | 0.515651 | 1.003261 | 4.914864 | 11.241076 | 11.237586 |
| update 3 | 0.032801 | 0.037321 | 4.422472 | 8.042169 | 8.036358 |
| update 4 | 0.034011 | 0.038651 | 11.954482 | 12.445102 | 12.426622 |
| update 5 | 0.043301 | 0.049851 | 9.652972 | 12.272038 | 12.264758 |
| update 6 | 0.377878 | 0.881208 | 11.636316 | 32.272908 | 32.265998 |
| update 7 | 0.131783 | 0.138583 | 5.074868 | 10.500171 | 10.495561 |
| update 8 | 0.082681 | 0.553311 | 1417.905380 | 14.964825 | 14.961755 |
| update 9 | 0.042681 | 0.380048 | 10.887598 | 11.638555 | 11.630785 |
| update 10 | 0.034831 | 3.996614 | 5.343634 | 15.041417 | 15.034907 |
| bootstrap_restore 0 | N/A | 21.106502 | 0.340728 | 11.480761 | 11.474271 |
| prepared_graph 0 | N/A | 198.934197 | 3.316290 | 15.506765 | 15.503645 |
| detach 11 | N/A | 3.568915 | 8.352396 | 21.228437 | 21.222367 |

The cold-publication bracket covers preparation/load and bootstrap publication until the controller begins restoring its bootstrap link. Traffic continued: its largest observed response interval was825.662420ms over the141.238470492s received bracket. Update-call wall time uses the controller interval around rt_kernel_rule_update; guest marker spans also include marker overhead. Received UART markers can be delayed or batched: update8 has a1417.905380ms received span versus0.553311ms guest span; bootstrap restoration has the converse compression. The client gaps are the largest consecutive-response intervals intersecting those received brackets, including neighboring completions. Raw per-client rows/timestamps expose this uncertainty. An exact isolated kernel pause is unmeasured.

Actual upstream load was trusted101/verified0. Publication/restoration was96/96 entries and6/6 operations maps, both errors0; five init/hotplug targets lacked resident bindings. The prepared graph reused48 direct function members and6 map FDs. All ten policy updates and final detach returned0. During baseline selection those FDs and the publisher keep upstream code resident; the recorded ownership does not establish final reclamation. Retirement2472 remains VERIFY-owned. The fixed supporting Native map_create package separately loaded trusted1 and published/restored1/1 with both errors0.

All8000 final immutable/latest-writer values matched master and replica; HTTP connection identity and bytes stayed valid; client errors and mismatched-key lists were empty. Both real virtio devices had positive RX/TX traffic, and device identities stayed fixed. Host-load maxima across windows ranged7.74–18.19; summed four-vCPU run-queue waits ranged16163.590919–37425.198324ms per window. The existing full host samples, requested/observed window durations and per-arm contention remain in the raw data.

Parent2235 sampled peak RSS1760559104B/PSS1739714560B, three RSS-fallback process observations,12GiB budget not exceeded, owned live members0. Posthoc2239 completed0 without a guest. virtio-2235 retains44 per-window stream rows,20 five-pair rows,16 complete client timestamp populations, every transition/client gap, complete original run/result and five raw archives totaling48209161B. Queue requests/receipts and supporting dependency are separate readable JSON files. Source/metrics are linked to the prewritten plan; no earlier cohort was repeated.

Ext42238 ended Failed1 with eleven segment/end and final-detach markers but no final guest export. The completion marker was concatenated to a partial JSON log line; the host did not end the continuous load and the transport terminated after450s of console inactivity. PostgreSQL logs, publication receipt and final application checks are unavailable: **INCOMPLETE**, no measured TPS gain or keep/withdraw result. Its original690s client horizon also cannot cover the observed 1035.632317s cold-load-to-first-window span. The completion framing and PG-only lifetime adapter fixes are committed1843a1dfe6; named continuation2244 retains the original eleven30s windows and five disjoint-pair median rule. See ext4-2238-incomplete.md.

Dual-PG2241 ended before initialization, scoped publication or clients because ports were inserted into the version-only command. Correction6488e02e0e preserved that command. Continuation2243 loaded trusted842/verified0 and bootstrap published/restored800/800 entries plus36/36 operations, both errors0, but its controller raised StopIteration before any timed clients/windows: the cgroup bootstrap was a kernel_rule link, whereas the adapter needs the entry-link member inventory. Both databases passed pg_amcheck0 and orderly stop0. Posthoc2250 retained64 original files in one23106555B archive under dual-pg-2243, plus readable resource receipts. There is no dual-process performance outcome.

Correction01d2acecc1 uses a global entry bootstrap before timed clients, restores it before ready, then uses the original pg-a-scoped prepared graph for the three B/U/B windows. Both already initialized idle servers may see the candidate during untimed cold bootstrap; B is not an untreated-from-boot control. Named continuation2251 and dependent posthoc2253 are pending. Global2244 and posthoc2248 remain pending; do not repeat either completed timed sequence for noise.

Coordinator selected case4 after global ext4:8ae36e4b55 repairs service-data-disk service holding and reuses actual Redis completion-count progress to address redirected-output silence with the same600s idle watchdog. The original five killed guests remain internally unobserved and their rows unchanged. Preparation2252 returned0 for all ten original/r4 scripts without guests. Named-defect five-pair task2254 is queued after2244, using the same r4 package/marked8GiB template/scale200/c16j4T60/scan and median rules. Its fresh results will be reported separately beside the two historical pairs, not pooled. No image/component rebuild or added check. See ../mballoc-policy-20261124/pg-cohort-runner-repair-20261128.md.

Failure originals are retained in full: ext4-2238 has47 files in five archives totaling119167016B; dual-pg-2241 has36 files in one archive740046B. Sampled parent RSS/PSS peaks were3678351360/3657244672B and1074671616/1039894528B respectively, budgets12GiB not exceeded and both owned live member lists empty. Posthoc2245/2246 completed0 without guests. Dependent posthoc2247/2248 will read2243/2244 outputs without launching workloads. No image, component, disk, kernel, JIT or compiler was rebuilt.

Publication packaging correction:2250's derived summary duplicated the full159291001B publication receipt, exceeding GitHub's100MB blob limit. The remote rejected the two unpublished own commits; they were repaired locally to3defa536ef/fb8a02e793, preserving all other paths and all original raw. Readable dual summaries now select receipt outcome/count fields; full receipt remains in the23106555B original raw archive. Global posthoc preserves its full source result as source-result.json.gz. No guest, metric, verdict or original observation changes, and no force push.

## Current ext4 outcomes

2244 ended Failed1 with all11 timed markers/final detach but no guest export; native PG stop defect and original114477103B raw are retained in ext4-2244. Posthoc2258 decision INCOMPLETE means missing PG logs, not zero transactions. Source2dbd9d3a5c uses the native ALRM handler, and2259/trial1795862683884841020 is the same-protocol named stop continuation; its actual staged command shows ALRM and T2147483647.2260 is its reader.

Dual2251/2253 completed0 and establishes simultaneous prepared A=upstream/B=image with stable server PIDs and successful policy/PG checks. Middle-window TPS541.364003/553.063945,p99142.917/132.297ms; full three-window table, app gaps, bootstrap exposure, shared-state limits, deliberate842-FD residency and resources are in dual-pg-2251/interpretation.md. Its planned INT stop aborted both clients(-2), seven terminal records are truncated, and A restored-window population is incomplete. No five-pair or causal gain verdict is drawn and no scope-demonstration rerun is requested.

Case4 original2254 and reader2257 ended DependencyFailed without any guest/data disk. The same untouched named five-pair cohort is now2261/trial1795862710625672875 after2259, with reader2262. Its historical two pairs remain separate; only new completed observations enter the prewritten medians.

## Completed global upstream ext4 result2259

2259 and2260 completed0. All five disjoint PG pairs are present; upstream-minus-image TPS differences are+234.030006507/−32.625146923/−99.992195861/−3.303380197/−35.624891819, median−32.625146923TPS (paired−5.768078108%). Original functionality and publication outcomes pass, but primary median is negative: WITHDRAW under the prewritten plan. PG p99 paired difference median+20.666ms is descriptive. No quiet-host gate, first-pair exclusion, percentage threshold or rerun.

ext4-2259/interpretation.md holds all11 windows/five streams,25pair-stream rows,app gaps versus control walls,49.6458万 complete PG logs with0failures/parsererrors,8000key checks,source/receipt/holder/resources and133.259MB original raw. Actualtrusted842verified0,800/800entrybindings+36/36maps/error0,614functionpreparedgraph/10updates/detach0; retained842refs/24.425MBJIT remain explicit beside numbers, not a retirement proof. Host maxload8.93–21.12 and wait21796–46774ms are retained and do not invalidate or causalize the median.

Revieweritem1 now has virtio2235 KEEP, globalext42259 WITHDRAW, plus scopedtwo-PG2251 bounded coexistence observation with its final-tail limitations; no further cohort for these items. Case4 named-defect five-pair2261 is running, reader2262 queued. No complete case4 pair or new per-file gain is claimed yet.
