# Real updates with applications running

## Question and setup

Can the retained upstream versions be selected in commit order without restarting the applications or restoring the image between steps? The completed upstream stream2317/trial1795892106720000887 uses the frozen Native/c642 image,2GiB/fourvCPU pinned0-3,the2235 persistent HTTP/Redis clients and2259 continuous PostgreSQL harness. PostgreSQL retains scale1/seed42/prepared/c16/j4/128MB/5s warmup on the existing snapshot-backed ext4 disk. The unchanged Native map_create dependency is separate. There is one boot, fourteen30s windows, twelve ordered records and one final image rollback. No timing or image rebuild was performed.

The source inventory contains14 new-runtime candidates, all ext4. Stages18–20 supply one observable packaged version;19/20 are aliases, not additional successful updates. The two virtio-net commits supply no new-runtime candidate. Applications and continuous clients start before isolated staging loads. An existing global rule then selects cumulative loaded entry sets; previous successful entries remain until replaced at the same target. Failed records retain the preceding entries. Actual program FD holders survive final withdrawal until guest shutdown.

## Completed upstream result

All14 windows and70 application/window rows are present. Eleven of12 distinct records have at least one live text entry selected(91.67%); four of12 load and select all their produced text entries(33.33%). These are entry-level outcomes, not a complete-patch application rate. Four distinct Native targets exist in the final cumulative graph. There are19 trusted/0 verified program loads across versions. Initial missing stage01 and seven partial records retain their failures;19/20 receive no independent-success credit. Final image-selection update and detach both return0. The original service outcomes pass:200179 PostgreSQL transactions/0 failures,pg_amcheck0,8000 key comparisons/0 mismatches,network client errors0 andHTTP continuity failures0.

| Record | New text entries selected | Named failure or scope |
|---|---:|---|
|01|0|45 original component links failed Source type correspondence for `_raw_spin_lock`; no package|
|04|1|`ext4_split_extent_at` load-524; unsupported Native varargs call to `__ext4_error_inode`|
|08|1|All produced text entries selected|
|09|1|All produced text entries selected|
|10|1|All produced text entries selected|
|11|1|All produced text entries selected|
|12|2|Missing Native `ext4_fc_range_cachep` and `__do_trace_contention_begin.5624`|
|13|2|Same missing data/provider symbols|
|14|3|Same missing data/provider symbols|
|16|3|Same missing data/provider symbols;`ext4fs_dirhash` additionally misses `.str`|
|17|2|Same missing data/provider symbols and`.str`|
|18|2|Same missing data/provider symbols and`.str`;19/20 share this observable version|

[stream-steps.csv](ext4-2317/stream-steps.csv) keeps every final error,source-prefix status,requested/text/table-only entry distinction and selection return code;[stream-entries.csv](ext4-2317/stream-entries.csv) keeps the final load evidence. Source-prefix/holder gaps and init-only bodies are not erased by selecting a surviving entry. A compiler/JIT/load failure is not an added publication gate; surviving trusted entries still run in the selected set.

Twelve per-step policy syscalls span0.062191–3.647284ms,median0.169314ms. Each syscall has one observation. The32-client HTTP/Redis/PG response-gap populations are separate: each step has median/p95/p99/max in stream-steps.csv and every client remains in[client-switch-gaps.csv](ext4-2317/client-switch-gaps.csv). Their per-step maxima span106.465–665.771ms, including scheduling and workload effects. Network clients use received UART brackets; PG uses guest realtime. Neither distribution is an isolated kernel or all-CPU pause. Final detach and graph preparation have their own brackets.

| Window | Selection | PG TPS | PG p99 ms | Selected HTTP req/s | HTTP p99 ms | Redis SET/s | Redis GET/s |
|---|---|---:|---:|---:|---:|---:|---:|
|0|image|559.930|133.103|830.381|14.546|919.708|924.097|
|1|01|527.251|142.009|770.536|15.331|848.178|853.361|
|2|04|502.706|154.012|786.883|15.697|849.808|850.979|
|3|08|518.082|149.218|762.440|16.078|829.399|834.718|
|4|09|523.829|151.511|799.522|15.265|845.889|840.363|
|5|10|508.024|151.050|820.025|14.672|873.662|882.817|
|6|11|496.256|173.103|751.816|15.753|821.012|824.435|
|7|12|531.359|141.623|778.349|15.462|843.358|857.053|
|8|13|521.160|145.561|774.141|15.551|835.031|830.564|
|9|14|465.205|186.534|791.502|15.498|816.628|820.160|
|10|16|400.760|170.312|730.882|15.053|687.007|683.739|
|11|17|469.381|168.826|760.915|16.181|806.786|809.120|
|12|18|291.229|268.362|736.141|16.034|718.566|712.730|
|13|image|267.164|326.961|701.435|16.778|686.147|688.780|

[stream-windows.csv](ext4-2317/stream-windows.csv) also includes peer HTTP,all Redis latency fields,request populations,guest durations and host context. Host maximum load spans6.08–14.15 across windows. This time-ordered stream is not a causal performance comparison; the final image window also remains slower than the initial image window. No performance KEEP decision or noise rerun is made.

## Repairs and completed fixed-version stream

Before the real-fix stream,the two recorded historical-layout faults were repaired through the existing component producer:2319 emitted`release_task`/`lock_task_sighand`;2322 emitted`zap_other_threads`,all from frozen c642 fixed-source projections. Both jobs return0. Both repaired packages and actual Native BTF report task.real_cred1552,task.sighand1648,task.signal1640 andcred.ucounts112 bytes. These host observations correct the named old offsets and are not a complete layout or safety proof. Full producer evidence and[layout-observations.json](layout-observations.json) are retained.

The separate79-commit/103-function fixed-version stream2324/trial1795892528945381511 completed0,19:03:09.994–19:47:11.858UTC,using the same one-boot harness and81 fixed30s windows. Reader2325 and the report corrections2332/2333 completed0 without another guest. All81 windows/405 application rows are present,including every missing or failed record's window. All80 policy updates return0;the last selects the image. Final detach returns0.

| Outcome | Commit records | Share of79 |
|---|---:|---:|
|At least one new text entry selected|34|43.04%|
|All produced text entries selected|32|40.51%|
|All produced entries loaded without a reported load failure|31|39.24%|
|Partially loaded text-entry set|2|2.53%|
|No usable loaded version|26|32.91%|
|Only table-only program loaded,no text binding|1|1.27%|
|No retained package|18|22.78%|

The first three rows overlap. The disjoint partition is31 clean records,one complete text set with failed table-only siblings,two partial text sets,26 unusable loads,one table-only record and18 missing packages. Forty-four trusted/0 verified program loads across35 staged versions supply41 distinct targets in the final cumulative graph. These are selected-entry observations,not a complete-patch application rate or a safety verdict on the103 functions.

`__sched_fork`(8f4a16200785) loads trusted but is table-only,with linked/restored text entries0;it contributes no live text fix. ebefca49e4c6 selects`do_kmem_cache_create`,while its two init/table-only siblings fail for missing`.str.169.12816`;its text set is complete but its whole produced set is partial. The other two partial text sets are3cc26c8907db(`walk_page_range_debug` selected;`vmap_range_noflush` misses`.str.27.13351`)and004f7232e497(`eventfs_remove_rec` selected;three siblings fail with missing`.str.13.22222`orEINVAL). Twenty-six unusable loads retain their named object/symbol errors. Where the loader reports onlyEINVAL and emits no deeper reason,the table retains that limit instead of inventing a verifier rejection. All18 absent packages retain the previous current-source producer evidence:14 commits lack a build recipe in this frozen configuration,two patches do not project,andtwo emit no root(one has the recorded compile-time signedness assertion).

[stream-steps.csv](real-fixes-2324/stream-steps.csv) provides all79 rows and exact causes;[stream-entries.csv](real-fixes-2324/stream-entries.csv) provides requested targets,table-only flags,actual loaded IDs/tiers and final errors. The18 historical producer failures are joined from the already committed final-20261127T0506/commits.csv;no production or guest was repeated to recover those reasons. Ordinary verifier/site outcomes remain reports beside the live results and were never publication decisions.

The corrected`zap_other_threads`package is selected at window27(trusted1/bound1),and`release_task`plus`lock_task_sighand`at window36(trusted2/bound2). Both staging receipts restore their bindings with errors0,then the cumulative global stream retains the actual program references through final withdrawal. The applications complete normally. This is real publication/application evidence for the repaired packages;there is no dedicated hardware or per-entry execution witness,so it is not proof that every repaired entry executed.

PostgreSQL completes1115984 transactions/0 failures;pgbench andpg_amcheck return0. Network clients report8000 keys checked/0 mismatches,byte/connection errors0 andHTTP continuity failures0. Per-step policy syscalls span0.064501–14.338387ms,median0.195825ms. Each step retains32 client response-gap observations;its largest client interval spans78.012–6184.573ms across the79 updates. The2624 complete client/transition rows include graph preparation,all updates and final detach. These are application intervals with host/UART/guest-clock limits,not isolated kernel pauses.

Every window's full metrics are in[stream-windows.csv](real-fixes-2324/stream-windows.csv),including peer HTTP andRedis p99. Selected examples below locate the initial/final image windows,the table-only record andthe repaired-package windows;the CSV retains all81 windows.

| Window | Selection | PG TPS | PG p99 ms | Selected HTTP req/s | HTTP p99 ms | Redis SET/s | Redis GET/s |
|---|---|---:|---:|---:|---:|---:|---:|
|0|image|283.816|301.036|837.089|14.475|726.089|726.355|
|7|8f4a16200785|244.527|342.827|867.317|14.063|733.645|727.625|
|27|dfcd0ba14769|487.975|151.176|706.842|17.189|775.702|772.547|
|36|ad1cafa1bdaa|543.642|141.227|803.266|14.659|866.832|871.717|
|80|image|285.935|280.855|802.296|14.835|725.194|723.753|

Host maximum load spans7.26–15.28 across windows;PG TPS spans227.417–574.146. Time ordering,cumulative fixes andhost history prevent a causal performance attribution. No benefit KEEP decision,host-noise exclusion or application rerun is made.

## Evidence and limits

The190 original upstream-run files remain in five archives totaling42726727B,with actual requests,receipts and memory records beside them. Readers2320/2326 return0 without another guest. The initial reader used a stale interim loader receipt for some failure labels(`load_error=0` with no program);its three original tables remain under`initial-reader-*`. The corrected tables use final receipts and exact missing-symbol diagnostics;no application was rerun.

The388 original fixed-stream files remain in five archives totaling239558486B,with actual queue receipts/resources alongside them. Parent2324 sampled peakRSS4010184704B/PSS3987519488B andsix RSS fallback observations;the12GiB reference was not exceeded. Reader2325 peakRSS540028928B/PSS532840448B stays below4GiB. No guest failure or new timing cohort was introduced by postprocessing.

The initial fixed-stream reader left the table-only outcome unnamed. Reader2332 names it. A second reporting defect counted the failed table-only siblings of ebefca49 against text-set completeness;reader2333 corrects31→32 complete text sets while retaining31 clean produced sets. Both prior summaries/step tables remain under`initial-reader-*`and`table-only-reader-*`;all underlying failures and measurements are unchanged. These report corrections leave the project's six measurement definitions unchanged.

Conclusion: both requested streams are complete. They demonstrate ordered live entry selection and final restoration with continuous real applications,while retaining partial publication and source-version failures. They do not establish full commit closure,execution of every selected entry,new fast-commit feature exercise,operation-version consistency or physical reclamation.
