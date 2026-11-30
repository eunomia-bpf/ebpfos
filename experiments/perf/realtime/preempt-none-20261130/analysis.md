# Scoped tick preemption under PostgreSQL and neighbours

RQ2: can a genuinely different policy be published under running applications, and what difference does it make? RQ3/RQ7: does PostgreSQL benefit while nginx/Redis keep the default?

One boot, three 30-second image/candidate/image windows. Continuous pgbench simple-update (-N, 128 clients, 8 threads), continuous existing HTTP/Redis clients. Report each window TPS/transaction p99, neighbour p99, errors, publication and rollback. Both image windows show drift; adjacent comparisons are not independent repetitions. All results are reported. Earlier virtio/ext4 runs do not answer this scheduler question.

The v6.19 sched_tick body equals the frozen body. PREEMPT_NONE makes dynamic_preempt_lazy false; the candidate specializes this branch away. Deferred scheduling at user return and explicit reschedule paths remain. This restores that tick semantic per scope, not a complete PREEMPT_NONE build or another whole scheduler. The existing producer compiles the complete sched_tick against frozen headers and publishes only to database cgroup. Outer loader and controller both use that scope. PostgreSQL postmaster and children join it before launch; neighbours remain outside.

CONFIG_PREEMPT_LAZY=y, !CONFIG_PREEMPT_DYNAMIC, CONFIG_NR_CPUS=8. Workspace has 16 CPUs without quota; guest uses frozen maximum 8. No kernel/image/Native rebuild. PostgreSQL max_connections=160 allows128 clients plus management. Prewarm and timed commands both use -N. Transaction logs supply TPS/p99; existing amcheck follows. Shared-host scheduling, single cohort, remaining immediate-reschedule paths, and possible native/eBPF execution differences limit attribution.

Hypothesis: suppressing tick lazy-to-immediate conversion increases PostgreSQL TPS under contention while neighbours retain their policy. A loss or mixed response bounds this policy/workload. Missing execution or failed workloads leave incomplete evidence, with their numbers still reported. No claim to reproduce the 96-vCPU arm64 AWS magnitude.

Prepare via experiments/perf/realtime/will-20261124/component/prepare.py --tree /workspaces/store/trees/edit-loop-native --out /workspaces/store/trees/edit-loop-native/raw/preempt-none-20261130 --definition experiments/perf/realtime/preempt-none-20261130/sched-tick.c --source kernel/sched/core.c --recipe kernel/sched/.core.o.cmd --roots sched_tick. Host --dry-run precedes heavy job; network shell dry run precedes KVM. Inputs are in config.json; numbers in results.csv, compressed raw under tree.

Plan review: a fresh read-only reviewer identified max_connections, missing -N and outer-loader scope. These are incorporated before guest execution; no expanded baseline or new gate.

Sources: [upstream](https://github.com/torvalds/linux/blob/v6.19/kernel/sched/core.c), [AWS report](https://lkml.iu.edu/hypermail/linux/kernel/2604.0/05932.html), [maintainer](https://lkml.iu.edu/2604.0/06091.html), [pgbench](https://www.postgresql.org/docs/current/pgbench.html).

Status: ec32486d85 pushed. Heavy job2920 returned0 in20.64s and produced one sched_tick entry. Host producer and network shell dry runs returned0. The final cohort is also the real-path preflight: every window, including partial or failing windows, remains reported. Service measurements pending.

The shared segmented controller now recovers scoped kernel_rule members from the existing loader receipt and producer plan, using the same loaded-members adapter as the update stream. bpftool exposes members directly only for global entry links. This named execution defect was repaired before the first guest. Package has1 trusted BPF root,55,047 stored bytes across5 files.

## Cohort2925: all observed windows

One boot,8 online guest CPUs,128 pgbench clients/8threads,30s per segment. Native/image/candidate inputs are unchanged during the three windows. PostgreSQL postmaster reports0::/database;final nginx/Redis masters report0::/. Scoped rule records cgroup ID13 and image/candidate/image policy IDs20/21/20;1function,0operations,2 policy loads,2successful updates,successful final detach. This establishes loading and rule selection; no hardware instruction witness of sched_tick was collected.

|Service|Image before req/s|Candidate req/s|Image after req/s|p99 before ms|p99 candidate ms|p99 after ms|
|---|---:|---:|---:|---:|---:|---:|
|postgres/selected|6168.250397|6533.066471|6415.870977|82.118000|66.205000|61.995000|
|http/selected|1358.388434|1576.490510|1410.530345|13.940332|13.779749|13.096075|
|http/peer|871.136780|927.639265|859.076942|18.260893|17.473187|16.698400|
|redis/selected|1091.591945|780.321945|1050.626289|24.225098|35.231429|25.673359|
|redis-get/selected|1095.531625|781.777585|1060.826545|23.774178|35.295420|25.882332|

PostgreSQL candidate/image TPS ratios1.059144 and1.018266;their descriptive median is1.038705. Transaction p99 ratios0.806218 and1.067909. Redis SET p99 ratios1.454336 and1.372295;GET ratios1.484612 and1.363688. Neighbour policy stays default but shared CPU/resource effects remain. Selected nginx p99 ratios0.988481 and1.052204. No isolated policy-causality or cross-host scaling conclusion.

612079total pgbench transactions,0failed;guest pgbench exit0,amcheck exit0,controller exit0. Three complete windows;transaction-log parser errors0. Two actual rule update durations3.192214ms and8.437666ms. Host load1 spans12.70–14.22;sum of eight vCPU runqueue waits59.01–61.04s per30s window, with host0–3 experiencing more wait than4–7. Candidate is trusted eBPF while image is Native, so measured difference includes execution-layer effects. Adjacent pairs share a candidate window and are not repetitions.

Raw: /workspaces/store/trees/edit-loop-native/raw/driver-upgrade/preempt-none-20261130. Queue receipt job2925/trial1796036707708213809 returned0 in167.251s. Source/preparation and application commands are in preceding records and raw launch.sh;5package files total55047bytes. Independent result review pending.

## Independent result review

A fresh read-only reviewer recomputed all PostgreSQL and HTTP/Redis windows from raw logs: exact match. Run status valid for this descriptive three-window comparison;hypothesis inconclusive;research value supporting;paper impact additional RQ evidence and workload boundary. Report the scope substitution and all numbers, without a full PREEMPT_NONE or isolated policy-causality claim. No repeat based on mixed numbers.

573784transactions fall inside measured windows;38295outside. PostgreSQL assigns by transaction completion guest realtime and guest boundaries;network assigns by request issue host time and UART-received boundaries. Total612079is not the window sum. 8000Redis key comparisons match;HTTP continuity failures0;host workload errors0. Network retains53658late completions. Controller stderr retains6missing /proc/*/task/*/children observation errors. Initial server-cgroup file is empty before cgroup mount;after/rollbackshow0::/.98program observations include78withsched_tickid6 but allrun_cnt/run_time_ns0,which prove neither execution nor nonexecution. No hardware entry witness. Raw diagnostic failures remain intact.

## Coordinator14:30UTC continuation:256clients

The ordered backlog asks for the largest possible guest and256pgbench clients beside latency services. Live host has16CPUs;the frozen CONFIG_NR_CPUS=8 restricts the actual guest to8,so16online guest CPUs cannot be provided without changing the prohibited image. Use8guestCPUs/host0–15,256clients/8threads,max_connections288,4GiB,andthe same simple-update protocol/package. Reuse the existing produced complete sched_tick and canonical pgbench/network/controller;no recompilation. This repeats the declared tick semantic at the requested higher client contention,not a new core-count point or full PREEMPT_NONE build. The128client cohort remains unchanged above.

One boot/three30s image/candidate/image windows once. PostgreSQL postmaster/children in/database;nginx andRedis retainroot/image. TPS/transactionp99,allneighbour throughput/p99,errors,amcheck,scope/selection/tier/update/detach andhostobservations allreported. Adjacent comparisons share the candidate anddo not estimate independent replicate uncertainty. The necessary matched image control measures whether this scoped semantic changes actual work at256clients;previous128client evidence cannot supply that matched observation. A gain,cost,mixed orflat result bounds this load andis retained. No scaling-to96cores orisolatedpolicy causality claim. Existing successful128client path supplies the real end-to-end setup;the one new fullcohort is also its actual256client preflight,with partial/failing windows preserved. Fresh plan review precedes submission.

Fresh256client plan review confirmed generatedwarm/timed -N -Mprepared/-c256/-j8,max_connections288,consistent/database publisher+controller+postmaster,rootneighbors,and8vCPU frozen limit.4GiB sufficiency is reported by actualexecution. Review found no blocker;no extra baseline or matrix.


## Cohort3001:256clients,all observed windows

One realKVM boot,8actual vCPUs (frozen maximum),4GiB,256clients/8threads/simple-update/prepared,max_connections288. Same retained sched_tick package,PostgreSQL/database androot/image neighbours.

|Service|Image before req/s|Candidate req/s|Image after req/s|p99 before ms|p99 candidate ms|p99 after ms|
|---|---:|---:|---:|---:|---:|---:|
|postgres/selected|10902.031723|11766.682314|10390.961341|72.100000|52.109000|79.076000|
|http/selected|1379.239042|1481.539260|1395.640548|8.492045|7.865282|8.358472|
|http/peer|1359.602257|1399.352168|1365.051806|8.577277|8.285541|8.475765|
|redis/selected|1450.925133|1452.306046|1367.320110|12.452127|12.094269|13.002098|
|redis-get/selected|1457.279204|1461.359990|1383.064806|12.375685|12.321304|13.082550|

PostgreSQL candidate TPS is+7.931096% versus before and+13.239593% versus after. These adjacent comparisons share a window andare descriptive,not independent repetitions orproof ofpolicy causality.1012576transactions processed,0failed,pgbench0/amcheck0/controller0;994277transactions insidewindows and18299outside.8000Rediskeys match,HTTPcontinuity/clienterrors0,35937late networkcompletions retained. Source semantics remain tick lazy-to-immediate specialization only,not completePREEMPT_NONE or16core/scaling evidence.

Rule/database cgroup13,1trusted/0verified root,publication/restoration1/1/errors0,2policyupdates3.131498/13.060276ms,detach0. PostgreSQL actualcgroup/database;neighboursactualroot. Six missing /proc/*/task/*/children diagnostic messages retained. Eight-vCPU single-window snapshots readable;observed runqueuewait.733400/.688625/.473066s. Hostload1max9.26/9.59/10.13. PGwindow assignment uses transactioncompletion guestrealtime;network usesrequestissue hosttime/UARTboundaries. Native-versus-BPF andshared-host variation remainconfounds;nohardwareentrywitness. Raw:/workspaces/store/trees/edit-loop-native/raw/driver-upgrade/preempt-none-256-20261130. Freshindependentresultreview completed.

Raw5secondwarmup processed0transactions/0failed (NaNpercentage);it does not establish effective prewarming at256clients. Formalcohort above completedactualwork andallwindows remain. Whole-run hostcontention lacks8finalvCPUsamples;3.278945swaitcovers109.481938slast-readable rather than115.474442sfullrun. These limits are retained without rerunning or tuning the cohort.

Fresh result review independently decoded8PGlogs/all16networkarrays(536714observations),exactly reproducingall15windows,totalcounts andratios. Database stop0/noBUG/Oops/panic/OOM.97program observations,79withsched_tick,allrun_cnt/run_time_ns0 do notproveexecution ornonexecution. Existing nohardwarewitness/warmup0/hostmisses/limitedticksemantics caveats stand;no rerun needed.


## Coordinator17:35UTC: image/global/PostgreSQL-only comparison

RQ3/RQ7: does selecting the same tick semantic for PostgreSQL preserve a different latency/throughput tradeoff in its neighbours than applying it globally? Earlier128/256client image/scoped/image cohorts did not measure global publication and cannot answer this comparison.

Reuse the exact retained sched_tick package and256client settings:8vCPU (frozen CONFIG_NR_CPUS maximum),4GiB,256pgbench clients/8threads/-N/-Mprepared/max_connections288,host0–15. No compiler/image/kernel rebuild. One boot has three30s windows in the requested order:image default,global candidate,PostgreSQL-only candidate. All services keep running across both updates;final detach restores image. PostgreSQL remains/database,nginx/Redis root. Report every service throughput/p99,counts/errors/amcheck,scope/policy/update/detach andhost observations. A finite3s-window setup run precedes the single fullcohort.

Existing global rule holds one resident graph. Its three existing query programs select Native0 globally,candidate1 globally,then candidate1 only for/database (0 elsewhere). One atomic policy update per boundary changes the same link;no new kernel/loader/query interface. Initial graph staging and restore occur before measured windows;the graph remains resident during image0. This is the existing pre-7.0 tick lazy-to-immediate branch specialization,not a complete PREEMPT_NONE build. No16core/96core scaling orper-entry execution proof is inferred.

Global and scoped publication are the necessary matched alternatives. Positive,mixed,flat orcontradictory numbers all remain;there is no result-selection rule or extra baseline. Hypothesis:PostgreSQL keeps a throughput gain while limiting the global variant's neighbour costs. A cost orflat result bounds that prediction. This supporting experiment directly tests the scope argument. Single order/onecohort/sharedhost/native-vs-BPF andpossibleineffective5s256client warmup limit attribution;all actual warmup andwindow data will be reported. No quiet-host selection or tuning. Fresh plan review pending before guest.

Fresh plan review for the global/scoped 256-client extension found no blocking issue. The reviewer independently checked global target_fd=0 versus cgroup_under query semantics, member recovery before bootstrap detach, retained program/map/predicate FDs, actual generated launch and PostgreSQL cgroup placement, and adjacent-window metrics. Proceed with the finite 3-second three-window KVM preflight, then the single 30-second three-window cohort. Fixed order, shared-host interference, resident-graph baseline overhead, possible ineffective warmup, and the tick-branch-only scope remain explicit limitations.

The actual finite KVM preflight, job 3069, returned 0. Its controller reports one resident function, three loaded policies in image/global/scoped order, one component load, two successful updates (7.249424/3.215391 ms), and final detach 0. The global link has no scope ID; its scoped predicate targets database cgroup inode 13. PostgreSQL reports `0::/database`, 256 clients and 8 threads; amcheck, pgbench and loader return 0. Every short window is recorded in results.csv: PostgreSQL TPS 10370.449203/10658.947470/10829.773062 and p99 61.866/51.511/50.518 ms. These are finite setup observations, not the planned cohort. The 5-second warmup completed zero transactions, network clients report zero errors, all 8000 Redis keys match, and the original host late_completions field is70999 (completion at/after the initial network start+9s), with96452 rawnetworkrequests:48914 issue-time assigned within the three windows and47538 outside;48 window-assigned requests complete across their window end. The 30-second-per-window host dry run also returns 0, saved as raw/preempt-global-scoped-256-20261130/cohort-host-plan.json. Proceed once with that exact cohort.


## Global versus PostgreSQL-only tick branch: actual cohort 3070

One boot, eight vCPUs, 4 GiB, 256 pgbench clients/eight threads and the same frozen image/package as 3001. The three requested 30-second windows select image default, the resident candidate globally, then the same candidate for database cgroup 13 only. This still removes only the lazy-to-immediate conversion branch in sched_tick; it is not full PREEMPT_NONE. The one resident graph remains installed even while policy zero selects Native. Initial staging and bootstrap restoration precede these windows.

| Service | Image req/s (TPS for PostgreSQL) | Global | PostgreSQL-only | Image p99 ms | Global | PostgreSQL-only |
|---|---:|---:|---:|---:|---:|---:|
| postgres/selected | 9820.379778 | 11140.025268 | 10747.073601 | 126.632 | 73.895 | 79.171 |
| http/selected | 1360.343509 | 1485.280014 | 1440.899005 | 8.825355 | 8.141298 | 8.378043 |
| http/peer | 1212.296739 | 1342.541860 | 1322.314305 | 10.68354 | 9.752387 | 9.182702 |
| redis/selected | 1317.065198 | 1448.131280 | 1464.642585 | 15.342234 | 14.222855 | 13.221739 |
| redis-get/selected | 1321.567755 | 1446.390979 | 1469.671029 | 15.229041 | 14.292597 | 13.040706 |

Global PostgreSQL throughput is +13.437825% versus image; scoped is +9.436436% versus image and -3.527386% versus global. Global HTTP and Redis throughput also rises versus image in this cohort, so this run does not show a global neighbour penalty. Scoped versus global HTTP selected throughput is -2.988057%, peer -1.506661%; Redis SET +1.140180%, GET +1.609527%. Scoped versus global p99 changes are HTTP selected +0.236745 ms, peer -0.569685 ms; Redis SET -1.001116 ms, GET -1.251891 ms; PostgreSQL +5.276 ms. These are observed adjacent-window differences, not isolated causal estimates or independent replicas.

The actual receipt loads one trusted function and zero verified functions, publishes/restores 1/1 entries with zero errors; controller records one component load, three policies, two successful updates (25.468783 and 1.534128 ms), and final detach 0. This trusted compat component provides isolation rather than verification. PostgreSQL is recorded in /database and the neighbours remain in the root group; policy selection is not an instruction-execution witness. All 995495 PostgreSQL transactions complete with zero failures: 951732 assigned by completion timestamp to the three windows and 43763 outside them. pgbench, loader, amcheck and shutdown complete successfully. The 5-second warmup again processes zero transactions; it does not establish effective prewarming. All 8000 Redis keys match, client and HTTP continuity errors are zero, and replication has no full/partial resync increments. All550953 raw network requests remain:497167 assigned by issue time within the three windows and53786 outside;48 assigned requests complete after their own window end. The original host late_completions=99020 instead counts completions from initial network start+90s (before the last segment ends), so it includes part of the last measured window and is not an outside-window population.

Fixed order and no final image window leave cache, startup and time effects confounded with selection. Baseline p99/max include approximately one-second network stalls; these are retained. Host-received network window lengths are 29.760865/29.879888/30.029169 s versus guest PostgreSQL lengths 30.011568/30.017167/30.018870 s. Per-window host vCPU wait is 465.026330/314.442650/358.242510 ms; host load1 max 6.35/7.62/8.02. Whole marker-window wait is 2525.841040 ms, with all eight final vCPU samples unavailable after teardown. Transaction parsing has zero errors and no missing populations. All windows, timing, contention, receipts and logs remain under raw/driver-upgrade/preempt-global-scoped-256-20261130/cohort; preflight 3069 remains adjacent. No repeat or quiet-host selection is requested.

Fresh independent RESULT REVIEW decoded all eight PostgreSQL logs and sixteen network raw arrays, reproduced all15 cohort and15 finite-preflight metric rows, the transaction populations, and the actual policy/publication receipts. It identified the legacy late_completions interpretation above; both finite and formal descriptions and data notes now distinguish that field from the issue-time window populations, without changing or dropping any raw values. There are103 program-counter observations,82 containing sched_tick, all run_cnt/run_time_ns0; observer errors0. Those zero counters prove neither execution nor nonexecution. Program counter rc0 and kernel log has no BUG/Oops/panic/OOM/WARNING. After these wording and rounding corrections, review finds no blocking defect; narrow conclusion is the single fixed-order coexistence/update and service observations, with no presumed global-neighbour loss. No rerun.
