# Generic AOT cost attribution and frame-ablation checkpoint

## Question

Which generic costs are supported by the existing process measurements and new ordinary file-path profiles? The profiles support generic frame, addressing and memory-lowering costs, but do not establish which is largest. Specialization is not the claim or result of this diagnostic.

## Setup

The historical paired artifacts are Linux v7.1.8 Native49 and AOT51: `/workspaces/perf-inputs/2026-11-02-rung1/{native,aot}.bzImage`. Their retained symbol images are `/workspaces/VERIFIER-inputs/rung1-current/native.vmlinux` and `aot-inputs/aot.vmlinux`. These are the existing Native/AOT cohort, not the new frame-change before/after cohort. Native49 is the competing retained native artifact; this diagnostic adds no PGO/BOLT result. Its retained configuration sets CONFIG_EBPFOS=y, so it is not stock Linux and cannot expose the support-code cost against stock. E1 in docs/paper/experiments.md requires a separate stock v7.1.8 O2 LTO arm alongside our native and AOT arms.

`profile-config.json` records the exact two-arm KVM invocation: same host, one cycle, 2048 MiB guests, unchanged perf cpu-clock sampling with callchains. The userspace executable is frozen at `/workspaces/uc1-inputs/codegen/low-level`, built statically with O2 from the existing `runtime/measure/low_level_workload.c` module. Its three ordinary file modes use a long-lived descriptor for 64-byte hot-cache pread/pwrite or repeated newfstatat on one stable file. Each mode runs seven windows of 1,048,576 calls. Reads check bytes, writes check the resulting bytes, stat checks file identity/mode/size, and cleanup checks the missing-file error. No specialized kernel body is generated for these measurements.

The existing workload runner was actually invoked through its main function. An earlier `python -m ...image_workloads` invocation only imported that module and produced no profiles; it is not an executed experiment. The corrected run has both guest outputs, perf reports/stacks and `comparison.csv` under `results/uc1-codegen/file-profiles/`. Every workload stdout/stderr comparison and the captured console comparison matches. Profiling runs are separated from clean timings.

## Results

| Workload | Native samples | AOT samples | Lost Native / AOT | Output |
| --- | ---: | ---: | ---: | --- |
| file-read | 424 | 578 | 0 / 0 | matched |
| file-write | 373 | 667 | 0 / 0 | matched |
| file-stat | 740 | 946 | 0 / 0 | matched |

`profile-summary.csv` records these observations; `profile-self.csv` retains sampled kernel symbols, raw periods and sample shares. These are sampling observations, not operation latency ratios. Internal `.__bpf_native_*` symbols can divide one AOT body: do not treat them as extra calls or independent Linux functions.

The file profiles sample the expected paths: VFS/shmem and copy-to/from-iterator work for reads/writes; path walking, stat copying, user string copying and dentry lookup for metadata. Prior process profiles also sample allocation/page initialization. Complete ELF st_value/st_size ranges, rather than symbol-only objdump selections, expose the following static differences:

| Function | Native / AOT nonpadding instructions | Native / AOT static calls | Evidence |
| --- | ---: | ---: | --- |
| kernel_init_pages | 17 / 31 | 1 / 1 | Identical 58-byte clearing primitive; additional frame/address setup in its wrapper |
| vfs_read | 116 / 183 | 3 / 3 | Frame/body inflation without added call sites |
| vfs_write | 165 / 249 | 7 / 7 | Frame/body inflation; movabs 1 / 5 |
| vfs_fstatat | 44 / 53 | 5 / 5 | No movabs in either; forced aligned private frame directly visible |
| filename_lookup | 81 / 155 | 5 / 8 | Native memset of224 bytes becomes28 eight-byte stores; duplicated fallback code |
| copy_process | 833 / 994 | 62 / 61 | movabs6 /31; addressing/register costs remain candidates |
| handle_mm_fault | 1530 /2050 | 104 /95 | movabs12 /51; fewer static calls despite code growth |

The independent preflight review records the disassembly method and its limits in `abi-preflight-review.md`. Static call sites are not dynamic invocation counts. Padding is not all executed overhead: the169-byte AOT kernel_init_pages symbol includes substantial reserved/padding bytes. The evidence does not support blanket lost inlining, a universally added call dispatcher, a slower clearing primitive, or runtime instruction-budget checks as the explanation.

The additional static call-form check in call-sites.csv uses the same retained Native49/AOT51 ELF symbols and each symbol's complete st_value/st_size range. vfs_read has1 direct and2 indirect call sites in both; vfs_write has5 direct and2 indirect in both; vfs_fstatat has5 direct and0 indirect in both. copy_process has62 native versus61 AOT direct sites and no indirect sites in either retained range. Native VFS already contains indirect call sites, and AOT does not increase their static counts in these ranges. Counts alone do not prove identical call-target dataflow or full-path absence of dispatch. This does not establish dynamic invocation counts, behavior outside these symbol ranges, whole-callgraph equivalence, or the largest slowdown cause. Full disassembly is retained under /var/tmp/uc1-codegen/call-attribution. This remains historical attribution; it is not the new same-input frame performance ablation.

## ABI setup failures retained; repair stopped

The failed BEFORE arm invalidates these as frame-change regression evidence. They are setup/cohort failures, not passing ABI tests and not performance results.

| Setup | BEFORE observation | Limit / evidence |
| --- | --- | --- |
| Minimal product exporter | External module preparation/symbol metadata missing; after preparation, driver rc3 | Module BTF disabled; `abi-checks.log`, `abi-symbols-checks.log`, `abi-prepared-checks.log` under owned inputs |
| Module-BTF control pair | Native fixture module rc22, driver rc3 | Pahole consistent_func omits a valid packed stack-argument FUNC; `results/uc1-codegen/abi-control-before/` |
| Live shared helper retry | Native-set importer aborts before guest execution | Variadic clone/importer cohort drift; `abi-fixture-before/` |
| Pinned SDK preparation attempts | Missing generated/support headers or host tool | headers_install/unifdef/bpf_helper_defs preparation; `abi-pinned-*`, `abi-sdk-*`, `abi-execution-*` records |
| Pinned full scope ABI fixture | Module loads; driver rc13; links fail, including -95 and prototype refusals | `abi-controls-before/`; the minimal config has guess unwinding and no reliable-stacktrace support for safe binding |
| Existing direct stack test attempt | Backend rc8 before guest execution | Unsupported source-ABI variadic lowering in this invocation; `direct-abi-before/` |

The closed failed-before ABI kernel images (before/after vmlinux and bzImage) were retired on 2026-11-04T00:33:02Z after checking current input configurations and open descriptors/mappings. This reclaimed 185856000 allocated bytes. Configuration and verdict evidence remain; the REVIEW-063 exporters, common-source inputs and every other lane's files were preserved. Exact paths and byte accounting are in cleanup.json.

All owned input logs are under `/workspaces/uc1-inputs/codegen/`; raw guest records are under `results/uc1-codegen/`. These setup repairs stop here by coordinator direction. No function was removed and no execution/tier assertion was relaxed to make them pass. Native-sequence comparisons already match on both JITs; MODULE_UNLOAD=n is explicitly recorded as unsupported cleanup. They do not certify the incomplete scope/direct-stack setups.

## Generic frame change: correctness checkpoint

The existing x86 BPF JIT now uses the declared native_stack_align (minimum8), reusing its existing incoming-frame layout when alignment8 suffices. Wider requirements retain the aligned private frame. An explicit alignstack native instruction record retains a minimum16 requirement. This is an emitter decision for every matching function, with no runtime dispatch or added ordinary-path check.

The companion LLVM BTF change preserves the source ABI minimum, because a scalar-only caller can need16 even when its local objects need only8. It uses the module stack-alignment override when present and the source data-layout alignment otherwise, combined with MachineFrameInfo's local requirements. The actual standard-source and Linux-source object tags are16 and8. Explicit wider locals/alignstack remain covered. Existing native stack fixtures now use the kernel's8-byte source convention; the alignment fixture explicitly requests16. The failed-before full stack/scope setups remain failures and were not rerun or repaired for this checkpoint.

`frame-check-config.json` and `frame-checks.csv` record the completed checks. The existing direct native-sequence comparison was rerun against both paired product kernels: module loading, native/compiled return values, memory, preserved registers and IRQ state, and missing-frame JIT rejection all pass. The native instruction fixtures are rejected by the normal verifier and execute in trusted_kernel; this does not establish verified admission. Module deletion remains unavailable with CONFIG_MODULE_UNLOAD=n, explicitly recorded rather than treated as a successful unload.

| Check | Before | After |
| --- | --- | --- |
| Existing direct native-sequence ABI comparison | pass | pass |
| Missing native-frame contract | expected JIT rejection | expected JIT rejection |
| Source minimum alignment | standard16 / kernel8 | same common compiler objects |
| Ordinary file read/write/stat and process batch boot | not rerun for this correctness checkpoint | pass |

The exported accumulator_choice body shrinks from72 to47 bytes: the unnecessary R12 save/restore and dynamic stack alignment disappear. The wider aligned_frame (247 bytes), alignstack (89 bytes) and frame_addresses (119 bytes) bodies remain the same size and retain32-byte alignment. These are direct emitted-code observations, not workload speedups. Raw exports and guest checks are under `results/uc1-codegen/frame-land/`; disassembly is retained under `/var/tmp/uc1-codegen/frame-land-disassembly/` and can be regenerated with objdump -dr on those exports.

Both test kernels use the recorded af64 source and identical product configuration, differing only in the frame-emitter hunk. The live shared submodule has since advanced with unrelated rule/relocation work; that work is preserved. A real AFTER kernel boot also passed the frozen ordinary file-read/write/stat executable and the256-job process batch with exact output checks. Those ordinary paths execute native bodies in this kernel, while the separate direct suite invokes the changed JIT; this check is not the pending whole-image AOT performance result.

The actual captured census-unit packager and companion backend also preserve alignment8 on the retained, unmodified copy_mm body (compiled source item0_2760). It emits bpf:stack-args:0:0:0:8 after packaging, so this ordinary-body check does not lose the kernel alignment override before JIT export. Commands, logs and emitted object are under /var/tmp/uc1-codegen/alignment-package-check; frame-checks.csv records the result. This is a compiler-contract check, with no argument specialization, guest execution, admission or speedup claim. The existing frozen c7b source snapshot now contains the packaging/export/link modules from that same revision. The workload runner's three focused host checks pass, including its multi-arm console-corruption control; real paired execution remains pending.

At the following30-minute blocking check, the four-worker common-source reconstruction was still making progress and had not published compilation.json. No fresh AOT arm was exported or timed. No additional whole-kernel job was started; the latest observed available memory was11 GiB. BOLT/perf2bolt are absent from the current PATH, and no PGO/BOLT baseline was built. No extra disk reclamation is claimed for this checkpoint; the earlier269549568-byte cleanup remains the recorded reclamation.

## REVIEW-063: one native-frame alignment calculation

The coordinator-approved review found that the verifier still charged a minimum16-byte realigned frame after the JIT stopped allocating it for an8-byte contract. Kernel d470a07b2 moves the effective alignment calculation into the existing bpf_native_seq.h: minimum8, minimum16 for a flag8 alignstack record in the current subprogram, and preservation of any wider compiler contract. Both the x86 JIT and verifier call it. The verifier charges alignment+8 only when this shared result exceeds8. The LLVM tag remains the compiler's requirement; no new ordinary-path check, dispatcher or admission bypass is added.

The existing host test now checks the shared calculation's floor, record bump, wider alignment and subprogram bounds. It passes. Its first run also exposed the existing entry-location harness's null-unsafe module stub after an unrelated caller change; the stub now accepts the null core-module case. No kernel entry-location behavior was changed.

A real KVM boot of the rebuilt AFTER product exporter passes the existing368 native/compiled return, memory, register and IRQ comparisons, normal-tier rejection of native instruction records, and missing-frame JIT rejection. The added load-only normal-tier boundary control admits and JIT-compiles a native frame with8192 local bytes and alignment8 in the verified tier. At the same local size, alignment16 and32 are rejected with combined depths8216 and8232. Thus the removed charge is tested directly, while the wider-frame charge remains. These load-only boundary programs are not executed; the separate existing native-sequence cases exercise JIT execution in trusted_kernel. Module unload remains unavailable under the unchanged configuration.

The BEFORE control reproduces the removed charge: alignment8 with8192 local bytes is rejected at combined depth8216. Its check.rc1 is the expected regression assertion, rather than an ABI setup failure; all368 execution comparisons and the separate missing-frame rejection still pass. The AFTER arm accepts that boundary case and returns check.rc0. Raw outputs are under results/uc1-codegen/review063/{before,after}/run; frame-checks.csv records both outcomes. Fourteen inactive regenerable link temporaries were deleted after the images were copied and open-file checks found no users, reclaiming124653568 allocated bytes; cleanup.json retains their paths and accounting.

frame-check-config.json records the rebuilt exporter pair for the pending timing experiment. Both contain the shared calculation; the BEFORE ablation control retains the old minimum16 in that one helper, so its verifier budget matches its intentionally retained realigned JIT frame. AFTER/product uses minimum8. The captured source inputs, configuration and companion backend remain common. The common whole-source reconstruction and five paired workload boots remain pending; these checks establish neither a workload gain nor the largest overhead cause.

## Common-source input recovery

Question: did the interrupted reconstruction lose completed compiler outcomes, and can the same input cohort continue without treating an infrastructure failure as native fallback? At2026-11-03T17:42:56Z the four-worker controller failed with FileNotFoundError for /var/tmp/compiler-source-tz8t305q/0/17720.bc; the extracted scratch directory was absent. The cause of that directory's removal is not established. This is an input/setup failure, not a compiler, verifier or JIT refusal. The completed journal and job metrics were copied under /workspaces/uc1-inputs/codegen/common-before-scratch-loss-* before recovery.

The existing content-cache path in the frozen c7b SDK resumed the same source modules, compiler profile, native proof image and four-worker concurrency. Its stage/pass/plugin recipe, with the recorded native-image context, matches the retained actual command logs. Available memory was20GiB before restart. No compiler/JIT rule, function selection or ordinary path changed. Recovery restored completed cached outcomes, passed the formerly missing unit and continued into later ACPI source. The thirty-minute recovery wait ends with the controller still running, most recently at acpi_read, and no final compilation.json.

| Observation | Result | Evidence under owned inputs |
| --- | --- | --- |
| Original controller | input/setup failure; no final manifest | common-resume4-status.json, common-resume4.log |
| Existing cache recovery | passed prior failure point; still running | common-cache-recovery-status.json, common-cache-recovery.log |
| Before/after AOT workload result | pending | final common compilation and both exports are still required |

The status names no image coverage, admission or performance result. This recovery establishes continued input preparation, not completion of the whole source cohort or a speedup. No additional disk reclamation is claimed in this step.

## Workspace eviction and persistent compiler cache

Question: can the completed common inputs be retained across a Workspace container replacement? The saved common-cache-recovery status records completion at2026-11-03T19:56:37Z. Later Kubernetes reports the previous ebpfos-dev pod Evicted for ephemeral-storage pressure; its replacement was created at20:50:02Z and running at21:26:44Z on the same host, will. The replacement retains /workspaces, both REVIEW-063 exporters, the compiler profile and the KVM device, but neither /var/tmp/uc1-codegen nor /var/tmp/ebpfos-source-cache. Therefore the completed intermediate objects and final manifest are unavailable. The saved completion status does not substitute for those artifacts, and no AOT arm was exported or timed.

The coordinator corrected this incident's storage estimate: the 2026-11-03 eviction occurred at about 109 GB of container-local storage, on a node with room for roughly 125 GB across all lanes. Those are coordinator-reported incident estimates, not a fresh disk measurement. This lane retains the 15 GB scratch bound and never removes another lane's files.

Recovery uses the existing compile_source cache argument, with compressed cache records under /workspaces/uc1-inputs/codegen/source-cache. The frozen c7b Python SDK and original source modules are now retained in the same approved input tree. The shared original native.o matched the retained Native49 object before copying the three source modules unchanged. Generated worker outputs remain node scratch; compiler results and extraction blobs now have persistent cache backing. No compiler rule, function selection, dispatch, Workspace setting, node setting or storage authority was changed, and no exporter kernel rebuild was needed.

The replacement job starts at21:39:58Z with8 workers after an actual22GiB available-memory preflight. The recorded preflight field is the launch measurement; the free-text reason also mentions an earlier27GiB observation. The prior4-worker job's observed peak was3041558528 bytes. During this wait the owned process tree used about3.4GB at the inspected instant; global available memory varied with shared work. The thirty-minute wait ends with compilation still progressing through machine_emergency_restart and no final manifest. The last persistent-input allocation is8927457280 bytes, below the20GB allowance.

| Observation | Result | Evidence under owned inputs |
| --- | --- | --- |
| Old common reconstruction | completed; container-local outputs subsequently lost | common-cache-recovery-status.json, pod-eviction.json |
| Same-Workspace access | Kubernetes execution works; original Coder SSH still reports agent shutting down | identified replacement pod; no restart or reconfiguration performed |
| Persistent-cache rebuild | running; final manifest absent | common-durable-cache-status.json, common-durable-cache.log |
| Closed ABI build retirement | 697876480 allocated bytes reclaimed | pod-eviction-cleanup.json; exact ABI .config and verdict logs retained |

The inactive abi-build tree was no longer named by the current input configs and had no open file descriptors. Only this generated tree was deleted; the old input recipe was saved before removing its closed ABI-control entry. cleanup.json records the path and byte accounting. This is recovery of input preparation, not a performance result, verified admission, whole-image coverage or proof that the frame cost is largest. Next restore a complete common manifest, export through both REVIEW-063 kernels and run the five paired workloads.

## Shared-memory interruption, bootstrap recovery and15GB scratch bound

The operator's new scratch bound is15GB for this lane, with deletion when the job ends and no removal of another lane's files. At 2026-11-03T23:16:48.634705+00:00, /var/tmp/uc1-codegen uses5655388160 allocated bytes and persistent /workspaces/uc1-inputs uses9898536960 bytes, below their respective15GB and20GB bounds. No other lane's scratch was removed.

The eight-worker rebuild encountered global available memory of0GiB. Only its identified process tree was stopped, and its completed journal was retained; cancellation is not a compiler/verifier/JIT refusal. Kubernetes subsequently reported a container restart at22:21:53Z with exit1 and reason Error. That status does not establish the restart's cause. Persistent cache, SDK and original inputs survived; container-local scratch was absent afterward, so no manual cleanup credit is claimed for that disappearance.

I started that rebuild through Kubernetes before verifying Coder startup was complete. This was too early: the restarted container was observed running Envbuilder and apt-get, with Python's standard library still incomplete. After installers finished and build markers appeared, the existing init command was invoked. The normal agent then started too, leaving the owned recovery agent25848 as a duplicate; only that idle duplicate was stopped after verifying it had no live children. PID1 and other agents/processes were preserved. Coder SSH executed a real hostname/free/main check during recovery. Kubernetes execution remains available in the same identified Workspace; no template, pod, node or credential configuration changed.

| Observation | Result | Owned evidence |
| --- | --- | --- |
| Memory interruption | owned rebuild stopped; cached results retained | common-durable-cache-status.json, common-before-memory-zero.partial.jsonl |
| Container restart | Error exit1; cause not established by this status | scratch-15gb-recovery.json |
| Four-worker resume | running after22GiB preflight; real boot initialization completed before launch | common-durable-resume4-status.json |
| Scratch and input storage | 5655388160 / 9898536960 allocated bytes | scratch-15gb-recovery.json |

On 2026-11-04, completed source.bc and old program.o files were retired after the worker completion journal and checks for open descriptors/mappings. The worker saves its result before appending that journal record; final cache close snapshots bookkeeping. The existing census packager reads lowered.bc and emits a new object with the common companion backend, so these old raw copies are not its queued inputs. Final IR, logs, original modules, cache and unfinished units remain. The removal reclaimed 4630806528 allocated bytes, reducing own scratch to 4081950720 bytes at the post-cleanup check. The original object paths in source outcomes now describe retired raw outputs, not a prepared load manifest. Exact file records are compressed in the owned-input ledger named by cleanup.json. This changes no compiler rule, function selection or timing cohort.

The four-worker job later ended at 2026-11-04T02:40:27Z after the source units producer received signal 9. Its measured peak process-tree RSS was 12543733760 bytes. The cgroup exposes two cumulative OOM kills, without a timestamp tying either one to this exit; the specific killer remains unestablished. This is an interrupted extraction/setup outcome, not a compiler, verifier or JIT refusal. The job retained common-interrupted.tar.gz (1963204637 compressed bytes) with completed lowered IR and logs, then removed 7181328384 remaining scratch bytes. That removal is additional to the earlier raw-output retirement, not net persistent-volume reclamation. No final common manifest or new AOT timing exists.

Recovery now uses the same producer captured as source-units-frozen and its existing --start continuation on unfinished ranges, followed by its complete inventory. Already completed lowered inputs remain in the interrupted archive; the completed prefix and remaining inventory are joined for the existing resume_extracted compiler path. Extraction and lowering run sequentially rather than overlapping their memory demands. The producer, source modules, lowering pipeline and eventual companion backend are unchanged; no function is filtered from the full cohort. The current extraction job began at 03:30:47Z after 25 GiB available memory, with status common-remaining-extraction-status.json. Its raw remaining source archive will be retained before removing its own scratch. This is input recovery, not a speedup or admission result.

The remaining-range producer also exited by signal 9 after global available memory reached 1 GiB; the cgroup OOM-kill counter increased from 2 to 3. This is consistent with memory pressure, without a kernel log identifying the killed process. A proposed owned-child stop reached the controller only after it had failed, so no manual signal was sent. Its controller is retaining ready source units in common-remaining-interrupted.tar.gz before scratch cleanup; this archive is not yet a completed input while phase is retaining. Standard stdout ready receipts and the matching TSV were copied into owned persistent inputs before that cleanup.

The already-landed global/native-declaration type-sharing fix 7fea46a53d was considered without changing lowering, backend or kernels. A focused comparison on four actual Native49 units produced one byte mismatch and three byte matches. That is an input-comparability failure, not an admission or execution failure; the candidate was not adopted into this frozen frame cohort. The check reclaimed 2162688 scratch bytes and the unused candidate copy 5586944 persistent bytes, with its original qualified producer retained by its owner. Raw results are producer-metadata-compatibility.json/log under owned inputs.

The short tail now uses the original captured producer and the existing continuation option after the last acknowledged ready unit. It started at 2026-11-04T04:24:22Z after 13 GiB available memory, independently of the earlier archive writer, in /var/tmp/uc1-codegen-tail. The earlier tree and tail used 3020939264 and 95952896 bytes respectively at the 04:25:59 check, below 15 GB together. No queued source files or other lane data were removed. Both raw-source archives and the compiled-prefix archive must finish retention before the existing compiler resume step. No frame workload, E1 or E2 result follows from these setup observations.

The remaining-unit archive finished at 04:51:55Z and its controller removed 3020939264 scratch bytes. The tail completed its complete inventories and source archive at 04:31:14Z, then removed 516009984 scratch bytes. The compiled-prefix archive, partial ready-source archive and tail archive now preserve the full source set for continuation. These source-preparation outcomes are not whole-image compilation, admission or execution results.

The existing compiler resume job 1058524 started at 04:48:01Z after 21 GiB available memory and is restoring those inputs for four lowering workers. Original source units are moved to canonical source.bc paths rather than duplicated; the existing resume_extracted path reuses prefix lowered IR and processes the complete inventory. Lowering has not started at the latest 05:09 check. Optional source-cache blobs and records were retired before the Cache was opened: the owned restoration parent was paused, open readers checked, then resumed. This reclaimed 5477605376 regular-file bytes with no shared-link bytes claimed. Required original modules, IR/logs and ready source archives remain; cache misses cause ordinary compiler regeneration. Owned inputs had measured 16083202048 bytes, including 5489119232 cache bytes, so retirement leaves room for new results within 20 GB.

Subsequent compiled-input retention uses compression level 1. On an actual 1596736-byte source unit, paired gzip runs at levels 9/1 took about 0.247/0.030 seconds with 799789/872200 output bytes and exact decompression. This supports the artifact-storage tradeoff only; it does not establish full-archive throughput or kernel workload performance. The first 6112-byte unrepresentative diagnostic is retained alongside the actual-source comparison in retention-compression.json. No kernel, compiler lowering rule, verifier or workload parameter changed.

At the earlier checkpoint, the four-worker job used the existing compiler/cache path and its end-of-job archive/cleanup was still pending. Its later failure and completed archive/cleanup are recorded above. Raw source copies and old backend objects are reproducible from the retained original modules and content cache and were omitted from that archive. At that checkpoint remaining-source recovery was the active dependency; no fresh AOT export, workload timing, verified-specialization gain or largest-cause conclusion follows from this recovery.

The same resume job subsequently entered compilation after observing22GiB available memory. Its full inventories contain21236 bodies across the three original modules. All10687 main-module prefix bodies have now reached the backend again; the remaining raw-source units are proceeding through full lowering. The complete manifest, AOT exports and five paired boots remain pending. This is source preparation, not an admission or performance result.

The existing workload runner now accepts the planned native/before/after images, rotates arm and workload order within the same cohort, and retains its per-cycle stdout/stderr/device-console comparisons. Focused host validation reports3 passed in6.96s, including a corrupted console stream in the AFTER arm. These checks do not execute a guest. This turn also retired6905 terminal old-backend objects after checking open descriptors and mappings, reclaiming2070949888 allocated bytes while preserving lowered IR and logs. Disposable pytest dependencies were removed after the checks, reclaiming15097856 further bytes. The exact receipts and ledger are referenced by cleanup.json and frame-checks.csv.

A second terminal-raw retirement removed3855 old objects and73 completed source copies, reclaiming1773793280 more allocated bytes. The closed earlier stock build contributed585265152 further bytes from1518 objects and481 archives, preserving its image, vmlinux, configuration, source and measured results. This checkpoint therefore reclaimed4445106176 allocated bytes:3859841024 from owned scratch and585265152 from the Workspace volume. The concurrent du traversal reports8864497664 scratch bytes and11312115712 input bytes, below15GB/20GB; it is not an atomic snapshot. No other lane's data was removed.

Baseline inspection for the subsequent E1 finds CONFIG_CC_OPTIMIZE_FOR_SIZE and GUESS unwinding in retained Native49, versus O2 and ORC in the earlier stock build. E1 must use a matched O2/LTO cohort; those historical images cannot be pooled to attribute the support-code gap. The frame experiment remains its unchanged same-input causal ablation.

The thirty-minute blocking check ended at2026-11-04T06:09:38Z with10804 terminal records out of21236 and the same compilation job still running. Its complete manifest remains absent. The follow-up setup observation is retained in frame-setup-checkpoint-20261104T060938Z.json under owned inputs. Both exports, the five frame pairs, E1 and E2 remain pending; no fresh workload gain or reversal is established.

E1 preparation extends the existing low_level_workload.c with fork-syscall-cost; the existing syscall-cost mode already supplies the raw getpid control. The new mode measures1024 sequential intervals from the parent's pre-SYS_fork clock read through the child's clock read after SYS_getpid. It includes userspace execution, clock reads and scheduling. Shared result stores, child exit, parent wait completion and post-wait identity/status checks follow the endpoint; the parent can enter wait during child scheduling. Using raw SYS_fork avoids libc child hooks issuing an earlier syscall. This is a support-cost probe, not POSIX fork-wrapper overhead or complete process lifetime.

The static O2 probe builds with -Wall -Wextra -Werror and passes its3075 assertions on host kernel6.8.0-124-generic. A complete strace records1024 fork returns and1024 children whose first syscall is getpid; their only subsequent syscall is exit_group. The full compressed trace, stdout and recomputation receipt are under owned inputs, referenced by frame-checks.csv. Removing the redundant uncompressed trace reclaimed417792 allocated bytes. Host and traced timing fields are not E1 KVM measurements. The frame cohort continues to use its unchanged frozen low-level binary, while the new probe is retained separately as low-level-e1.

A further configuration check finds PTVIEW disabled in Native49, while the retained scoped AOTDEMO configuration enables PTVIEW and AUTOBIND. E1 must record the scoped platform's effective feature settings, keep ordinary Linux options and guest paging conditions matched where available, and report the support-only configuration deltas. CONFIG_EBPFOS=y alone does not establish that per-process view costs were exercised. This does not change the ongoing frame ablation.

At2026-11-04T06:44:42Z, another509 terminal source copies and509 old backend objects were retired after descriptor/mapping checks, reclaiming561102848 allocated scratch bytes. Original source archives, final lowered IR, logs, cache and unfinished inputs remain. The old source-outcome object paths describe retired raw outputs; the census consumes lowered.bc and re-emits the companion-backend objects. This retirement changes no function selection, source, lowering recipe or frame-cohort workload.

The next thirty-minute blocking check ended at2026-11-04T06:49:24Z with11312 terminal records of21236 and job1058524 still compiling, without a final manifest. A follow-up observation is retained in frame-setup-checkpoint-20261104T064924Z.json. The concurrent disk traversal reports8132071424 scratch bytes and11578789888 input bytes, below15GB/20GB. This step has completed only the E1 probe adapter and its host correctness check. The two AOT exports, five frame pairs, E1 KVM comparison and E2 remain pending.

The thirty-minute check ending2026-11-04T07:32:45Z observes11699 terminal records and the same full-source job still running. A complete journal check detects two types-stage tool timeouts (rc124/BATCH_TIMEOUT), not compiler rejections or native fallbacks. The retained pre-types inputs are real unmodified Linux bodies. Retrying the exact pass sequence and backend without the tool time limit succeeds for both; the existing lowering runner with the generic fix also compiles both inputs.

| Body | Original types result | Unbounded types / backend | Patched shared lowering runner | Admission |
| --- | --- | --- | --- | --- |
| reclaim_clean_pages_from_list | tool timeout124 | 0 / 0 | compiled | not loaded |
| reclaim_pages | tool timeout124 | 0 / 0 | compiled | not loaded |

The existing runner now supplies timeout=None for every source-lowering command and backend emission, rather than inheriting its180-second tool limit. No compiler pass, source assumption, binary, verifier rule or JIT rule changes. The same two-line orchestration fix is applied to the retained SDK for future resumptions; the already-running process retains its loaded old code. Its original failure records remain intact, and successful final lowered inputs are retained beside them. After the current full attempt ends, use the existing resume_extracted path over the complete inventory to obtain normal backend outcomes and a corrected complete manifest before census/export. Do not manually replace failure rows or omit either body.

Raw commands, failed logs, pre-types inputs, successful lowered inputs and shared-runner logs are retained in types-timeout-recovery-evidence.tar.gz, with retry/check receipts under owned inputs. Closed validation copies reclaimed4644864 bytes;330 newly terminal source/object pairs reclaimed321126400 bytes, totaling325771264 allocated bytes this turn. Failed and unfinished inputs, canonical lowered IR and logs remain. The next source checkpoint retains11990 terminal records (11988 compiled;2 original types failures), not a completed common image.

A read-only controller sample also observes cache budget-lock and filesystem waits. Tracer attachment was denied without attaching to the job. These setup observations do not identify the largest build bottleneck or explain the kernel runtime gap. No new AOT boot, performance gain, verifier admission or specialization result is established; the five frame pairs, E1 and E2 remain pending.

## Source recovery after the November 4 Workspace OOM

At 2026-11-04T08:13:28Z the Workspace container terminated with the kubelet's reason OOMKilled and exitCode 1, then restarted at 08:13:29Z. The old source job 1058524 is gone and its scratch tree is absent. Its last live observation contains 12,315 terminal records, including the two original types timeouts; that observation is neither a complete source manifest nor an execution result. The node's later Ready state did not mean this job survived. Which individual job caused the shared-memory exhaustion is not established.

The original three source archives, frozen compiler/native inputs, successful types-retry inputs and per-function content cache on /workspaces survive. The cache occupies 2006605824 allocated bytes after restart and preserves successful terminal lowering IR/logs for normal replay. Recovery uses the existing complete-inventory resume_extracted API, the same compiler passes and four workers, and the already-landed generic timeout fix. It restores actual successful final lowered inputs from the retry evidence rather than editing verdict rows. The new controller waits for the real Coder agent before source work, then performs the required available-memory check before compilation. Its current state is common-lowering-oom-resume-status.json under owned inputs. Bootstrap, reconstruction and cache replay are setup, not a boot, performance gain or static-admission result.

Before the restart, retiring 700 newly terminal source/object pairs reclaimed 574164992 allocated bytes; no open/map users were found, and lowered IR, logs, unfinished inputs and all source archives were kept. The receipt is lowering-raw-retirement-20261104T080804Z.json. This is the reclamation performed by this lane; scratch disappearance in the container restart is not counted as deliberate reclamation. After a complete valid manifest, the same BPF inputs still go through both REVIEW-063 exporters and normal image links, followed by the five frame pairs, E1 and E2 in that order.

The 08:47Z post-cleanup traversal reports 8478138368 scratch bytes and 12142895104 input bytes, both below the 15 GB/20 GB bounds. Both du commands exit 0; this is a concurrent traversal, not an atomic snapshot. cleanup.json retains the exact observation and memory output.

The recovery passed the old interruption point. Both formerly timed-out bodies now have successful normal replay/backend outcomes (codegen rc0); oom-resume-backend-check.json retains those actual rows and the 20 GiB compilation preflight after the Coder agent became ready at 08:26:00Z. The common source manifest remains unfinished. Retiring 12395 replayed objects and 1708 completed source copies subsequently reclaimed 5417607168 allocated bytes. Together with the earlier 574164992 bytes, this turn deliberately reclaimed 5991772160 bytes; the new receipt is oom-resume-raw-retirement-20261104T083945Z.json. Lowered IR/logs, archived sources, cache and unfinished inputs remain.

After the thirty-minute blocking check, the observation at 2026-11-04T08:57:12.143459+00:00 finds source controller 30797 still running, 12840 successful terminal records and no final common manifest. No failed stage is observed in this incomplete attempt. The checkpoint is oom-resume-wait-check.json; it is setup progress only. Next remains the complete common manifest, both REVIEW-063 exports/image links and five paired frame boots, followed by E1 and E2.

The thirty-minute blocking check from 2026-11-04T10:52:53Z to 11:22:54Z leaves controller 30797 running with 17914 successful terminal source records and no final common manifest. No failed stage is observed in this incomplete attempt. The retained checkpoint is common-lowering-wait-20261104T1054.json. During that wait, retirement of 1456 completed source/object pairs reclaimed 918618112 allocated bytes, with no open/map users; final lowered IR, logs, original archives, active cache and unfinished inputs remain. The concurrent scratch-only traversal reports 9672724480 allocated bytes (du return code 0). This is source preparation and storage maintenance, not admission or a workload result. Finish the common manifest, package the same BPF inputs through both REVIEW-063 exporters, and run the five frame pairs before E1 and E2.

The next thirty-minute check (2026-11-04T11:26:00Z to 11:55:59Z) observes the same controller running with 19498 successful terminal source records and no final manifest or failed stage. common-lowering-wait-20261104T1127.json retains the observation. A concurrent input scan starting11:26Z and finished by11:26:55Z reports14128967680 allocated bytes; the separate post-retirement scratch scan at11:47Z reports9299243008 bytes. These are not an atomic snapshot. Retiring2032 completed source/object pairs reclaimed1095110656 allocated bytes after descriptor/mapping checks, keeping lowered IR/logs, original source archives, cache and unfinished inputs. No AOT export, frame timing, E1 or E2 result was produced. The next dependency remains the complete common manifest.

## E1 configuration preparation (no execution result)

**Question.** Can the later stock/native/AOT E1 comparison hold ordinary Linux configuration options equal, instead of comparing the earlier size-optimized/GUESS native image with an O2/ORC stock image?

**Setup.** Kconfig resolves the retained upstream v7.1.8 source and the shared fork source with LLVM 18.1.3. The configuration receipts retain resolution times and the observed shared source identity; the final E1 build source is still to be captured. The existing AOTDEMO container/filesystem configuration supplies the common platform, with the optimization choice changed to O2. e1-common.config retains the resolved upstream configuration. The existing AOT build's pahole 1.31 is used in both resolutions. The two-line e1-support.config selects EBPFOS and PTVIEW; the existing merge_config.sh plus olddefconfig resolves the support configuration without changing any stock option. No kernel image was built in this preparation.

| Configuration control | Stock | Support native/AOT |
|---|---|---|
| Optimization | O2 | O2 |
| Full Clang LTO | enabled | enabled |
| ORC unwinder | enabled | enabled |
| Pahole version | 1.31 | 1.31 |
| Cgroups, namespaces, ext4, overlayfs | enabled | enabled |
| PGTABLE_LEVELS | 5 | 5 |
| Differences among ordinary resolved options | none | none |

Every stock option remains present with the same value in the resolved fork configuration. e1-config.csv records the common controls and the complete extra-symbol difference: BPF_STACK_SHIFT=13; EBPFOS, BUILD, KOPERATION, ENTRY_LINK, PTVIEW and AUTOBIND enabled; PLT disabled. The earlier VERIFIER_ABLATION=n symbol is absent in the final shared-source resolution; no verifier-tier conclusion is drawn from that difference. The overlay names only the two required choices; Kconfig derives the other support options. The raw make logs, resolved support configuration and common-overlay-pahole131-check.json are retained under /workspaces/uc1-inputs/codegen/e1-config.

The first resolution used the system pahole 1.25, leaving CONFIG_PAHOLE_VERSION as the sole difference from the retained stock configuration. Re-resolving with the existing AOT builder's pahole 1.31 makes every resolved option match that retained stock build; common-overlay-pahole131-check.json records the comparison. The old stock image is therefore a reuse candidate, subject to its exact source/compiler/link flags and final runtime-condition comparison. Preserve it rather than rebuilding it without need.

The retained stock build's actual commands also support reuse. e1-stock-build.csv records kernel/fork.c, kernel/sys.c, fs/read_write.c, fs/stat.c and fs/namei.c: every inspected translation unit uses clang-18 with -O2, the last LTO flag is -flto (after an earlier -fno-lto), and no project compiler plugin or PGO flags appear. Ordinary Linux -pg/-mfentry tracing flags are retained explicitly. The saved build headers identify Ubuntu Clang/LLD 18.1.3 and Linux 7.1.8. The full inspected argv, retained relocatable-link commands and headers are in retained-stock-build-commands.json under owned E1 inputs. This qualifies the recorded optimization/toolchain evidence for these paths, not a new guest run or a comparison with the still-unbuilt support-native/AOT cohort. Keep the existing stock image and perform the remaining source/build/runtime and workload checks when E1 starts.

During the stock-command qualification, another 2014 completed source/object pairs were retired after checking for open/map users, reclaiming 1924378624 allocated bytes. Final lowered IR, logs, archived sources, active cache and unfinished inputs remain. The post-cleanup scratch traversal reports 8881033216 allocated bytes (concurrent observation; return code 0). This is storage maintenance, not a finished source manifest or performance result.

**Limits and next step.** These are configuration and retained-build-command observations, not E1 kernels, workload results or evidence that a scoped mapping is active. Both builds are five-level-capable; effective guest paging and prototype CPU conditions still have to be matched and recorded. The exact source/build/flags cohort must be captured when E1 starts after the five frame pairs. Re-resolve the common configuration and overlay on that captured source and retain any differences. Then measure null syscall, fork plus first syscall, read/stat and the application set on stock, support native and AOT; attribute the two gaps separately. This preparation removes the known configuration mismatch without claiming a support cost or speedup.

Closed Kconfig host outputs from both tool-version resolutions reclaimed 4198400 allocated bytes; 1302 completed source/object pairs reclaimed 1124069376 bytes; obsolete stock-link temporaries reclaimed 193400832 bytes. Total deliberate reclamation in the earlier configuration-preparation step (8a9f80975b) was 1321668608 allocated bytes; the common/overlay files, resolved configuration and logs remain. No whole-kernel build or E1 guest ran, and the running frame-source job remains unchanged.

## Limits

Both historical profiling kernels use CONFIG_UNWINDER_GUESS=y, with neither ORC nor frame-pointer unwinding. Kernel callchains therefore are tentative stack-scan attribution, not reliable proof of exact nesting; self instruction-pointer samples and complete-body disassembly are the firmer evidence. Sampling shares and raw periods cannot be converted into percentages of slowdown. The single profiled cycle ran on a shared host, and the new common-input before/after timing cohort has not run. No claim that frame realignment is the largest cause, no gain claim, no coverage/admission census, and no new verified-specialization result is supported.

## Conclusion and next steps

Generic forced frame realignment is a concrete removable cost: the prior x86 JIT imposed16 even on kernel bodies declaring alignment8. Address materialization, bulk-memory lowering, register pressure and code duplication are competing costs. The generic JIT frame change and its boundary/boot correctness checks are landed in this checkpoint. Next execute the five paired same-input AOT before/after boots, retaining a null gain or reversal. The full result review and performance conclusion remain pending.

Disk cleanup in this step reclaimed 269549568 allocated bytes from inactive, regenerable Kbuild link temporaries. `cleanup.json` records exact paths and byte accounting. The common-source reconstruction remains a separate running input-preparation job, using four workers after observed shared-memory pressure; its status is `/workspaces/uc1-inputs/codegen/common-resume4-status.json`.

Checkpoint recorded 2026-11-03T14:25:16.783075+00:00: the next30-minute blocking check also ends with common-source reconstruction running and no final compilation manifest. The original native.o, kernel.config and native-kcflags.txt are now retained under /workspaces/uc1-inputs/codegen/native-proof alongside the existing proof vmlinux. The planned product_config names that retained, unchanged configuration; both future arms will use the retained native.o. No AOT performance arm was exported or timed at this checkpoint, and no additional disk reclamation is claimed.
