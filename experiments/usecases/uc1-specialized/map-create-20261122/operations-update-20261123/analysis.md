# Case4 operation-table update and live file choices

Question: which check returns EINVAL, and can the retained image publish its operation version while real applications continue?

Setup: kernel c6426300d8 and the restored isolation Native/AOT pair remain frozen. The existing nginx/wrk, Redis and PostgreSQL/pgbench commands run concurrently, with the existing 5-second warmup, 30-second HTTP/database windows and one million requests for each Redis SET/GET test. Four guest vCPUs use host CPUs0–3 and2048MiB per guest. Each arm has its own queue job and raw directory in config.json. The observer, image-link, compiler, libraries and applications are retained binaries. The published source change in these application arms is the approved one-line map_create change; its already captured Source IR supplies the AOT syscall holder. The separate request preparation below emits only its needed historical correctness-witness component and never enters a guest. The operation version is the current unchanged shmem_file_splice_read body, a scope control.

## EINVAL diagnosis and repair

The earlier statement that2034–2037 created an operations map was incorrect. Each current-entry object omitted `.maps` and `__ops_shmem_file_operations`; operations.tsv alone does not create the map. `image_link.c::read_tables` allocates root0/fd-1, while `prepare_image_table` initializes these only when libbpf encounters the actual map. `populate_image_tables` then calls `rt_btf_method_slot(source_types,0,...)`, which returns EINVAL before `rt_btf_operations_populate` or BPF_MAP_UPDATE_ELEM. Host2043 explicitly passed valid root103500, so its successful offset184 lookup did not exercise this failing call.

Diagnostic2052 installs all eleven existing kprobes successfully. Its retained eight-event trace has zero drops, a constant-pool type2 update and zero operations-update entries. This agrees with the missing map marker and userspace failure. No new loader or kernel check is involved.

The repair uses the existing native-component packager on the retained current entry IR, then the existing KOperation/pool binder. It preserves the source-selected operations table and actual ELF coordinates and emits the map marker. Preparations2055/2056 succeed. Initial2053/2054 failed because a command-record filename overwrote the descriptor; their raw folders are preserved, and the command-record name is corrected.

Native diagnostic2057 now enters bpf_operations_update and returns0: map type35, key size4, value size272,32 fields, splice_read slot184 containing program FD9. The printed Native function-entry flags register is an optimized-away argument; the syscall attributes, rather than that dead register, describe the update flags. Positive kernel pointer returns from __bpf_prog_get are addresses, not errno values.

AOT diagnostic2058 still fails map creation with EPERM: the actual syscall wrapper calls private compiled copies of __sys_bpf/map_create, bypassing the separately published global map_create entry. Source preparation2059 reuses the already captured one-line-fixed IR, packages __x64_sys_bpf with those callees, and binds the actual syscall entry. It compiles zero C files and changes the same single capability case. Diagnostic2062 then completes operation publication/withdrawal1/1 and all three applications. Its actual trace records bpf_operations_update result0. Diagnostic tracing is excluded from the final application/timing arms.

## Completed application arms

[Native results](native-results/results.csv), [application windows](native-results/applications.csv), [all handle snapshots](native-results/handles.csv), [byte checks and return codes](native-results/checks.csv), [control calls](native-results/control-timings.csv), and [active clients](native-results/active-clients.csv) come from2060/2061/2063, projected by reader2069. Every producer and reader worker records CC/LD/AR0/0/0. CLI previews return0. Reader2068 initially interchanged the phase/handle column names; its generated table is retained under raw/case4-native-reader2068-before-phase-correction and reader2069 corrects the projection of the same guest data.

|Native arm|nginx requests/s|HTTP p99 ms|Redis SET/GET requests/s|SET/GET p99 ms|PostgreSQL TPS|PG p99 ms|
|---|---:|---:|---:|---:|---:|---:|
|Control2063|33182.38|27.20|4564.94 /6350.34|25.087 /18.095|1406.128386|65.676|
|Same filesystem2060|33500.87|30.47|5616.02 /6041.09|24.319 /19.151|1443.357717|66.896|
|Mixed filesystems2061|31670.42|22.52|5503.64 /6204.05|25.535 /18.079|1453.449926|66.206|

All four publication arms load trusted1/verified0, publish/restore operations1/1, and record publication/restoration errors0. All three clients remain active in each of four observed switch phases. HTTP error counters are0; worker, integrity, file witness and pg_amcheck return codes are0. Redis and PostgreSQL metric error dictionaries are empty, so their successful command/integrity observations are reported separately from the explicit HTTP counters.

Each same-filesystem run records11 handle snapshots and10 byte comparisons; each mixed-filesystem run records9 snapshots and9 comparisons. Across Native/AOT this is40 snapshots and38 byte comparisons. Target data is4096B and the distinct peer data35B. Old handles retain the original table. A newly opened selected handle uses the published table; it retains that table after withdrawal while a fresh handle returns to the original. A new same-filesystem peer also inherits the matching object-creation view. The other-filesystem peer retains its original table throughout. This policy selects matching newly created objects within the server cgroup; it is not an arbitrary pathname selector.

The Native publish control calls take0.434832ms and11.897816ms; detach takes30.825us and35.262us. These are loader control-call durations, not measured global stop pauses. Each arm is a single shared-host concurrent window. Host CPU sharing, different client completion lengths and the same-body version prevent a causal gain/overhead claim.

## Per-request boundary

The historical request witness uses io_uring and the PLT request binding context. The actual restored build has CONFIG_IO_URING and CONFIG_EBPFOS_PLT disabled. Its actual Native BTF contains a64-byte bpf_kernel_rule_ctx with neither process nor file_descriptor. Needed component preparation2065 reaches Native binding, then the shared BTF reader reports the absent field; there is no request guest run or request-selection verdict. Enabling the absent request mechanism would require a different build, which the current task forbids. The finite request witness source is prepared for that existing ABI and is distinct from the unchanged real-application benchmark; no microbenchmark request timings run.

AOT official arms2066/2067 and control2064 completed successfully. [Final six-arm results](final-results/results.csv), [all application metrics](final-results/applications.csv), [host scheduling](final-results/host.csv), [boot memory in KiB](final-results/memory.csv), [handle snapshots](final-results/handles.csv), [byte checks and return codes](final-results/checks.csv), [active clients](final-results/active-clients.csv), and [timings](final-results/control-timings.csv) are projected by2070 from the retained outputs. All6 producer workers and the reader have CC/LD/AR0/0/0; the reader CLI preview returns0. The completed file choices establish object-lifetime coexistence and byte correctness for these observed handles. Per-request selection and a gain on a changed implementation remain open.

|AOT arm|nginx requests/s|HTTP p99 ms|Redis SET/GET requests/s|SET/GET p99 ms|PostgreSQL TPS|PG p99 ms|
|---|---:|---:|---:|---:|---:|---:|
|Control2064|62603.49|4.15|27517.89 /14787.43|10.167 /14.399|4021.343567|18.158|
|Same filesystem2066|27215.87|50.59|8606.67 /5616.97|26.591 /18.863|1495.370880|93.371|
|Mixed filesystems2067|25134.31|22.59|4749.42 /54591.11|28.047 /11.991|883.075803|113.359|

AOT publish control calls take24.613983ms /1.567151ms and detach34.358us /35.258us. All four operation arms have1/1 operations publication/withdrawal, trusted1/verified0 and zero publication/restoration errors. The two controls have global repair links but no requested operation publication. Across the6 arms, maximum host load1 is10.36–13.42; summed sampled four-vCPU runqueue wait is122.337675–749.877658s per arm. The AOT control has substantially less sampled scheduling wait and a different overlap with the second guest. Therefore the apparent throughput/latency difference is reported as a window observation, not a causal cost or benefit of selection. CPU sharing and each Redis test's fixed request count give different whole-run lengths; the wrk/pgbench windows remain30 seconds.

Only the before-applications meminfo snapshot is present in this case controller: Native MemTotal2039836KiB, AOT2024708KiB; all per-arm MemAvailable/Slab observations are in memory.csv. A post-run guest memory comparison is unrecorded. No benchmark settings or image/configuration are changed to improve these results. The ELF table in package-markers.csv and raw diagnostic table in diagnostics.csv preserve the exact repaired boundary.

The complete raw byte-marker projection corrects the earlier progress total: each mixed-filesystem run also checks the old peer during publication, giving19 Native plus19 AOT comparisons,38 total. Earlier18/36 prose totals omitted these two observations; the retained CSV rows were complete.
