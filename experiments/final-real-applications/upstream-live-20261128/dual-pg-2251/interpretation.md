# Two simultaneous PostgreSQL scopes, job2251

2251 completed0,2026-11-28 10:21:42.279067322Z to10:48:13.295001071Z; posthoc2253 completed0. The three30s windows are one scope demonstration, not five pairs and not a keep/withdraw performance decision. Original scale1/seed42/prepared/c16j4/shared_buffers128MB, two independent data/socket/port groups on the existing shared ext4 snapshot, same Native2GiB4CPU/host0-3 and retained ext4 package.

| Window | A selection | A logged TPS | A p99 ms | B selection | B logged TPS | B p99 ms |
|---|---|---:|---:|---|---:|---:|
| 0 | image |510.761332|144.957|image|454.195256|152.913|
| 1 | upstream |541.364003|142.917|image|553.063945|132.297|
| 2 | image |at least558.164972|136.084 retained rows only|image|550.298329|137.218|

A postmaster142 stays in pg-a/inode13 and B postmaster133 stays in pg-b/inode28 before/after; both pgbench processes are alive at controller completion. Actual prepared policy scope is pg-a13, with two0/1 updates and final detach returning0. Its graph has614 functions/36 operation maps. The initial global bootstrap separately loaded trusted842/verified0 and published/restored800/800 entry bindings plus36/36 operation maps, both errors0; those binding counts are not614 unique functions. Both databases passed original pg_amcheck and orderly stop0. No process restart was used to switch. Scope configuration and publication are recorded; no per-function entry-hit evidence is asserted from generic program statistics.

Both already initialized idle servers can see the candidate during untimed global bootstrap, which is restored before timed clients. B is not untreated-from-boot, and shared superblock/background effects are not isolated. From first to middle window both A(+30.603TPS) and image-selected B(+98.869TPS) increase; this does not isolate a code-induced A gain.

The already-staged helper used its original planned SIGINT stop after the three windows. Both pgbench returncodes are-2; neither printed final statistics, and seven final log lines are truncated. These are controlled termination outcomes, not hidden client success. All32 clients have a later retained completion after windows0/1, and every B client also after window2. A has only7/16 clients with a retained completion after window2; final valid completions range147.191ms after to329.711ms before its end. Thus the A restored-window TPS is a lower bound on logged completions and its p99 is not a full-population p99. Complete raw log populations48349/47969 and every partial final line remain unchanged; log-coverage.json records the boundary evidence. No rerun is needed for the middle-window coexistence observation; the separate global five-pair experiment remains2259. Future helper source uses the native ALRM stop.

At warm updates1/2 the per-client maximal response gaps are A145.246/165.465ms and B81.698/137.159ms. Guest control brackets are0.432289/0.061512ms, with actual controller call walls0.424889/0.054482ms; app gaps include workload/scheduler effects and are not isolated kernel pauses.

The deliberate whole-version holder retains842 program refs through baseline selection: reported JIT24425202B,memlock14872576B,holder RSS17825792B. Shared maps/BTF/allocator costs are separate and these figures are not an additive resident total. released_programs0 is the in-run record; release is VM shutdown, not an object-retirement proof. VERIFY owns2472.

Host recorder covers1503.767683s including cold bootstrap:1348 samples,maxload12.99,summed vCPU runqueue1298279.779683ms. It is arm context, not a direct per-window contention allocation. Parent peakRSS2505728000/PSS2470422528B,nineRSS-fallback observations,12GiB not exceeded,owned live0. All82 original files are in six archives totaling39652168B; readable resources, logs, scope/controller/retention records and coverage are alongside. The exported function_counts verified2300 field is retained but is not executed-tier evidence; actual loaded_programs is trusted842/verified0. No new image/component build, verification claim, significance claim or five-pair verdict.
