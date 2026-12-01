# Unbound local DNS over TCP

Coordinator17:35 item4, RQ3/RQ7 supporting experiment. Question: can a live service-specific kernel component answer an immutable local DNS record with changing transaction IDs, preserve full bytes and ordinary fallback, and improve official DNS throughput while a root nginx neighbour keeps the image? A gain supports useful protocol-specific specialization; a cost or zero engagement bounds this construction, without changing the RQ or claiming general DNS superiority.

Own next-usecase shortlist: (1) Unbound fixed local DNS/TCP, high expected gain from removing userspace dispatch/parse/reply while preserving changing transaction IDs; it reuses the demonstrated TCP receive component and has a direct official benchmark. (2) Sustained mutable Memcached refill could help realistic mixes, but the existing permanent invalidation cohort already answers its present implementation and correct rearming needs a new coherence mechanism. (3) LevelDB completion-side traversal has unresolved request-origin selection and its old bespoke reader cannot answer a new real-application question. (4) TCP policy replacement is already under another lane. Choose1 for the largest credible near-term application gain; this expectation is qualitative, not an unmeasured numerical prediction. This adds a real DNS protocol/ID relation beyond fixed HTTP and Memcached payloads, not a new general fastpath architecture contribution.

Main baseline: same packaged Unbound, same immutable local-zone/local-data config and same DNSperf workload, with ordinary Native TCP and no component. Candidate uses the existing inet_accept/tcp_close receive component, only in Unbound's cgroup; root nginx remains ordinary. Closest existing system: dnsdist packet caching (https://www.dnsdist.org/guides/cache.html) already supports cached DNS answers; its AF_XDP/XSK is an existing high-performance UDP DNS mechanism, requiring its documented build/capabilities. It is a capability counterexample, never a component candidate and not a matched numerical baseline for this TCP test. No claim that DNS acceleration itself is new or faster than dnsdist/XDP. Primary sources: https://www.dnsdist.org/advanced/xsk.html ; https://github.com/NLnetLabs/unbound/blob/master/doc/example.conf.in ; https://github.com/DNS-OARC/dnsperf . Official docs/source snapshots stay compressed in tree/raw/dns-tcp-20261130.

One local static A record: benchmark.test. 3600 IN A192.0.2.7; loopbackTCP5353, no upstream resolution. Four Unbound threads. DNSperf TCP,4thread groups(eight sender/receiver threads)/4clients/4outstanding total (one per connection), one repeated A question, default DNS flags and no EDNS; fixed30s. Official DNSperf completed queries/s is primary; lost/interrupted/RCODE counts and official latency mean/max/stddev accompany it. If this binary provides an official histogram it is retained; absent per-query p99 stays unknown rather than estimated. Root nginx uses existing wrk4threads/32connections/30s and p99. Same4vCPU/2GiB/host0-3 guest, one5-alternating-pair cohort through existing nginx.py --server unbound --cohort. Full matrix runs once, all10arms and failures retained; no tuning/quiet-host selection/replay by direction.

Component change is confined to existing receive.h plus prepare protocol selection: match complete length-prefixed DNS request exactly except the two transaction-ID bytes; clone the Native answer into a fresh reply skb and copy that request ID into its response. No shared-template mutation. Preserve original TCP accounting, checksums, queuing and consume-after-reply behavior. Fragmented/coalesced/pipelined or different questions/flags delegate permanently to Unbound. Only this fixed local record/config is immutable during an arm; no general recursive cache, DNSSEC proof, update/reload coherence or TTL cache is claimed. Port/socket ownership and existing shutdown drain remain necessary.

Before guest: stage official prebuilt Unbound/DNSperf and dependencies using existing stage_packages; record package/tool versions and actual CLI. Existing producer --protocol dns-tcp prepares the two roots in one component without any kernel/image/Native/toolchain change. Host dry run precedes each queued action. Fresh plan review, finite real KVM preflight, then full5pair cohort and fresh result review. Reuse existing guest/controller/stats/teardown, no parallel runner or control format.

Finite preflight compares full Native/actual response bytes for changing IDs, A/AAAA/NXDOMAIN and differing flags; Native oracle first sends a nonmatching query on the same connection to force permanent delegation before selected queries. Preserve raw bytes, fragmented and pipelined fallback, actual fast replies, tier/publication/drain and benchmark errors. Official1second DNSperf preflight validates its real path; no throughput claim from setup. Formal source/template capture occurs before timing, with identical Native warmup in both arms. Full raw: tree/raw/dns-tcp-20261130/cohort; plan command: python3 tools/eval/workloads/nginx.py --tree /workspaces/store/trees/edit-loop-native --package /workspaces/store/trees/edit-loop-native/raw/dns-tcp-20261130/component/package --out /workspaces/store/trees/edit-loop-native/raw/dns-tcp-20261130/cohort --server unbound --cohort. Fresh plan review is recorded below.

Host preparation dry runs return0 for official application packages and the two-root dns-tcp producer. Python compilation returns0. The implementation reuses the existing service_measure, template/stats, callback lifetime and drain paths; DNS-specific code only builds/parses its necessary wire adapter and official client command. Missing service p99 no longer causes the generic paired summary to subtract nulls; existing measured tails retain their prior path. There is no standalone DNS runner or control schema. Documentation HTTP403/404 attempts were retained as discovery diagnostics; primary example.conf and src/dnsperf.1.in were subsequently fetched successfully. No guest or scientific result exists yet.

The official DNSperf src/dnsperf.c prints completed queries per second, average latency and a parenthesized(min,max) on that same latency line. The adapter now extracts that official format and retains RCODE counts; no synthetic p99 is derived. Source/manual snapshots are retained. This is a pre-guest parser correction, not a changed cohort oracle or a replay.

Fresh PLAN REVIEW and actual-code followup find no blocking defect and permit producer/application preparation. Official DNSperf distributes both clients and outstanding queries with per_thread, so -T4 -c4 -q4 creates four total sockets, each one outstanding. Its -T4 means four sender/receiver pairs(eight benchmark threads), not four OS threads; Unbound has four threads independently. Unbound services/localzone.c local_encode uses time0 for fixed local-data TTL, matching the immutable reply contract. The reviewer checked private-skb ID patching, permanent same-connection Native oracle delegation and missing-p99 summaries. dnsdist ordinary packet caching is the closer existing capability, with AF_XDP its separate UDP acceleration; no extra numerical baseline is needed for the narrowed claim. Actual preparation and finite preflight remain dependencies, not new scientific results.

Application preparation3075 returns0 in2.845662s. Actual packages: Unbound1.19.2-1ubuntu3.12 and DNSperf2.14.0-1build2; host Unbound -V and DNSperf -h return0 with retained text. Producer3076 returns0 in13.700012s and packages exactly inet_accept/tcp_close(auto until real load). Existing canonical apps directory contains both binaries and dependency payloads. Both candidate and control host launch preparations return0, including sh-n; actual script places only Unbound in/unbound, publishes against that cgroup, warms DNS with the official5-second command and keeps peer nginx root. The real finite candidate preflight will use a fresh/preflight path, separate from host plan directories. No guest evidence yet.

FiniteKVM3077 returns1 in7.684671s before application start/publication/metrics: unbound-version reports missing libprotobuf-c.so.1. Application staging had retained that library, but unbound_files supplied only binaries to the shared dependency resolver, whose host-default ldd cannot locate staged-only libraries. Fix the service payload as existing Memcached does: supply its staged library families before resolving transitive dependencies. This repairs the named runner defect without changing component, workload, oracle or benchmark; keep3077 intact and use fresh preflight2. No component rebuild or formal cohort replay.

FiniteKVM3078/preflight2 succeeds in19.158412s. Actual2trusted/0verified,2/2entries publish/restore with0errors, controller0. Unbound is/unbound and peer nginx root. Ten retained full-response comparisons match Native: before/after, two actual fast replies for ID0/65535(2hits/100wirebytes), AAAA/missing-name/different-flags, fragment and both pipelined replies. These are finite sampled byte comparisons, not per-query body validation of the benchmark. Official1second DNSperf:7410sent/completed,7403.788222queries/s,0lost,NOERROR7410; mean85us/min5us/max1498us/stddev53us.5second Native warmup:37157sent/completed,7430.389467queries/s,0lost,NOERROR37157,mean126us/min12us/max2791us/stddev59us. Those setup observations are not a paired performance claim. Absent query-interrupted output stays unknown rather than invented0; p99 remains unknown. Shutdown0,drain0.108930322s,0runningPIDs/0socketentries. Previous3077missing-library failure remains unchanged.

Both formal control/candidate launch dry runs return0 with the corrected payload and unchanged protocol/component/client settings. Proceed once with the planned five alternating pairs,30seconds per arm and root nginx peer. No tuning or repeat by result direction. Frozen kernel/image/Native/toolchain remain unchanged.


## Formal3079: all five pairs

The single planned cohort completes all10arms without a replay. The unchanged Native Unbound baseline and component arm use the same local record, client, guest and root nginx neighbour. DNS p99 is not available; the following latency numbers are the official DNSperf means/minima/maxima/stddev, converted from seconds to milliseconds.

| Pair | Arm | DNS queries/s | DNS completed | Lost | DNS mean ms | Min ms | Max ms | Stddev ms | Peer HTTP req/s | Peer p99 ms |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|0|control|1005.738908|30173|0|0.221000|0.011000|35.162000|0.696000|34885.05|11.06|
|0|candidate|9790.013990|293706|1|0.063000|0.004000|41.445000|0.367000|33630.36|9.13|
|1|candidate|8821.636967|264650|0|0.080000|0.004000|60.695000|0.639000|25823.46|36.01|
|1|control|1286.177878|38586|0|0.308000|0.011000|38.352000|0.756000|35380.58|11.76|
|2|control|861.257830|25840|0|0.276000|0.011000|56.719000|0.964000|28230.80|10.65|
|2|candidate|8990.371899|269713|0|0.060000|0.004000|36.498000|0.262000|34045.66|10.44|
|3|candidate|8232.616851|246981|0|0.086000|0.004000|32.153000|0.298000|33513.08|35.46|
|3|control|1367.542233|41027|0|0.320000|0.011000|76.636000|0.817000|34467.53|219.03|
|4|control|1114.682983|33441|0|0.229000|0.011000|24.571000|0.558000|36028.18|8.97|
|4|candidate|8930.923727|267971|0|0.102000|0.004000|131.437000|1.043000|22923.41|60.02|

| Pair | Candidate/control DNS ratio | DNS difference queries/s | DNS mean delta ms | Peer throughput difference % | Peer p99 delta ms |
|---|---:|---:|---:|---:|---:|
|0|9.734151|+8784.275082|-0.158000|-3.596641|-1.930000|
|1|6.858800|+7535.459089|-0.228000|-27.012333|+24.250000|
|2|10.438653|+8129.114069|-0.216000|+20.597574|-0.210000|
|3|6.020009|+6865.074618|-0.234000|-2.769128|-183.570000|
|4|8.012075|+7816.240744|-0.127000|-36.373666|+51.050000|

Median paired DNS ratio8.012075x (+701.207506%), paired increase7816.240744queries/s; all5 positive, range6.020009–10.438653x. Median paired mean-latency delta-0.216000ms. Root peer median paired throughput change-3.596641%,p99 delta-0.210000ms; the table preserves all gains/costs, including large adverse peer tails and pair3control219.03ms. This is coexistence with measured resource effects, not a no-interference guarantee.

Across10arms,1512089queries are sent and1512088complete, all completed responses NOERROR. Pair0candidate sends293707/completes293706 and loses1; every other arm loses0. Do not state zero losses for this cohort. Its stdout records Timeout msgid9068 and6successful connections. Candidate0 official run30.000570s contrasts with its35.145125s marker/benchmark window including5s timeout drain; keep the vendor metric rather than divide by drain time. Candidate completed1343021queries with exactly1343021fast hits/67151050wire bytes (50bytes per framed answer), control fast hits0. Observed fast-hit fraction uses completed queries, not all sent queries. No timed full-byte comparison of all1.5Mresponses was performed; DNSperf IDs/RCODE and finite before/after Native samples are distinct evidence.

Every candidate loads2trusted/0verified and publishes/restores2/2entries; errors0. Controller/launch/client/shutdown status0, no residual PIDs/socket entries; drain0.051012–0.262883s. Trusted compat isolation is not verification. Before/after full-byte samples match the same-connection forced-Native oracle. Finite ID-edge/fallback/fragment/pipeline samples stay in3078;3077failure remains adjacent. The local record/config is immutable during each arm; no recursive DNS/DNSSEC, reload coherence, general cache ownership, UDP or dnsdist superiority claim. All9596201peer HTTPrequests have0socket/HTTPerrors.

| Pair | Arm | Host wait s | Host load1 max | Marker window s |
|---|---|---:|---:|---:|
|0|control|9.219661|16.40|30.129718|
|0|candidate|8.946729|20.81|35.145125|
|1|candidate|26.811237|24.22|30.165931|
|1|control|8.974917|22.09|30.128282|
|2|control|16.710374|17.95|30.066327|
|2|candidate|5.885146|13.16|30.110124|
|3|candidate|4.698962|14.70|30.649635|
|3|control|5.812880|15.53|30.140581|
|4|control|9.802821|16.37|30.127171|
|4|candidate|24.743663|12.94|30.080247|

All arms share the host pool with other work; no quiet-host selection or outlier removal. VERIFY stock preflight3080 and later matrix3081 overlap parts of the cohort, including final candidate. Host contention,separate boots/cache state and alternating order limit causal precision; report full6.020009–10.438653x paired range. Guest CPU counters are unknown for every arm, and19finalvCPU observations are absent; cumulative wait is last-readable, not an exact full-window total. Native Unbound is the same current-practice service/config, not dnsdist's packet cache or XDP implementation. Engagement and all5paired gains support this fixed local DNS/TCP use case, not a broad DNS ranking. Fresh result review is underway. Raw tree/raw/dns-tcp-20261130/cohort and ignored results/dns-tcp-20261130 retain every vendor text,stderr,sample,command,version,cgroup,kernel log,receipt and host record.

Fresh independent RESULT REVIEW recomputes all10DNSperf/wrk texts and every5pair ratio/delta, with no discrepancy. QEMU/actual versions/cgroups/tiers/restore/drain and sampled bytes match the plan. -c4 is concurrent clients; actual connection attempts(control each4;candidate6/8/4/8/4) all succeed.337program observations include145each root/scope-query; root runstats0,145positive queries andobserver errors0. These are distinct from actual reply counters matched to independent client completions.19missing finalvCPU samples are pair1control4,pair3candidateCPUs1–3,pair3control4,pair4both4;guest CPU counters unknown. Kernel BUG/Oops/WARNING/OOM/panic0;70libbpf-skipping and10legacy-stack notices remain. Pair0candidate's one timeout remains in the result and no rows are removed.

Review judgments: valid for this finite comparison; fixed-local-record hypothesis supported with neighbour tradeoffs; supporting research value/additional RQ evidence/workload boundary. No rerun. Not an unbounded/general DNS ranking, quiet-host causal constant, full reply-body proof or security-effectiveness result. The coordinator's19:05 cancellation of new stock/profile/repeated-preemption tasks does not remove any of this Native-versus-Native-plus-component evidence.

## Normal-check source preparation, 2026-12-01

The retained Unbound TCP component was loaded with the existing exporter
--verify-only, without a trusted retry, on frozen Native c6426300d8,
4 vCPUs and 2048 MiB. Job 3165 completed with queue and receipt rc0;
rc0 means the diagnostic completed, not that both programs passed.

| Program | Normal result | Instruction | Category | Message |
|---|---|---:|---|---|
| inet_accept | rejected, errno -13 | 5 | pointer_provenance | R1 invalid mem access 'untrusted_ptr_or_null_' |
| tcp_close | verified | none | verified | no terminating verifier diagnostic |

tcp_close processes 55 instructions, stack depth 8, with 83018 usec
verification time. inet_accept stops in the unchanged accept prefix before
the receive hook. The common component source now checks sock->sk and the
single READ_ONCE(sk_prot) result before dereferencing either pointer;
the valid-socket accept/reply path is unchanged. This is source preparation,
not an accepted changed-version verdict or a new performance result.
The kernel, checker, image and Native base are unchanged. No cohort is
replayed. The next step is the existing producer followed by normal guest
verification of each resulting component; reply comparisons and a single
matched cohort are pending full verified admission.
Raw: /workspaces/store/trees/edit-loop-native/raw/verifyfast-20261201/baseline-unbound-verdicts/verifications.json.

## Normal check after accept guards, job 3178

Job 3178 completed with queue and receipt rc0 on frozen Native
c6426300d8, 4 vCPUs, 2048 MiB, --verify-only and no trusted retry.
The complete, untruncated normal diagnostics report:

| Program | Normal result | Instruction | Category | Message |
|---|---|---:|---|---|
| inet_accept | rejected, errno -13 | 167 | pointer_provenance | R1 invalid mem access 'untrusted_ptr_or_null_' |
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
Raw: /workspaces/store/trees/edit-loop-native/raw/verifyfast-20261201/pointer-unbound-verdicts/verifications.json.


## Normal check after receive protocol guard, job 3190

The frozen Native c6426300d8 normal check uses 4 vCPUs and 2048 MiB,
--verify-only, with no trusted retry. tcp_close is accepted; inet_accept
is refused at instruction 514, category pointer_provenance. Each component
therefore has one accepted and one refused program. Complete checker text
and program summaries are retained in check-3190/. The reported access is
sk_has_account in kernel/include/net/sock.h:1574, inlined into
sk_wmem_schedule after reply allocation. The common receive source now
checks sk->sk_prot in the same expression before calling the unchanged
allocation-accounting predicate. A null protocol frees the unqueued reply
and delegates the untouched request. This source adjustment has passed
the existing producer host dry run; guest acceptance is pending. No kernel,
checker, image, workload or Native base was changed. No new cohort,
throughput, p99 or reply-comparison result exists for this version.


## Verified-tier cohort 3248, 2026-12-01

Job 3248 (Unbound TCP, DNSperf 4 clients/4 outstanding, nginx Native neighbour). Native against Native plus the verified component, five alternating 30 s pairs, same Native kernel c6426300d8, 4 vCPU/2048 MiB guest and workload as the 11-30 cohort; package verified-package-unbound (image.tsv requests verified for inet_accept and tcp_close; census = check 3245). Output T/raw/verifyfast-20261201/cohort-verified-unbound. Returncode 0, complete=True, all five pairs valid=True.

|Arm|primary queries/s|primary p99 ms|neighbour req/s|neighbour p99 ms|requests|host load1 max|
|---|---:|---:|---:|---:|---:|---:|
|0 candidate|9471.282424|n/a|30993.61|8.41|284143|19.92|
|0 control|893.618678|n/a|32622.09|11.25|26809|21.44|
|1 candidate|8850.584042|n/a|32381.62|10.32|265525|18.81|
|1 control|764.61689|n/a|33332.52|13.06|22940|19.75|
|2 candidate|7933.51773|n/a|32154.79|9.34|238027|17.8|
|2 control|595.158017|n/a|34109.19|10.23|17855|18.82|
|3 candidate|8883.388111|n/a|31595.67|11.4|266507|17.89|
|3 control|591.425546|n/a|36483.82|9.26|17743|17.95|
|4 candidate|9376.732138|n/a|30693.42|12.33|281310|18.76|
|4 control|1063.899714|n/a|33950.92|8.18|31918|18.19|

Medians: Native 764.62 queries/s, Native plus component 8883.39 queries/s (per-pair ratios 10.60, 11.58, 13.33, 15.02, 8.81, median 11.575); median paired difference 8291.96 queries/s. Neighbour medians 33950.92 / 31595.67 req/s. Tier counts in all five candidate arms: loaded verified 2, trusted 0, native 0 (inet_accept verified, tcp_close verified); publication/restoration 2/2, errors 0/0, refused 0, pipeline bugs 0; integrity mismatches 0 and every before/after Native-versus-actual reply comparison equal; shutdown 0, final socket entries 0. Candidate fast-path share (hits/requests) 1.0000, 1.0000, 1.0000, 1.0000, 1.0000. Host load1 max 17.8 to 21.4 with vCPU run-queue waits of 6 to 62 s per window and no outlier exclusion; the Native and candidate arms alternate under these conditions, and the paired differences carry that spread.

DNSperf: queries lost 0 in every arm, response codes NOERROR 100%; candidate mean latency 0.078 ms against 0.298 ms Native in pair 0 (p99 not provided by this DNSperf build).

Earlier 11-30 cohort: median paired ratio 8.012x, paired increase 7816.24 queries/s (2 trusted, 0 verified). The one cohort stands as recorded; no rerun is queued. Rates cross jobs differ by host conditions, so no change is attributed to verification itself.
