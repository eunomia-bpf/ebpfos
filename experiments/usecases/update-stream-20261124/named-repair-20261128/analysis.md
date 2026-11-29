# Named-fault update stream

The question is whether producer/linker repairs make the twelve distinct upstream records apply while the original applications keep running. Job2354/trial1795900753666485109 runs once, from2026-11-28 23:45:48 to2026-11-29 00:18:11UTC; reader2355 uses that same run. The frozen c642 Native guest,2GiB/four vCPUs,existing PostgreSQL disk,fourteen30-second windows,ordered cumulative selection and one final rollback are retained. No kernel,image,backend,JIT or verifier is rebuilt. The longer startup budget covers cold staging only.

|Observation|2317|Named-fault2354|
|---|---:|---:|
|Distinct records with at least one live text entry|11/12|2/12|
|Distinct records with every produced text entry live|4/12|0/12|
|Final cumulative text targets|4|25|
|Policy selection syscall min/median/max,ms|0.062191/0.169314/3.647284|0.145902/0.251564/5.603364|
|PostgreSQL transaction rows|200179|578429|

This is a regression in record applicability. Stages01 through16 have no selected text entries;stages17 and18 each select25 of28 entries. Per-object loading does succeed for many siblings:the first stage has90 unique load records and14 failures,the fourth92/36,and the final two28/3 each. Those successes do not establish publication. The first ten staging attempts do not supply a selectable version;the controller still performs all twelve successful policy selections. All twelve loader receipts retain returncode1. `rerun/stream-loads.csv` reports unique object/program outcomes independently of controller selection;`stream-steps.csv` retains named causes,producer failures and per-step client gap distributions. The exact cause of the staging loss remains under investigation.

The actual load logs still contain missing literal symbols. Stage12's shared fast-commit object fails on `.str.15` in its retained super.c provider,which was outside the root-selected TU refresh. Varargs warnings also remain,including `__ext4_error_inode`;these warnings alone are not failed loads,as the frozen kernel subsequently attempts its Native ABI fallback. Record04's `ext4_split_extent_at` actually loads trusted(program326),although the failed table prevents its publication. Native symbol existence and a produced BTF signature do not alone prove that runtime relocation selected that signature. Source8–16 also retain the missing `init_once.20843` extractor root;Source17–18 retain the new buffer API/frontend gap. Produced-text completeness is not complete patch or Source-prefix application. The new range-cache cell's retained NULL initializer is not evidence of cache-constructor execution.

Application outcomes pass the existing harness:PostgreSQL worker and final check return0,8000 checked keys have no mismatch,client error arrays and HTTP continuity failures are empty,and PostgreSQL log parsing reports no error. The support component loads trusted and publishes/restores1/1. Final rollback,detach and controller return0. `rerun/stream-windows.csv` retains all70 application/window rows,throughput,p99 and host contention;these observations make no performance KEEP claim. Client gap quantiles and serial brackets are not repeated publication measurements or exact guest pauses. Ordinary/site outcomes stay beside applicability and never decide publication.

Raw outputs remain under `/workspaces/store/trees/edit-loop-native/raw/driver-upgrade/20261128-update-stream-named-repair`. Reader archives and the full source snapshot stay in its sibling `-report-raw` directory. The five gzip archives cover175 files and148884528 compressed bytes;`rerun/raw-manifest.json` records their locations. Only summaries and small CSVs are committed. The failed named-fault result is retained before further mechanism changes;the completed retained-fix stream2324 is not repeated.

The continuation names two faults before any repetition:`populate operations ext4_sops: Invalid argument (-22)` aborts unrelated text publication,and the refresh omitted unchanged Source providers of the selected components. The existing linker now retains successful text and independently populated tables while reporting a failed table;the producer refresh covers every retained proposed TU. The packager describes declarations lacking DI before specializing variadic operands;the loader retains exact ELF callsite declarations for fixed variadic imports through the frozen Source-BTF boundary. Host build2394 returns0;these changes still need focused KVM evidence. No repeat of the full stream is submitted at this checkpoint.

The table fault is localized further:the retained catalog supplies `bindings` but no `operations_tables`,and actual object76 has no `.maps` section despite an ext4_sops binding. The existing packager now emits those maps from either catalog representation. Build2396 exposes a catalog pointer-access compile error;the correction builds successfully in2399. Producer2400 refreshes all retained proposed TU providers and re-emits the stream. Static-name read2405 independently finds845 retained Native definitions with two C-name aliases;`init_once.20843` is super.c's `init_once`,line1483,while the captured proposed declaration is line1486. Build2406 passes the existing name restorer with moved-line matching;focused retained-frontend restoration2407 follows2400. It reuses Source IR and updates extractor products rather than supplying an old Native body.

The stream controller also omitted operations maps from cumulative versions. The existing loader receipt now reports actual populated map IDs and Native storage IDs before the staging child announces readiness;the controller acquires those map FDs and retains each cumulative operations array. Text-rate definitions remain unchanged,with operations application separate. This loader update is committed but its build and focused KVM validation follow the already running case2 cohort,so that cohort keeps its original loader. New cache-cell constructor execution and the remaining Source-prefix gaps still need actual evidence before a further full stream;no new full-stream guest is queued.

The focused validation input selects record04 through the same Native harness,one boot and the same30-second windows. It tests missing-map creation,partial publication and fixed Native-callsite relocation after the provider refresh,without the later new range-cache cell. This is a diagnostic for the named2354 faults,no new performance cohort or complete-stream result. Its CLI dry execution returns0. Loader build2408 follows2397;the diagnostic follows2408 and2400. Existing raw receipts remain the authority for whether any dependent job actually starts.

The all-provider refresh phase of2400 completes76 retained TU records with returncode0;component re-emission remains active. The existing operations-population helper now converts the syscall wrapper's-1/errno into the negative errno expected by both link callers,so a failed table retains its actual cause. Targeted image-link build2437 returns0. No focused/full-stream KVM result is added here.

Closed-provider retention2439 follows both the static-name control2407 and focused guest2410. Its actual dry selection covers61989 logical `.bc` records/14286246176 logical bytes across twelve proposed-provider roots;shared aliases mean these are not independent physical bytes. Gzip preserves the bytes and aliases,with detailed gzip records remaining in raw and summaries only in git. The existing retention control2438 passes in0.83s,including gzip record decoding and aliased-byte restoration. Inputs still used by running jobs and the Native provider library are outside this retention operation.

The first two re-emitted records become ready while2400 continues later versions. Record04's actual package again has92 entries,so focused2410 is started from its existing queued request at2026-11-29 02:01:46UTC,instead of waiting for unrelated later records. The loader prerequisite2408 and the additional errno-correction build2437 have both completed0. This remains the same unique focused guest;reader2411 and retention2439 keep their dependencies. No new full-stream run is submitted.

Focused2410/trial1795913165233877475 completes0 at02:08:06UTC;reader2411/trial1795913228433038820 completes0 at02:08:15UTC. On the frozen Native image,record04 loads all92 composed entries without a failed load:41 text entries publish and51 table-only entries load,six operations tables publish and remain held through the window. Final rollback and detach return0. PostgreSQL contributes30111 transaction rows,8000 checked keys,no mismatch,parse error,client error or HTTP continuity failure. The single selection syscall is0.528502ms;32 clients' transition gaps have median65.753798ms,p99/max531.816ms. These are diagnostic observations,not repeated pause samples or a performance gain. The committed `focused-record04` CSVs preserve all application windows,loads,client gaps and transition brackets. Raw evidence is retained under the diagnostic's `-report-raw` tree. This supports the operations-map,partial-publication and fixed Native-callsite repairs for this record;it does not establish the later range-cache initialization or full-stream result.

The coordinator's01:50UTC host comparison instruction is implemented in the existing package helper as an observation mode,without adding a product refusal or guest. Its dry execution returns0. The first saved `host-comparison/entry-comparison.csv` compares the saved2317 guest inputs with actual current `image.tsv` rows,including text/table-only splits. Ready records01/04/08/09 contain90/92/97/97 entries against0/2/1/1 respectively. Eight records remain absent from the in-progress manifest and are explicitly unavailable,not borrowed from their older packages. No further complete stream is launched from this partial comparison. The comparison describes composition counts only,not semantic completeness,loading or execution.

Static-name control2407 completes0 at02:13:42UTC. The retained-frontend refresh emits114 roots and explicitly restores `init_once.20843` to `compiled/726/lowered.bc` in stage12's super.c provider inventory. This is a host producer result,not execution. The same restoration is queued for the already closed08/09 providers in2449,after an actual host dry execution returns0;active10/11 providers are excluded from that refresh.

Starting2407 before2400 finished also released retention2439 prematurely at02:13:42UTC. That dependency error is retained:compression reached records in active10/11 as well as closed earlier providers. The job is paused and then cancelled;the durable cancellation callback records the separately sessioned compressor stopped,and no owned descendant remains. No raw bytes or metadata are discarded. A complete readable metadata prefix contains25512 logical records;the unfinished gzip metadata remains in raw. The existing preparation command now accepts explicit retained-record roots for restoration through the shared byte restorer. Its actual dry selection finds7994 missing logical bitcode paths in10/11;restoration2448 returns those retained bytes in place,without compiling or replacing an already present logical output. It is not a guest or timing rerun. Later retention must depend directly on2400 as well as any remaining provider refresh,not on an indirectly dependent focused control. No automatic compression job remains running at this checkpoint.

Restoration2448/trial1795918679789834377 completes0 at02:18:25UTC:7994 logical paths,1001220984 retained bytes restored to1895872904 decoded bytes. The summary is committed as `early-retention-restoration.json`;full per-file restoration records stay in raw. Producer2400 remains active,so the effect of the premature compression on its eventual component results is not yet resolved. Static-provider refresh2449/trial1795918728586777185 runs only the already closed08/09 providers after the restoration. No further retention job is scheduled.

Static refresh2449 completes0 at02:22:08UTC,with115/114 roots in08/09 and actual `init_once.20843` roots recorded in `static-name-controls.json`. Record10 then finishes its2400 emission with85 entries and two producer failures,including the still missing static constructor correspondence. Its closed super.c provider receives the same retained-frontend restoration in2457,after a successful actual host dry execution. Record11 remains active;no active11 input is refreshed.

Two explicit component compatibility ports are prepared and committed. The range allocation port removes the uninitialized new cache cell by converting every range allocation/free and its lifecycle together to the existing Native kmalloc/kfree boundary. Its zero-fuzz patch dry application passes all six affected versions12/13/14/16/17/18. The frozen SLUB_TINY accounting convention is retained as a compile-time choice. Refresh2452 follows2400 directly and touches only the proposed fast_commit.c providers. This is a changed component allocation policy,not a claim that a zero-initialized cache pointer was constructed.

The buffer read port converts the17/18 super.c read submission,ialloc.c completion callback and matching ext4.h declarations together to the frozen Native buffer API. It retains the proposed changes elsewhere and pairs the original buffer reference acquisition/release. All six file/version dry patch applications pass. The existing refresh selects header consumers through Kbuild dependencies,and now also selects failed frontends through their retained proposal records instead of requiring an extracted unit path. The host dry selection includes14 TUs,seven per version,including both failed providers. Refresh2456 follows both2400 and2452 and supplies the existing Native source-name facts. The individual port plans retain the precise scope and unresolved execution evidence. Neither port changes the image or adds a publication rule;no new full-stream guest or performance repeat is submitted.

Closed10's static-name refresh2457 completes0 with114 roots,including `init_once.20843`. Failed-component emission2458/trial1795919767667894455 then completes0 at02:41:43UTC for08/09/10,with98/98/100 entries respectively and zero producer failures or Native backend exceptions in all three. `static-reemit-summary.json` retains those host results. The refreshed host comparison reads actual package tables,so these current counts supersede the earlier in-progress2400 manifest's counts for those records;that manifest itself is not a ready final stream input. The current comparison covers six ready records;the last six are still explicitly unavailable. No loading or complete-patch claim follows from these host counts.

The component retry API now accepts the Source members changed by an explicit refresh. It re-emits every current text or operations holder of those members,as well as failed or repartitioned groups,and retains unrelated completed entries and backend exceptions. The stream adapter passes these same members to emission and subsequent target binding. This prevents a successful old body being reused after a component input port. One existing Source-failure unit case is extended without increasing the unit-case count;queued2459/trial1795920088009980596 passes1 in9.16s,returncode0. It exercises a private provider held by both text and table groups plus retained independent results. Actual port compositions and KVM publication remain pending.

The remaining moved-name restoration2460 follows2400,2452 and2456 directly and covers11/13/14/16. Its actual host dry execution returns0. Closed-input gzip2461 selects only01/04/08/09/10,with direct dependencies on2400 and every completed writer of those roots. Its actual dry selection is9114 logical bitcode paths/2205254768 logical bytes. It does not select the future range/buffer provider roots,and cancelled2439 is not resumed. All detailed metadata and bytes stay in raw. New full-stream or timing work is not submitted here.

The03:00UTC coordinator note identifies lazy upstream-object downloads from the partial kernel clone. This continuation reads the checked-out Native source and retained inputs only. The existing stream planner's timestamp lookup is changed from kernel `git show` to the79 exact commit timestamps retained in the completed stream manifest;all79 current fix records are covered and their ordering is unchanged. No upstream kernel object is read for this repair. At this checkpoint2400 has ten manifest records through16;the two latest Source provider ports remain queued after it. No complete-stream application rate is added.

Producer2400/trial1795912356899080953 completes0 at03:10:40UTC with all12 manifest records. `provider-complete-summary.csv` distinguishes its captured entry/failure counts from current stage records:08/09/10 were subsequently repaired by2458 and now have98/98/100 entries with zero producer failures. The remaining moved-name and17/18 frontend failures are carried into the queued repairs,not presented as limits or successful application. Range refresh2452 starts automatically after2400;buffer2456 and static-name2460 retain their direct dependencies. A final rescan and host comparison remain necessary after these Source changes.

Closed-provider gzip2461/trial1795920217930756018 completes0 at03:11:01UTC:9114 logical files,2205254768 logical input bytes and1158114921 compressed bytes. Its complete byte/volume summary is in `closed-provider-retention.json`;per-file gzip metadata stays in raw. It selects only the closed01/04/08/09/10 providers,while new range and buffer inputs stay available to their writers. No full stream or additional performance repetition is run for this retention operation.

Range refresh2452/trial1795919398248740293 completes0 at03:13:14UTC. The input port applies to all six requested versions and each proposed fast_commit.c provider produces35 lowered roots,with returncode0. `range-allocation-port/producer-summary.json` retains the per-provider results and zero image compilation fields. This is the real proposed-TU frontend/lowering result,not component loading or range-path execution. Buffer-boundary refresh2456 starts automatically afterward;remaining static-name2460 remains dependent on it. Changed-member component re-emission is still required before a final stream package or guest.

Buffer refresh2456/trial1795919656482333228 completes0 at03:18:32UTC. All14 proposed TUs return0. Each version17/18 produces97 inode.c,50 namei.c,56 extents.c,35 fast_commit.c,3 hash.c,114 super.c and13 ialloc.c lowered roots. The previously failed two providers are included,and their proposed read callback uses the frozen Native boundary. `buffer-read-port/producer-summary.json` retains the per-TU results without claiming ELF loading or execution. Static-name2460 starts afterward;all Source changes still need their holding components re-emitted.

Static-name2460/trial1795920089273494833 completes0 at03:22:00UTC for11/13/14/16. Each provider emits114 lowered roots with restored `init_once.20843`;the compact result is `remaining-static-name-summary.json`. All three actual refresh reports now exist. The exact recomposition command's host dry execution returns0 with those reports,followed by2472/trial1795922574685170573 on the committed incremental path. It selects11/12/13/14/16/17/18 and supplies all three changed-member reports,so successful old components holding changed Source are re-emitted along with failed/repartitioned groups. It performs no C frontend refresh or image build. Its actual composition,package counts and failures remain pending;no new complete stream is launched here.

The03:58UTC storage task is handled before any further stream guest. Closed-stage retention2479/trial1795925403156632910 completes0 after its real host dry selection and focused control2477. It excludes active/upcoming16/17/18 inputs,includes every closed `previous-runs` record under the selected stage roots,and skips open descriptors or memory-mapped inodes. Objects retain their logical names;the existing loader already reads gzip ELF bytes. Bitcode is retained as gzip with original timestamps preserved. Detailed `files.jsonl.gz` under raw lists original sizes and retained paths;no raw bytes are discarded. Existing test2477 passes1 in0.53s,including mapped/open aliases,closed object byte recovery and bitcode timestamp restoration.

The first pass retains28252 files:6064791424 logical input bytes become3141774559 compressed bytes. The volume has33111691264 available bytes at completion,about30.84GiB (`df -h`:31G). Other running jobs can change free space;these are the actual completion observations. `storage-20261129/compression-summary.json` preserves the exact volume and byte fields. The active16/17/18 roots still require a closed pass when2472 returns,before another stream guest.

Unchanged stage outputs now reuse successful products by their existing dependency timestamps and paths. A refresh report older than a completed stage does not force that Source change a second time. Real replacements retain only the overwritten component outputs and diagnostic records in parallel gzip members of the existing archive format. No digest,publication gate or extra runtime check is introduced. Actual no-change producer replay2480/trial1795925531485634128 completes0 after retention:stage14 reuses its107 entries,creates no previous-attempt archive,and writes10578 result bytes. It emits no new component body and executes no guest. `storage-20261129/reuse-summary.json` records this measured rerun footprint,well below1GB;it does not promise the same size for a genuinely changed component. No timing cohort is repeated for this confirmation.

Changed-component composition2472/trial1795922574685170573 completes0 at04:21:26UTC. All seven repaired versions11/12/13/14/16/17/18 have zero producer failures,with100/105/105/107/108/112/112 entries respectively. The final16/17/18 stages then close and receive retention2482/trial1795926218767227985 after its actual host dry selection. It completes0:19445 files,4291953780 logical bytes become2245581677 compressed bytes. Its raw list preserves original sizes and paths;no open or mapped inode is replaced. Completion free space is34639593472 bytes,about32.26GiB (`df -h`:33G). `storage-20261129/remaining-compression-summary.json` records this second pass.

The producer also distinguishes a legacy gzip timestamp change from an actual new lowering using the producer's existing completion record. The completed scheduling-module edit does not invalidate unchanged compiled bodies. Actual full12-stage no-change replay2484/trial1795926501814542337 completes0 with every stage reused,no previous-attempt archive and106380 new result bytes in total. It performs no new component emission or guest run. This complete-stream producer replay confirms the requested rerun footprint is well under1GB for unchanged inputs;`storage-20261129/all-stage-reuse-summary.json` preserves each reuse observation.

Final package-only rescan2486/trial1795926667142141839 completes0 with all12 actual stage records. The host comparison in `final-host-comparison` passes for every record against saved2317 inputs:current entries90/92/98/98/100/100/105/105/107/108/112/112 are each at least the corresponding baseline count. These are composed-entry counts,not complete upstream-patch semantics or actual publication. The range allocation and buffer callback input ports remain explicit component compatibility changes. The exact existing one-boot,30-second-window stream CLI host dry execution returns0 with this final manifest. The next complete named-fault guest is not submitted until this storage and comparison checkpoint is committed.

The completed storage and host-comparison checkpoint b8c506361c is pushed before the next stream. Job2489/trial1795926978582960584 submits the one complete named-fault KVM stream at04:36UTC: final12-version manifest, frozen Native, unchanged one-boot30-second windows and one final rollback. Its exact CLI already returned0 in host dry execution. The guest has not completed; no new application rate is claimed.

Reader2490/trial1795927088170648487 is queued directly after2489,using the existing live-report CLI and final12-record manifest. Argument parsing succeeds through its help path;the reader starts no workload. It will retain the per-step complete/partial observations,failed-load causes,syscall/client-gap distributions and all application windows beside2317 and2354. Large supporting snapshots and split archives remain in raw. DATA516e3a4928 restores image_source.py as a producer staleness dependency;its existing preserved timestamp precedes these results,so this does not require an extra run. No new timing cohort or LLVM/npm substitution is submitted.

2489/trial1795926978582960584 ends04:42:29UTC with controller137 and passed=false. It never constructs the final graph or selects a live policy. The Native guest logs two OOM kills of Python holder/controller processes while image-link allocates;host peak PSS2820482048B is below the12GiB budget. Five staged records are retained,not five applications. Holder RSS grows19.28/175.82/197.63/208.38/158.00MB because forked holders retain the changing parent heap. The earliest failures in stages08/09/10 also expose a separate producer alias bug: distinct retained load_ir modules now share emitted-0.o (and stage10 emitted-1.o);the object contains init_once but the old __ext4_error plan row still names it. The incremental offset counted only bound-N.o even when pool-free outputs resolve to emitted-N.o. These two named faults are repaired in the existing paths;guest/image/settings remain unchanged. Reader2490 never started after its dependency failed;the completed retained-output host read writes component-rerun with complete=false,zero policy applications and missing transition distributions. It starts no workload. The original2317/2354 outcomes remain unchanged.

The incremental binder now continues past both bound-N and emitted-N logical object names (and their constant-pool sidecars). Its existing failure-isolation control covers the pool-free alias case. The existing stream producer can rebind only entries sharing one overwritten output across distinct retained LLVM modules;it uses the normal target-binding/emission/package functions,with no Source frontend or image build. The actual host dry selection is retained in output-alias-repair-dry.json. The FD holder now execs this same controller in a minimal holding mode after inheriting its acquired descriptors;the existing fdinfo correspondence and ready-file handshake run in the new process. Old holders still live until guest shutdown;no teardown or physical-reclamation claim is added. Syntax/CLI dry preparation passes before the queued proofs.

Focused existing control2493/trial1795927777321967688 passes1 in6.56s,covering failed/shared-holder retry and pool-free retained output numbering. Alias repair2494/trial1795927778133526312 runs through the existing binder on committed e0e87cd090;the actual dry selection names only collided modules. The stream reader now reports per-record preparatory loading time and retained-holder RSS beside policy syscall/client-gap observations,so preloading cost is not confused with a live policy pause. This reader change adds no experiment,publication gate or verifier decision.

Alias repair2494 ends1 at04:53:33UTC,after seven ordered manifest records. Stages08/09/10/11/12 have completed alias-repair records;01/04 require none. The failed stage13 census requests ext4_get_fc_inode_loc from source/component-22/component-0.package.bc,but that directory now contains ext4_fc_update_stats;the current catalog assigns ext4_get_fc_inode_loc to27. A prior incremental catalog insertion changed component ordinals without retrying unchanged groups whose retained load_ir still named an overwritten ordinal. This is a producer directory dependency fault,not an unsupported function or guest result. Remaining attempts and prior raw bytes stay retained. Repair the shared retry selection to rebuild those moved groups before rebinding the remaining output aliases;no full guest is rerun before this repair.

The shared retry selector now includes retained entries whose component-N load_ir directory belongs to a different current catalog component. The existing control exercises a catalog insertion/reordering with unrelated groups and Native exceptions retained. Actual dry inspection names32 moved groups in12,16 each in13/14,17 in16,and11 each in17/18;other completed stages need none. The stream producer restores Source units only for selected groups after this retry decision;unchanged closed inputs stay compressed. Directory repair runs before remaining alias repair,through the same compiler/binder. All restored closed inputs will be recompressed through the existing retention command before the next guest;no Source frontend or frozen-image build is requested.

Existing focused control2495/trial1795928250156109111 completes0 after the directory-dependency extension. Retry2496/trial1795928250999445690 starts04:57:31UTC on committed56f5b38c9b,with the same12GiB limit and two stage workers. Its CLI dry execution returns0. It recomposes moved groups first and then repairs any remaining output aliases;no new full guest or timing cohort is submitted at this checkpoint. Closed restored Source inputs are recompressed before the next guest.

At the coordinator storage stop,2496 is Paused but its producer process is already a zombie and repair-result.json contains all12 completed versions/zero producer failures. Resuming cannot run another stage in that process;the paused queue wrapper still needs to collect its exit. Compression2497 fails with MemoryError while gzip.compress buffers multi-GB previous-runs archives;original files remain. The shared gzip retention now streams each input in1MiB blocks,with the same lossless bytes,alias preservation,mtime and original-size records. The existing retention control forbids whole-file read_bytes during gzip. This repairs compression memory use without changing experiment settings.

The storage producer repair selects only current replaceable files directly in the affected component directories;timestamped compressed generations and retention subdirectories remain at their original raw paths and are not recopied into another attempt archive. Each stream stage now finishes by gzip-retaining its closed .bc/.o and earlier-attempt archives in place;after all stage workers join,the shared Native-input data is retained too. The explicit retention command and stream producer share closed_record_paths,with open/mapped inputs skipped by the existing inode-aware helper. This changes storage representation and archive selection,not Source contents,loaded entries,publication or settings. The existing retention control covers exclusion of prior generations and archive byte recovery;no test case or publication check is added.

Compression2499 completes0 with streaming gzip after2497 fails. A second storage fix writes each completed file original-size record from its worker before returning it;the record stream stays open until every worker finishes,even if another input fails. This prevents a failed early multi-GB item from hiding later successful compression records. The existing retention test injects one input MemoryError while an independent input completes and requires its size record to remain. No original raw bytes are deleted.

Before resuming paused2496,the host observes all12 completed producer records,zero pending component retries,no remaining output aliases,and producer PID1457390 as zombie/wait_status0. The exact producer dry CLI returns0 with zero rebinds for all12;the actual remaining producer output is0B,below the requested2GB budget (queue receipt/resource-end writes only). This is a bound for the actual paused job tail,not a changed-component cohort. Final explicit compression dry returns files0/bytes0/skipped_open[]. Streaming2499 completes0:four remaining large archives5876040314→5867538923B;most content is already compressed. Available space before resume is26446495744B. Earlier2497 partial records stay raw;an additional gzip-footer size inventory explicitly labels ISIZE modulo2^32 rather than claiming unknown large/multi-member exact sizes. Controls2498/2500 pass;2501 exposes a local record-stream name shadow,ae042e7b8b fixes it,and2502 passes. All changes and summaries are committed before resuming. No raw data,Native,image or benchmark setting is removed or changed.

After the compressed-storage and host-dry checkpoint is committed/pushed,2496 is resumed with the existing queue client. It completes0 at05:27:09UTC. All12 versions retain zero producer failures and the same90/92/98/98/100/100/105/105/107/108/112/112 entries. Available space immediately after resume is26439118848B(about24.62GiB;df25G). The optional footer inventory is stopped with its partial raw CSV retained and explicitly labelled incomplete;it is not used for the budget or compression-completion claim. Exact per-file retention records remain primary evidence. Full named-fault KVM2503/trial1795930051607417678 now runs on the repaired manifest after2496,with the exact host CLI dry returning0 and unchanged Native/one boot/30s windows/final rollback. Reader2504 is queued after it. No new application success or pause distribution is claimed until the real guest output is read.

2503/trial1795930051607417678 ends1 at05:39:40UTC. The serial has bootstrap_begin only and no policy update;segment-loader.rc is137. The intact prefix of the retained tar recovers Native kernel OOM evidence:Python controller308 is killed at166412KiB anonymous RSS;at OOM unevictable176209 pages,unreclaimable slab156087 pages and active/inactive anonymous7601/90353 pages. Host PSSpeak3082094592B remains below12GiB. The controller dies while staging the eighth package;its image-link descendant keeps rewriting publication.json during tar creation,which reports short read and ends before the other version records. This is incomplete evidence/zero observed policy updates,not a complete0/12 application cohort. Reader2504 never starts after the failed dependency. The intact raw prefix and the entire original serial/tar stay preserved;no workload is repeated during recovery. The next mechanism repair compresses RAM-backed evidence,isolates full receipt decoding,and stops owned orphan staging descendants before archive creation. Frozen settings and diagnostics are retained.

The evidence-memory repair retains all diagnostic content with the existing JIT flag and sampling interval. A fresh invocation of the same guest controller decodes each full publication receipt and returns only program IDs,load outcomes,operation-map records and aggregate outcome fields;the live controller does not retain the large decoded source/copy graph. Closed per-step publication/log/FD-holder records are gzip-retained in RAMFS,with original sizes recorded. For this stream only,the unchanged program-counter sampler writes the same JSONL records directly to gzip. The host reader accepts the existing exporter double-gzip naming for already-compressed guest records. A separate staging process group is killed on controller failure before export,while the intentionally separate FD holders remain alive until guest shutdown. This stops an orphan loader rewriting a receipt during tar. Frozen Native,memory,vCPUs,applications,windows,publication rules and diagnostics are unchanged. The existing standalone small-package control covers compact receipt IDs,lossless evidence,gzip counter values and generated-shell syntax;it remains beside publication,never a gate.

Focused existing standalone control2505/trial1795931301253226130 passes1 in0.89s,including child-decoded IDs,byte-identical gzip receipt recovery,unchanged counter values and stream/process-group shell syntax. The final exact network CLI dry returns0 and its generated launch selects the compressed counter sink. Per-step preparation now includes both receipt extraction and closed-file compression;policy syscall timing remains the same existing measurement. No compiler,Source,image or diagnostic setting is changed. The next full stream is a named evidence-memory/failed-controller cleanup rerun,with prior failed runs retained beside it.

The repaired exact-host-dry/control checkpoint f6fdddabc8 is pushed before KVM2506/trial1795931390777926137 is submitted. The one named evidence-memory/failed-controller cleanup rerun uses the same12-version manifest and all frozen workload/guest/window settings;it rebuilds no component or image. Reader2507/trial1795931439886172607 follows it into evidence-memory-rerun. Runtime raw records stay compressed under the run directory;the reader handles the exporter double-gzip wrappers. No new live-application share,pause or integrity outcome is claimed while the guest runs.

2506 ends137 at06:03:58UTC with an intact guest archive after the evidence-memory/descendant cleanup repair. Ten step records/eight staged records and zero policy transitions are recorded;no live-application rate is substituted. Closed per-step evidence shrinks about24–26MB to1.8–2.0MB. The guest still OOM-kills later image-link processes and finally controller303. The last observer snapshot retains892 programs across487 BTF objects. Thus ordinary separate holder objects duplicate type/module metadata across the prepared versions;compression alone does not bound loaded kernel metadata. A separate real load failure in records7/8 is ext4_fc_commit importing ext4_get_inode_loc_noio,which is absent from frozen Native and omitted from the proposed provider index despite being named in stage08 source changes. Resource allocation errors remain separate from normal-verifier struct-return diagnostics. Reader2507 never starts after its failed dependency. The route is revised before another full guest:coalesce each version through the existing multi-entry component producer so its roots share one module/BTF and Source data;include changed Source-only providers and bind their calls to that compiled body. This changes producer packaging/composition,not frozen Native or experiment settings,and preserves the previous failed outcomes.

The revised producer keeps the existing multi-entry compilation path and coalesces each selected version catalog,including its text and operations roots,into one module. Its functions retain their existing targets and storage bindings;this shares BTF/module data rather than loading one type object per holder. Shared merge_groups also supplies the existing source-storage grouping. Source refresh now extracts changed definitions omitted from the retained Native selection,preserves prior static-name restoration,and appends their real units to the shared provider index. The compiled-unit linker can use the frozen Native callable inventory:when a selected Source provider has no Native counterpart,its import links to that Source definition;actual Native imports keep the existing boundary. No admission check,budget tuning,Native rebuild or verifier gate is added. New component ordinals retain every overwritten current artifact;binding numbers continue past all previous entries. A stage12 host pilot is selected before another full stream.

Incremental user-space linker2509 completes0;the existing merge/retry unit2511 passes1 in66.82s(including shared toolchain-lock time). Stage12 Source-provider refresh2510 completes0 with98 inode,92 VFS inode,114 super and38 fast-commit units,including ext4_get_inode_loc_noio. It reuses existing Source frontend products and preserves static restoration. Job2512 returns0 without executing the intended existing function-unit control because that file defined main but had no script entrypoint;its empty log/no output directory is not a passing control. The same script now invokes its existing main when run directly,and the actual control will be queued on this commit. No guest is repeated here.

Focused legacy control2513 fails before reaching the import fixture because the old full script expects functions.tsv while the current splitter produces partitioned manifests. This is a host control harness mismatch;the focused Source import mode now invokes the existing fixture directly. Coalesced stage12 pilot2514 has queue return0 but actual entries0/producer_failures1:__ext4_error has identical variadic signatures but caller fixed argument3 retains zeroext while the compiled provider removes it. The existing scalar argument-extension normalization now also covers an identical variadic fixed prefix,without changing payload operands or call attributes. The pilot also archives retired component IDs after repartitioning;retry selection now includes only current catalog IDs,and binding numbering scans retained output filenames even after a failed attempt empties entries. These are named host faults;no new full guest is submitted before the focused pilot succeeds. Available volume space is about22GiB after the failed pilot;all earlier attempt bytes remain retained.

Incremental linker2515 and the existing retry/binding control2516 complete0. Focused fixture2517 reaches Source-only import and variadic extension normalization but fails because its three provider table rows mistakenly name the same multi-definition unit,causing duplicate source_only definitions. The fixture now uses the production per-function-unit shape. This is a fixture correction,not another linker change;the failed log remains raw. Stage12 producer2518 is independent and still running.

Corrected focused import control2519 completes0,covering real-Native boundary preservation,Source-only direct linking and identical variadic fixed-prefix normalization. Existing retry/binding control2516 also completes0. Stage12 coalesced pilot2518 remains in its actual compiler,with one component/1257 members/103 roots;no new guest or component success is claimed. Commit efe1cb2eb8 accidentally included the concurrently staged foreign evidence-digest row;its bytes are preserved and ownership is recorded here. Subsequent publication uses the existing owned-path/row helper.

Coordinator06:45 reports20GB free and gzip-retains closed .bc/.o/.ll outside active stage12,with original sizes in COMPRESSED-coordinator-20261129.tsv. Further stream jobs will reuse emitted objects rather than regenerate entire stages. Stage14 packaging-only dry reads62 existing objects/16982703 uncompressed bytes;the storage planning allowance is270079352B(eight input byte sets plus128MiB metadata),below2GB. No Source frontend,LLVM emission,image build or guest is requested. The shared image preparer now feeds those objects to the existing libbpf ELF linker,preserving each entry original membership/scope instead of the coalesced IR Cartesian product;closed link inputs and output remain gzip raw. Readers accept coordinator .o.gz representations through the shared retained-path helper. The ELF tool now delegates link acceptance to libbpf directly;its extra project-specific pre-link callable admission gate is removed,consistent with the existing no-extra-gate rule. A separate binder fix reads module-wide KOperation metadata once per module rather than once per root;the existing retained-group control exercises this. Active2518 continues unchanged and is not regenerated.

ELF tool2520 completes0 and existing retained-group control2521 passes. Packaging-only pilot2522 fails before libbpf:coordinator gzip wraps some already-gzip .o contents,while pack_object decodes one layer. No Source stage runs. The shared retained reader now streams every gzip wrapper;the existing packed-object control checks nested lossless retention. The initial270079352B planning allowance counted only the inner compressed bytes and is superseded:fully decoded stage14 inputs are128367600B across62 objects,with conservative planning allowance1161158528B,still below2GB. Prior failed raw logs/outputs are preserved. The link-input finalizer also retains partial inputs if unpacking fails. No completed link or guest is inferred.

Nested-retention existing control2523 passes1/0.93s. Pilot2524 now reaches libbpf and fails on a globally exported implementation copy __do_trace_contention_begin.5667 with static/missing non-static BTF;that definition occurs privately in many separate input modules. The shared object packer now makes each module non-entry function definitions ELF-local before joining,leaving its actual publication program exports and all instructions intact. This preserves separate component implementation copies rather than merging functions by name;Native undefined imports remain unchanged. Link attempts retain distinct compressed raw directories,so a later named-fault retry cannot overwrite an earlier partial link. Actual2524 closed inputs/partial output47217368→13580966B,with no Source or image compilation;current free space about20.68GB. No successful ELF join or guest claimed yet.

Private-function existing control2525 passes1/1.17s. Packaging-only2526 passes that former libbpf boundary and then fails because generated license symbol __wk_license is a global ELF definition without non-static BTF. The packer now also makes license/version metadata symbols local before static linking;these remain metadata bytes,not published roots or Native imports. Both named-fault attempts stay in distinct compressed raw directories. No Source recompilation or guest is requested.

Pilot2527 passes function/license symbol handling but libbpf cannot link .stack_sizes relocations against STT_SECTION in non-executable metadata. Existing LLVM stack-size records already identify exact function offsets;the shared frame module now expresses those same addresses through their real function symbols,with zero residual addend. No instruction bytes,frame values or layout are inferred. Unmatched records stay for the actual linker outcome. The existing packed-object control compares all frame values before/after this representation change. All attempt raw directories together remain about40MiB;no Source stage is regenerated.

Frame-preservation existing control2528 passes1/2.44s. Pilot2529 passes stack metadata relocation but libbpf reports no new mapping for original BTF type633(I_BDEV in the first object). ELF-local implementation symbols still had global BTF linkage;libbpf skipped those global types while declaration tags referenced them. The packer now marks the same existing private symbols static in both ELF and BTF,using the shared BTF record reader;all type IDs,prototypes,operands and declaration-tag references remain. Native undefined imports and actual entry exports are unchanged. This repairs one metadata correspondence class;no Source stage/image/guest is rebuilt.

Host inspection of retained2529 input frames finds7 private names with different actual stack sizes across modules(e.g.ext4_fc_free_inode_snap0/8 and __ext4_read_dirblock48/56). A merged name-only frame table would lose those distinctions. Packaging now gives private function copies a module namespace in both ELF symbols and BTF FUNC names,with their declaration-tag IDs and prototypes retained;actual publication root names remain. The existing control compares instruction bytes,BTF type identities/prototypes/payloads and correctly renamed exact frame sizes. This is a named metadata bug found before any new guest,not a stack budget adjustment.

Pilot2531 reports another unmapped global BTF FUNC677:the producer names it __wk_btf_<hex of ELF function>,as specified by whole_kernel/btf_function_names.h. Packaging now resolves that existing compiler encoding to the real ELF function before applying root/private linkage and namespace changes;no new function-specific exception is added. Control2530 stops earlier in an unrelated partial-retention fixture:its first worker fails before the independent queued worker starts,so cancellation leaves no completed record. The fixture now establishes both workers started before injecting the failure;this makes its intended overlap deterministic. The prior failure remains raw. Neither outcome is called a successful join or guest.

Encoded-name/control2532 passes1/1.17s. Packaging2533 advances to Native import unification and fails on jbd2_journal_abort:across different objects it has a function import and a function-address import,and the shared linker tries to resolve a function prototype as a sized variable. .ksyms imports now receive per-object ELF/BTF flavors,using the same ___ essential-name semantics the current libbpf already applies at libbpf.c4381 and the existing compiler import path;their actual Native target and per-import type contracts remain. This separates distinct import representations instead of merging them by source spelling. The existing control includes a real compiled .ksyms function import and checks preserved prototype/linkage with the new symbol correspondence. No full-stage regeneration or guest is launched.

Native-import existing control2534 passes1/0.97s. Pilot2535 advances beyond that conflict and finds duplicate strong ext4_kill_sb entry definitions. Actual input rows show separate operations roots in ext3_fs_type and ext4_fs_type objects;both copies must remain. ELF joining now namespaces entry definitions as well as private function copies per object,and updates only the compiled program label in each prepared entry. Its Native target,operations table/slot,membership and source_program remain. BTF entry linkage remains exported;Native import essential names remain their original targets. This preserves both recorded callback instances rather than choosing or discarding one. Existing frame/type/instruction controls cover exported and private renamed functions.

Pure emitted-object pilot2537 completes0 with62 input objects/107 retained entry rows and a4647527B compressed linked object;package function metadata is2573637B. Existing root/private/Native import control2536 passes1/1.04s. This is host packaging evidence only;no live share,verifier acceptance or application effect is inferred. The next remaining Source-only fault is discovered in the retained stage13 graph:ext4_fc_commit→ext4_get_inode_loc_noio(import_boundary),while Native has no such symbol. Missing-provider refresh now selects that definition even though it was absent from the old Native-root index,and the existing Source producer lowers only that new definition from its retained frontend. All97 prior selected products remain;inventory ID49 is unoccupied in stage13 and belongs to that new function in stage12. The stage13 exact dry selects one Source function/no existing unit restoration/no C frontend;five root Source inputs total7751844 decoded bytes,with196232480B planning allowance,below2GB. Retained compiler graphs generically add available Source-only callees to their consuming components;unchanged Native-provider imports do not join. Only affected components will be rebound/repackaged after this repair;no whole stage is regenerated.

Missing-provider focused control2538 passes1/9.37s. Actual Source2539 completes0 with exactly one lowered function ext4_get_inode_loc_noio/id49 and no C frontend;97 prior provider records remain in the index. Dry component inspection initially exposed unnecessary catalog metadata rewrites for already-present members;provider expansion now changes only genuinely missing members. The actual stage13 pending set is function:ext4_fc_commit and operations:ext4_file_operations(the latter also imports available Source-only ext4_can_extents_be_merged);91 emitted entry records remain reused. Their union requires596 providers,but only20 inputs need restoration/8452276B;the job planning allowance is1082194100B,below2GB. No full-stage regeneration is queued.

Source13 single-provider result2539 has sampled tree PSS peak230640640B,far below its original12GiB reference. Remaining14/16/17/18 exact dry each selects one missing provider and zero old units/no C frontend. Their four independent Source root input sets total31021968 decoded bytes;the combined planning allowance785046656B is below2GB. The combined helper-only job uses4GiB declared memory and4GiB per-process address limit,with four independent proposals in parallel;no full stage is regenerated. Stage13 only-two-component repair2541 is separately queued after its actual20-input/8452276B restoration inspection.

Old coalesced-IR pilot2518 finally completes0 with103 entries/zero production failures;its slow repeated module census is fixed for future binding and no stage is regenerated. Helper-only2542 completes0 for all four remaining versions;each lowers only ext4_get_inode_loc_noio. Existing provider expansion control2540 passes1/3.60s. Stage13 repair2541 successfully emits its two selected components but fails while preparing reused emitted-0.o,which coordinator retention moved to .o.gz. The public ELF reader/image preparer now follows retained logical paths and streams nested gzip. Stream packaging writes one normalized gzip layer for the guest loader. The existing binder-recovery path also selects those two emitted-but-unbound objects after interrupted preparation;actual dry names14 entry records/two modules/no Source frontend. Rebinding/repackaging will reuse those actual outputs instead of recompiling either component. Producer completion is updated only after successful binding/preparation/export.

Post-retention public reader control2543 passes1/15.05s. Stage13 bind recovery2544 runs only14 already-emitted entries/two modules after exact dry;no Source recompilation. Remaining14/16/17/18 inspection finds the same two affected components each,reusing93/94/98/98 emitted entries. Each union has596 provider inputs/167932336 or167938968 decoded bytes even if every input needed restoration;per-job planning allowance1241674160 or1241680792B is below2GB. These four repairs will be separate queued jobs after2544,not a whole-stage rerun.

Four remaining affected-component jobs2545/2546/2547/2548 are submitted separately for14/16/17/18 after bind recovery2544,with8GiB declared memory/8GiB address limit/two component workers each. Exact CLIs dry0;all Source-only provider lowerings have already completed. Each job plans at most1241680792B additional storage and reuses the remaining entries. The earlier two-component attempt2541 sampled tree PSS peak2236922880B before its compressed-path preparation fault. All raw outputs remain compressed where closed. No full KVM or application cohort is submitted at this checkpoint.

Remaining affected-component jobs2545–2548 all complete0 with107/108/112/112 entries and zero production failures;closed-stage retained bytes179181774/179220406/178852051/178846375. No live execution inferred. All12 current versions now have a packaging-only ELF dry plan;each additional-storage allowance is281739008–1230666944B,below2GB. The existing linker path reuses a sole emitted object directly instead of invoking a two-input linker or re-emitting Source. Per-stage linked manifests retain original commit/order metadata,and the existing stream-manifest assembler accepts those package replacements while preserving the completed real-fix stream. The existing packed-object control covers the one-object path.

All12 retained-object link jobs2550–2561 complete0 without Source/LLVM/image emission. Before another full guest,the stream-only compact receipt represents the same complete per-entry diagnostics once in entry_loads;source copies retain load_ref and their existing scope/reason/tier. Default non-stream receipts stay unchanged. The guest controller and host live reader share a decoder for both representations,and controller summaries deduplicate actual load identities. This removes the known function-copy multiplier without dropping verifier logs or changing publication/timing. The existing standalone small-package control compares legacy and4096-copy compact summaries and lossless retained evidence. A focused one-boot Native2048MiB/4CPU KVM load/publication/withdrawal of retained stage12 and14 packages in empty cgroups is prepared through the existing guest runner,no application timing;payload19983655B and no image compilation. This diagnoses new ELF names/imports/frame metadata and receipt memory before the full named-fault stream.

The existing manifest assembler now combines all12 linked packages in the original record order,retaining stage18 aliases19/20 and the previous1800s preparation allowance/30s windows. Every host package is present;entry rows90/92/98/98/100/100/103/105/107/108/112/112. Stage12 coalesces duplicate callable copies;these are produced-entry counts,not a full-patch execution claim. Repaired packages clear historical producer cause text while originals stay in prior records. The completed79-commit real-fix stream is not rerun. New compact receipt and focused KVM proofs are queued before another full stream.

User-space image-link2562 builds0. Existing standalone control2563 passes the new shared-receipt assertions,then fails its separate callback file-workload child.wait(timeout=10). This is not a compact receipt failure or an application measurement. The functional fixture no longer imposes a10s host-performance assertion on ready/durable writes;it still requires the same10 held inodes/10 completed4096-byte writes and child success. No workload settings are changed or performance cohort repeated. Focused two-package Native KVM2564/trial1795938422602706170 is running after the committed loader build;ordinary/site status remains beside publication.

Standalone compact receipt control2565 passes1/0.91s. Focused KVM2564 guest returns0 but BOTH actual package loads fail-EPERM before any prepare_program context;loaded_programs0/0. Kernel raw records map_create warning at its unsupported-map switch. The frozen Native needs the existing retained map_create single-component replacement already supplied by the full network harness;the new focused harness omitted it. It now delegates to that same with_map_create_version wrapper and retained approved package. No kernel/image is rebuilt. This failure is not a new ELF/JIT rejection or a successful load;full raw and compact receipts remain.

All12 ELF packaging outputs total302633025B;largest per-job raw output28534482B,well below2GB(actual retained files,not only planning). Available space24958713856B at observation. Full linked-stream exact network CLI dry returns0 with the same Native,2GiB/4CPU,420s total live windows,30s per window,existing map_create repair,PG data disk and diagnostics. Its bootstrap uses the linked stage04 package to share BTF there too. Focused missing-bootstrap fault rerun2566/trial1795938736310700114 is in progress;no full KVM cohort submitted before reading actual load evidence.

Actual focused2566:stage12 loads103 trusted programs,publishes/restores101 entries and6 operations tables with all errors0. Stage14 loads0:missing kernel data address __tracepoint_ext4_error___object0. The ELF namespace repair preserved ordinary function essential names,but libbpf explicitly clears essential-name fallback for VAR imports without ksym:name. The packer now carries the original Native data name in that existing BTF declaration-tag interface when assigning an alias;existing target tags remain unchanged. No code,Native image or runtime check changes. The existing packed-object control now compiles a real .ksyms data import and checks its alias/tag/unchanged type. Focused failure raw is retained;no full stream has been attempted.

Native data alias unit2567 passes1/1.16s;stage14 object-only relink2568 completes0 with4690365B compressed object. Focused stage14 data-alias fault rerun2569 is queued,while2570–2579 apply the same generic metadata repair to the other10 multi-object versions using retained emitted inputs;stage12 already passed and is not replayed. No Source frontend/LLVM/image emission. Successful stage12 compact receipt from2566 retains all129471 function-copy records with103 entry diagnostics;its exact raw/gzip byte and guest meminfo values are recorded beside the load outcome. No application timing or full-stream result claimed.

Data-alias focus2569 passes the former missing-symbol boundary but loader is killed137 in bpf_native_seq_clone_records;no receipt/publication completion. Raw kernel stack shows allocation while cloning Native-sequence records,with loader anonymous RSS61540KiB. The ELF linker concatenates .bpf.native bytes yet had left per-object BPF_PSEUDO_NATIVE_SEQ handles at their original byte offsets;later modules therefore read another record boundary/size. The existing C++ ELF linker now relocates exactly those compiler handles by the aligned native-section base,using unchanged input/output function symbols. Native record bytes,other instructions and frozen kernel remain. This is compiler/linker relocation,not a runtime check or a guest memory increase. The existing packed-object control links two real BPF objects and checks the first/second handles remain0/become64. No Source stage is regenerated or full stream replayed.

Native-sequence linker build2580 and existing control2581 both return0. All eleven multi-object retained versions relink successfully in2582/2584–2593;stage12 reuses its already successful coalesced package. Focus2583 finishes with guest0 but actual loader1/package-22,zero loaded programs and no publication. The first actual failure is the Source-only static-call trampoline `__SCT__tp_func_ext4_fc_lock_updates`;a direct symbol inspection of frozen Native finds neither that trampoline nor its trace iterator. The linked package also retains an undefined `__tracepoint_ext4_fc_lock_updates`. This is a Source-provider/assembly closure defect to repair,not ordinary verifier refusal or an ELF namespace success. Raw diagnostics remain in `update-stream-link-focus-native-seq-20261129`.

The complete ordered manifest now points to those actual retained link outputs and keeps stage18 aliases19/20. The exact original application CLI dry run returns0:Native2GiB/four vCPUs,the existing PG disk,thirty-second windows,1800-second startup allowance and one final rollback. A full named-fault stream will retain each real loading outcome alongside its application window,including the known new tracepoint failure;no host-package presence or successful policy syscall is substituted for complete application. Repair of missing Source-only storage/trampolines remains work after this run,not a published limitation. The79-commit retained-fix stream is not repeated.

Full application stream2594/trial1795940132196666584 is submitted on committed8572efc305 with12GiB declared memory and12GiB process address limit;available host memory was26GiB. Reader2595/trial1795940207289769241 follows that exact run and writes `linked-stream-2594`,using the same ordered manifest. Their actual requests are retained in `linked-stream-jobs.json`;no application result is available at submission. Further inspection finds the new tracepoint,key,iterator and assembly trampoline in stage14's retained super.c frontend,but neither generated iterator nor probestub is in its selected provider list. The current refresh helper also returns an empty dry plan for those explicit missing names. Merely attaching a Native-name tag cannot repair this:the canonical symbols are absent from frozen Native. The next repair must retain Source definitions and mutable static-call semantics rather than freeze a trampoline target or remove tracing.

Stream2594 ends09:12UTC with actual job1/guest incomplete. All fourteen live windows and thirteen update brackets,including the final image selection and detach bracket,are present in the retained UART observations. Shortly after detach,the ordinary Native `__es_tree_search` faults with invalid opcode in PostgreSQL;later faults include `__blk_flush_plug`. No final guest archive or PostgreSQL transaction/check logs are exported. The controller's final JSON is interrupted by that first fault after4131 bytes,so the per-step load/applicability outcomes cannot be reconstructed from it. Successful-looking serial update brackets do not establish applied versions or successful rollback. Reader2595 never starts(worker log absent,DependencyFailed),rather than yielding a report.

The existing live reader now reuses the original network window computation when final export is missing but retained worker samples and window markers exist. It leaves absent PG data,final integrity and step load/applicability unknown,and keeps serial fault symbols beside host request observations. It adds no measurement,check or publication condition;the six measurement definitions are unchanged. The existing small-package control includes a failed-export fixture requiring recovered host windows,unknown PG/application share and no complete result. The failed stream itself will be read once after this reporting repair;no application cohort is repeated here.

Reader-control2596 and read2597 first fail because the new worker path passed an already suffixed gzip file to the existing logical-path JSON reader. Correction04a0b0a742 uses its established suffix contract. Control2599 passes1/1.12s;actual reader2598 returns0 and recovers all70 application/window rows from the original2594 inputs. Its fourteen PG rows have unavailable request counts and TPS,not zero transactions. The56 HTTP/Redis rows contain745544 HTTP requests(both NICs),383361 Redis SET and384169 Redis GET requests. All16 workers retain connection errors after detach;eight HTTP workers fail continuity at shutdown. Final PostgreSQL/Redis integrity and live-application share remain unknown. `linked-stream-2594` retains per-window application numbers,per-client gaps,fifteen serial transition brackets and twelve explicitly unobserved step rows. The five original raw archives retain52 files/169268897 compressed bytes;no new guest is run to recover them.

The existing producer refresh now accepts a source-qualified function request for a generated definition absent from the old Native inventory. The real stage13 dry plan names only `super.c`'s new trace iterator and probestub,two lowerings from the retained frontend,no C frontend or image compilation. It leaves all previous provider units in place. This prepares missing Source definitions;it does not yet supply the mutable static-call trampoline or demonstrate a load/publication repair. The same Source-only failure class spans the later versions and remains separate from2594's observed Native extent-tree fault.

Generated-provider job2601 returns0:stages13/14/16/17/18 each lower only the requested iterator and probestub,ten functions total,with no C frontend/image compilation. Existing units remain in each provider inventory;the new products are212/213 in each retained super.c proposal. The combined decoded frontend restoration is92800400B and its eight-copy-plus128MiB allowance876620928B,below2GB. Focused controls2600 pass2/14.34s. Reader2602 returns0 after the fault-symbol formatting correction,but exposes another reporting bug:re-reading its already generated segments bypassed worker error recovery. Recovery now still reads the workers when the final host report is absent;the existing control repeats that read and requires the same connection failure to remain.

For subsequent diagnostics,the existing controller transmits completed per-step observations through the same UART channel before final guest export. The host joins those observations without changing publication,selection or workload decisions;the reader uses them only when its final controller file is absent. Full per-program diagnostics stay in the existing guest receipts. A guest fault can still leave missing data,but a completed serial update bracket is never substituted for a publication receipt. Three focused application diagnostics select retained stages01/04/12 independently,each with the unchanged thirty-second baseline/version/rollback windows and existing workload disk. They isolate the named2594 extent-tree fault in parallel;they are neither a repeated full stream nor performance cohorts. Their plans remain in `extent-tree-focus`.

Control2603 passes1/2.80s,including the serial-step join and repeated failed-export read with the same retained connection error. Actual reader2607 returns0 and preserves all sixteen original2594 worker errors,eight HTTP continuity failures,unknown PG/final integrity/application share and all fourteen windows. Its serial fault list now names `__es_tree_search`,`do_exit` and `__blk_flush_plug`. The invalid2602 summary stays losslessly compressed beside its named reporting defect;the canonical report is corrected from the original worker data. Focused stage01/04/12 jobs2604/2605/2606 are submitted after all three exact CLI dry runs return0,with8GiB reference/address bounds each and unchanged2GiB/four-vCPU Native guests. Each uses QEMU's existing data-disk snapshot path,with no shared writes to the canonical disk. No focused application outcome is claimed at submission;no full stream or retained real-fix stream is repeated.

Stage01 diagnostic2604 completes0 with actual application pass and full export;reader2608 returns0. Its one version loads90 trusted programs,selects all39 produced text bindings(the remaining51 entries are table-only),and has zero load/publication/restoration errors. Final rollback/detach and PostgreSQL worker/check return0;8000 keys match,client errors and HTTP continuity failures are empty. All three windows are complete,with53338 retained PG transactions. The single selection syscall is0.442909ms and preparation171684.428537ms;these are diagnostic observations,not a benefit comparison. This does not reproduce2594's Native extent-tree failure,but neither complete patch closure nor cumulative-stream recovery follows. Stages04/12 remain outstanding. The queue initially serialized the three USECASE jobs behind another lane's guest;after observing24GiB available,only queued2606 is started explicitly so the remaining diagnostics run together,without changing the shared group's two-slot setting or releasing other queued jobs.

The new tracepoint also exposes an independent storage lowering fault:the existing Native-symbol relocation pass retained new Source definitions only when their C declaration was file-local. It now uses an actual Source definition and the existing frozen-ELF absence observation regardless of C visibility. New public definitions retain their real initializers in version storage;existing Native allocations and external declarations keep their Native imports. No runtime check or new allocation policy is inserted. The existing program-storage control now exercises new public/private definitions,an actual symbol in its own executable,and a declaration lacking an initializer. Its result and the production plugin build are still pending. The source-qualified refresh also keeps an explicit two-function lower list when those generated providers already exist;its dry stage14 request names only212/213,so a retained alias map cannot accidentally request the entire TU on this retry.

The independent application diagnostics are complete. All use the frozen Native image,existing PG disk and continuing clients,one version between the same30-second baseline/active/rollback windows. Each version loads trusted,all its produced text entries are selected,and final application/PG/8000-key checks pass with empty client errors. No member of this three-version diagnostic reproduces the2594 fault.

|Diagnostic|Produced text selected|Trusted programs|PG transaction rows,all windows|Selection syscall,ms|Preparation,ms|
|---|---:|---:|---:|---:|---:|
|Stage01/job2604|39/39|90|53338|0.442909|171684.428537|
|Stage04/job2605|41/41|92|52441|0.226415|466373.343585|
|Stage12/job2606|52/52|103|74471|0.060912|510628.936063|

The respective readers2608/2614/2615 return0 and retain all15 application/window rows per run,per-client gaps,actual load records and raw archives. Rollback and detach return0 in each. These are focused correctness observations under concurrent host work,not performance cohorts or complete-patch application. Stage12's selected text target set contains stages01/04's sets,and all three supply the same six operations-table identities;that comparison does not prove object-state compatibility across transitions. The next parallel diagnostics use cumulative subsets01→04→12,08→09→10→11,and12→13→14→16→17→18 to separate earlier transitions,intermediate versions and later failed-stage/withdrawal handling. Each exact CLI dry run returns0;all retain the same application inputs/windows. The full twelve-record stream remains unrepeated.

Storage compiler build2610,installed production plugin2611 and real-executable program-storage control2612 all return0;qualified-refresh control2609 passes1/36.77s. Actual stage14 refresh2613 lowers only providers212/213 with no frontend or image compilation. Its compiler record and IR retain the real `__tracepoint_ext4_fc_lock_updates` and `__SCK__tp_func_ext4_fc_lock_updates` initializers with version-storage metadata,rather than unresolved Native data declarations. This fixes the public Source-allocation representation;the mutable static-call trampoline and cross-provider binding remain unresolved. No new package load or live application claim follows from these host results.

The three cumulative diagnostic subsets are now submitted:early2617/trial1795945964712356970,middle2618/trial1795945965431811214,andlate2616/trial1795945964061104293. They use the original retained linked packages,not the newly lowered tracepoint providers. Host memory is26GiB available before submission and24GiB before explicitly starting only the two queued subsets beside the already started late subset;shared group limits and other queued tasks remain untouched. Each job retains its8GiB reference/address bound and original2GiB/four-vCPU guest. `extent-tree-focus/cumulative-jobs.json` preserves the exact requests. No cumulative diagnostic application outcome is available at submission.

Early cumulative diagnostic2617 and reader2619 return0. The original01→04→12 sequence selects all39/41/52 produced text entries,loads90/92/103 programs trusted,and keeps six operations tables at each step. All five application windows are retained with144958 PG rows;PG worker/check,rollback/detach and final8000-key comparison pass,with no client errors or HTTP continuity failures. The three actual selection syscalls are0.180584/28.054365/0.246686ms;the per-client pause distributions and per-window application values remain in `extent-tree-focus/cumulative-early-report`. These correctness diagnostics do not reproduce2594 and do not establish full-stream recovery or a performance benefit. Middle2618 has now ended1 and is read independently;late2616 remains active.

The compact stream summary previously dropped load diagnostic text,leaving serial failed-step causes empty. It now retains each existing diagnostic first line and leaves full raw receipts intact. This changes observation only,with no added publication condition.

The late linked packages expose a loader failure class:one actual trusted program rejection causes libbpf to discard every independent entry in the same joined ELF. The live transaction loader now retains the failed root and its full diagnostic,reopens the same emitted object with that root disabled,and asks the kernel about the remaining roots. A failed root stays a pipeline bug;it is not reclassified as Native or a successful patch. Aggregate failure remains nonzero while independently loadable entries may publish and restore,matching existing continuation across objects. Verification-only and embedded export/census callers retain their existing protocol. The existing KVM continuation case now also joins two independent good entries and a missing native callable into one ELF. Production build and the retained stage14 failure reproduction follow this commit;no execution success is claimed here.

Middle cumulative diagnostic2618 ends1;reader2622 returns0 and recovers all six windows/four actual step receipts. Stages08/09/10/11 load98/98/100/100 trusted programs and select46/46/48/48 produced text bindings,with six operations tables each. All four selections and final rollback/detach return0;single selection syscall observations are13.956185/0.192855/0.181014/0.174614ms. PostgreSQL retains234759 transaction rows;its worker and final pg_amcheck return0. Application continuity fails:eight HTTP workers receive status200/matching4096-byte bodies/unchanged connection IDs but `will_close=true` at3599.665–3599.927s after the bootstrap marker,during stage09. The near-common one-hour boundary suggests a connection lifetime limit;this is an inference,not a diagnosed component failure,and no server setting is changed. All eight Redis workers subsequently see EOF,at about3682s during stage11;the master PID is absent from the rollback snapshot and the host replica records lost master connectivity. Its exit cause is not retained. Final Redis comparison is unavailable. There is no serial kernel fault in this diagnostic. It does not reproduce2594's Native invalid opcode and is not an application pass despite all four actual publications.

The incomplete-run reader previously called the exported PostgreSQL check unavailable when only the final host report was missing. It now reports the existing guest return codes independently;Redis integrity stays unknown and the run stays incomplete/failed. The old2622 summary is retained compressed beside this named reporting defect. Host control2620 passes1/1.42s and production image-link build/install2621 returns0 for the independent-root fix. Focused KVM2623 uses only the same stage14 emitted package and Native bootstrap,without app timing or a new image;its load/publication result remains pending.

Guest-status control2624 passes1/1.93s;retained reader2625 returns0 and explicitly preserves PG worker/check0 beside the original application failure and unknown Redis comparison. The step reader now also retains the first actual load rejection from full receipts in each named-cause field;this can recover the precise missing callable from older completed guests whose serial summaries omitted it. No program,application window or cohort is rerun for this reporting correction.

Focused real KVM2623 ends0 with the unchanged stage14 emitted ELF. The component itself still exits1 and records-22:one of107 actual roots,`ext4_fc_commit`,cannot resolve `__SCT__tp_func_ext4_fc_lock_updates___object12`. Unlike the prior whole-object failure,the repaired loader retains106 successful trusted programs,then publishes/restores104 entry bindings and all six operations tables,with publication/restoration errors0. These104 include prepared entry bindings and are not a claim of104 changed text functions. The failing root keeps program ID0,its exact original/trusted diagnostics and a pipeline-bug label. This is real load/publication/restoration evidence for independent-root continuation in empty cgroups;it is not an application run,whole-patch success or a verified-safety result. Full raw receipts/logs remain in `focused-independent-roots-result.json`'s archive path. The mutable Source-only static-call provider still needs repair. Control2626 passes1/1.22s for the reader's first-line actual rejection retention. Since image_link.c is also embedded by the existing AOT exporter,compatibility build2627 targets only image_export and its existing worker fixture;no image generation/install is requested.

Late cumulative diagnostic2616 ends1 with a real guest panic,while retained reader2630 returns0. All six preparation steps survive in UART observations:stage12 actually loads/selects its produced text set;13/14/16/17/18 each fail the old whole-object loader with-22 and remain unapplied. The same stage12 version consequently stays active through the failed-version windows. Five complete application windows and a begun stage17 window precede `sb_clear_inode_writeback+0x47/0x90` NULL-pointer failure and fatal interrupt panic. The stack runs through folio-end-writeback,ext4_finish_bio/ext4_end_bio and virtio-block completion. Native disassembly places the fault at the write through the writeback-list previous pointer;this locates the damaged list operation and does not identify which writer corrupted it. There is no final image rollback,PG check/export or Redis integrity result. Eight HTTP connections already report matching200/4096-byte responses with closing connections near one hour;all16 client errors remain. The report retains eight planned window positions,with absent/unfinished application populations left missing. The step share is1/6 observed produced-text versions,not a complete-patch success share. The exact missing callable observed independently for stage14 is retained beside these-22 outcomes;lost full guest diagnostics are not invented for the other five failed records.

Exporter compatibility build2627 returns0 for image_export and the existing worker fixture. Initial worker invocation2628 omitted its two mandatory arguments and stops at its argc assertion,134;corrected2629 returns0 with the existing loss/census arguments,parallel retry and CPU-budget cases. Both requests/receipts are retained;neither is kernel execution. The next application diagnostic uses the same six late packages,existing Native/PG inputs and30-second windows with the now KVM-proven independent-root loader. It is a named repair run of2616,not another full twelve-record or79-fix stream. Source-only mutable static-call and any remaining application fault continue as repair tasks;the new partial versions will not be called whole patches.

The exact late-loader repair CLI dry run returns0 and its plan/output are committed before submission. Application diagnostic2631/trial1795950595756071049 is submitted with26GiB available,8GiB reference/address limit,the same2GiB/four-vCPU Native guest,existing PostgreSQL disk,unchanged30-second windows and six original packages. No application outcome is claimed yet. This job tests the repaired independent-root loader in the continuing application stream;it cannot by itself repair the missing Source static-call provider or establish safety of a partial patch.

The next Source-storage repair preserves external C linkage during compiled
composition. The old linker renamed every new allocation by its defining
translation unit, including public definitions, leaving another unit's
original-name declaration disconnected. Public version-storage definitions
now keep their C symbol and coalesce through LLVM; file-local allocations keep
their source-qualified identity. A coalesced initialized Source definition
also sheds a retained declaration's `.ksyms` section. This changes no call path
or publication decision. The existing Source-import control now exercises both
link orders, cross-unit writes and reads, distinct same-spelled local cells,
LLVM verification and BPF object emission. The mutable static-call lowering
and real application outcome remain open.

Old-linker control2634 reproduces the public-definition/declaration split.
Incremental linker build2635 returns0. The host behavior checks then pass for
both link orders. Initial KVM2636 stops before loading because the handwritten
fixture omitted BTF instruction locations for its helper functions; its raw
libbpf failure is retained, with no execution credit. The fixture now carries
real LLVM subprogram/location descriptions. Corrected KVM2637 returns0:
both emitted objects load and BPF test_run observes the cross-unit write42,
reader44 and writer-local3 while the reader's independent local cell stays2.
Full requests, receipts and raw paths are in `source-public-linkage-result.json`.
This establishes the focused shared-storage behavior, not mutable static-call
closure, a whole patch, or continuing-application success. The next bounded
composition reads only the two already-produced stage14 trace providers into
one IR component; it performs no frontend, image compilation or publication.

Actual retained-provider composition2638 returns0. Both public allocations,
`__tracepoint_ext4_fc_lock_updates` and `__SCK__tp_func_ext4_fc_lock_updates`,
keep their original C names, real mutable initializers and version-storage
roles, with no `.ksyms` section. The key still names the Source iterator, and
the tracepoint initializer still contains the missing mutable trampoline.
`source-public-linkage-composition.json` retains these observations and the
actual command/receipt. Resolving the data definitions therefore does not
resolve the callable or Native tracepoint update semantics; those remain the
next repair, with no replacement application stream claimed. The corrected
shared linker is installed through the existing incremental toolchain target.

The existing producer2640 composes/packages/emits just the two retained stage14
trace providers as one component, with no frontend or image compilation. It
returns0, with no producer failure or native exception. Focused Native KVM2641
ends0 externally, but its component CLI exits1 and receipt returns-2. Both
entry program IDs stay0, and no publication is attempted. The actual libbpf
warning is `failed to find BTF for extern '__SCT__tp_func_ext4_fc_lock_updates'`:
the source tracepoint initializer still refers to that missing callable even
when the selected roots themselves are the generated providers. This is an
ELF/BTF preparation failure before program submission, not a verifier result.
The full raw warning, request, receipt and entry records are retained in
`source-public-provider-load-result.json`; this is not application evidence.

That real failure also exposes a diagnostic omission: every structured
`load_rejection` is null because no program callback has run. The live loader
now temporarily records libbpf's last warning for each actual load attempt,
preserves the existing print callback, and uses that warning only when an
errored entry lacks its own kernel diagnostic. The original load result,
retries, publication behavior and borrowed AOT/census logger remain unchanged.
The existing missing-data continuation fixture now checks that this actual
missing symbol reaches its receipt. Build2642 and a focused reload of the
unchanged provider object will validate the diagnostic repair; no application
cohort is replayed.

Build2642 returns0 for the live loader and both embedded-export targets;
production install2647 returns0. Existing reader control2645 passes1/1.34s.
Initial worker control2644 omitted its output directory and stops at the
fixture's file-open assertion (queue134/outer receipt1); after preparing that
data directory,the same worker arguments in2648 return0. The raw failed
attempt is preserved. Actual focused KVM2646 again retains component-2,
program IDs0 and no publication for the unchanged provider object,but now
both `load_rejection` fields contain the exact missing-SCT BTF warning.
`loader-object-diagnostic-result.json` retains every request,receipt and the
new raw archive. This proves the missing diagnostic is repaired;it supplies
no callable,verifier success,Source execution or application claim.

Application diagnostic2631 completes all eight fixed30-second windows and
exports its original data. The question was whether independent-root loading
lets the same six late versions advance under continuing applications instead
of discarding every sibling of a missing callable. Setup remains the frozen
c642 Native2GiB/four-vCPU guest,existing PostgreSQL disk,original six packages,
and continuing HTTP/Redis/PostgreSQL inputs. Reader2649 returns0.

| Version | Selected / produced text entries | Selection syscall ms | Client-gap median / p95 / maximum ms |
| --- | --- | --- | --- |
| stage12 | 52/52 | 0.472900 | 66.9405 / 805.5929 / 806.6928 |
| stage13 | 51/52 | 0.092122 | 678.4541 / 1131.5650 / 1160.3260 |
| stage14 | 53/54 | 0.163703 | 84.9095 / 374.1627 / 375.1266 |
| stage16 | 54/55 | 0.263896 | 151.7985 / 1850.3350 / 1856.4534 |
| stage17 | 58/59 | 0.120362 | 24.1416 / 1749.4030 / 1751.4520 |
| stage18 | 58/59 | 0.246616 | 1223.6786 / 1602.9850 / 1701.3860 |

All six snapshots select some produced text live;only stage12 selects all its
produced text. Each later snapshot retains the same named `ext4_fc_commit`
missing-SCT failure while its successful siblings and all six operations
tables advance. These are partial versions,not a six-of-six full-patch claim;
stage18's retained source-prefix gap and aliases remain explicit. Each switch
has one syscall observation,and each gap distribution covers32 observed client
groups,not repeated publications or isolated kernel pauses. The eight-window,
five-application `stream-windows.csv` and per-client distributions are in
`extent-tree-focus/cumulative-late-loader-repair-report`.

Across the original full run,802577 PostgreSQL transaction rows parse without
errors;the worker and final PostgreSQL check both return0. All8000 final Redis
keys match,client error arrays are empty,and HTTP continuity failures are0.
Rollback and detach both return0. The original run nevertheless stays failed:
the stream controller prints its complete final JSON,including detach0,then
its process exits139/SIGSEGV. The guest launch returns0 and serial has no
kernel fault header;the actual controller exit cause is not established.
`extent-tree-focus/late-loader-repair-outcome.json` preserves the raw statuses,
complete-stdout observation and stderr. The reader now includes those actual
application/controller return codes for complete reports too,so a complete
table cannot hide a failed controller. No full12-version or79-fix replay is
made. The Source-only mutable binding and the controller exit are repair
tasks;this result is not promoted to a whole-stream or safety success.

Corrected reader2652 returns0 on the same original data and now explicitly
reports launch0,controller139,PG worker0 and PG check0;the earlier2649 summary
is preserved compressed. Existing control2653 passes1/5.23s. Two bounded
Native KVM exit controls also return0:2651 uses the controller's same Native
BTF lookup/free declarations and completes Python exit;2654 uses its existing
stream function with six empty descriptors,seven policy selections,rollback0,
detach0 and normal interpreter exit. Neither runs applications or Source
components,and neither reproduces139. Their exact requests and observations
are in `extent-tree-focus/controller-exit-isolation.json`.

The next isolation reuses the existing focused loader,original six late
packages and same controller,with faulthandler enabled and zero diagnostic
window sleeps. It runs no application or benefit cohort,does not compile a
component/image,and retains every program through guest shutdown as before.
This distinguishes loading/selection of the real components from the two
passing controls;an outcome is not yet claimed. The actual original failure
and all application observations remain unchanged.

A bounded read-only comparison of actual Native BTF and the retained linked stage12 object finds one layout variant each for inode,ext4_inode_info,super_block and ext4_sb_info. Their sizes and every member name/bit offset/bitfield width match;inode.i_wb_list is at bit1984(byte248),matching the Native fault disassembly. This rules out a simple BTF member-offset difference in these four recorded types,not incorrect emitted GEPs,other types or a corrupting write. The faulting Native instruction writes the writeback-list previous pointer's next link;the original writer remains unidentified. No component or layout is changed based on this observation.

Loaded-component exit isolation2655 completes in the same frozen Native
2GiB/four-vCPU guest. It stages the original six retained late packages,
selects their cumulative versions,rolls back once and detaches,with no
applications or timed windows. Launch and controller both return0,stderr
is empty,and rollback/detach return0. All six versions retain their original
entry outcomes:stage12 binds52/52 produced text entries;stages13/14/16/17/18
bind51/52,53/54,54/55,58/59 and58/59 respectively,with the same five
missing-SCT root failures. Exact requests,receipts,transitions and raw file
paths are appended to `extent-tree-focus/controller-exit-isolation.json`.
Together with2651/2654,this does not reproduce2631's exit139. It does not
repair or erase the failed application run,identify its cause,or establish
complete patch application. No application cohort or compilation is repeated.

The three no-application exit controls2651/2654/2655 pass,so the next
named isolation of2631 keeps its actual continuous-application context.
The existing stream controller now enables standard Python faulthandler
before its Native/BPF calls and retains it through interpreter exit. This
adds crash diagnostics,not a load/publication decision or a claim that139
is fixed. The committed `extent-tree-focus/cumulative-late-exit-diagnostic.json`
keeps the original six retained packages,the same application inputs and
30-second windows,with one final rollback. It changes no image,Source body,
workload setting,publication tier or verifier/site result. This is one
bounded named-fault run of2631;the original twelve-record and79-fix streams
are not replayed,and no new benefit verdict is requested. Its next evidence
is the actual controller exit and traceback,if any,beside all application
return codes and original five missing-SCT failures. No result is yet claimed.

Application-context diagnostic2657/trial1795955381738392070 is now running
from committed3bc043095d/c0fd70a780. Its exact existing-harness dry run
returns0;the queue-selected request is USECASE/KVM with8GiB reference and
8GiB address-space limit. Available host memory before launch is26GiB.
The actual request and running status are retained in
`extent-tree-focus/controller-application-exit-job.json`. No application,
controller-exit or139 repair outcome is claimed at submission.

Application-context exit diagnostic2657 and reader2661 both finish0. The
question is whether the original2631 interpreter-exit139 reproduces with
standard faulthandler enabled after the passing three no-application controls.
Setup remains the same six retained late packages,continuous HTTP/Redis/PG
applications,frozen Native2GiB/four-vCPU guest and eight30-second windows,
with one final rollback. No Source/image generation or full stream replay
occurs. Launch,controller,PG worker and PG check all return0;rollback and
detach return0. Neither controller log nor serial has a Python fatal header,
segmentation-fault header,traceback,Oops or kernel-panic header. This fails to
reproduce139;it does not establish a cause or a repair of2631.

| Stage | Bound/produced text | Selection syscall ms | Client gap median ms | p95 ms | p99/max ms |
|---|---:|---:|---:|---:|---:|
| stage-12 | 52/52 | 12.764709 | 293.1815 | 1494.569238 | 1660.412 |
| stage-13 | 51/52 | 0.212085 | 150.97902299999998 | 1007.369 | 1045.394 |
| stage-14 | 53/54 | 0.166784 | 17.078459000000002 | 201.899 | 279.244 |
| stage-16 | 54/55 | 0.124933 | 1705.1516285 | 1991.049 | 2270.176 |
| stage-17 | 58/59 | 0.237965 | 356.5669615 | 1936.356 | 1992.129 |
| stage-18 | 58/59 | 0.197444 | 60.016 | 203.378 | 1242.769 |

Each selection has one syscall observation;gap quantiles cover32 client
groups at that step,not repeated publications or an isolated kernel pause.
All six versions select some produced text;only stage12 selects all produced
text. The other five retain the same ext4_fc_commit missing-SCT diagnostic.
This is partial-entry application,not complete patch or14-candidate coverage.
The reader retains all40 application/window rows and each step's failures
in `extent-tree-focus/cumulative-late-exit-diagnostic-report/`. The PG logs
contain604612 total transactions,including preloading,with no parse errors;
PG worker/check0,8000 compared keys,no client errors and no HTTP continuity
failures remain separate observations. Full original output is retained in
the raw run and its report archive;exact requests/receipts/outcomes are in
`extent-tree-focus/controller-application-exit-job.json`. No benefit verdict
is calculated. The original2631 failure and Source-only mutable-call binding
remain unresolved;another identical application run is not scheduled.

Source pointer-field initialization asks whether new data/function fields
keep their C initial values after component loading. The retained stage14
trace provider ELF has six ordinary data relocations:tracepoint name,key,
trampoline,iterator,probestub and key.func. Libbpf skips ordinary .rel.data.
The focused fixture uses the existing Source-storage diagnostic on frozen
Native2GiB KVM. It compares pointer identity and a direct compiled function
result;it never dereferences the tested pointers or makes an indirect call.
The same C source executes natively with returncode0.

| Job | Observed outcome | Meaning |
|---|---|---|
|2662|load rejected:callback function not static|No probe executed;fixture callback made private.|
|2663|load rejected:No program to jit at insn22|Address-only function lacked a discovered subprogram;fixture retains its direct call too.|
|2665|test_run0/probe3/launch134|Both initial pointer identities wrong;direct function result correct;actual baseline defect.|
|2670|four host targets build0|Loader,library,borrowed exporter and worker fixture compile;no image generation.|
|2671|initializer-22/launch134|Cold syscall initializer lacked required sleepable type flag;no probe executed.|
|2672|initializer0/test_run0/probe2|Data pointer repaired;private function still used unresolved section-symbol spelling.|
|2673|four host targets build0|Existing syscall type contract supplied.|
|2677|initializer0/test_run0/probe0/launch0|Both tested pointer identities and direct body result correct.|
|2678|four host targets build0|Final loader/library/export/worker compatibility build passes.|
|2679|initializer0/test_run0/probe0/launch0|Added array-element pointer verifies nonzero symbol offset plus addend.|
|2680|install0|The current shared image-link is installed in the persistent tree.|
|2681|existing worker fixture0|Original loss/retry/CPU-budget fixture passes with losses1/census0.|

The shared cold loader `runtime/link/source_initializers.h` resolves ordinary
R_BPF_64_ABS64 data relocations after program/map loading and before
publication. It reuses the existing BTF/JIT-location reader,including private
functions named by section-plus-offset. A temporary privileged trusted BPF
program writes addresses into the loaded object's own maps;it preserves
ELF addends and closes before publication. Image-link and component-version
loading share it. No method-path call,guard or lookup is added. The trusted
initializer provides no verifier proof. Undefined symbols retain their
existing path;this does not supply the missing mutable SCT binding.

The original2677 export remains under storage-kvm-passed-2677;2679 uses
the same persistent fixture tree and retains its new export separately.
The actual extended ELF records include the array symbol offset and its
nonzero element addend. No application cohort is repeated.

All requests,receipts,ELF relocation rows and original outputs are retained
in source-initializer-diagnostic.json and its raw paths,including failed
storage-kvm-failed-2662/2663/2671/2672 outputs. The conclusion is confined to
the executed initializer fixture;no application cohort,full Source-patch
application or mutable-call rebinding success follows. The Source tracepoint
binding remains implementation work.


## Source mutable direct-call primitive, 2026-11-29

The question is whether the frozen Native can update a compiled direct
call with eight native arguments, using its existing static-call lifecycle.
The existing function-unit diagnostic now accepts the shared
`source_static_calls.c` input through the current native-assembly adapter
and BPF producer. The adapter retains the Source syscall section for this
mode;its earlier default remains unchanged. The NativeSequence section
allocator places one writable key and three ordinary `.static_call_sites`
records near their direct CALL instructions. No static-call trampoline is
compiled. Native `__static_call_update(key,NULL,target)` performs all three
updates. The shared Source initializer supplies the two actual private JIT
function addresses. Six integer registers and two native stack arguments
carry distinct weighted inputs 1 through8.

|Job|Setup/result|
|---|---|
|2685|Existing adapter incremental build0;kernel CC/LD/AR lines0.|
|2686|Frozen Native c6426300d8,2GiB/four CPUs,8GiB queue reference/address limit;trusted object load0,Source initialization0,test_run0,probe0,launch0.|
|2686 stored values|Ordinary first/second Source calls454/1463;mutable direct calls454→1463→454 after first/second/first updates.|

The guest closes the object and exits successfully;no kernel failure header
is present in the retained kernel log. This establishes the executed
single-program direct-call primitive and rollback of its target. It does
not establish deferred retirement completion,concurrent updates,ordinary
verifier admission,shared key identity across different programs,or a full
upstream patch. The original application streams are not repeated.

Linux static-call records use signed32-bit relative key/site addresses.
The coallocated NativeSequence key satisfies that representation;the
ordinary Source map allocation does not generally do so. Production work
therefore still needs Source key allocation/address relocation and shared
multi-program ownership,while preserving Native tracepoint registration
and updates. The five late `ext4_fc_commit` SCT failures remain open.
All selected requests,receipts,allocated ELF sections,observed values and
raw paths are in `source-static-call-diagnostic.json`. Kernel/image/Native
compilation and application measurement runs are zero for this control.


## Shared Source auxiliary key, 2026-11-29

The question is whether different loaded programs can use one mutable
Source key despite the signed32-bit native site relocations. The shared
`source_initializers.h` cold API reads the component's declared NativeSequence
storage exports,loads only its allocation program and address map,and
executes that cold program once. It binds undefined symbols in the
component's existing native records to those allocated addresses before
libbpf opens the consumers. Definitions,other externs and executable bytes
remain unchanged. The consumers reuse the address map. The key is allocated
by the ordinary module section loader;neither a second JIT/cache nor a
method-path address lookup is introduced.

The existing eight-argument control was extended with a separate cold
owner and a second syscall program. Both consumers keep direct calls and
use Native `__static_call_update`. Only this new cross-program control runs;
2686 and the application streams are not replayed.

|Job|Setup/result|
|---|---|
|2689|Frozen Native c6426300d8,2GiB/four CPUs,8GiB queue reference/address limit;22GiB host memory available before submission.|
|2689 load/execution|Cold storage prepare0/one symbol,consumer object load0,Source pointer initialization0,main test_run/probe0,peer test_run/probe0,launch0.|
|Stored values|Ordinary Source functions454/1463;main direct calls454→1463→454;peer direct calls454→1463→454.|
|Storage/linking|One key definition retained;eight undefined key references become absolute references to one nonzero address.|
|Retention|After the userspace objects close,the owner program remains present through its explicit bpffs pin.|
|2690|Existing image-link,libcomponent.so,image_export and test-image-export-workers build0 under the shared toolchain lock;host compatibility only,kernel CC/LD/AR lines0.|
|2691|Same frozen Native and guest settings;ordinary Source map fields initialized to the native key base and key+8 both match in both consumers;storage prepare/load/Source init/main/peer test/probes/launch0. Existing Source function-pointer initializers and both direct-call sequences also pass.|
|2692|After the pointer-initializer extension,the same four shared loader/export targets build0;existing unused export_object warning retained,kernel CC/LD/AR lines0.|
|2694|Install the same existing image-link build into the persistent tree compiler/image-link path0;kernel CC/LD/AR lines0.|

No kernel failure header or kernel CC/LD/AR line appears in the retained
logs. The cold allocation does not initialize or create the component's
other maps;their ordinary loader path remains responsible for those maps.
The production image/component loaders are not connected to this API yet.

The conclusion is confined to shared addresses and actual direct-call
updates. The owner is deliberately pinned through guest shutdown. This
is not an automatic lifetime,retirement or reclamation result,and cannot
be published as a complete upstream patch. Linux PROG_ARRAY clears its
program entries when its last user reference closes,so binding that map
to a consumer alone does not preserve its owner. The frozen config also
has MODULE_UNLOAD disabled;generated section images still have their own
release path. Ordinary native module-reference assumptions therefore do
not supply a demonstrated cross-program Source lifetime here. Integrating
existing component leases and the actual Source SCT/global lowerer remains
implementation work;the five real SCT failures remain open.

All selected request/receipt details,Native ELF symbol states,stored values
and raw paths are in `source-shared-static-call-diagnostic.json`. The
linked consumer ELF and all original records stay in the raw guest export.

The2691 extension addresses ordinary Source data fields which point into
shared native storage. The cold binder resolves the outer ELF data symbol
as well as NativeSequence symbols. For the allocation-only open,it gives
that unused outer declaration an absolute zero placeholder;the allocation
program creates only its address map and does not read those fields. After
allocation,the real address replaces it before consumer opening. The
existing Source initializer writes SHN_ABS relocations with their original
addends into the consumers' ordinary maps. The actual ELF has key-pointer
addends0 and8. This is the field representation needed for a Source
tracepoint's key pointer,not yet the complete Source tracepoint or SCT
lowering. No request-path address lookup/check or Native fallback is added.


## Producer-generated Source native storage, 2026-11-29

The question is whether the existing producer can generate the shared data
representation from ordinary Source definitions. Earlier controls supplied
the allocation assembly and export table by hand. This control instead
defines `static_call_key={first,1}` and a record containing values9/13 and
a pointer to its own second value. Both definitions carry the producer's
existing `ebpfos.version.storage` ownership marker. Native imports retain
their original allocation;the pass does not snapshot them.

`source_native_storage.h`,called by BPF codegen,finds Source-owned data
named by native assembly and follows its Source initializer graph. It
serializes aggregate/scalar bytes,preserves ordinary native relocations,
and emits the allocation program and export/initializer metadata through
the existing NativeSequence backend. Ordinary address uses materialize
the same exported symbol;symbolic asm immediates remain symbolic. Source
data maps no longer hold a second definition of the selected allocation.
The normal IR call ABIs are unchanged;this does not lower SCT declarations.

The shared cold initializer resolves Source function pointers from actual
JIT/BTF metadata and pointers into the allocated Source graph. A static-call
key's function initializer invokes Native `__static_call_update`,so the
already registered direct sites and the key receive the same first target.
Ordinary map and native-data initialization share the same temporary
trusted BPF execution path. It adds no request-path guard or lookup.

|Job|Setup/result|
|---|---|
|2697|Existing shared bpf-codegen/inlineasm-retarget incremental build0;kernel CC/LD/AR lines0.|
|2699|Frozen Native c6426300d8,2GiB/four CPUs,8GiB queue reference/address limit;22GiB host memory available before submission.|
|2699 initialization|Two Source native symbols generated in one data record;cold allocation,consumer load,ordinary Source init and native Source init all0.|
|2699 execution|Main and peer test_run/probes0,launch0;ordinary targets454/1463 and each direct sequence454→1463→454.|
|2699 data|Initial9/13,self-pointer+8 and Source first-function identity match;main writes42,peer sees42/13 and the same pointer. Native key pointers in ordinary maps retain base/+8 identity.|
|2700|Four shared loader/export targets build0 after the initializer changes;existing export_object unused warning retained,kernel CC/LD/AR lines0.|

The kernel log has no failure header. The owner remains present through
its explicit bpffs pin after userspace objects close. This proves the
executed generated-data/control case in the trusted tier;it supplies no
ordinary verifier proof,automatic owner retirement,real SCT declaration
lowering or complete upstream patch. Image/component loading still needs
the metadata integration. The original application streams are not replayed.
The selected requests/receipts,actual metadata and raw paths are retained in
`source-native-emitter-diagnostic.json`.

### Logical Source static-call emission (November29)

Question: can a Source-only SCT declaration retain an ordinary direct BPF call and its complete eight-argument ABI while Linux updates that call through a shared mutable key? The existing producer carries the logical declaration to machine selection, resolves its real CALL to the initial Source body and records that CALL in `.static_call_sites`; the marker has no executed native text. The initial LLVM alias form was replaced after the real-component control exposed an extra exported entry. Source key/data allocation and initializers use the same producer and cold loader as the preceding control.

| Run | Setup and outcome |
| --- | --- |
| 2703/2704 | Compiler build0; first control failed before a guest with six nonrelocatable expressions. The required fallthrough machine labels were omitted. Original incomplete output retained. |
| 2705 | Label-emission repair; incremental compiler build0, kernel CC/LD/AR0. |
| 2706 | Frozen Native c6426300d8,2GiB/4CPU;22GiB available before queue8GiB/AS8GiB. Allocation,load,map/native initializers,both test_run results,probes and launch0. Six registered sites each have zero native text bytes. Stored values454/1463/454 and peer1463/454/454/1463/454;shared write42 and pointer/addend identities pass. Kernel failure headers0;kernel CC/LD/AR0. |

The original C logical SCT calls, rather than handwritten call instructions, perform both updates and restoration across the two independent load roots. This finishes the focused compiler mechanism. The allocation owner remains explicitly pinned through guest shutdown;automatic production ownership,reclamation and the five real ext4 versions remain to be demonstrated. There is no application replay or full-patch claim. Exact selected requests,receipts and raw paths are in `source-logical-binding-diagnostic.json`;the first failure remains beside its named repair.

### Real Source caller closure and three-entry cold load (November29)

Question: does the existing producer preserve the real stage14 `ext4_fc_commit` closure and its Source-only trace providers through cold loading,without an SCT trampoline or an extra program entry? Setup: the original235-member caller component plus the two retained `__traceiter_ext4_fc_lock_updates`/`__probestub_ext4_fc_lock_updates` providers,three declared load roots,the original retained units and frozen Native c6426300d8. Only this component is emitted;the frontend,Native,kernel and image are not rebuilt. The existing storage control keeps its allocation owner pinned through guest shutdown.

| Attempt | Observed result and named repair |
| --- | --- |
| 2707/2708/2710 | First emission aborted because a promoted hidden Source global became an external declaration without dso_local. Exported visibility repair builds and emits0. |
| 2713 | The three-member diagnostic omitted the original caller closure;allocation0 but consumer−22 names ext4_get_inode_loc_noio. Restore original235 members and add the two provider roots. |
| 2714/2716 | Existing producer0/failures[];actual KVM allocation,load,both initializers and launch0. LLVM alias incorrectly exports a fourth root. Resolve a declaration directly to the original Source target during machine selection. |
| 2722/2727 | Existing producer0/failures[];actual frozen Native2GiB/4CPU KVM0. Three native Source allocations and exactly three loaded BPF roots:caller,iterator,probestub. Allocation,consumer load,map/native initializers and launch0;kernel failure headers0. |
| 2721/2726/2728 | The updated two-root direct-call control first fails−22 as non-GPL:the fixture marked ELF license metadata as mutable Source storage,which DEFECT edc86777cc now promotes generically. Correct the fixture ownership annotation;keep the all-mutable-Source product change. Rebuild0 and actual KVM0:seven native C globals,GPL section preserved,both eight-argument call mutation/recovery and pointer/shared-data probes0,six registered sites each with zero native text bytes. |

The early compiler-used-retention explanation for2721 was an unconfirmed hypothesis and is withdrawn;the committed all-mutable-Source selection plus the fixture's metadata annotation isolates the actual cause. No production selection filter or substituted license is introduced.2727/2728 each had17GiB available before queue8GiB/AS8GiB;all associated worker kernel CC/LD/AR counts are0. Exact requests,receipts,diagnostics and raw paths are in `source-logical-real-diagnostic.json`;all earlier failures remain.

This finishes the focused real-Source cold-load mechanism. It does not execute or publish the real ext4 method,and supplies no application-window,complete-patch or automatic reclamation result. The next work is the production loader's shared-owner handoff to the existing stream FD holder,and the five named failed versions. The original12-version/79-fix streams are not replayed.

### Production Source allocation ownership and publication (November29)

Question: can the production image loader publish the real ext4 caller components and hand the shared allocation owner to the existing whole-version FD holder? Setup: the five named failed versions13/14/16/17/18,one frozen Native c6426300d8 guest per focused attempt,2GiB/4CPU,queue8GiB/AS8GiB. Image-link allocates Source data before opening consumers,reuses its address map through load retries,and executes native field initializers after all consumers load. It keeps the owner descriptor open until the existing experiment holder acquires every loaded program;that holder retains the version through guest shutdown. No new invocation dispatch or check is added.

| Attempt | Actual outcome |
| --- | --- |
| 2740/2743 | Three shared targets build0. Controller,launch,rollback and detach0;stage14 loads3trusted consumers and publishes1text entry. Owner54 and consumers57/58/59 have acquired FD references. Four older provider inputs still import the absent tracepoint/SCT;their exact−2/−22 failures remain. |
| 2748/2751–2754 | Only eight retained provider units refreshed through the existing producer;C frontends0. Source key/tracepoint initializers return in all four inputs. Each caller component re-emits3entries/3native allocations with failures[]/native[]. |
| 2756 | Four named stale-provider retries,one guest:each loads3trusted consumers,publishes1text entry,withdraws cleanly,and hands owner plus3consumer references to the holder. Controller,launch,rollback,detach0;kernel failure headers0. Owner IDs15/51/87/123 remain in their respective4-reference holder records. Stage14 is reused from2743. |
| 2757 | Existing package API retains every other original entry,replaces the failed caller row and adds its two provider roots. Full produced versions have107/109/110/114/114rows and2objects each;decoded inputs50.7–52.2MB,estimated additional storage0.540–0.552GB/version. No Source,LLVM,kernel or image compilation. |

All five named components have now demonstrated cold loading and scoped publication across these focused diagnostics. This is not the complete upstream-patch rate,and no actual ext4 method invocation or application-window result is claimed by the empty-cgroup control. Owner references persist through guest shutdown;physical reclamation is not demonstrated. Source fields/verifier/site-checker results do not gate publication. The first four failures,their stale lowering cause and the named repair stay beside the successful controls in `source-native-loader-diagnostic.json`;raw outputs and exact selected receipts remain. Worker kernel CC/LD/AR counts are0. The original12-version and79-fix application cohorts are retained;only the five repaired late versions proceed to the existing application harness.

### Five repaired versions under application load (November29)

Question: do the five repaired produced versions apply while the existing PostgreSQL/HTTP/Redis applications continue? Job2758 uses the original Native/data disk and30-second windows,one boot,queue8GiB/AS8GiB. Guest configuration requests2GiB/4CPU;the shared memory allocator records an effective3GiB guest. Kernel/image CC/LD/AR remain0. All five loaders and selection syscalls return0,and all52/54/55/59/59 produced text entries are bound. The five selection syscall observations are0.088852/0.068361/0.217225/0.060371/0.112412ms. These are one observation per step;the16-client pause distributions and each recovered HTTP/Redis application window are in `source-native-application-report`.

The run fails1 during the begun stage18 window with a NULL-pointer write at `sb_clear_inode_writeback+0x47/0x90`,through folio-end-writeback,ext4 bio completion and virtio-block IRQ completion. This is the same fault site observed in2616,where the Source fast-commit component was never loaded. The damaged operation is inode writeback-list removal;neither occurrence identifies the writer or corruption mechanism. Attribution to the new fast-commit list or static-call repair is unsupported. Five windows complete;the last version window and final rollback window are incomplete. Final rollback/detach,PostgreSQL transaction export/check and Redis comparison are unavailable. All16 host client errors remain. Reader2760 returns0 and recovers host samples without asserting application integrity.

The applied-produced-text share is5/5;this failed run does not establish application continuity or complete upstream-patch application. Stage18 preserves the historical incomplete prefix and aliases. Exact requests,selected receipts,memory observations and compact failure evidence are in `source-native-application-diagnostic.json`;raw data is retained. Original12-version and79-fix cohorts are not replayed. The writeback corruption remains a repair task.

### Actual emitted inode addresses (November29)

The next read-only diagnostic compares the actual retained stage12 and stage18 runtime objects with the frozen Native allocator and constructor. Both emitted `ext4_alloc_inode` bodies consume the Native `ext4_inode_cachep` through `kmem_cache_alloc_lru_noprof`,but return allocation+232. Native returns allocation+224. Both emitted `init_once.20843` bodies also pass allocation+232 to `inode_init_once`;the original constructor uses+224. The added `i_fc_snap` pointer shifts the Source embedded inode and later fields by8bytes. Emitted fast-commit initialization uses inode−80/−96 for its two lists,where Native requires−72/−88,and the allocation initializer writes i_version at+512 instead of+504. These are actual instruction operands,not merely different source declarations.

This establishes a physical layout defect in the produced components. The earlier four-type packaged-BTF comparison remains an accurate observation of those metadata records,but it does not rule out this defect:the generated addresses disagree with the allocation and existing objects despite that metadata agreement. Job2758's fault registers also fit a Native-initialized inode subsequently viewed8bytes too far forward:next=inode+240 instead of+248,and prev reads the original zeroed i_dentry. That arithmetic is consistent with the observed corruption;there is still no allocation/writer trace establishing that this was the particular failing inode's provenance. No claim that the new static-call repair caused the panic is made.

`extent-tree-focus/emitted-layout-20261129` retains both actual emitted disassemblies,Native allocator/constructor/list-removal disassembly,selected original Source IR and explicit observations. No new guest,emission or application cohort runs for this comparison. The repair continues through the existing Source layout mechanism:keep original member and embedded-object addresses,handle added inode/superblock fields through their object-keyed storage and initialization/free paths,and share that storage across retained versions. A one-offset correction would leave the added field and other users inconsistent. The original12-version/79-fix cohorts and2758 outcomes remain unchanged;this is an identified repair task,not an accepted application limit.

The existing `layout-types` reader also returns0 on the two requested retained old/new Source descriptions:ext4_inode_info grows1000→1008bytes and ext4_sb_info grows2240→2368bytes. Its current anonymous-field handling reports `epoch` for both with `layout alternatives need named complete byte-aligned fields`;this is retained diagnostic output,not a publication gate or a decision that these additions require copying live objects. The frozen image has CONFIG_HAVE_LIVEPATCH but no CONFIG_LIVEPATCH,so the existing klp_shadow-backed Native fixture alone cannot supply this application's added-field storage. The repair must stay within the compiled component and existing producer.

The first shared layout-adapter repair,d7c7fb4515,preserves each anonymous aggregate as its own field,identified by promoted Source member names rather than an empty name or a moving byte offset. Previously the physical-field adapter refused an otherwise unchanged anonymous union,and the layout reader's map silently overwrote earlier anonymous fields with later ones. The same shared representation now serves static/argument/owner-slot field adaptation and Source-layout reporting;no application-path instruction,publication gate or verifier rule is added.

Focused host job2770/trial1795973988678379077 completes0:the existing test is extended,still one host test,and passes in42.07seconds. Its Native adapted body moves `other`0→24 and `value`24→16 while retaining two anonymous union sentinels101/202. The classifier also retains an earlier anonymous member's representation change despite a later unchanged anonymous member. Existing BPF emission,atomic alignment,pointer/owner-slot,TLS and metadata cases pass in the same test. This is compiler/host evidence,not kernel execution or dynamic added-field support. `anonymous-host-result.json` retains the selected request/receipt/raw log and produced fixture path. A separate frozen-Native KVM configuration executes that already-produced Native body without a new build;its result is not yet claimed.

Frozen-Native KVM2772/trial1795974200029894651 then completes0:probe0,launch0,stderr empty. It executes the already-produced Native adapted function and its two-union sentinel harness in a guest user process,without rebuilding a module or image. Available memory is26884MiB before boot;configuration requests2048MiB/fourCPUs and the shared allocator records3072MiB effective. This completes that focused compiler-value diagnostic. It is not BPF loading,kernel-method execution or an application repair;2758's physical layout defect and the complete added-field/lifetime work remain open. Raw guest output and selected request/receipt are retained in the same result record.

The member-level Source report now identifies both real changes precisely:the8-byte `i_fc_snap` pointer at Source offset176,and the104-byte `s_fc_snap_stats` aggregate at2136. Every retained member has the same Source representation;offsets move around those additions. The historical classifier's generic `epoch` reason consequently did not establish a removed or reinterpreted retained field. b1b31cabae removes its integer-only prefilter,so these additions reach the existing added-field route and its actual lowering rather than being preemptively sent to migration. This adds no publication or verifier decision.

Focused2775 and2777 each pass the existing one host test. The new public-API integration first fails in2778 because its fixture calls nonexistent `prepare_layouts`;the next commit corrects the call to `prepare_layout_update`. Actual2779 then passes1/7.84s:the public API returns `prepared/fields`,and its generated Native owner-slot body and typed defaults execute successfully. Both success and fixture failure remain in `typed-layout-routing.json`;the before/after real-Source reports remain separate. This supplies no dynamic ext4 storage or Native-alias/lifetime proof. The next implementation work is the same shared field adapter's aggregate/interior accesses and actual object-keyed ownership,without publishing a partially relocated ext4 version.

d355f32483 implements interior accesses once in the common field representation:each load/store/atomic retains its byte displacement within the retained or added field. Static CO-RE,record arguments,opaque owner slots and added fields consume that same displacement,including alignment and diagnostic offsets. The original instruction,width,ordering and field's physical representation remain. Aggregate initialization stores the already-specified target memory bits directly;it no longer attempts LLVM's invalid integer-to-aggregate bitcast. No method-path check or dispatch is added.

Host2782 passes the existing one test in41.52s. Its public-API aggregate control creates a32-byte side view containing the original pointer plus24 added bytes;defaults5/7/9 become8/14/1 through atomic/scalar accesses at relative0/8/16. A retained nested flags member at relative4 updates6→8,while original padding99,value7 and flags.low5 remain. Actual frozen-Native KVM2784 then executes that produced Native initializer/body/harness in a guest user process:probe0,launch0,outer0. It builds no image/module and is not BPF/kernel-method execution. Exact requests,receipts,raw paths and values are in `aggregate-layout-result.json`.

The first real retained super.c preparation2783 stops1 with `cached pointer needs its complete source variable type`;no frontend,emission,guest or publication runs. Its failed report is retained under `attempt-2783`,and the generic follow-up restores a described record from its complete retained IR shape when an optimized local value location is absent. This is a preparation repair;the actual kernel's s_fs_info remains untouched and Native-alias/lifetime obligations are not discharged.

The subsequent shared preparation repairs handle three representation-discovery cases without rebuilding the reference:optimized local value locations can disappear while a complete typed GEP remains;GNU empty members occupy no bytes and do not prevent retaining the rest of the record;and the original record shape can be shared across functions,including newly reading functions. The captured old super.bc is O0 IR with argument allocas and out-of-line EXT4_SB calls,so its Source return type plus the caller's complete GEP supplies the same original shape. The extended existing host control removes value locations and the old entry's read,retains an unoptimized separate accessor/reader,and executes the generated Native candidate successfully.

Host2785/2788/2791 pass. Accessor control2794 initially stops at a C++ API error(`DITypeRefArray` has size(),not empty());2795 therefore never executes. The next commit corrects that API call,and actual2797 passes1/30.13s. Real preparations2786/2789/2792 preserve their distinct earlier outcomes;2798 now advances to `dynamic object reference needs another side-storage policy`. `source-owner-preparation.json` retains every selected trial and cause,including the dependency that never ran. No real Source body has yet completed preparation,and no ext4 version/application cohort is rerun. The next generic class is dynamic field-address lowering;the original-layout and added-field storage/lifetime work remain active repair work.

8ec11e7527 rebases a dynamic GEP's field anchor,retaining its original variable indices and the following memory,atomic or call operations. Fused record/array GEPs use the same field representation with their original byte-index terms. Alignment and alias metadata are adapted at that address once;read-only original array readers are not tagged as writers. Host2800 executes both owner-slot controls successfully but fails its coverage assertion because Clang canonicalizes both inputs to separate GEPs. The fixture repair84704edd44 explicitly constructs the equivalent legal fused input;2802 passes the existing one test in9.00s,including both forms and a relocated static array. Values,raw paths and the retained failed test are in `dynamic-layout-result.json`.

Real preparation2803 then passes the earlier dynamic-address failure and stops in `ext4_block_bitmap`:the loaded owner pointer is used only by an offset-zero scalar load,with no local record description or typed GEP. The candidate's configured owner-slot record needs the same module-wide shape reuse already used for the reference. 3bc7a5c218 shares that discovery and adds an offset-zero control to the existing test;its execution remains pending. Actual `s_fs_info` and Native aliases are unchanged,and no real Source output,application rerun or complete storage/lifetime repair is claimed.

Host2804 subsequently passes1/54.56s,including the offset-zero reader. Real2806 advances to a pointer PHI that merges two loads of the same owner slot before and after a trace branch;the earlier offset-zero failure is absent. 756478b39d retains those original PHI/select values,discovers their configured owner representation together,and relocates each resulting field access once. The existing control now selects between two distinct original allocations and added-field views,covering both branch outcomes without substituting one object's storage for another. Host2807 and dependent real2808 are pending. Frozen-Native guest control2805 uses the already-produced2802 bodies and three executables;it is queued,with no execution result claimed. Selected requests,trial paths and each prior failure remain in the two result records.

Host2807 initially fails in the fixture parser because its pattern omitted the newly volatile load;dependent2808 never executes.202bc4062b corrects that spelling,and2809 passes1/10.16s. The generated O1 select and O0/mem2reg PHI remain in their actual outputs,and both selected objects produce the expected independent sums. Real2810 then advances to the original `___ratelimit` call with a constant field pointer.8b7bcc2376 rebases that individual call operand through the same field representation,retaining the original callee and other arguments. The existing control adds constant scalar and nested-array pointers passed to the original updating callee. Host2811 is pending. All failures and produced diagnostic inputs are retained;the actual ext4 module is still not prepared or published,and complete added storage and lifetime remain unfinished.

Host2811 passes1/42.59s:the constant scalar and nested-array call operands update the original value7→10 and retained array entry14→17,return27,and preserve padding99. Real2812 passes the earlier field-call case and stops at the whole-record `save_error_info` call boundary. Its callee record representation remains the next shared repair;there is no prepared real Source body or publication.

Frozen-Native KVM2805 also completes0,using the already-produced2802 dynamic bodies without rebuilding:both owner-slot address forms and the static-array executable return0,launch0,and all three stderr streams are empty. Requested2GiB/fourCPUs becomes an effective3GiB guest;25968MiB is available before boot. This proves those produced Native functions in guest user processes only. The subsequent offset-zero,PHI/select and constant-call extensions have host controls here;the guest does not supply BPF,kernel-method,application or lifetime evidence for them. Exact selected trials,raw outputs and all earlier failures remain in the result records. No original application cohort is replayed.

### Original object pointers through record calls (November29)

The cached view cannot replace a real Native s_fs_info pointer while Native aliases continue using the original allocation.50bcfbd855 adds object-keyed addressing to the existing compiler/API:owner slots and record arguments retain the original pointer,retained fields use the old allocation directly,and only added fields call the supplied lookup(object). The same actual Source record discovery covers promoted arguments whose logical prototype still names their former owner. Original whole-record calls and returned aliases retain pointer identity;there is no cloning,view dispatch or copying of Native objects.

Host2814 initially fails because the original full shape occurs in a callee argument,then the wrapper loses that compiler result in a NoneType epoch exception.7ec5a76172 recovers that shape and retains unsupported results without an invented epoch. It also relaxes stale memory,allocation,synchronization,progress and capture promises through every affected caller,including indirect callers of an affected address-taken function.2816 passes the existing one test in50.93s. The actual O2 optimized Native control shares one original object across independent callers and the owner call chain,keeps returned pointers and padding unchanged,and reconstructs the supplied side payload after its supplied free boundary. Detailed values and both outcomes are in `object-keyed-result.json`.

Real2817 uses the retained super.c inputs and an external lookup declaration. It passes the earlier save_error_info boundary and stops at a pointer select between constant field addresses in mount-option users. No real output is emitted. This is still host preparation:the lookup service,first-use allocation,real free hooks and complete Source/embedded-inode adaptation remain implementation work. There is no BPF/kernel execution,application repair or replay of either original stream.

4ec55fdaee extends the same pointer-operand representation to select/PHI,returned field addresses,pointer observations and stored field pointers. A PHI's incoming field address is generated in its corresponding predecessor,so the PHI remains before ordinary instructions. Memory width,atomic/volatile operations and the original selection are retained.2818 passes1/55.73s:both field choices update their intended retained/added locations to19/22,and the object-keyed O2 control also passes. Real2819 passes the earlier mount-option select and stops at `access crosses a source field boundary`. Its old diagnostic contains no exact memory instruction;dc5e112f5a adds the function,offset,width and root relationship to that existing failure. Shared diagnostic build2821 and real2822 are pending,without an additional compiler or runtime decision. Guest2820 uses the already-produced2818 controls;its execution result is pending. No real module,service or application repair is claimed.

Diagnostic build2821 completes0. Real2822 identifies `print_daily_error_info`,offset−624,width8,base_matches1. The argument denotes an embedded timer,and the local parent pointer's DIExpression subtracts1184. The type recovery had treated that derived pointer as the argument itself;this was not a widened memory access.2bfe1789bf preserves that origin,recovers the Native parent using the old member position,and keeps the callback argument's own type. The same common rule handles explicit parent GEP values and whole-parent returned aliases. Host2823 passes1/47.37s,using Source origin16 versus Native8 and returning122 with the original alias.2824 then advances to storing an original pointer in fs_context. b99184e972 retains stored aliases,equality and address observations in place;2825 passes1/50.07s.

The2822 short JSON report was accidentally overwritten when2824 reused its path. The original worker log and receipt,including the complete distinctive diagnostic,remain intact. `attempt-2822/recovered-summary.json` is explicitly derived from that log,not presented as the original file. Subsequent preparations use distinct report or work paths;no observed result is reconstructed as an executed run.

The generated temporary directories from host2823 and2825 were also already removed by pytest's automatic numbered-directory retention before archival. Their original queue logs and receipts remain;the result record does not claim those generated artifacts exist. Later retained controls include the same container/alias behavior plus their added cases,but are not substituted as those earlier runs. Subsequent host jobs use distinct persistent result directories.

Frozen-Native guest2820 completes0 for the already-produced2818 keyed/fused/separate executables:each0,launch0,all stderr empty,25501MiB available before boot,2GiB/fourCPUs requested and3GiB effective. It exercises Native user processes and the harness-supplied lookup/lifetime boundary only. Later container/factory changes have host controls here. No BPF/kernel-method or real lifecycle claim follows.

2d032f7880 includes described Native factory results in the common root discovery;9b69bd5351 also recovers typed record loads without a fabricated owner slot. Their host controls2828/2830 pass1/48.59s and1/49.14s. The factory's original object is shared with ordinary callers and side state,returns48,and ends with original values17/21. SBI-only real2826 first completes IR preparation. Both-record API2832 then completes inode-info but stops on an SBI PHI with an undescribed alternate load. c55e763043 recovers both loads from the common typed GEP after their merge;2833 passes1/69.65s with local value locations removed from that choice function.

Real2834 finally returns prepared/fields for both changed records of the retained stage18 super.c. The side payloads are16B/112B,holding the8B inode pointer and104B superblock statistics at offset8 after their original-object pointer. The selected prepared IR now returns allocator+224 from ext4_alloc_inode and passes constructor+224 to inode_init_once,matching the frozen Native addresses instead of the earlier+232. `prepared-inode-selected.txt` retains those actual prepared bodies. This is a compiler IR result,with external lookup declarations:it is not a produced runtime object,linked service,published component,kernel execution or application repair. The remaining work is the complete Source scope and the production side-storage sharing/first-use/free path through the existing producer. Neither original application stream is replayed.

### Generated object-keyed side service in the frozen kernel (November29)

Question: can the shared object-fields compiler emit first-use/delete services whose side fields persist across real BPF versions? The existing single host test now emits two versions and retains compiler frame sizes. The production loaders reuse compatible hash FDs and pinned storage;the loader derives the default preallocated capacity from guest RAM and the original object BTF size. Original pointers and retained fields remain in their original allocation.

Jobs2835–2849 retain setup,backend,header,BTF and controller failures beside their repairs. In particular,2841 loads trusted programs but executes none after generated unnamed BTF arguments fail.2845/2847 execute first-use and shared-state observations but the controller omits compiler stack sizes,so its delete call returns0 without removing the entry. Supplying the actual compiler sizes repairs the control;these failed runs remain and are not evidence of working deletion.

Job2850 uses frozen Native c6426300d8,requested2GiB/4CPU,one real KVM boot,queue8GiB/AS8GiB. Ordinary load returns−13 beside trusted tier1 execution. The observed results are first-use20,next-version32,old owner closed44,forget0,side entries1→0,recreated object24,distinct object34,and reopen without previous owner36. Long map names match their full BTF record despite kernel name truncation. The reopened version retains the same kernel map ID;original padding/values match the control. Launch and controller return0. No kernel or image is built.

This completes the generated kernel-map service control,not the ext4 repair. Its originals are kernel array-map objects,and its explicit delete simulates an object lifetime boundary. Job2843 prepares both real super.c record views and generated services as IR only. Full Source users,production emission,global free integration and application continuity remain unfinished. Exact selected receipts,all failures,raw paths and effective guest memory are in `extent-tree-focus/emitted-layout-20261129/side-map-result.json`. Original twelve-version and79-fix application cohorts are not replayed.
