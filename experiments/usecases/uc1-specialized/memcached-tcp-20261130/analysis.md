# Scoped Memcached ASCII GET receive path

RQ7/RQ3: does the existing scoped receive implementation extend to Memcached's real ASCII protocol while an nginx neighbour keeps the original? This is the coordinator13:30UTC task2. The comparison adds another protocol and real service, beyond Apache/HTTP and Redis/RESP. Positive, mixed and negative performance are all reported;the experiment bounds this immutable GET workload rather than changing the paper thesis.

Reuse the existing inet_accept/tcp_close component producer and receive implementation. Specialize port11211 and omit HTTP Date formatting at compile time. No image/kernel build or new hook. The existing request/response map holds the actual Memcached response for one immutable key with256byte value. Nonmatching/fragmented forms permanently delegate that socket to the original server, as in the retained component. No mutable-cache invalidation claim.

Use official memcached1.6.24Ubuntu binary and official memtier_benchmark2.6.1Ubuntu asset,staged in the existing canonical app base. Planned memtier load:ASCII,read-only ratio0:1,key:1 only,pipeline1,4threads/8clients each,30seconds,5second warmup. Concurrent nginx8081 uses unchanged wrk4threads32connections30seconds outside/memcached. Compare five alternating control/candidate pairs once after finite protocol/counter preflight;report every per-service ops/s,p99,error/counter/pub/restore/integrity/drain and host observation. Real Memcached without the component is the required matched baseline. Raw paths are in the existing tree;plan review precedes guest execution.

Userspace staging is setup only. Primary client metrics and percentile format follow the official [memtier documentation](https://github.com/redis/memtier_benchmark/tree/2.6.1). Kernel/compiler/source image remain frozen. Plan and implementation reviews completed;independent final-result review completed.

Plan review confirmed official memtier key generation and wire format:11byte get key:1 CRLF,read-only ratio0:1 does not autoSET. The object is created before publication with flags0/TTL0 and never mutated during timing. Claim excludes LRU/hit-statistics/expiry equivalence. Native oracle first sends version on that connection to delegate it,then fully reads VALUE lengths and END. Percentile keys follow actual vendorJSON;latencies are milliseconds. No extra baseline or threshold.

Setup2969 returned0 and staged official server/client debs. Host client --version returned127 because libevent core/extra/pthreads/openssl shared libraries were absent. The same package staging now includes those four observed runtime dependencies;no system package installation or image build.

Runtime staging2972 returned0 for the four named libevent packages;host loader then identified their declared libevent-core transitive dependency (client exit127),now included in the same stage. Shared receive.h/prepare.py specialize only port11211 and disable HTTP Date at compile time for this service;default HTTP remains8080/Date enabled. Both service variants use the same C implementation and existing producer. Host component dryrun0;no guest yet.

Runtime staging2978 returned0 and the client loads;component producer2979 returned0 with2entries. Guest adapter reuses the existing finite preflight and alternating-pair runner:ASCII seed/native oracle/fallbacks,official memtier JSON,concurrent unchanged nginx. Implementation review found daemonization-before-listen race;seed now waits for the actual11211connection before SET (5second existing socket timeout). Other protocol/metric/scope checks confirmed. Host pycompile and separate preflight prepare-only both0 before guest submission.

KVM preflight2982 returned0:2actual fastGET/564bytes;five alternate forms plusfragment andbefore/after match original;integrity0. Official1second memtier completed234986GET at234931.97ops/s,p99.551ms,misses0;kernelqueued234986/66266052bytes. These are setup numbers,not the cohort.2trusted/0verified,publication/restoration2/2/errors0;shutdown0,drain.101455s,pids0/sockets0. nginx peer reports root cgroup.0wakeups covers recorded leaderIDs only.


2984 completed five alternating pairs/ten30second arms once,returncode0. Official metrics:

|Pair|Image GET/s|Image p99 ms|Image neighbour req/s|Image neighbour p99 ms|Scoped GET/s|Scoped p99 ms|Scoped neighbour req/s|Scoped neighbour p99 ms|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|0|48294.28|2.927|20407.12|6.59|103950.31|2.511|22605.75|5.91|
|1|48314.52|2.879|20593.87|6.19|103903.68|2.511|22603.58|4.8|
|2|47941.14|2.927|20116.76|5.9|106210.02|2.623|23166.28|5.04|
|3|46776.17|2.975|20534.57|5.92|100561.12|2.639|23208.69|4.85|
|4|49924.92|2.815|20602.11|5.92|104234.26|2.431|22982.76|4.86|

Median paired Memcached delta:+55589.16GET/s,+115.056840% (2.150568x),p99-.368ms (-12.782216%). Original-policy nginx neighbour:+2380.65req/s,+11.555370%,p99-1.06ms (-17.905405%). The neighbour remains root/image;reduced server work can release shared guest resources,so retaining its policy does not imply unchanged performance.

All22803635client GETs completed;15565978in candidate arms. Each candidate queued counter exactly equals official completed Count,with282response bytes each:counter agreement here,not a general exact-attribution proof. All arms:0misses,command returncodes0,20before/after byte comparisons equal,integrity0,shutdown0,drain pids0/sockets0. Each candidate loads2trusted/0verified and publishes/restores2/2 witherrors0. Arena compat isolation is not verification;trusted execution is not a safety proof. Per-arm queue/byte/drain/host values remain in results.csv and raw.

Scope:one immutable256byte,flags0,TTL0 ASCII GET key,32connections/pipeline1. No mutable-cache invalidation,expiry,LRU/hit-statistics equivalence,all-command or general safety claim. Fallbacks/fragmentation are finite preflight observations.0wakeups covers leaderIDs,not all workers. Native-versus-BPF and shared-host effects limit isolated causal attribution;all five pairs remain. Raw:results/memcached-tcp-20261130 -> tree/raw/memcached-tcp-20261130,including prior setup/preflight.

All-arm host load1 maximum range3.30–6.26;four-vCPU observed runqueue wait14.75672–28.43456ms. Pair1/control and pair3/control lack all4final vCPU samples (8missing observations);their values cover only the last-readable intervals,not exact full-window totals. Shutdown drain.052633–.893935s. Candidate queued response bytes total4389605796. No outlier exclusion or host-quiescence selection.

Independent raw review also found all10arms retain1missingpidfile diagnostic in controller.stderr and1kill-without-PID diagnostic in outer-shutdown.stderr after successful in-guest shutdown/drain removed the PID file. These are post-timing redundant cleanup errors,not measurement failure;raw remains and no arm is replayed. The outer fallback shutdown now runs only while its PID file exists.

Fresh independent result review opened all10vendorJSON/text and peerwrk logs,actual QEMU command and recorded input size/mtime,cgroups,receipts,byte files,stderr andhost samples. It independently reproduced all paired statistics and totals,confirmed22803635GET/0ConnectionErrors/0misses and the bounded supporting protocol-extension conclusion. No additional run or baseline was needed. Aggregate counter agreement is not a one-to-one attribution proof.


## Normal-tier candidate,job3089,2026-11-30

The existing candidate workload runs once for30s,with its original
neighbour and unchanged objects. Previous Native controls and five-pair
cohort remain. The actual graph changes0verified/2trusted to1verified/
1trusted:tcp_close verified,inet_accept trusted. Its unchanged Linux
prefix is rejected before the new receive hook. Both roots load/bind0,
2linked/2restored,publication/restoration errors0/0,refused0,pipelinebugs0.

|Service|Rate|p99ms|
|---|---:|---:|
|memcached|64157.31|9.343|
|nginx-peer|12263.48|31.6|

Queue/controller/benchmark/complete rc0;both benchmark commands0,
integrity mismatches0,shutdown0,final socket entries0. Requests1924725,fast-path counter hits1924725,queued bytes542772450.
Host load1max7.3,runqueue wait53478.906724ms,window30.588251072s/28samples;vCPU sampled span28.779491928s,4finalvCPU samples missing.
Counter/window boundaries and host contention remain. This mixed graph
and single candidate window cannot isolate a verification-layer performance
effect. Raw:/workspaces/store/trees/edit-loop-native/raw/headline-normal-verifier-20261130/memcached-service.

## Normal-check source preparation, 2026-12-01

The retained Memcached GET component was loaded with the existing exporter
--verify-only, without a trusted retry, on frozen Native c6426300d8,
4 vCPUs and 2048 MiB. Job 3164 completed with queue and receipt rc0;
rc0 means the diagnostic completed, not that both programs passed.

| Program | Normal result | Instruction | Category | Message |
|---|---|---:|---|---|
| inet_accept | rejected, errno -13 | 5 | pointer_provenance | R1 invalid mem access 'untrusted_ptr_or_null_' |
| tcp_close | verified | none | verified | no terminating verifier diagnostic |

tcp_close processes 55 instructions, stack depth 8, with 112228 usec
verification time. inet_accept stops in the unchanged accept prefix before
the receive hook. The common component source now checks sock->sk and the
single READ_ONCE(sk_prot) result before dereferencing either pointer;
the valid-socket accept/reply path is unchanged. This is source preparation,
not an accepted changed-version verdict or a new performance result.
The kernel, checker, image and Native base are unchanged. No cohort is
replayed. The next step is the existing producer followed by normal guest
verification of each resulting component; reply comparisons and a single
matched cohort are pending full verified admission.
Raw: /workspaces/store/trees/edit-loop-native/raw/verifyfast-20261201/baseline-memcached-verdicts/verifications.json.

## Normal check after accept guards, job 3177

Job 3177 completed with queue and receipt rc0 on frozen Native
c6426300d8, 4 vCPUs, 2048 MiB, --verify-only and no trusted retry.
The complete, untruncated normal diagnostics report:

| Program | Normal result | Instruction | Category | Message |
|---|---|---:|---|---|
| inet_accept | rejected, errno -13 | 153 | pointer_provenance | R1 invalid mem access 'untrusted_ptr_or_null_' |
| tcp_close | verified | none | verified | no terminating verifier diagnostic |

The first accept-prefix guards pass. The next refusal is the nullable
sk_prot read inside the inlined sk_stream_memory_free predicate, after
request matching. The common receive source now retains the original
queued-bytes/sndbuf predicate and optional protocol stream_memory_free
callback, capturing sk_prot once and checking it before dereference.
A null protocol delegates without consuming the request or queuing a reply.
The kernel checker, image and Native base are unchanged.

This is one additional source adjustment, pending a new normal guest
check; it establishes neither full verified admission nor reply equality
for the changed component. The previous version has one verified and one
refused program, so no verified-component cohort is run for this version.
No new throughput or p99 observation exists.
Raw: /workspaces/store/trees/edit-loop-native/raw/verifyfast-20261201/pointer-memcached-verdicts/verifications.json.


## Normal check after receive protocol guard, job 3189

The frozen Native c6426300d8 normal check uses 4 vCPUs and 2048 MiB,
--verify-only, with no trusted retry. tcp_close is accepted; inet_accept
is refused at instruction 476, category pointer_provenance. Each component
therefore has one accepted and one refused program. Complete checker text
and program summaries are retained in check-3189/. The reported access is
sk_has_account in kernel/include/net/sock.h:1574, inlined into
sk_wmem_schedule after reply allocation. The common receive source now
checks sk->sk_prot in the same expression before calling the unchanged
allocation-accounting predicate. A null protocol frees the unqueued reply
and delegates the untouched request. This source adjustment has passed
the existing producer host dry run; guest acceptance is pending. No kernel,
checker, image, workload or Native base was changed. No new cohort,
throughput, p99 or reply-comparison result exists for this version.


## Verified-tier cohort 3247, 2026-12-01

Job 3247 (memcached GET, memtier, nginx Native neighbour). Native against Native plus the verified component, five alternating 30 s pairs, same Native kernel c6426300d8, 4 vCPU/2048 MiB guest and workload as the 11-30 cohort; package verified-package-memcached (image.tsv requests verified for inet_accept and tcp_close; census = check 3244). Output T/raw/verifyfast-20261201/cohort-verified-memcached. Returncode 0, complete=True, all five pairs valid=True.

|Arm|primary ops/s|primary p99 ms|neighbour req/s|neighbour p99 ms|requests|host load1 max|
|---|---:|---:|---:|---:|---:|---:|
|0 candidate|100283.56|2.879|21372.83|12.56|3008517|18.16|
|0 control|20228.55|19.839|10346.31|52.58|606862|18.42|
|1 candidate|55842.88|10.687|10148.24|49.8|1675354|19.6|
|1 control|22990.59|18.047|11272.25|50.74|689732|21.05|
|2 candidate|78988.09|7.263|12271.42|46.14|2369689|20.49|
|2 control|20621.66|19.967|11010.84|44.88|618672|21.49|
|3 candidate|75591.32|6.879|13864.6|36.2|2267757|21.18|
|3 control|26138.61|14.719|13373.26|32.17|784177|22.03|
|4 candidate|70781.93|8.191|14122.24|49.91|2123484|22.39|
|4 control|27180.11|14.719|12857.81|40.21|815472|23.43|

Medians: Native 22990.59 ops/s, Native plus component 75591.32 ops/s (per-pair ratios 4.96, 2.43, 3.83, 2.89, 2.60, median 2.892); median paired difference 49452.71 ops/s, median paired p99 difference -7.84 ms. Neighbour medians 11272.25 / 13864.60 req/s. Tier counts in all five candidate arms: loaded verified 2, trusted 0, native 0 (inet_accept verified, tcp_close verified); publication/restoration 2/2, errors 0/0, refused 0, pipeline bugs 0; integrity mismatches 0 and every before/after Native-versus-actual reply comparison equal; shutdown 0, final socket entries 0. Candidate fast-path share (hits/requests) 1.0000, 1.0000, 1.0000, 1.0000, 1.0000. Host load1 max 18.2 to 23.4 with vCPU run-queue waits of 6 to 62 s per window and no outlier exclusion; the Native and candidate arms alternate under these conditions, and the paired differences carry that spread.

All arms: misses per second 0.0; GET only.

Earlier 11-30 cohort 2984 (2 trusted, 0 verified): Native median 48,294.28 ops/s (p99 2.927 ms), Native plus component 103,950.31 ops/s (p99 2.511 ms). The one cohort stands as recorded; no rerun is queued. Rates cross jobs differ by host conditions, so no change is attributed to verification itself.
