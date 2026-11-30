# Per-service slab free zeroing

Coordinator17:35 item3. RQ2/RQ3/RQ7: what throughput and p99 cost does an init_on_free-style slab path impose when global versus selected only for PostgreSQL, beside HTTP/Redis on the same frozen guest? This is a new hardening tradeoff experiment, not a claim of a vulnerability or an exploit reproduction.

One proposed component changes the complete frozen slab_free definition only at its init predicate. It passes the image slab_free_hook the same enabled-mode eligibility expression as mm/slab.h: no ctor, SLAB_TYPESAFE_BY_RCU or SLAB_POISON cache. The existing hook retains KFENCE/KASAN handling, object/orig-size and redzone layout, then performs its normal zeroing before free-to-pcs or slow free. The existing producer compiles two full callers, kmem_cache_free and kfree, from that one changed translation unit, preserving their original ABI and all remaining behavior. No allocator implementation, kernel image or verifier changes. Actual loaded tier, compiler result and source ownership will be reported.

The scope is calls through these two published entry copies while the executing task belongs to database cgroup; it does not follow historical allocation ownership or deferred frees in other tasks. Bulk, nolock, RCU-callback and large-kmalloc page frees remain outside the changed paths. The global comparison selects this same component for everyone; it is not the complete global init_on_free boot option or a whole-memory erasure guarantee. This experiment measures the cost of the bounded zeroing path, not security effectiveness or isolation proof.

Use the existing network.py --global-then-cgroup adapter, same eight-vCPU/4GiB/256-client/eight-thread simple-update PG and root HTTP/Redis workloads as3070, with one resident graph and image/global/database selection. Host dry run, a finite3-second three-window KVM preflight, then a single3x30-second cohort; all metrics, errors, contention, warmup and windows retained. No quiet-host selection, tuning or repeat absent a named implementation bug. PG transaction completion timestamps and network request issue timestamps define their existing windows. Report each service throughput/p99, actual publication/update/detach results and existing data checks; root runstats if present are engagement evidence, not a proof that every eligible object was zeroed.

The plan and fresh review below precede execution. After preparation inspect the actual entry graph and source origins to confirm the changed slab_free and existing slab_free_hook are contained in both callers. The five-second PG warmup may again process zero transactions; report the actual result. Fixed order, resident-component baseline overhead, Native/BPF substitution and shared-host variation limit attribution. Closest baseline is Linux's own init_on_free slab behavior, narrowed here to a live per-current-task scope and these entries.

Fresh independent PLAN REVIEW finds no blocking issue: enabled predicate and cache exclusions match the image, hook layout and sanitizer logic remain, and both caller roots use the proposed private provider (or its inline copy). The producer replaces proposed private providers before selecting only the two caller roots. After preparation inspect this actual graph, rather than requiring the inline helper name to appear in both root source-origin lists. Host producer dry run returned0 and is retained as raw/slab-free-zeroing-20261130/producer-host-plan.json. Proceed with that existing producer, without an image build.

Producer3071 returns0 in13.417096s with exactly the two requested roots. Each actual scope_record includes slab_free and slab_free_hook in its inline source origins, matching the changed translation unit and actual root ELF. Those inline-body records are the evidence for the changed predicate/hook. Emitted binding CSVs contain numeric IDs; absence of helper names there alone does not prove absence of Native imports. Proposed private-provider selection is preserved. Caller loads have not yet occurred: package tier=auto is not an actual execution-tier claim. The finite3x3-second KVM host dry run returns0, retained as preflight-host-plan.json. A local metadata-inspection attempt initially iterated the scope_records dictionary as a list and raised AttributeError; correcting that read-only inspection yielded the origin facts above, without rebuilding or running a guest.

Finite KVM preflight3072 returns0 in77.959744s. All three selections are observed, one graph/two functions and three policies load, two updates succeed (57.807010/0.575224ms), final detach0. PostgreSQL/loader/amcheck return0 and8000 Redis keys match with no client errors. Every3-second window remains in results.csv: PG TPS8711.714243/10135.909662/9078.159861, p99184.083/96.242/123.816ms. These short setup observations do not replace the formal cohort. Actual per-copy load tier, rather than the loader's descriptive function summary, determines the tier report. The separate30-second-per-window host dry run returns0 and is retained as cohort-host-plan.json; proceed once with that exact cohort.

Preflight actual receipt:2 trusted/0 verified,2/2 entries published/restored with no errors. Loader descriptive function summaries instead print verified and its kfree summary has pipeline_bugs1/source_native_calls1; retain those raw diagnostics without promoting them to verified execution. The original host late_completions field is83555 (initial network-start+9s completion cutoff), not the three-window outside population.


## Actual formal cohort3073

One boot,8vCPUs/4GiB,256 PostgreSQL clients/eight threads, simple-update/prepared, three requested30-second windows in image/global/PG-only order. Guest kernel.log explicitly reports heap alloc:off, heap free:off and the command line has no init_on_free override. Thus the component enables a previously disabled eligible-object zeroing branch for these two entry copies; it does not change the whole allocator or all free paths. Every service/window is retained below and in results.csv.

| Service | Image req/s (PG TPS) | Global | PG-only | Image p99 ms | Global | PG-only |
|---|---:|---:|---:|---:|---:|---:|
|postgres/selected|9584.812200|11203.873633|10842.923945|214.726|56.698|58.683|
|http/selected|1363.687695|1464.478916|1383.721965|10.370968|7.933472|8.391143|
|http/peer|1259.292952|1422.924227|1334.461104|12.517008|8.243239|8.71702|
|redis/selected|1271.468436|1457.304006|1363.459575|25.139937|12.765993|14.181655|
|redis-get/selected|1274.846798|1452.387864|1366.083720|25.331222|12.939177|14.37196|

| Service | Global/image throughput % | PG-only/image throughput % | PG-only/global throughput % | PG-only/global p99 delta ms |
|---|---:|---:|---:|---:|
|postgres/selected|+16.891947|+13.126097|-3.221651|+1.985000|
|http/selected|+7.391078|+1.469125|-5.514381|+0.457671|
|http/peer|+12.993901|+5.969076|-6.216995|+0.473781|
|redis/selected|+14.615823|+7.235031|-6.439592|+1.415662|
|redis-get/selected|+13.926463|+7.156697|-5.942224|+1.432783|

PostgreSQL completes1000566transactions/0failed, with949217inside the three completion-time windows and51349outside.

Global and scoped windows are faster than the image window for all five rows in this cohort; a global neighbour penalty is not observed. Scoped is slower than global in all five throughput rows and its p99 is higher. These observations do not isolate a cost or speedup caused by zeroing: fixed order, startup/cache state, Native-versus-BPF code and shared-host changes compete with selection. The5-second PG warmup completes0transactions, so it establishes no effective prewarming. No repeat or selection by direction.

Actual load receipt:2 trusted/0 verified,2/2 roots published/restored, publication/restoration errors0. The graph loads once with three policies, updates return0 (39.415233/.139523ms), and final detach0. Database cgroup inode13 selects current executing tasks; neighbours remain root in the scoped window. The source and graph enable the original bounded zeroing path, but no per-object byte-erasure witness or security-effectiveness proof is claimed. Trusted compat components provide isolation, not verification. Retain the loader's descriptive verified/pipeline_bugs counters separately from the actual trusted loads.

pgbench, loader, amcheck and controller return0; shutdown text says server stopped. Network clients/HTTP continuity errors0,8000 Redis keys match, replication full/partial resync increments0. Original host late_completions99632 is the initial-network-start+90s completion cutoff, not a three-window outside population. Parser errors0/no missing PG populations. Per-window host wait646.714160/295.616120/410.406580ms, load1 maxima8.44/10.70/12.60. Whole-marker host wait2447.493659ms over126.990252s; all8 final vCPU samples are unreadable after teardown, so that wait is last-readable only. Actual network window lengths29.896141/30.104906/30.105036s and PG30.020932/30.005783/30.000303s remain separate. Raw data: tree/raw/driver-upgrade/slab-free-zeroing-20261130/cohort, finitepreflight adjacent. Fresh independent result review is recorded below.


Fresh RESULT REVIEW independently decodes all8 PG logs and16 network arrays and reproduces all15 formal and15 finite rows, including median, maximum and populations. Formal network552620=493067inside59553outside by issue time, with48 completing across their assigned window end; legacy99632 is reproduced separately. Finite PG133483=84145inside49338outside, network103100=43786inside59314outside with48 across end; legacy83555 reproduced. Both roots occur79times within97 counter observations, all runstats0. There are217 scope-query records,147positive, observer errors0; query activity is not root-instruction or per-object clearing evidence. Kernel has no BUG/Oops/WARNING/OOM/panic. Metadata graph description is corrected above: inline origins/changed TU/root ELF carry the evidence; numeric binding CSV name absence alone does not.

Review judgments: run status valid for these finite observations; independent hardening-cost hypothesis inconclusive; supporting research value; additional RQ evidence/workload boundary; next paper decision retain all results and limits and move to the next real application. No rerun. PG global/image+16.891947%, scoped/image+13.126097%, scoped/global-3.221651%. All four neighbouring traffic rows also have lower throughput scoped/global. This run does not establish a global penalty avoided by scoping, a causal zeroing benefit, complete init_on_free coverage, verification or security effectiveness.
