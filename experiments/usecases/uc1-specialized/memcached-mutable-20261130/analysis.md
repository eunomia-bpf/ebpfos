# Memcached SET with monotonic template invalidation

Coordinator14:30UTC item4,RQ3/RQ7:extend the received immutable GET path to mutable keys by retiring its fixed kernel copy before SET reaches Memcached. Real Memcached remains authoritative for writes. This adds a functional boundary to the immutable2.15x result;that earlier cohort stays unchanged. Compare official GET/SET mixes with the same service scope and root nginx neighbour,report gains or costs without selecting results.

Reuse the same receive.h,inet_accept/tcp_close producer and actual server1.6.24/clientmemtier2.6.1. Mutable specialization adds the complete frozen tcp_recvmsg to the SAME component:when native bytes are delivered on11211,atomically set the config's existing pad word to invalid before returning to userspace. This covers old/delegated sockets as well as new callbacks. Every ambiguous callback/accept ownership or allocation failure also invalidates before handoff. Fast GET checks this monotonic word. The config is writable only in this compile specialization;default HTTP/immutable modes remain read-only. No image/verifier/helper change orsecond cache implementation.

Copy initialization occurs once at a controlled idle point before the client phase,with initialkey256B/flags0/TTL0 and no pending owned mutations. After any invalidation,requests go to the original Memcached userspace while the component stays installed;there is no automatic refill or rearm during load. This conservative SET support preserves changing data while measuring the cost of giving up the fixed-copy acceleration. It does not promise continuing mutable-cache speedup,LRU/statistics equivalence,arbitrary pre-initialization buffered writes or a cache-coherence proof.

Finite real preflight must show two actual cachedGETs,then a SET through an already-delegated connection is observedinvalid0beforeSET and1afterSTORED (sourceordering invalidates beforeuserspaceparse). Following completed writes,concurrent reads on old/fresh/writer sockets must match the latest256byte value. Include fragmentedSET,pipelinedGET/SET/GET,noreplySET+GET and repeated value changes;keep every actual/expected response andcounter. Configuration is not rearmed after the firstwrite. Timing uses fresh service arms and template initialized once;firstwrite/fallback retires it,alllater requests remain native. Final read-after-write comparison andinvalidword accompany timing.

One planned comparison matrix:three official memtier SET:GET ratios1:99,1:9,1:1,each five alternating image/candidate pairs once,4threads8clients/pipeline1,256B random-data,30s;4-vCPU/2GiB KVM. Only warmup is existing read-only5s before publication so it cannot preemptively retire the copy. Concurrent unchanged rootnginx useswrk4threads32connections30s. Report total/GET/SET ops/s andp99,counts/hits/misses/errors,first/remaining kernelreplies,invalidword,bytes/functionaloracle,publish/restore/drain andhost context. Matched image baseline is necessary for each mix;no extra algorithmic baseline. No claim that aggregatecounteragreement proves per-request attribution.

A flat/mixed/cost result remains a completed functional comparison,not a failure to retain. Trusted arena compat is isolation,not verification. No general safety orfullprotocol proof. Host dryruns before queuedproducer/guest;freshplan andactualadapter reviews before guest,then fullmatrix once andfreshresultreview. Plan and actual adapter reviews completed before guest execution.

Actual adapter nowuses sameguest/measurement/shutdown path with --memcached-mix. OfficialTotals andindividualGets/Sets supplycounts/ops/p99;32freshGETs scheduled by8workers,after serialold/writerresponses follow eachSTORED. version/Nativeoracle precede arm,legacywriter remainsdelegated. Pipelined/noreply/fragmented cases remainfullwirelogs. Official --random-data mutates payload content perobject (pinned obj_gen.cpp),so timedSETs change data instead of repeatedly storing initialx;defaultconstantseed remains. No --data-verify inference is made underconcurrentwriters. Controlhostprepare-only0;candidatehostpreparation awaits3019product.

Controlarm hostprepare-only0. Candidateprepare-only attempted before3019started andreturned1 because package/files.json didnotexist:pendingproduct dependency,not guestresult. Candidatefullhostdryrun required after producercompletion;no guestsubmitted. FreshGETbatch is32requests via8workers,not32simultaneousreads. Existingfast_path_share diagnostic denominator isofficialTotals(GET+SET),not completedGETcount. Oracle observespad0beforeSET/pad1afterACK;only sourcecontrolflow establishes before-userparse ordering.

Actualadapter independentfollowup completed:no substantivepreflightblocker. Confirmed oracle/VERSION-before-arm,2cachedGET/pad0 thenlegacySET/ACK/pad1,no rearm,old/writer+32freshGETvia8workers,fragment/pipeline/noreply,readonlywarmup andofficialrandomdata/Totals/Gets/Setsmetrics. Candidateprepare/loading/realcorrectness remainunverifieduntil actual3019productandKVM. No newbaseline ormatrix.

Producer3019 completed0 andactualpackagecontains3entries:inet_accept/tcp_recvmsg/tcp_close. Refreshedcandidateprepare-only withthisrealpackage0. These arepreparationresults;realmutationoracle/loadingremainpending.

RealKVMpreflight3021 completed0:2actualcachedGET/564B,pad0beforelegacySETand1afterSTORED,8distinctvaluechangesplusfragment/pipeline/noreply;278comparisonsallmatch.3trusted0verified,publishrestore3/3/errors0,finalinvalid1,normalshutdown0/pids0/sockets0/drain0.104559s. Official1second1:9client86942totalops/86880.58ops/s/p991.079ms/misses0.0;thesearepreflightnumbers,notmatrixperformance. All6hostcohortplans(control/candidateforeachmix)0usingrealpackage in separatediagnosticdirs. The full matrix was then queued once per ratio; completed results follow.


## Completed matrix: 3022, 3023 and 3024

All three planned five-pair cohorts completed once: 30 real KVM arms, each with 4 vCPUs and 2GiB. All arms remain. The changing Native value was preserved, while all 15 candidates finished with invalidation flag 1 and zero timed kernel GET hits/bytes. These measurements describe permanent Native fallback after the first write, rather than continuing mutable acceleration. The earlier immutable 2.15x result remains separate. Here, Native fallback means the original Memcached userspace handles requests. The three-entry component remains installed, including the replacement tcp_recvmsg; this is not detachment or a wholly Native kernel. The measured cost includes that retained receive wrapper.

Medians of five paired candidate-minus-control changes:

|SET:GET|Total delta ops/s|Total throughput %|Total p99 delta ms|nginx throughput %|nginx p99 delta ms|
|---|---:|---:|---:|---:|---:|
|1:99|-922.46|-3.612468|-0.128|-3.763681|-2.720|
|1:9|-4116.60|-16.307677|1.792|-9.769710|1.040|
|1:1|-2895.71|-5.860952|0.080|-3.564319|0.070|

Percentages are medians of paired percentages. Every arm, count, GET/SET/Total metric, paired change, neighbour metric, counter, invalidation flag, publication, drain and host observation is in results.csv. Tables below round only for display; CSV retains vendor precision.

|Requested SET:GET|Completed Total|GET|SET|
|---|---:|---:|---:|
|1:99|7539872|7464312|75560|
|1:9|7419679|6677562|742117|
|1:1|14043394|7021613|7021781|

There were 29002945 operations: 21163487 GET and 7839458 SET. All 30 final values matched Native and differed from the initial template. Misses and final integrity mismatches were zero. Timing did not enable vendor data_verify; individual timed values were not checked. Preflight3021 separately demonstrated two cached GETs/564B, flag0 before SET and flag1 after ACK, and278 comparisons (3 before the first write,275 after mutation), including fragmentation, pipelining and noreply. This is finite evidence, not a proof of unlimited coherence, LRU/statistics equivalence or safety. Each candidate loaded3trusted/0verified programs; arena compat isolation is not verification.

Jobs3022/3023 overlapped on host0–3. Job3024 began after3022 ended while3023 was finishing, so its first control also overlapped that tail. Absolute rates across mixes do not isolate ratio effects. Host load1 maxima ranged6.02–8.68 for1:99/1:9 and5.16–7.95 for1:1. Four-vCPU observed runqueue waits ranged35.252–59.483s,38.192–56.950s and0.014628–12.089s respectively. Twenty final samples were absent: all4vCPUs in1:99 pair1/control andpair3/candidate, and1:1 pair0/3/4 control. Their waits cover only last-readable intervals. All samples remain.

All shutdown returncodes were0, with no remaining processes or sockets; drains ranged0.051367–1.037615s. Normal shutdown and rollback are observed, not universal lifetime safety. Native/BPF differences, shared-host variation and single cohorts limit isolated causal attribution. All preparation outcomes and raw data remain under results/memcached-mutable-20261130. Independent review details follow.

### SET:GET 1:99

|Pair|Arm|Total ops/s|Total p99 ms|GET ops/s|GET p99 ms|SET ops/s|SET p99 ms|nginx req/s|nginx p99 ms|
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
|0|control|21171.220|16.639|20958.980|16.639|212.240|15.807|11031.260|30.290|
|0|candidate|21313.430|15.679|21099.820|15.679|213.610|14.719|11497.440|24.120|
|1|candidate|24560.540|13.503|24314.330|13.503|246.220|13.759|12700.000|22.720|
|1|control|29099.630|11.903|28808.130|11.903|291.500|11.903|13426.660|21.220|
|2|control|28834.470|12.607|28545.550|12.543|288.920|13.823|14529.130|25.490|
|2|candidate|26256.420|12.479|25993.260|12.479|263.150|12.415|13682.630|22.770|
|3|candidate|24612.990|13.247|24366.360|13.247|246.620|12.671|12318.780|22.770|
|3|control|25535.450|14.143|25279.500|14.143|255.950|14.079|12386.260|31.550|
|4|control|24881.430|14.271|24632.180|14.271|249.250|14.527|12535.600|22.810|
|4|candidate|25038.450|14.143|24787.500|14.143|250.940|15.551|12063.800|26.410|

### SET:GET 1:9

|Pair|Arm|Total ops/s|Total p99 ms|GET ops/s|GET p99 ms|SET ops/s|SET p99 ms|nginx req/s|nginx p99 ms|
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
|0|control|23275.920|15.743|20947.880|15.743|2328.040|15.807|11983.050|38.650|
|0|candidate|24404.590|14.463|21963.580|14.463|2441.020|14.463|12329.010|22.140|
|1|candidate|24618.440|14.591|22156.010|14.527|2462.430|15.103|12556.930|25.550|
|1|control|29415.410|12.031|26473.400|12.031|2942.010|12.095|14065.880|19.620|
|2|control|25896.180|13.567|23306.010|13.567|2590.170|13.823|12453.840|25.080|
|2|candidate|21255.830|15.615|19129.850|15.551|2125.970|15.807|11017.440|26.120|
|3|candidate|20244.950|15.999|18220.010|15.999|2024.950|15.999|10911.170|27.010|
|3|control|24361.550|14.207|21924.830|14.079|2436.730|14.719|12092.580|21.740|
|4|control|26809.710|12.671|24128.180|12.607|2681.530|12.927|13050.310|22.260|
|4|candidate|27002.050|12.479|24301.450|12.479|2700.590|12.863|13511.400|22.490|

### SET:GET 1:1

|Pair|Arm|Total ops/s|Total p99 ms|GET ops/s|GET p99 ms|SET ops/s|SET p99 ms|nginx req/s|nginx p99 ms|
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
|0|control|42629.020|4.927|21314.270|4.895|21314.740|4.927|17797.140|14.230|
|0|candidate|46042.440|2.975|23020.950|2.959|23021.490|2.991|19554.140|5.700|
|1|candidate|45613.400|2.991|22806.370|2.991|22807.040|3.007|19362.610|5.930|
|1|control|49237.720|2.911|24618.510|2.911|24619.210|2.927|20145.630|5.660|
|2|control|48478.590|2.847|24239.010|2.831|24239.580|2.847|20311.030|5.640|
|2|candidate|45789.740|2.927|22894.650|2.927|22895.090|2.943|19587.080|5.710|
|3|candidate|44825.040|3.119|22412.240|3.119|22412.800|3.119|19084.440|6.270|
|3|control|49570.170|2.943|24784.800|2.943|24785.370|2.943|19816.460|6.190|
|4|control|49406.820|2.975|24703.130|2.975|24703.700|2.991|20340.360|6.160|
|4|candidate|46511.110|3.023|23255.290|3.007|23255.820|3.023|19711.220|6.200|


## Independent result review

A fresh reader independently recomputed all30 official JSON/text outputs and neighbour wrk logs, paired metrics, counts and278 preflight response bodies. All matched. The matrix contains13403148 neighbour requests; misses, ConnectionErrors and client errors are0. All30 read-only warmups actually completed GETs. Recorded image/vmlinux/server/client/nginx/wrk/guest-script inputs were consistent, as were candidate component objects and frames.

Median paired GET/SET throughput changes were -3.612176%/-3.645243% at1:99, -16.308408%/-16.301100% at1:9, and -5.860958%/-5.860984% at1:1. GET/SET p99 changes were -0.128/-1.088ms, +1.920/+1.280ms and+0.080/+0.080ms respectively. All per-pair data remain in CSV.

The review confirmed every candidate's3trusted/0verified publication/restoration3/3 with errors0, invalidation1, timedkernelhits/bytes0, and final Native value equality. It also confirmed the shared-host overlap and20 missing final vCPU observations. Raw logs retain345libbpf skipping and45legacy-stack notices; no kernel BUG/Oops/panic/WARNING/OOM appeared. Named replacement observations were tcp_close392,tcp_recvmsg391,inet_accept389, all with zero runstats. The389scope_query observations had388positive samples; those are policy queries and cannot serve as replacement-entry execution witnesses.

The supported conclusion is finite read-after-write correctness after one-way invalidation and the measured fallback cost. There is no evidence here for sustained mutable acceleration, unrestricted concurrency coherence or safety. No result-direction rerun or additional baseline was needed.
