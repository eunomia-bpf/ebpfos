The runtime now selects independently admitted functions across modules from the last completed WK table. The intake contains 3,996 original functions, with no scheduler/BusyBox allowlist. This first framework commit adds **zero verified new links**: the last completed retained cohort remains **whole image linked in place 366**, including scheduler 261. Larger switch attempts and refreshed-source preparation are still being checked.

Raw evidence is `results/rt-image-intake-20261017-01/`. The [control receipts](../../archive/experiments/rt-live/image-intake-data/control-arms.csv) come from three separate native, normal and forced-failure KVM guests on the retained aa8331b8 image (Linux 7.1.8, 8,518 registrations). The two resident scheduler entries receive two valid same-body versions and two deliberately malformed ELF offers. Both valid updates apply; both malformed updates refuse and keep the current version. Normal and forced rollback each restore both entries, with zero controller errors. [Complete workload blocks](../../archive/experiments/rt-live/image-intake-data/control-workload.csv) match the separate native oracle; this bounded workload check does not prove individual scheduling effects. The exact control sources, objects, field tables, controller, manager and snapshots are retained in `control-inputs.zip`; its [digest](../../archive/experiments/rt-live/image-intake-data/control-archive.csv) is extracted beside this analysis. These controls establish descriptor retention across updates and rollback, not a larger active cohort.

The first large run exhausted the guest controller's inherited 4,096-descriptor hard limit after 648 complete graph admissions and 622 published entries. It rolled those entries back, but the controller reported an error. Its late `-EMFILE` load errors are resource failures, not verifier rejections. The controller now releases libbpf ELF/BTF/map descriptors after cold export/type resolution, retaining program descriptors until quiescence and rollback release. The kernel program owns its actual map/BTF references. Userspace descriptor capacity is derived from the offered cohort; verifier limits and analyses are unchanged. Successful logs use the stock concise log level. The serial-export timeout increases to accommodate larger actual receipts. [Attempts](../../archive/experiments/rt-live/image-intake-data/attempts.csv) preserve the incomplete first export and the separate unsupported BusyBox `tar -T` diagnostic; the latter transport change was reverted.

A subsequent guest faulted in `will_become_orphaned_pgrp` on the real Linux exit path. [Actual artifact feedback](../../archive/experiments/rt-live/image-intake-data/runtime-failures.csv) records that failed version. Native machine code tests the list's NULL terminator before subtracting the container offset. Compiled IR inserts a NULL trap before the same non-inbounds container arithmetic and before the original source termination test. The offsets agree; this is an observed premature-trap semantic failure, not evidence of a field-layout mismatch. The crashed guest supplies no successful rollback receipt. The generic runtime feedback reader excludes that exact failed object on the retry; a changed object can be checked again. An unattributed guest fault remains an error. No source admission is revoked or execution success invented.

The framework also attaches removable fentry/fexit observers to an automatically selected sample of real entries. Their output records attachment failures, excluded/migrated/switched samples and observed equal scalar inputs where eligible. These are instrumented body/callee spans from separate guests, not isolated binding overhead, and do not establish pointer/state/effect equivalence. The collector checks the reported sample count against actual rows. The production direct binding remains resolved at switch time; descriptor retention adds nothing per call. New timing and differential results will be reported with a completed cohort, not inferred from partial guests.

Source intake replays existing compiler passes for the missing selected inputs; refreshed source must pass runtime preparation and kernel admission again. This is not a second whole-image admission census and contributes no WK verdict gains. The missing old source archive, declaration-filter failure, refreshed inputs and refusal classes remain in raw logs. No verifier budget, kernel change, new KOperation, custom verifier/JIT/cache or unchecked provider is introduced. Per-process versions remain a separate unfinished task; these controls exercise component versions, not process isolation.

Cleanup: no unpushed whole-image evidence or active intake build is removed in this step; the preceding pushed BusyBox ABI tree/raw retirement is recorded by d192a117f. Only the existing two RT build roots are retained.


The completed normal arm of batch 05 now has **1,757 whole-image functions linked together**, scheduler 262 under the submitted module labels, in 14 quiescent journals. It restores all 1,757 with zero controller errors; the separate native arm also completes. [Normal receipts](../../archive/experiments/rt-live/image-intake-data/normal-cohort-arms.csv) are retained, while the forced-failure arm is still exporting and the final cohort comparison remains pending. This is 1,391 more names than the prior 366; it is not yet credited as the completed three-arm cohort. Batch 06 is independently checking the next 467 ready offers against those normally restored objects; it has no published linking gain yet.

The normal run records 170,210 compiled spans for 15 of 16 automatically selected functions. [Per-function medians and tails](../../archive/experiments/rt-live/image-intake-data/normal-sampled-costs.csv) retain the separate native values. Median deltas range from -10 to +555 ns across copies; these unpaired, instrumented source-body spans include state-dependent callees and do not measure direct-binding overhead. The scalar-eligible `fault_in_kernel_space` has 131/128 observed common scalar inputs in the two copies, with zero mismatches; [the bounded comparisons](../../archive/experiments/rt-live/image-intake-data/normal-sampled-differentials.csv) prove no unsampled inputs or mutable effects. The actual failed differential remains the one recorded JIT fault. [Actual normal refusal diagnostics](../../archive/experiments/rt-live/image-intake-data/normal-load-refusals.csv) keep 284 load refusals, including 78 native-replacement result-interface refusals; these are not all verifier instruction stops.

Readback of the largest observed span gap, `update_curr_fair`, retains [every decoded instruction](../../archive/experiments/rt-live/image-intake-data/largest-span-instructions.csv), [direct transfers](../../archive/experiments/rt-live/image-intake-data/largest-span-calls.csv) and aligned native callers. The compiled root has 27 instructions/85 bytes versus native 7/36. Two generated checked-read helpers each add 20 static instructions; the source also calls the actual native per-CPU selector (10 instructions) before the common native `update_curr`. Native computes that address inline and tail-jumps. Compiled NULL guards, read-range guards, helper frames and argument moves remain visible; there is no evidence licensing removal of their checks. No new timing study or claimed few-nanosecond equivalence follows from this stateful span difference. The code reader now falls back to actual load input receipts when canonical publication is pending, rather than requiring a nonexistent final manifest.

The complete source recovery considered the 2,428 initially missing selected inputs: 2,264 compile to retained final IR, 164 retain actual compiler refusals. Four recovered names were already resident; 2,260 receive cold preparation, with 1,343 emitted entries. Initial preparation emitted 799 from 1,345 nonresident originals. These are refreshed-source preparation outcomes, not 2,142 new admissions or links. [Source intake extracts](../../archive/experiments/rt-live/image-intake-data/source-intake-01.csv) and [actual recovery refusals](../../archive/experiments/rt-live/image-intake-data/source-recovery-refusals.csv) preserve their scopes. The first 86 complete WK open-boundary offers produce 46 ready entries and 40 preparation refusals. Generic offer intake carries each actual type image and owning authority table to the same checked cold linker; it adds no function-specific handling. Later WK offers remain available for following switches.

The [input archive](../../archive/experiments/rt-live/image-intake-data/source-archive.csv), `results/rt-image-intake-20261017-01/source-inputs.zip`, has 27,532 actual source/tool/provider/manifest/emitted-artifact entries and passed full ZIP readback. It retains exact replay inputs before scratch retirement; canonical execution/source ELFs remain at the external paths recorded in the commands. Rebuildable preparation intermediates and completed guest staging will now be removed. Active batch 05 failure and batch 06 guests and all current object/field/final-IR triples remain until their receipts are extracted and pushed.


Disk retirement after eaeec0a89: removed 95,894 selected paths / 143,947 files, freeing 11,937,959,936 allocated bytes. [Aggregated inventory](../../archive/experiments/rt-live/image-intake-data/retirement.csv) records the removal. The retained input ZIP was read back before deletion. Rebuildable preparation intermediates, duplicate recovered units, completed guest staging and already-pushed control/failed-attempt raw outputs were removed; active guests, actual emitted triples, source/compiler refusal logs, serial fault evidence and exact replay archives remain. The whole-scheduler tree is 2.4 GiB, with two RT roots; workspace usage fell to 74%. Future batches keep only their active staging and final triples, retiring intermediates after each switch.


Batch 05 is now complete in all three separate KVM guests: **whole image linked in place 1,757 together (+1,391)**, scheduler 262 under the submitted module labels, canonical BusyBox 138/1,012. [Arms](../../archive/experiments/rt-live/image-intake-data/batch-05/arms.csv), [module counts](../../archive/experiments/rt-live/image-intake-data/batch-05/modules.csv), [every function](../../archive/experiments/rt-live/image-intake-data/batch-05/functions.csv), and [switch-point progress](../../archive/experiments/rt-live/image-intake-data/batch-05/progress.csv) retain the complete cohort. Both switched guests restore all 1,757; errors are zero. All 86,270 entry-byte checks match, including actual direct E9 targets; [byte-table parts](../../archive/experiments/rt-live/image-intake-data/batch-05/entry-byte-parts.csv) and [journal parts](../../archive/experiments/rt-live/image-intake-data/batch-05/journals-parts.csv) keep every receipt below 1 MB per CSV. No input or verifier limit changes between arms. All prior 366 remain linked with their retained artifacts.

The separate native oracle has two complete BusyBox blocks. The normal guest has 194 matching complete blocks, including two at the final 1,757 cohort; the failure guest has 189 matching complete blocks and an uncredited 280-byte tail. Its injected termination exercises rollback of the whole cohort; that arm has no complete workload block labeled with the final cohort, and it supplies no additional per-function effect proof. [Workload extract](../../archive/experiments/rt-live/image-intake-data/batch-05/workload.csv) distinguishes these cases. [All sampled spans](../../archive/experiments/rt-live/image-intake-data/batch-05/sampled-costs.csv) total 369,456 across three guests (170,210 normal compiled; 144,523 forced-failure compiled); 15 functions have compiled samples. [Observed scalar comparisons](../../archive/experiments/rt-live/image-intake-data/batch-05/sampled-differentials.csv) retain zero mismatches without extending coverage to unsampled inputs/state. One actual failed JIT version remains native.

The next normal switch, batch 06, has independently linked and restored 2,140 functions with zero errors; its forced-failure arm is in progress. This pending next cohort is not added to the completed 1,757 headline. No old failed artifact is promoted merely because the new cohort grows.


Automatic staging retirement is now exercised by three additional separate KVM controls, [all zero-error receipts](../../archive/experiments/rt-live/image-intake-data/staging-control-arms.csv). Both valid versions apply, both malformed offers refuse while preserving residents, and normal/forced arms each restore both entries. After export, kernel-fault and clock checks, the guest helper removes its duplicate filesystem/initramfs/plain serial staging, retaining the compressed raw receipts and original inputs. All three staging directories are confirmed absent. This is functional cleanup validation, with no timing study or cohort gain.

Preparation with `--discard-intermediates` completes all 56 newly selected WK offer inputs: seven emitted entries and 49 explicit refusals; [outcomes](../../archive/experiments/rt-live/image-intake-data/pruned-preparation.csv) preserve actual diagnostics. Completed compiler children are joined and refusal details captured before cleanup. Final object/field/IR, entry/ABI reports and original contracts remain, while rebuildable intermediate IR is removed immediately. The original source units remain separately replayable. [Exact source/control archive](../../archive/experiments/rt-live/image-intake-data/staging-archive.csv) passed readback. These seven are prepared offers, not new verified links.

After dd49aa296's complete batch evidence and bounded extracts were pushed, [batch 05 retirement](../../archive/experiments/rt-live/image-intake-data/batch05-retirement.csv) removed 34,650 duplicate staging/raw files and freed 456,441,856 allocated bytes. The canonical 1,757 manifest, retained execution triples, exact replay ZIPs and all committed extracted receipts remain. Batch 06 staging and inputs stay while its forced rollback/export is active. The root stays below 3 GiB (2.5 GiB at this check); only two RT build roots remain.


Batch 06 is complete in all three guests: **whole image linked in place 2,140 together (+383)**, scheduler 263, canonical BusyBox 139/1,012. [Arms](../../archive/experiments/rt-live/image-intake-data/batch-06/arms.csv), [functions](../../archive/experiments/rt-live/image-intake-data/batch-06/functions.csv), [modules](../../archive/experiments/rt-live/image-intake-data/batch-06/modules.csv) and [progress](../../archive/experiments/rt-live/image-intake-data/batch-06/progress.csv) retain 17 journals and 125,218 successful entry-byte checks. Both switched arms restore all 2,140 with zero errors. All prior 1,757 objects remain byte-identical; canonical publication follows batch 05's durable manifest, rather than propagating the build paths in the provisional normal-arm pipeline snapshot. The new canonical manifest has zero build-path object/field references.

There are 227 normal / 237 failure complete native-equal BusyBox blocks, with two normal final-cohort blocks; the 294-byte forced-failure tail is uncredited. [All 84 load refusals](../../archive/experiments/rt-live/image-intake-data/batch-06/load-refusals.csv) stay explicit. [Sampled costs](../../archive/experiments/rt-live/image-intake-data/batch-06/sampled-costs.csv) contain 363,935 spans across the three guests (normal compiled 168,627; failure compiled 141,188), covering 15 functions. Normal median deltas run 0 to +890 ns, including state-dependent callees and removable observer costs; no binding-overhead equivalence is claimed. The normal arms compare 260 common scalar input observations without mismatches; they are bounded observations, not a general differential of all 2,140 bodies. The one earlier actual JIT fault remains excluded.

The [earlier actual refusal classes](../../archive/experiments/rt-live/image-intake-data/batch-05/refusal-classes.csv) identify the next framework/compiler limits without waiting for another workstream: 78 result-interface refusals (P/RT), 40 unavailable existing instruction registrations (P), 30 trusted/reference argument failures (U/V), 14 pointer-store failures (U/V), and 12 pointer-arithmetic bound failures (U/V), plus individually retained diagnoses. These counts concern 284 runtime loads in batch 05, not the scheduler's entire compiled-but-unlinked list. They are not all verifier instruction stops, and none is converted into admission by relaxing a check.

The archived [legacy build leaves](../../archive/experiments/rt-live/image-intake-data/legacy-builds.csv), separate from the active image-intake directory, contain 1,414 files / 544,567,296 allocated bytes. Their [exact ZIP](../../archive/experiments/rt-live/image-intake-data/legacy-archive.csv) has passed readback before retirement. They are rebuildable, completed RT staging and do not contain current guest inputs; both retained RT roots and the SDK stay. Batch 07 is now checking the seven newly prepared scheduler bodies together with the 2,140 residents, using automatic guest-staging retirement; no new result is yet credited for it.


After 658279e0b was pushed, [batch 06 / legacy retirement](../../archive/experiments/rt-live/image-intake-data/batch06-retirement.csv) removed 49,886 completed files and freed 1,625,477,120 allocated bytes. Both canonical manifests and batch 07's actual input dictionary were checked for references to the removed legacy leaves. Replay archives and all current execution triples stay; the whole-scheduler build is now 1.4 GiB with the next guest active, and two RT build roots remain.


Batch 07 is complete: **whole image linked in place 2,145 together (+5)**, scheduler 268, canonical BusyBox 142/1,012. [Three-arm receipts](../../archive/experiments/rt-live/image-intake-data/batch-07/arms.csv), [module counts](../../archive/experiments/rt-live/image-intake-data/batch-07/modules.csv) and [progress](../../archive/experiments/rt-live/image-intake-data/batch-07/progress.csv) retain 18 journals and 138,738 successful entry-byte checks. Normal and forced rollback each restore all 2,145; errors are zero. The five new real-entry bindings are `sched_cgroup_fork`, `task_sched_runtime`, `ttwu_do_activate`, `wait_task_inactive`, and `wake_up_new_task`. The two other offered bodies, `migrate_disable` / `migrate_enable`, receive the stock diagnostic “Attaching tracing programs to function … is rejected” at zero processed instructions; both stay native. This is a replacement-context refusal, not an instruction-verification failure or revocation of their separate WK own-body receipts.

The normal / failure guests have 214 / 215 complete native-equal BusyBox blocks; the normal guest has two final-cohort blocks and the failure guest an uncredited 321-byte tail. [Sampled costs](../../archive/experiments/rt-live/image-intake-data/batch-07/sampled-costs.csv) retain 376,220 spans across three guests (normal compiled 173,146, failure compiled 149,073), for 15 functions. The normal span median deltas run 0 to +1,360 ns under this different stateful workload; source-body/callee spans and observer effects remain distinct from binding overhead. No new few-nanosecond or no-performance-loss claim is made. Normal scalar comparisons have 260 common input observations and zero differences.

The collector now automatically joins actual sample counts, medians/tails and bounded scalar results into [per-function rows](../../archive/experiments/rt-live/image-intake-data/batch-07/functions.csv), with an explicit program-copy/scope column. [Coverage](../../archive/experiments/rt-live/image-intake-data/batch-07/observation-coverage.csv) distinguishes 15 functions with observed calls/timings, one with observed matching scalar inputs, and the remaining unmeasured functions; arbitrary individual state/effects remain unproved for every function. It never turns a missing sample into a zero-cost or passing differential. Existing KVM records validate the complete integration and all 2,145 unique function rows. Rewriting a formerly partitioned report removes its stale part index/files before writing the replacement; otherwise the new sample join would duplicate old suffix rows on replay. Every CSV remains below 1 MB. This is host extraction of existing execution, not a new timing study.

All three guest staging directories were automatically retired after checked exports. The [exact batch source/controller/snapshot archive](../../archive/experiments/rt-live/image-intake-data/batch-07/input-archive.csv) passed readback; source/tool/provider archives, the seven offer inputs, canonical manifests and all actual object/field/IR triples remain. The new canonical manifest has no build-path object/field references. The larger build is 1.4 GiB with two RT roots, and completed raw outputs will be retired only after this analysis/extract push.


Before final raw/preparation retirement, [all 3,747 preparation outcomes](../../archive/experiments/rt-live/image-intake-data/preparation-outcomes-parts.csv) are extracted with actual structured ABI/closure diagnoses or compiler error text. They are input variants (initial 1,345, recovered 2,260, first open 86, following 56), not 3,747 distinct admissions. Every row explicitly grants zero runtime-admission credit. Full source/tool/provider and final-triple ZIPs remain, along with canonical execution artifacts and the failed-JIT serial evidence; the now-pushed large preparation/raw trees can be removed without losing their actual diagnoses.


After e1d47936d's diagnosis extract was pushed, [final retirement](../../archive/experiments/rt-live/image-intake-data/final-retirement.csv) removed 215,054 completed files / 1,870,532,608 allocated bytes across 28 paths. This retires preparation, duplicate source recovery, completed batch staging and pushed batch 07 raw exports. Exact replay ZIPs, all 2,145 canonical object/field bindings and the actual failed-JIT serial remain. No active guest referenced these paths. The whole-scheduler build is now 107 MiB, with two RT build roots and the reusable compiler/loader SDK retained; the workspace was 61% used at this check.


Batch 08 consumes the remaining fresh offers available through WK open batch 20: 16 inputs, five emitted bodies and 11 explicit preparation refusals. **Whole image linked in place 2,148 together (+3)** across 74 source modules; scheduler 268 and canonical BusyBox 142/1,012. The new bindings are `forward_event_to_ibs`, `hybrid_tsx_is_visible`, and `perf_ibs_event_update`. Both `__wait_on_bit` and `ds_clear_cea` retain their actual stock loader diagnostics, “Caller passes invalid args into func#1,” after six / four processed instructions respectively, with the unchanged one-million limit. No refused entry replaces its native version. [All candidates](../../archive/experiments/rt-live/image-intake-data/batch-08/candidates.csv) and [actual load failures](../../archive/experiments/rt-live/image-intake-data/batch-08/load-refusals.csv) retain those separate stages.

[Three KVM arms](../../archive/experiments/rt-live/image-intake-data/batch-08/arms.csv) pass 18 journals and 138,798 direct-entry byte checks. Normal and injected-failure arms both restore all 2,148, with zero errors. Their 228 / 212 complete BusyBox blocks match the separately booted native oracle; normal has two final-cohort blocks, while failure has an uncredited 100-byte tail and no final-cohort workload block. [Module counts](../../archive/experiments/rt-live/image-intake-data/batch-08/modules.csv) and [progress](../../archive/experiments/rt-live/image-intake-data/batch-08/progress.csv) distinguish binding presence from observed execution.

Automatic observations contain 374,216 spans (normal compiled 172,192; forced-failure compiled 149,362) for 15 timed functions. The normal observed median deltas are 0..745 ns and include body/callee state and removable instrumentation. They do not isolate binding overhead. There are 261 common deterministic scalar input observations and zero mismatches, again for the single scalar-observed function; the other 2,147 individual differentials and arbitrary state/effect equivalence remain unmeasured. The three new PMU bodies have no observed BusyBox calls and no measured per-call costs. [Per-function rows](../../archive/experiments/rt-live/image-intake-data/batch-08/functions.csv) retain the unknown cells.

The [exact source/arrival/controller archive](../../archive/experiments/rt-live/image-intake-data/batch-08/input-archive.csv) passed full ZIP readback. It retains actual source authority and the final inputs, including both refused bodies. All three guest launch staging trees retired automatically after checked exports; canonical 2,148 execution triples remain outside build scratch. Two RT build roots stay, and the root remains below 3 GiB while the separate task-entry build is active. Pushed raw/preparation copies retire after this evidence publication.


After batch 08 and task-entry evidence were pushed, [shared RT retirement](../../archive/experiments/rt-live/task-views-data/retirement.csv) removed 36,355 completed files / 2,071,359,488 allocated bytes, including batch 08 launch/build/raw duplicates. The exact batch ZIP, task-entry replay ZIP/images and all canonical 2,148 execution bindings remain. The two RT roots are now 107 MiB / 704 MiB; workspace use is 60%. Small unresolved compiler diagnostics remain available.


Arrival batch09 prepared32 fresh open-boundary offers:17 emitted and15 refused during preparation. Three KVM arms physically linked/restored2,164, with18 journals,138,976 direct-entry checks and zero execution errors. Normal/forced workloads contained226/218 complete native-equal BusyBox blocks. [Historical diagnostic extracts](../../archive/experiments/rt-live/image-intake-data/batch-09/arms.csv) preserve that run without promoting its peak to the current headline. Subsequent [source/text review](text-variants-analysis.md) found nine bare constant bodies with unresolved native text choices, including eight older entries and one arrival. Guests lacked XFD, so the constant-false XFD case was not an enabled-CPU differential. The review is a conservative refusal, not a fabricated runtime failure. Historical physical bindings and current accepted coverage remain separate.

**Corrected batch10: whole image linked in place2,155 together**, across74 source modules; kernel/sched268 and canonical BusyBox142/1,012. This is15 new accepted functions and eight older withdrawals, net+7 over2,148. All nine unresolved variants stay native. The32 arrivals now prepare16 bodies; `get_tsc_mode` retains its actual replacement-load rejection, “sleepable global function … called in non-sleepable prog,” after3 instructions with the unchanged one-million limit. Its preceding UNKNOWN-reference-size diagnostic also remains in the raw log. No program flags or budgets were relaxed. [Current per-function rows](../../archive/experiments/rt-live/image-intake-data/batch-10/functions.csv), [load refusals](../../archive/experiments/rt-live/image-intake-data/batch-10/load-refusals.csv) and [module counts](../../archive/experiments/rt-live/image-intake-data/batch-10/modules.csv) distinguish these stages.

Two corrected KVM boots run normal and injected-failure arms. They both restore all2,155, with18 journals,138,838 entry-byte checks and zero errors. They run concurrently on the shared host. The completed separate native guest from batch09 is reused: identical original image/workload and byte-identical function/slot/sample plan were checked before joining observations. It contains two complete baseline BusyBox blocks; the corrected switched arms contain226/222 complete native-equal blocks. Normal has two final-cohort blocks; forced failure has no final-cohort block and its426-byte partial tail is uncredited. These checks establish binding/rollback and bounded workload behavior, not individual semantic equivalence for every function. [Arms](../../archive/experiments/rt-live/image-intake-data/batch-10/arms.csv), [workload](../../archive/experiments/rt-live/image-intake-data/batch-10/workload.csv), [progress](../../archive/experiments/rt-live/image-intake-data/batch-10/progress.csv).

Automatic observations retain367,686 spans across15 timed functions (normal168,634; forced147,050; reused native52,002). Normal median body/callee-span deltas range0..45,210.5ns. The upper value is `update_curr_fair` generation2 with only two compiled samples and two native samples; it is not a binding-overhead estimate or a basis for a compiler speed claim. All rows and recursion misses remain visible. There are459 common scalar input observations for `fault_in_kernel_space`, zero mismatches; the other2,154 individual differentials and arbitrary shared-state/effect equivalence remain unmeasured. The15 new bindings were not selected by this historical sampler, so their per-call cost cells remain unknown. [Sampled costs](../../archive/experiments/rt-live/image-intake-data/batch-10/sampled-costs.csv), [bounded scalar checks](../../archive/experiments/rt-live/image-intake-data/batch-10/sampled-differentials.csv).

[Actual code dumps](../../archive/experiments/rt-live/image-intake-data/batch-10/instructions.csv) retain1,835 instructions for15 newly linked roots, their native bodies/callees and ten aligned native callers. They introduce no BPF program runner or per-call version service. These dumps do not establish native-equivalent instruction sequences, and this step removes no compiler safety checks. The earlier diagnostic dumps retain the erased XFD body rather than hiding it. The [new arrival replay ZIP](../../archive/experiments/rt-live/image-intake-data/batch-10/input-archive.csv) includes the generic source-completion tool/checks, exact source units/authority, final triples and frozen runtime sources, with full readback. The earlier diagnostic/class ZIPs remain distinct.

Raw execution paths are `results/rt-image-intake-20261017-01/batch-09/kvm/` and `batch-10/{compiled,failure}/`; batch10's `kvm/` view links the actual exports and reused native arm. All guest launch staging retired after checked export. Two reusable RT build roots stay below3GiB each. Completed raw and preparation duplicates retire after these analyses/extracts are pushed; final canonical2,155 triples and replay inputs remain.

After `0ae2b3f15` and corrected evidence `11dc37f79` were pushed, [retirement](../../archive/experiments/rt-live/image-intake-data/batch-10/retirement.csv) removed74,438 completed files /408,883,200 allocated bytes across15 owned paths: both arrival preparations, runtime build scratch, all pre-review/corrected guest exports and class-check raw. Canonical2,155 object/field/IR references were checked before and after. All source/class replay ZIPs remain, and the separate [exact executable archive](../../archive/experiments/rt-live/image-intake-data/batch-10/executables-archive.csv) retains the actual guest transport binaries and launch recipes. No active process referenced retired paths. Raw paths above are now historical; two RT roots remain107MiB/704MiB. Inventory bytes are allocated-file counts, not a claim about net shared filesystem reclamation.

**Arrival batch11: whole image linked in place2,177 together (+22)** across74
source modules, with kernel/sched268 and canonical BusyBox142/1,012. One bounded
cut takes32 fresh completed WK offers, prepares23, and actually loads/links22
at the next switch points. This is runtime intake, not another image-wide
compiler/admission batch. All2,155 preceding accepted bindings remain.
[Per-function results](../../archive/experiments/rt-live/image-intake-data/batch-11/functions.csv),
[module counts](../../archive/experiments/rt-live/image-intake-data/batch-11/modules.csv),
[actual preparation](../../archive/experiments/rt-live/image-intake-data/batch-11/preparation.csv).

Three constant bodies refuse the existing generic native-text check:
`acpi_processor_init_invariance_cppc`, `ap_init_aperfmperf`, and
`bp_init_aperfmperf` contain unresolved native alternatives. They stay native;
they are not fabricated failed CPU differentials. Three other inputs refuse
native-boundary preparation and three have init-only native entries. Of the23
emitted arrivals, `ap_starting` refuses actual replacement loading before
instruction analysis: `kfunc btf_id 41183 is not registered as a KOperation`.
Both copies in both switched arms retain that exact stop,0 processed and the
unchanged1,000,000 limit. No new KOperation, registration bypass, verifier rule,
JIT or budget change is made. [Load failures](../../archive/experiments/rt-live/image-intake-data/batch-11/load-refusals.csv),
[candidates](../../archive/experiments/rt-live/image-intake-data/batch-11/candidates.csv).

A fresh original-native KVM guest is the oracle. The normal and forced-failure
KVM guests both activate and restore all2,177, in18 journals, with139,148 matching
direct-E9 entry-byte observations and zero runtime errors. Both run concurrently
on the shared host. Native has two complete BusyBox blocks; normal231 and
forced226 complete blocks have byte-equal bodies. Normal has two final-cohort
blocks. Forced failure has no final-cohort block; its220-byte incomplete tail
is retained without credit. [Arms](../../archive/experiments/rt-live/image-intake-data/batch-11/arms.csv),
[workload](../../archive/experiments/rt-live/image-intake-data/batch-11/workload.csv),
[journals](../../archive/experiments/rt-live/image-intake-data/batch-11/journals.csv),
[entry-check parts](../../archive/experiments/rt-live/image-intake-data/batch-11/entry-byte-parts.csv).

Automatic sampling retains375,811 body/callee spans: native52,127,
normal173,158, forced150,526, across15 sampled functions. Normal median deltas
range0..995ns; the upper `update_curr_fair` generation2 row has only three
compiled/two native samples. These instrumented, unpaired state-dependent
spans do not isolate binding cost or establish near-native overhead. There
are520 common scalar observations for `fault_in_kernel_space`, zero mismatches;
individual differentials for the other2,176 functions and general state/effect
equivalence remain unmeasured. The22 new entries are outside the historical
sampler's selected set: their hits and individual call costs remain unknown.
[All costs and tails](../../archive/experiments/rt-live/image-intake-data/batch-11/sampled-costs.csv),
[bounded scalar comparisons](../../archive/experiments/rt-live/image-intake-data/batch-11/sampled-differentials.csv).

Actual JIT/native/caller dumps retain3,259 instructions for22 new roots and
five aligned native callers. They preserve the existing direct binding shape;
no new instruction is placed on their ordinary call paths by this step.
[Dump extracts](../../archive/experiments/rt-live/image-intake-data/batch-11/instructions.csv).

RT also removes one generic cold-report bottleneck: the collector reparsed the
entire normal sampled-span CSV separately for every source module. It now
counts those same samples during its existing checked arm pass and uses that
counter for module rows. This changes no refusal, admission or execution check.
Both collectors process the same real KVM receipts; **all97 emitted CSVs are
byte-identical**, and their full result JSON agrees. No timing speedup is
inferred. [Paired extract hashes](../../archive/experiments/rt-live/image-intake-data/batch-11/collector-equivalence.csv),
[before/after source replay](../../archive/experiments/rt-live/image-intake-data/batch-11/collector-archive.csv).
This minimal shared-code piece is built directly in RT; it does not wait on
another workstream.

The current manifest is
`results/rt-image-intake-20261017-01/batch-11/current-functions.json.gz`.
Raw is `batch-11/{native,compiled,failure}/`, with a `kvm/` view of the actual
exports. [Arrival replay](../../archive/experiments/rt-live/image-intake-data/batch-11/input-archive.csv) retains
exact units/authority, final triples, structured failures and frozen runtime
sources. [Exact executables](../../archive/experiments/rt-live/image-intake-data/batch-11/executables-archive.csv)
retain actual controllers/managers/observer, workload, scheduler stimulus,
sample plans and commands. Both original execution images are unchanged;
retained Linux7.1.8/L1 extensions and inherited2,048-subprogram ceiling are
not relabeled upstream-stock whole-image admission. TSC is checked in every
completed guest.

A separate evidence-transport diagnostic under
`results/rt-export-check-20261017-01/` tries QEMU's faster ISA-UART clock while
exporting a deterministic1MiB payload. Only QEMU monitor text appears; no
complete guest/payload receipt is observed. The owned probe is terminated and
**no transport change is adopted**. This is neither a successful KVM workload
nor an established kernel failure. [Actual attempt](../../archive/experiments/rt-live/image-intake-data/batch-11/transport-control.csv)
and [compact input/command/serial archive](../../archive/experiments/rt-live/image-intake-data/batch-11/transport-archive.csv)
retain the negative result. Ordinary batch11 exports use the unchanged path.

Guest launch staging is retired after checked export. Two RT build roots remain
under3GiB each; completed raw/build duplicates retire only after this analysis
and extracts are pushed. Canonical current2177 triples, exact replay archives
and active per-process inputs remain.

After `a013cad20` and the clock-interface correction were pushed, [retirement](../../archive/experiments/rt-live/image-intake-data/batch-11/retirement.csv) removed36589 completed files /252502016 allocated bytes across16 owned paths: arrival preparation/runtime/dump scratch, all three guest exports, paired collector copies, and the completed clock/transport diagnostics. Raw citations above are now historical. All6531 canonical2177 object/authority/final-IR references, current manifest and compact replay archives stayed present and hash-identical before/after. [Readback checks](../../archive/experiments/rt-live/image-intake-data/batch-11/retirement-checks.csv). No live process referenced a removed path. Two reusable RT build roots remain; no foreign path is removed.

**Arrival batch12: whole image linked in place2,192 together (+15)** across74
source modules; kernel/sched268 and canonical BusyBox142/1,012. A bounded
32-row offer cut contains31 complete own-load receipts. The existing intake
excludes `lapic_update_legacy_vectors` because its complete-load flag is0;
it is not a new admission or missing-source result. The31 eligible originals
prepare17 entry objects and actually load/link15. All preceding2,177 accepted
bindings remain. Fourteen preparation refusals retain six non-live-text
entries, four register/physical-argument barriers, three emitted native
contracts and one `poison_control` refusal. [Excluded receipt](../../archive/experiments/rt-live/image-intake-data/batch-12/not-complete-offers.csv),
[preparation](../../archive/experiments/rt-live/image-intake-data/batch-12/preparation.csv),
[candidates](../../archive/experiments/rt-live/image-intake-data/batch-12/candidates.csv).

`should_flush_tlb` retains the actual replacement load's invalid-arguments
refusal at the call into its global body, after4 processed instructions.
`try_release_thread_stack_to_cache` retains unregistered KOperation BTF41160,
with0 processed. Both copies fail in both switched arms under the unchanged
one-million limit. No new KOperation or relaxed argument/context check is
introduced. [Actual load stops](../../archive/experiments/rt-live/image-intake-data/batch-12/load-refusals.csv).

A fresh separate-native KVM control and concurrent normal/forced-failure KVM
boots pass. Both switched arms activate and restore2,192 in19 journals, with
152,486 matching entry-byte observations and zero errors. Native has two
complete BusyBox blocks; normal231 and forced234 complete block bodies equal
the native oracle. Normal has two final-cohort blocks. Forced has none and its
220-byte partial tail is uncredited. [Arms](../../archive/experiments/rt-live/image-intake-data/batch-12/arms.csv),
[journals](../../archive/experiments/rt-live/image-intake-data/batch-12/journals.csv),
[workload](../../archive/experiments/rt-live/image-intake-data/batch-12/workload.csv),
[current per-function rows](../../archive/experiments/rt-live/image-intake-data/batch-12/functions.csv).

Automatic observation retains370,480 spans: native52,745, normal168,267,
forced149,468, across15 timed functions. Normal median deltas are0..1,455ns;
the upper `update_curr_fair` generation2 row has only two compiled/two native
samples. These include probes and state-dependent callees, not isolated binding
cost. There are467 common scalar observations for `fault_in_kernel_space`,
zero mismatches; individual differentials for the other2,191 functions and
arbitrary state/effect compatibility remain unmeasured. None of the15 new
bindings is in the historical sampler's selected set, so their individual
hits/costs remain unknown. [Costs and tails](../../archive/experiments/rt-live/image-intake-data/batch-12/sampled-costs.csv),
[scalar observations](../../archive/experiments/rt-live/image-intake-data/batch-12/sampled-differentials.csv).
Actual JIT/native/caller extracts contain3,811 instructions for15 new roots
and eight aligned callers. [Instruction dump](../../archive/experiments/rt-live/image-intake-data/batch-12/instructions.csv).

The first collection wrapper correctly targeted the new run but accidentally
kept `--out` at historical batch09. Before publication, RT saved the misplaced
outputs, restored all104 tracked historical files byte-for-byte from committed
content and removed only that invocation's additional part files. Historical
batch09 is clean. Collection and code extraction then reran with explicit
batch12 paths. This is an extraction-path error, not a guest or compiler
failure; no overwritten historical table is published.
[Restoration inventory](../../archive/experiments/rt-live/image-intake-data/batch-12/historical-extract-restoration.csv),
[diagnostic wrapper/receipts](../../archive/experiments/rt-live/image-intake-data/batch-12/collection-diagnostic-archive.csv).

Current manifest:
`results/rt-image-intake-20261017-01/batch-12/current-functions.json.gz`.
Raw: `batch-12/{native,compiled,failure}/`, with its joined `kvm/` view.
[Exact arrival inputs](../../archive/experiments/rt-live/image-intake-data/batch-12/input-archive.csv) retain the
actual31-source preparation and32-row offer cut; the
[executable replay](../../archive/experiments/rt-live/image-intake-data/batch-12/executables-archive.csv) retains
actual transports, sample plans, workload and commands. The original execution
image and its L1/verifier identity, inherited2,048-subprogram ceiling and
processed-instruction budget are unchanged. All completed guests retain TSC.
No whole-image compilation/admission batch or per-call instruction change is
made. Guest launch staging auto-retires after checked export; completed raw and
preparation duplicates retire after evidence push. Two RT build roots remain
below3GiB, alongside the active per-process effect-recovery step.

After `bad1cc330` and effect recovery `78660f5aa` were pushed, [retirement](../../archive/experiments/rt-live/image-intake-data/batch-12/retirement.csv) removed45718 completed files /1215762432 allocated bytes across14 owned paths: arrival preparation/runtime/dump copies, collection-error scratch, the per-process replay build and all seven completed KVM export trees. Raw citations above are now historical. All6576 canonical2192 object/authority/final-IR references, current manifest, original execution images, compact source/executable archives and the reused PP bundle stayed present and hash-identical before/after. [Readback checks](../../archive/experiments/rt-live/image-intake-data/batch-12/retirement-checks.csv). No process referenced a removed path;no foreign path was removed. Two reusable RT roots remain.

## Batch 13: 2,210 linked together; cancellation recovery remains separate

**Whole image linked in place: 2,210 together (+18)** across 74 modules,
including 268 scheduler functions and 142/1,012 canonical BusyBox members.
The [three arms](../../archive/experiments/rt-live/image-intake-data/batch-13/arms.csv) use the same retained
execution image. Both switched guests load, link and restore all 2,210 in
19 switch journals, with 152,756 matching entry-byte checks and zero runtime
errors. Native has two complete BusyBox blocks; normal switching has 237
(two at the final cohort), and forced rollback has 232 (none at the final
cohort). All complete bodies match native. The forced arm's 342-byte partial
tail receives no complete-block credit.
[Workload](../../archive/experiments/rt-live/image-intake-data/batch-13/workload.csv),
[journals](../../archive/experiments/rt-live/image-intake-data/batch-13/journals.csv),
[entry-check parts](../../archive/experiments/rt-live/image-intake-data/batch-13/entry-byte-parts.csv).

The bounded arrival cut contains 32 offer rows: 31 complete own-load receipts
and the unchanged `lapic_update_legacy_vectors` row marked incomplete, which
is excluded rather than credited or reported as missing source. All 31
complete units are retained. Twenty-two emit for this execution image; nine
preparation refusals remain: four register-ABI roots (six to eight native
arguments), two emitted native argument-contract roots, two init-only text
entries and one unavailable source/native entry.
[Candidates](../../archive/experiments/rt-live/image-intake-data/batch-13/candidates.csv),
[preparation](../../archive/experiments/rt-live/image-intake-data/batch-13/preparation.csv),
[incomplete offer](../../archive/experiments/rt-live/image-intake-data/batch-13/not-complete-offers.csv).

Four emitted roots fail loading in both copies and both switched arms:
`lookup_resource` hits the replacement interface's scalar/void-result
restriction before instruction checking; `proc_int_k2u_conv_kop`,
`proc_int_u2k_conv_uop` and `proc_uint_u2k_conv_uop` fail the independently
checked global-call arguments because a `FUNC_PROTO` reference size is not
determined. The latter logs also retain an earlier `UNKNOWN` argument-size
message; the final wrapper call is at instruction 8/8/6, after 5/5/4 processed
instructions. These failures differ from WK's own-load context. They receive
no live-link credit, and no type check, prototype, budget or KOperation is
changed to bypass them.
[All sixteen copy/arm refusals](../../archive/experiments/rt-live/image-intake-data/batch-13/load-refusals.csv),
[named causes](../../archive/experiments/rt-live/image-intake-data/batch-13/live-load-causes.csv).

The actual newly linked names are `__x64_sys_personality`, `adjust_resource`,
`capable_wrt_inode_uidgid`, `cpu_down`, `cpu_hotplug_disable`,
`cpu_hotplug_disable_offlining`, `cpu_hotplug_enable`, `cpu_maps_update_begin`,
`cpu_maps_update_done`, `cpuhp_ap_report_dead`, `cpuhp_ap_sync_alive`,
`cpuhp_rollback_install`, `cpuhp_wait_for_sync_state`, `force_sig_info`,
`iomem_fs_init_fs_context`, `r_stop`, `request_resource` and
`set_current_blocked`. The canonical current manifest retains every tested
object, authority table and final IR; no module-wide completion is awaited.
[Functions](../../archive/experiments/rt-live/image-intake-data/batch-13/functions.csv),
[modules](../../archive/experiments/rt-live/image-intake-data/batch-13/modules.csv).

Existing automatic sampling records **369,071 instrumented body/callee spans**
(53,676 native, 168,499 normal, 146,896 forced), with 15 functions timed from
16 selected rows. Normal-arm median differences range from -10 to +68,646.5
ns. The upper value is `update_curr_fair` generation 2 with only two compiled
and two native samples; generation 1 has 177 compiled/two native samples and
+890 ns. These are unpaired, state-dependent spans with removable observers,
not an isolated direct-binding cost or causal regression. They do not justify
a near-native whole-kernel claim. The full distributions and tails remain
visible. The eighteen new names are outside the historical sample selection,
so their call counts and costs remain unknown.
[Costs](../../archive/experiments/rt-live/image-intake-data/batch-13/sampled-costs.csv).

There are 230 common deterministic scalar input observations for
`fault_in_kernel_space`, with zero mismatches. The other 2,209 members have
no individual differential or effect-proof credit from this sample; complete
BusyBox output and installation counts are distinct results.
[Differentials](../../archive/experiments/rt-live/image-intake-data/batch-13/sampled-differentials.csv).
The independent [per-process cancellation step](../pp-process-versions/effect-cancel-analysis.md)
is pushed as `2707bd9e0`: it adds no source-function coverage and uses its
retained 272/230-scheduler image, not this 2,210-function cohort.

The static dump covers all 18 new roots, 11,959 instructions across their JIT,
native and execution-image forms, direct native callees and straight-line
tail forwarders. It is a one-hop static comparison, not an unbounded native
closure or evidence that every path executed. The old code collector rejects
its 1,152,760-byte instruction CSV at the per-file limit. Reusing the existing
switch collector's record partitioner preserves every instruction, keeps each
CSV below 1 MB and leaves ordinary-call code unchanged. The failed original
collection and oversized input remain in the compact postprocessing replay;
reassembling the two new parts reproduces the original table byte-for-byte,
and 41 aligned native caller edges are retained.
[Extents](../../archive/experiments/rt-live/image-intake-data/batch-13/code-counts.csv),
[instruction parts](../../archive/experiments/rt-live/image-intake-data/batch-13/instructions-parts.csv),
[aligned native callers](../../archive/experiments/rt-live/image-intake-data/batch-13/native-callers.csv),
[collection checks](../../archive/experiments/rt-live/image-intake-data/batch-13/code-partition.csv).

Raw: `results/rt-image-intake-20261017-01/batch-13/{native,compiled,failure}/`.
[Replay inputs](../../archive/experiments/rt-live/image-intake-data/batch-13/input-archives.csv) retain the actual
source/authority, prepared triples, frozen runtime and executed controllers,
managers, observer and commands. LLVM 18.1.3, the original execution image,
retained L1 verifier/extensions, inherited 2,048-subprogram ceiling versus
upstream 256, and 1,000,000 processed-instruction budget remain unchanged;
all three guests retain TSC. No whole-image compiler/admission batch, kernel
change or per-call instruction change is made. Completed raw and rebuildable
scratch retire only after evidence push; two reusable RT roots stay below
3 GiB each.

After `5a565954b` was pushed, [retirement](../../archive/experiments/rt-live/image-intake-data/batch-13/retirement.csv) removed 37,386 completed files / 225,673,216 allocated bytes across 13 owned paths: arrival preparation, three guest exports, dump/build copies and archived host-collection diagnostics. Raw directory citations above are now historical. All 6,630 canonical 2,210 object/authority/final-IR references, current manifest, original execution images, source/executable/postprocessing replays and the per-process cancellation replays stayed present and hash-identical. [Compact runtime receipts](../../archive/experiments/rt-live/image-intake-data/batch-13/retained-receipts.csv) retain the exact four load refusals across both copies and arms. [Readback checks](../../archive/experiments/rt-live/image-intake-data/batch-13/retirement-checks.csv). No live process referenced a removed path; no foreign path was removed. Two reusable RT roots remain.

## Batch 14: 2,230 linked together, including kernel-thread and workqueue entries

**Whole image linked in place: 2,230 together (+20)** across 74 modules,
including 268 scheduler functions and 142/1,012 canonical BusyBox members.
Separate native, normal-switch and forced-rollback KVM guests complete.
Both switched guests load, link and restore all 2,230 across 19 switch journals,
with 153,064 matching entry-byte checks and zero runtime errors. Native has
two complete BusyBox blocks; normal has 271, including two at the final cohort;
forced has 264, none at the final cohort. Every complete body matches native.
The forced arm's 140-byte partial tail receives no complete-block credit.
[Arms](../../archive/experiments/rt-live/image-intake-data/batch-14/arms.csv),
[workload](../../archive/experiments/rt-live/image-intake-data/batch-14/workload.csv),
[journals](../../archive/experiments/rt-live/image-intake-data/batch-14/journals-parts.csv),
[entry checks](../../archive/experiments/rt-live/image-intake-data/batch-14/entry-byte-parts.csv).

The cut takes 32 fresh complete own-load offers, filtering incomplete offers
before selection. All source units are retained; 24 emit for this execution
image. Eight preparation refusals remain: five unavailable source/native
entry bindings, one missing entry trace site, one emitted pointer-result contract and
one executable-poison source refusal in `kthread_use_mm`.
[Candidates](../../archive/experiments/rt-live/image-intake-data/batch-14/candidates.csv),
[preparation](../../archive/experiments/rt-live/image-intake-data/batch-14/preparation.csv).

Four emitted functions refuse in both copies and both switched arms.
`__x64_sys_getresgid`, `__x64_sys_getresuid` and `__x64_sys_rt_sigsuspend` call
sleepable globals from the current non-sleepable replacement context, at the
wrapper call at instruction 2, after two processed instructions. An earlier
UNKNOWN reference-size message is also retained; it is not substituted for
the final context refusal. `kthread_unuse_mm` needs existing KOperation BTF ID
41185, absent from this image, and stops before instruction checking. These
functions remain native. No context check is removed, sleepable permission
is granted without a caller contract, budget is raised or KOperation is added.
[All copy/arm refusals](../../archive/experiments/rt-live/image-intake-data/batch-14/load-refusals.csv),
[named causes and owners](../../archive/experiments/rt-live/image-intake-data/batch-14/live-load-causes.csv).

The twenty newly linked names are `__kernel_text_address`, `__kthread_parkme`,
`__ns_common_free`, `abort_creds`, `apply_workqueue_attrs`, `flag_nproc_exceeded`,
`kernel_param_lock`, `kernel_param_unlock`, `kthread_cancel_delayed_work_sync`,
`kthread_cancel_work_sync`, `kthread_fetch_affinity`,
`kthread_freezable_should_stop`, `kthread_should_park`, `kthread_should_stop`,
`kthread_should_stop_or_park`, `kthreads_online_cpu`,
`kthreads_update_housekeeping`, `platform_power_off_notify`, `uevent_filter`
and `workqueue_set_min_active`. The canonical manifest retains their actual
object/authority/final-IR triples alongside the existing 2,210. Installation of
these functions does not establish kernel-worker execution or callback closure
for the separate per-process ownership experiment.
[Functions](../../archive/experiments/rt-live/image-intake-data/batch-14/functions.csv),
[modules](../../archive/experiments/rt-live/image-intake-data/batch-14/modules.csv).

Existing automatic observation records **366,695 body/callee spans**: 52,541
native, 167,227 normal and 146,927 forced. Fifteen functions are timed from
16 selected rows. Normal median differences are 0..+821 ns; the upper
`update_curr_fair` generation has 209 compiled samples against only two native
samples. All medians, tails and counts remain visible. These unpaired,
state-dependent instrumented spans do not isolate direct-binding overhead or
establish a causal speedup/regression. The twenty new names are outside the
historical sample selection; their individual hit counts and costs remain
unknown. There are 230 matching deterministic common scalar observations for
`fault_in_kernel_space`, with zero mismatches. The other 2,229 members receive
no individual differential or state/effect proof from this sample.
[Costs](../../archive/experiments/rt-live/image-intake-data/batch-14/sampled-costs.csv),
[differentials](../../archive/experiments/rt-live/image-intake-data/batch-14/sampled-differentials.csv).

The existing lossless code exporter completes without the previous per-file
size stop: all 20 new roots, 13,239 instruction rows in two parts and 21 aligned
native caller edges are retained. The extent counts equal the instruction-row
count and every CSV stays below 1 MB. Native callees use the existing one-hop
and straight-line-tail census, not an unbounded native closure. No ordinary-call
instruction is changed by this batch.
[Extents](../../archive/experiments/rt-live/image-intake-data/batch-14/code-counts.csv),
[instructions](../../archive/experiments/rt-live/image-intake-data/batch-14/instructions-parts.csv),
[callers](../../archive/experiments/rt-live/image-intake-data/batch-14/native-callers.csv),
[partition check](../../archive/experiments/rt-live/image-intake-data/batch-14/code-partition.csv).

The independent [constructor-result delivery step](../pp-process-versions/delivery-analysis.md)
is pushed as `a8f861f32`: 64 final native/compiled cancellation cases deliver
32 successful file descriptors and 32 errors, with no unclaimed successful
objects. It uses the historical 272/230-scheduler image and adds zero coverage
to this 2,230-function cohort. Its completed scratch is retired in `52cc1358a`;
compact receipts reproduce all 35 functional CSVs byte-for-byte.

Raw: `results/rt-image-intake-20261017-01/batch-14/{native,compiled,failure}/`.
[Replay archives](../../archive/experiments/rt-live/image-intake-data/batch-14/input-archives.csv) retain source,
authority, prepared triples, frozen runtime, actual controllers/managers,
observer, manifests and commands. LLVM 18.1.3, the original execution image,
retained L1 extensions, inherited 2,048-subprogram ceiling versus upstream 256,
and 1,000,000 processed-instruction budget remain unchanged; all three guests
retain TSC. No whole-image compiler/admission batch, kernel change or new
KOperation is made. Completed raw and rebuildable scratch retire after this
analysis/extract push, retaining two reusable RT roots below 3 GiB each.

After `45dfc83e7` was pushed, [retirement](../../archive/experiments/rt-live/image-intake-data/batch-14/retirement.csv) removed 37,711 completed files / 234,115,072 allocated bytes across 10 owned paths: arrival preparation, three guest exports, dump/build copies and rebuildable preparation diagnostics. Raw directory citations above are now historical. All 6,690 canonical 2,230 object/authority/final-IR references, current manifest, original execution images, source/executable replays and the per-process constructor delivery replays stayed present and hash-identical. [Compact runtime receipts](../../archive/experiments/rt-live/image-intake-data/batch-14/retained-receipts.csv) retain the exact four load refusals across both copies and arms. [Readback checks](../../archive/experiments/rt-live/image-intake-data/batch-14/retirement-checks.csv). No live process referenced a removed path; no foreign path was removed. Two reusable RT roots remain.

## Batch15: 2,256 linked together, with a real mutex fault withheld

**Whole image linked in place:2,256 together (+26)** across74 modules;
`kernel/sched`268 and canonical BusyBox142/1,012. One bounded cut consumes32
new complete offers, retains all32 source units and emits28 bodies. Of those,
26 actually load and link, `__x64_sys_getgroups` is load-refused, and the exact
`mutex_spin_on_owner` object is withheld after real execution failed.
[Functions](../../archive/experiments/rt-live/image-intake-data/batch-15/functions.csv),
[modules](../../archive/experiments/rt-live/image-intake-data/batch-15/modules.csv),
[preparation](../../archive/experiments/rt-live/image-intake-data/batch-15/preparation.csv).
This is a scoped runtime arrival cut, not another whole-image compiler run.

The26 arrivals include the read/write/spin lock/unlock variants, mutex
lock/interruptible/io/killable/unlock, rwsem trylock and per-CPU read-state
accessors. Four preparation refusals retain two nonregister native argument
ABIs (`in_group_p`, `in_egroup_p`), init-only text
(`idle_thread_set_boot_cpu`) and a missing live entry trace site
(`in_lock_functions`). No prototype, context, verifier or source check is
relaxed; no native boundary or KOperation is added.

The first two switched boots fault in `mutex_spin_on_owner` at JIT+0x57:
a compiler guard rejects legitimate NULL `ww_ctx` before a speculative field
GEP and before the source's guarded use. This guard already exists in the
offered lowered IR. Those guests have no completed rollback and earn no new
link/timing credit. [The failure analysis and generic cold feedback recorder](runtime-fault-analysis.md)
retain both actual serials, registers, source/final IR and native/code dumps.
The exact failed object is excluded from both retries; a changed object can
be checked again. [All five attempts](../../archive/experiments/rt-live/image-intake-data/batch-15/attempts.csv)
include one separate native boot, two failed boots and two completed retries.
The compiled function remains one new failed runtime differential, not a
successful replacement. Its compiler repair remains open. There are now two
recorded failed versions in this arrival series, including the earlier pgrp
failure; these are separate from the2,256 successful current bindings.

Both final arms admit, link and restore all2,256 through19 journals, with
**153,444 matching entry-byte checks and zero controller errors**. The normal
arm has270 complete BusyBox blocks, including two at the full cohort; the
forced arm has268 complete blocks and no final-cohort complete block. Every
complete body matches the separately booted native oracle; the forced
180-byte tail is partial and uncredited.
[Arms](../../archive/experiments/rt-live/image-intake-data/batch-15/arms.csv),
[progress](../../archive/experiments/rt-live/image-intake-data/batch-15/progress.csv),
[workload](../../archive/experiments/rt-live/image-intake-data/batch-15/workload.csv).
`__x64_sys_getgroups` retains the real final refusal in both copies/arms:
sleepable global called from a non-sleepable replacement program, at wrapper
instruction2 with two processed instructions under1,000,000. Earlier messages
are not substituted for this cause.
[Raw-load classification](../../archive/experiments/rt-live/image-intake-data/batch-15/load-refusals.csv),
[context](../../archive/experiments/rt-live/image-intake-data/batch-15/live-load-causes.csv).

Existing automatic observation supplies375,749 spans:52,391 native,
172,781 normal and150,577 forced. Fifteen functions have nonzero matched
cost samples; the16th selected function has none. Normal per-function/version
median deltas range0..+1,140ns. The upper value is `update_curr_fair`
generation1 with210 compiled samples versus only two native samples. These
are instrumented, unpaired, state-dependent body/callee spans, not isolated
binding overhead or a causal compiler comparison. All p99/maxima, omissions,
recursion losses and empty rows remain in the extracts.
[Costs](../../archive/experiments/rt-live/image-intake-data/batch-15/sampled-costs.csv),
[exclusions](../../archive/experiments/rt-live/image-intake-data/batch-15/sampled-exclusions.csv),
[misses](../../archive/experiments/rt-live/image-intake-data/batch-15/sampled-misses.csv).
No new targeted timing study is run. All26 new entries remain individually
unsampled; their per-call cost and hit count are unknown. The automatic scalar
comparison has498 common input observations for `fault_in_kernel_space`, zero
mismatches; the other2,255 current functions have no individual source/effect
differential result. Aggregate BusyBox equality does not fill that gap.
[Differentials](../../archive/experiments/rt-live/image-intake-data/batch-15/sampled-differentials.csv).

Static inspection retains9,639 instruction rows over26 new roots, their
native one-hop boundaries/tail forwarders and343 aligned native caller edges.
These are machine-code dumps, not a full transitive closure or execution trace;
no instruction-removal or nanosecond improvement is claimed.
[Instructions](../../archive/experiments/rt-live/image-intake-data/batch-15/instructions.csv),
[counts](../../archive/experiments/rt-live/image-intake-data/batch-15/code-counts.csv),
[callers](../../archive/experiments/rt-live/image-intake-data/batch-15/native-callers.csv).
All6,768 object/authority/final-IR references in the current2,256-function
manifest are canonical and retained outside prunable build leaves. The exact
source/executable replays, failed-object archive and compact actual load
receipts are checked and retained.
[Inputs](../../archive/experiments/rt-live/image-intake-data/batch-15/input-archives.csv),
[receipts](../../archive/experiments/rt-live/image-intake-data/batch-15/retained-receipts.csv).

Independent per-process progress is pushed in `54d3c8043`: the
[shared-mm exact-address fix](shared-mm/conflict-analysis.md) passes936 final
checks,18 contention/transfer rounds and130/130 actual compiled calls.
Both hint policies preserve MAP_FIXED_NOREPLACE using their existing mask;
JIT instruction counts stay96/125 and each body grows3B, with no new timing.
That advances bounded shared-state compatibility, not scheduler algorithm
replacement, arbitrary asynchronous closure or agent evolution. Its scratch
retired in `ef3ad78a9`. The shared-mm reader also preserves historical schemas
without inventing conflict observations; the current ten functional tables
still reproduce byte-for-byte after that host-only change.

Raw completed retries: `results/rt-image-intake-20261017-01/batch-15/{native,compiled,failure}/`.
The actual runtime358 execution/native images, LLVM18.1.3 output, L1 extensions,
inherited2,048-subprogram ceiling and1,000,000 processed-instruction limit are
unchanged. No kernel code or ordinary-call selector changes. After the fault
analysis/CSVs were pushed in `6a3fde124`, failed launch/raw duplicates retired
in `29a75afe5`:9,105 files /696,803,328 allocated bytes across four owned paths;
all6,690 preceding canonical references stayed hash-identical. Remaining
completed arrival raw/build copies retire after this evidence is pushed.
Two reusable RT roots remain below3GiB.

After `281c9afaf` was pushed, [retirement](../../archive/experiments/rt-live/image-intake-data/batch-15/retirement.csv) removed 38,391 completed files / 224,854,016 allocated bytes across 10 owned preparation,raw,dump and build paths. Raw directory citations above are now historical. All 6,768 canonical 2,256 object/authority/final-IR references, current manifest, both execution-image pairs, exact source/executable replays, full mutex-fault archive, compact refusals/rollback receipts and shared-mm replays remain hash-identical. [Readback checks](../../archive/experiments/rt-live/image-intake-data/batch-15/retirement-checks.csv). No live reader referenced a removed path and no foreign path was removed. Two reusable RT build roots remain below3GiB.

### Batch16:28 arrivals,2,284 linked together

**Whole image linked in place:2,284 together (+28),74 modules, kernel/sched268;
canonical BusyBox143/1,012.** The additional canonical member is
`rcu_gp_kthread_wake`. This is one bounded32-complete-offer preparation cut
from the last completed verdicts, with31 emitted and28 newly linked;
there is no whole-image compiler/admission run. Existing failed exact object
versions remain withheld. The corrected mutex body in `d2831c0c4` ran in its
own scoped experiment and is not added to this simultaneous count.
[Functions](../../archive/experiments/rt-live/image-intake-data/batch-16/functions.csv),
[modules](../../archive/experiments/rt-live/image-intake-data/batch-16/modules.csv),
[preparation](../../archive/experiments/rt-live/image-intake-data/batch-16/preparation.csv).

One preparation refusal, `rcu_momentary_eqs`, retains
`missing_compiled_dependency` with two executable-operand/poison-control
source stops. Three emitted functions refuse live load in both copies and
both switched arms (12 actual records): `irq_finalize_oneshot` fails at
instruction27, `r1 = *(u64 *)(r1 +120)`, with scalar memory access after26
processed instructions; `irq_forced_thread_fn` fails the scalar-or-void
replacement-result requirement before instruction processing; tracing
attachment to `rcu_read_unlock_strict` is rejected before instruction
processing. Native fallbacks remain. No scalar-pointer assumption, result
classifier relaxation or tracing/RCU restriction bypass is introduced.
[Live refusals](../../archive/experiments/rt-live/image-intake-data/batch-16/live-load-causes.csv),
[raw-log extract](../../archive/experiments/rt-live/image-intake-data/batch-16/load-refusals.csv).

Separate native, normal switch and forced rollback KVM boots use the same
actual runtime358 image as Batch15, with4 CPUs/2GiB. Both switched arms
admit/link/restore2,284 bindings in19 journals, zero controller errors;
153,880 entry-byte checks match. Native has two complete BusyBox output
blocks, normal284 (two at full cohort), forced271 (zero at full cohort).
Every complete body equals the separate native body. The forced arm has a
321-byte incomplete tail, `workload_ok=false` and an intentional failure;
this is binding rollback evidence, not full workload completion or effect
rollback. [Arms](../../archive/experiments/rt-live/image-intake-data/batch-16/arms.csv),
[progress](../../archive/experiments/rt-live/image-intake-data/batch-16/progress.csv),
[entry checks](../../archive/experiments/rt-live/image-intake-data/batch-16/entry-byte-parts.csv),
[workload](../../archive/experiments/rt-live/image-intake-data/batch-16/workload.csv).

The existing automatic removable sampler records371,898 instrumented spans:
52,044 native,172,153 normal,147,701 forced,15 timed functions out of16
selected. Normal per-function/version median deltas are -10..+560ns;
the upper row is `update_curr_fair` version1,223 compiled/two native
samples, median1710/1150ns, p998580ns and maximum335097ns. These are
unpaired, state-dependent instrumented body/callee spans, not isolated
binding overhead or a causal improvement. Empty rows, exclusions and
recursion misses remain in the tables. No new targeted timing study is run.
All28 additions have no individual hit/cost samples and receive none.
[Costs](../../archive/experiments/rt-live/image-intake-data/batch-16/sampled-costs.csv),
[attachments](../../archive/experiments/rt-live/image-intake-data/batch-16/sampled-attachments.csv),
[exclusions](../../archive/experiments/rt-live/image-intake-data/batch-16/sampled-exclusions.csv),
[misses](../../archive/experiments/rt-live/image-intake-data/batch-16/sampled-misses.csv).

The automatic scalar comparison finds459 common input observations for
`fault_in_kernel_space` (normal107/128, forced131/93), zero mismatches;
the other2,283 individual source/effect differentials remain unknown.
Aggregate workload equality does not establish their shared-state invariants.
[Differentials](../../archive/experiments/rt-live/image-intake-data/batch-16/sampled-differentials.csv).
Static inspection preserves28 roots,9,671 instruction rows and55 aligned
native caller edges, including one-hop boundaries/tail forwarders. These
are machine-code dumps, not a full transitive closure or execution trace.
[Instructions](../../archive/experiments/rt-live/image-intake-data/batch-16/instructions-parts.csv),
[counts](../../archive/experiments/rt-live/image-intake-data/batch-16/code-counts.csv),
[callers](../../archive/experiments/rt-live/image-intake-data/batch-16/native-callers.csv).

All6,852 canonical object/authority/final-IR references are retained outside
prunable build leaves. Full exact source/executable replays and actual
refusal/rollback receipts pass ZIP CRC readback.
[Archives](../../archive/experiments/rt-live/image-intake-data/batch-16/input-archives.csv),
[receipts](../../archive/experiments/rt-live/image-intake-data/batch-16/retained-receipts.csv).
Raw run: `results/rt-image-intake-20261017-01/batch-16/{native,compiled,failure}/`.
No kernel, verifier semantics, JIT, instruction budget, KOperation or ordinary
call-path selector changes. LLVM18.1.3 and actual runtime358 image identities
are as recorded in Batch15 and the retained executable manifests, not the
repository's later kernel gitlink.

Per-process progress remains the bounded936-check shared-mm exact-address
compatibility run in `54d3c8043`. The source-faithful nullable-context repair
in `d2831c0c4` now exercises the existing automatic fault recorder end-to-end;
its corrected root executes8,966 normal compiled entries and shrinks99→90
JIT instructions without a timing study. Neither experiment adds a new
scheduler-policy algorithm, general asynchronous shared-state compatibility
proof, agent-evolution episode or joint semantic state/effect rollback claim.
The corrected triple stays ready for the next normal arrival switch.

Cleanup already pushed in `cb84b9dac`:3,831 completed nullable-context files /
106,708,992 allocated bytes across eight owned paths retired after `d2831c0c4`;
all6,855 current-cohort-plus-repaired-root artifact references stayed
hash-identical, and ten extracted functional tables reproduced byte-for-byte.
Batch16 scratch retires after this evidence is pushed. Two reusable RT build
roots remain below3GiB.

After `fa4aaa8e0` was pushed, [retirement](../../archive/experiments/rt-live/image-intake-data/batch-16/retirement.csv) removed 38,801 completed files / 238,575,616 allocated bytes across 10 owned preparation,raw,dump and build paths. Raw directory citations above are now historical. All 6,855 canonical 2,284-cohort-plus-one-scoped-repair object/authority/final-IR references, both manifests, both execution-image pairs, exact source/executable/refusal/rollback replays and shared-mm archives remain hash-identical. [Readback checks](../../archive/experiments/rt-live/image-intake-data/batch-16/retirement-checks.csv). All retained ZIP archives passed full CRC before retirement; no live reader referenced a removed path and no foreign path was removed. Two reusable RT roots remain below3GiB.

### Batch17:20 fresh arrivals plus the repaired mutex,2,305 together

**Whole image linked in place:2,305 together (+21),74 modules, kernel/sched268;
canonical BusyBox143/1,012.** One bounded32-complete-offer cut emits20 fresh
entries;the independently repaired `mutex_spin_on_owner` ready triple adds
one more. All21 actually link with the preceding2,284 in the same running
guest;there are no live-load refusals. This is not a whole-image compiler or
admission batch, and the repair adds no new WK verifier admission.
[Functions](../../archive/experiments/rt-live/image-intake-data/batch-17/functions.csv),
[modules](../../archive/experiments/rt-live/image-intake-data/batch-17/modules.csv),
[offers](../../archive/experiments/rt-live/image-intake-data/batch-17/offer-receipts.csv).

Twelve preparation refusals remain explicit: eight DMA tracing entries need
native argument-register lowering (six to eight formals);`dma_vmap_noncontiguous`
refuses its emitted native result contract;`rcu_spawn_core_kthreads` refuses
physical-result-register lowering;`rcu_softirq_qs` and `rcutree_report_cpu_dead`
retain executable-operand/poison-control dependency stops. None is substituted
with a placeholder, hidden by bytecode rewriting or given execution credit.
[Exact preparation diagnostics](../../archive/experiments/rt-live/image-intake-data/batch-17/preparation.csv),
[candidate outcomes](../../archive/experiments/rt-live/image-intake-data/batch-17/candidates.csv).

Separate native,normal switch and forced rollback KVM guests all export checked
receipts. Both switched arms admit/link/restore2,305 through19 journals,zero
controller errors;154,258 actual entry-byte checks match. Native has two
complete BusyBox output blocks,normal279 (two at full cohort),forced281
(zero at full cohort). Every complete body equals the separately booted native
body. The forced arm has an incomplete384-byte tail and `workload_ok=false`;
it receives binding restoration credit,not complete workload or semantic
state/effect rollback credit.
[Arms](../../archive/experiments/rt-live/image-intake-data/batch-17/arms.csv),
[progress](../../archive/experiments/rt-live/image-intake-data/batch-17/progress.csv),
[entry checks](../../archive/experiments/rt-live/image-intake-data/batch-17/entry-byte-parts.csv),
[workload](../../archive/experiments/rt-live/image-intake-data/batch-17/workload.csv).

The existing automatic removable sampler records368,634 instrumented spans:
53,404 native,167,661 normal,147,569 forced. Fifteen of16 selected functions
have actual timing rows. Normal per-function/version median deltas are
-10..+490ns;the upper row is `update_curr_fair` version1,216 compiled/two
native samples,median1860/1370ns,p9974552ns,maximum155003ns. These unpaired,
state-dependent instrumented body/callee spans do not isolate binding overhead
or establish a causal compiler gain. Empty rows,exclusions and recursion
misses remain explicit. No new targeted timing study is run. All21 additions,
including the repaired mutex in this combined run,are individually unsampled;
the previous scoped8,966-entry mutex result is historical,not a hit count for
this cohort. [Costs](../../archive/experiments/rt-live/image-intake-data/batch-17/sampled-costs.csv),
[attachments](../../archive/experiments/rt-live/image-intake-data/batch-17/sampled-attachments.csv),
[exclusions](../../archive/experiments/rt-live/image-intake-data/batch-17/sampled-exclusions.csv),
[misses](../../archive/experiments/rt-live/image-intake-data/batch-17/sampled-misses.csv).

The automatic scalar comparison has453 common input observations for
`fault_in_kernel_space` (normal131/99,forced130/93),zero mismatches. The other
2,304 individual source/effect differentials are unknown;aggregate BusyBox
output equality is not their semantic proof.
[Differentials](../../archive/experiments/rt-live/image-intake-data/batch-17/sampled-differentials.csv).
Static inspection preserves21 roots,8,530 instruction rows and four aligned
native caller edges,including one-hop boundaries/tail forwarders. These are
actual machine-code dumps,not a transitive closure or execution trace.
[Instructions](../../archive/experiments/rt-live/image-intake-data/batch-17/instructions.csv),
[counts](../../archive/experiments/rt-live/image-intake-data/batch-17/code-counts.csv),
[callers](../../archive/experiments/rt-live/image-intake-data/batch-17/native-callers.csv).

All6,915 canonical object/authority/final-IR references in the current manifest
are retained outside prunable build leaves. The repaired ready triple also
remains at its original canonical location. Exact source/executable replays
and compact actual controller/refusal/rollback receipts pass CRC readback.
[Archives](../../archive/experiments/rt-live/image-intake-data/batch-17/input-archives.csv),
[receipts](../../archive/experiments/rt-live/image-intake-data/batch-17/retained-receipts.csv).
Raw: `results/rt-image-intake-20261017-01/batch-17/{native,compiled,failure}/`.
All three use4 CPUs/2GiB,TSC before/after and the actual existing runtime358
image. [Image hashes and Linux versions](../../archive/experiments/rt-live/image-intake-data/batch-17/images.csv)
identify execution,not a later repository kernel gitlink. LLVM18.1.3,L1
extensions,inherited2,048-subprogram ceiling and1,000,000 processed-instruction
limit remain. No kernel,verifier semantics,JIT,budget,KOperation or ordinary
selector changes.

Per-process progress is the independent [task-owned lease experiment](shared-mm/lease-analysis.md)
pushed in `770aa7d72`:45 final functional/18 lifecycle checks,four observed
compiled calls;fork child executes after creator exit/all producer views close,
its graph ID retires while peer stays live,and the peer manipulates the creator
VMA afterward. ENOENT is required for disappearance;this does not establish
physical code-page reclamation timing. No new stateful scheduler algorithm,
IRQ/kernel-worker propagation,general mixed-state proof or joint effect rollback
claim. The three fixed headline categories remain distinct.

Cleanup already pushed in `0224cd747`:230 completed lease-test files /
15,360,000 allocated bytes across four owned build/raw paths;all6,855 then-current
canonical references and four exact replay archives stayed hash-identical,and
seven functional tables reproduced byte-for-byte. Batch17 completed scratch
retires only after this evidence is pushed. Two reusable RT roots stay below3GiB.

After `e69c2094c` was pushed, [retirement](../../archive/experiments/rt-live/image-intake-data/batch-17/retirement.csv) removed 38,660 completed files / 232,026,112 allocated bytes across 10 owned preparation,raw,dump and build paths. Raw directory citations above are now historical. All 6,918 canonical 2,305-cohort-plus-one-scoped-repair object/authority/final-IR references, both manifests, both execution-image pairs, exact source/executable/refusal/rollback replays and shared-mm archives remain hash-identical. [Readback checks](../../archive/experiments/rt-live/image-intake-data/batch-17/retirement-checks.csv). All retained ZIP archives passed full CRC before retirement; no live reader referenced a removed path and no foreign path was removed. Two reusable RT roots remain below3GiB.

### Batch18:26 arrivals,2,331 linked together

**Whole image linked in place:2,331 together (+26),75 modules,kernel/sched268;
canonical BusyBox144/1,012.** The additional canonical member is
`clockevents_program_event`. This is one bounded32-complete-offer preparation
cut from completed WK verdicts,not a whole-image compiler/admission run.
Twenty-eight emit and26 actually link alongside the preceding2,305.
[Functions](../../archive/experiments/rt-live/image-intake-data/batch-18/functions.csv),
[modules](../../archive/experiments/rt-live/image-intake-data/batch-18/modules.csv),
[offers](../../archive/experiments/rt-live/image-intake-data/batch-18/offer-receipts.csv).

Four preparation refusals retain their real entry constraints:two
`__initstub__kmod_syscall_common` trace-init bodies and `init_timer_cpus` are
outside live core text;`exit_to_user_mode_loop` has no entry trace site.
No freed initialization text is made eligible and no per-function entry patch
is invented. [Preparation](../../archive/experiments/rt-live/image-intake-data/batch-18/preparation.csv),
[candidates](../../archive/experiments/rt-live/image-intake-data/batch-18/candidates.csv).

Two emitted bodies refuse real load in both copies/both switched arms (eight
raw refusal rows). `unwind_deferred_request` refuses actual BTF41179,
`bpf_ebpfos_kop_percpu_area_regstore32`,because that existing operation is not
registered as a KOperation in this execution image. Its name is read from the
actual ELF BTF through the retained SDK libbpf after the host lacks bpftool.
`unwind_user_next_common` refuses a sleepable global called in a non-sleepable
program,after three processed instructions. Both keep native fallbacks.
No new KOperation,registration workaround,context relaxation or verifier-budget
increase is introduced. [Load causes](../../archive/experiments/rt-live/image-intake-data/batch-18/live-load-causes.csv),
[raw-log extract](../../archive/experiments/rt-live/image-intake-data/batch-18/load-refusals.csv),
[actual refused binding](../../archive/experiments/rt-live/image-intake-data/batch-18/refused-binding.csv).

Separate native,normal switch and forced rollback KVM boots export checked
receipts. Both switched arms admit/link/restore2,331 through20 journals,zero
controller errors;168,468 actual entry-byte checks match. Native has two complete
BusyBox output blocks,normal314 (two at full cohort),forced306 (zero at full
cohort). Every complete body equals the separate native body. The forced
arm's incomplete26-byte tail and `workload_ok=false` remain explicit:binding
restoration receives credit,not complete workload or semantic effect rollback.
[Arms](../../archive/experiments/rt-live/image-intake-data/batch-18/arms.csv),
[progress](../../archive/experiments/rt-live/image-intake-data/batch-18/progress.csv),
[byte checks](../../archive/experiments/rt-live/image-intake-data/batch-18/entry-byte-parts.csv),
[workload](../../archive/experiments/rt-live/image-intake-data/batch-18/workload.csv).

The existing automatic removable sampler records370,556 instrumented spans:
53,972 native,168,134 normal,148,450 forced. Fifteen of16 selected functions
have timing samples. Normal per-function/version median deltas are -10..+985ns;
the upper row is `update_curr_fair` version1,254 compiled/two native samples,
median1780/795ns,p9928960ns,maximum116793ns. These unpaired,state-dependent
instrumented body/callee spans do not isolate binding overhead or establish a
causal gain. Empty rows,exclusions and recursion misses remain in the extracts.
No new targeted timing study is run. All26 additions are individually unsampled
and have unknown hit/cost counts. [Costs](../../archive/experiments/rt-live/image-intake-data/batch-18/sampled-costs.csv),
[attachments](../../archive/experiments/rt-live/image-intake-data/batch-18/sampled-attachments.csv),
[exclusions](../../archive/experiments/rt-live/image-intake-data/batch-18/sampled-exclusions.csv),
[misses](../../archive/experiments/rt-live/image-intake-data/batch-18/sampled-misses.csv).

There are433 common scalar-input observations for `fault_in_kernel_space`
(normal131/99,forced107/96),zero mismatches;the other2,330 individual
source/effect differentials remain unknown. Aggregate workload equality does
not establish their semantic compatibility.
[Differentials](../../archive/experiments/rt-live/image-intake-data/batch-18/sampled-differentials.csv).
Static inspection preserves26 roots,16,513 instruction rows and66 aligned
native caller edges,including one-hop boundaries/tail forwarders. These are
actual code dumps,not a complete transitive closure or execution trace.
[Instructions](../../archive/experiments/rt-live/image-intake-data/batch-18/instructions-parts.csv),
[counts](../../archive/experiments/rt-live/image-intake-data/batch-18/code-counts.csv),
[callers](../../archive/experiments/rt-live/image-intake-data/batch-18/native-callers.csv).

All6,993 canonical object/authority/final-IR references are retained outside
prunable build leaves. Exact source/executable replays and actual compact
load/refusal/controller/rollback receipts pass full CRC readback.
[Archives](../../archive/experiments/rt-live/image-intake-data/batch-18/input-archives.csv),
[receipts](../../archive/experiments/rt-live/image-intake-data/batch-18/retained-receipts.csv).
Raw: `results/rt-image-intake-20261017-01/batch-18/{native,compiled,failure}/`.
All three use4 CPUs/2GiB,TSC before/after and the same actual runtime358 image.
[Image hashes and Linux versions](../../archive/experiments/rt-live/image-intake-data/batch-18/images.csv) identify
execution,not the repository's later kernel gitlink. LLVM18.1.3,L1 extensions,
inherited2,048-subprogram ceiling and1,000,000 processed-instruction limit stay
unchanged. No kernel,verifier semantics,JIT,budget,KOperation or ordinary-call
selector changes.

Per-process progress is separately pushed in `63e746749`:
[the metadata-driven two-export memory component](shared-mm/component-analysis.md)
loads mmap+munmap in four immutable views/eight bodies per compiled guest.
Three component KVM guests pass45 functional/36 lifecycle checks,eight actual
compiled calls,and eight invalid-second-export refusals after valid first
input. Both graphs survive creator exit/fork inheritance and retire while the
peer pair remains live. Three fresh single-export regressions pass45/18/four
calls;seven historical tables remain byte-identical. No timings,unique source
coverage,sleeping-frame proof,kernel-worker/IRQ propagation,stateful scheduler
algorithm or joint layout/effect rollback claim. The fixed headline categories
remain distinct.

Cleanup already pushed in `2e60fef52`:276 completed component files /15,597,568
allocated bytes across four owned build/raw paths;all6,918 then-current
canonical references and two exact six-guest archives stayed hash-identical.
Fifteen component/single-export tables reproduce byte-for-byte. Batch18 completed
scratch retires only after this evidence is pushed;two reusable RT roots remain
below3GiB.

After `cd3a46f25` was pushed, [retirement](../../archive/experiments/rt-live/image-intake-data/batch-18/retirement.csv) removed 39,624 completed files / 241,045,504 allocated bytes across 10 owned preparation,raw,dump and build paths. Raw directory citations above are now historical. All 6,996 canonical 2,331-cohort-plus-one-scoped-repair object/authority/final-IR references, both manifests, both execution-image pairs, exact source/executable/refusal/rollback replays and shared-mm archives remain hash-identical. [Readback checks](../../archive/experiments/rt-live/image-intake-data/batch-18/retirement-checks.csv). All retained ZIP archives passed full CRC before retirement; no live reader referenced a removed path and no foreign path was removed. Two reusable RT roots remain below3GiB.

### Batch19:three arrivals,2,334 linked together

**Whole image linked in place:2,334 together (+3),75 modules,
kernel/sched268;canonical BusyBox144/1,012.** A bounded19-complete-offer
cut from WK's published receipts produces three live-entry candidates:
`cpu_stop_park`,`cpu_stop_should_run` and `cpus_peek_for_pending_ipi`.
All three link at the next switch point alongside the preceding2,331.
This is not a whole-image compiler/admission batch.
[Functions](../../archive/experiments/rt-live/image-intake-data/batch-19/functions.csv),
[modules](../../archive/experiments/rt-live/image-intake-data/batch-19/modules.csv),
[actual offers](../../archive/experiments/rt-live/image-intake-data/batch-19/offer-receipts.csv).

Sixteen preparations refuse:14 lack an entry trace site,one is outside live
core text,and `__trace_event_discard_commit` retains its exact closure-selection
`native_entry_abi/logical_argument_layout` refusal. No freed-init publication,
per-function entry patch,type relaxation or placeholder is used. All three
emitted arrivals pass actual load;no new live-load refusal is introduced.
[Preparation](../../archive/experiments/rt-live/image-intake-data/batch-19/preparation.csv),
[candidates](../../archive/experiments/rt-live/image-intake-data/batch-19/candidates.csv).

Separate native,normal-switch and forced-rollback KVM guests complete their
receipt exports. Both switched arms admit/link/restore2,334 through
20 journals with zero errors;168,654
entry-byte checks match. Complete BusyBox bodies equal the separate native
body:normal324 (full cohort
2),forced326
(full cohort0),native
2. The forced tail has
426 bytes and workload_ok=
False;binding restoration is separate from full
workload completion or semantic effect rollback.
[Arms](../../archive/experiments/rt-live/image-intake-data/batch-19/arms.csv),
[progress](../../archive/experiments/rt-live/image-intake-data/batch-19/progress.csv),
[byte checks](../../archive/experiments/rt-live/image-intake-data/batch-19/entry-byte-parts.csv),
[workload](../../archive/experiments/rt-live/image-intake-data/batch-19/workload.csv).

The existing automatic removable sampler records367,938 instrumented
body/callee spans across15 functions:native
53015,normal
169119,forced
145804. Normal per-function/version median
deltas span-10..+1580ns;the upper row is
`update_curr_fair` version2,
2 compiled/2 native samples,
median3060.0/1480.0ns,
p993350ns,max3350ns. These are unpaired,
state-dependent instrumented spans,not isolated binding overhead or a causal
speed comparison. Empty rows,exclusions and recursion misses remain visible.
No targeted timing study runs. All three additions are individually unsampled;
their hit counts and per-call costs remain unknown.
[Costs](../../archive/experiments/rt-live/image-intake-data/batch-19/sampled-costs.csv),
[attachments](../../archive/experiments/rt-live/image-intake-data/batch-19/sampled-attachments.csv),
[exclusions](../../archive/experiments/rt-live/image-intake-data/batch-19/sampled-exclusions.csv),
[misses](../../archive/experiments/rt-live/image-intake-data/batch-19/sampled-misses.csv).

There are430 common scalar-input observations across
1 function(s),zero mismatches. Other2,333
individual source/effect differentials remain unknown. Aggregate workload
equality is not a proof for those bodies.
[Differentials](../../archive/experiments/rt-live/image-intake-data/batch-19/sampled-differentials.csv).
Static inspection retains3 new roots,652 instruction rows
and0 aligned native caller edges,including retained boundaries and
tail forwarders. These actual dumps are not complete transitive closure or
an execution trace. [Instructions](../../archive/experiments/rt-live/image-intake-data/batch-19/instructions.csv),
[counts](../../archive/experiments/rt-live/image-intake-data/batch-19/code-counts.csv),
[callers](../../archive/experiments/rt-live/image-intake-data/batch-19/native-callers.csv).

All7,002 canonical object/authority/final-IR references remain outside
prunable build leaves. Exact frozen sources/executables and compact actual
controller/rollback receipts pass full CRC readback.
[Archives](../../archive/experiments/rt-live/image-intake-data/batch-19/input-archives.csv),
[receipts](../../archive/experiments/rt-live/image-intake-data/batch-19/retained-receipts.csv).
Raw: `results/rt-image-intake-20261017-01/batch-19/{native,compiled,failure}/`.
All three use4 vCPUs/2GiB,TSC before/after and the actual retained runtime358
image. [Image hashes and Linux versions](../../archive/experiments/rt-live/image-intake-data/batch-19/images.csv)
identify execution,not the later repository kernel gitlink. LLVM18.1.3,
existing L1 extensions,the inherited2,048-subprogram ceiling and1,000,000
processed-instruction budget remain. No kernel,verifier,JIT,KOperation or
ordinary-call selector change;no upstream-stock whole-kernel claim.

Per-process step `1e3fad54b` is independently pushed:
[live two-export memory-component switches](shared-mm/switch-analysis.md).
Three native/compiled guests pass972 checks,248 expected/actual compiled
mmap/munmap calls,18 concurrent claim/transfer rounds,24 refused selections
followed immediately by both exports,and eight partial-export construction
refusals. Sixteen graph instances retire. Fresh single-export regression
passes972 checks/137 observed calls/eight retirements;ten historical conflict
tables remain byte-identical. All16 executable section records are unchanged,
with no per-call additions or new timing. Source hint policies over native
allocator/locking remain;stateful scheduler algorithms,workers/IRQ and general
shared-state proofs remain open. PoC5 joint effects recovery is separate.

Cleanup `bb3003545` retired381 completed component files/9,302,016 allocated
bytes across three owned paths after `1e3fad54b` was pushed. All7,005
baseline/repair/active-arrival canonical references stayed hash-identical;
21 functional tables reproduce from six-guest compact observations. Batch19
completed scratch retires after this evidence is pushed;two reusable RT
roots remain below3GiB.

After `ac52ee492` was pushed, [retirement](../../archive/experiments/rt-live/image-intake-data/batch-19/retirement.csv) removed 38,499 completed files / 236,224,512 allocated bytes across 10 owned preparation,raw,dump and build paths. Raw directory citations above are now historical. All 7,005 canonical 2,334-cohort-plus-one-scoped-repair object/authority/final-IR references, both manifests, both execution-image pairs, exact source/executable/refusal/rollback replays and shared-mm archives remain hash-identical. [Readback checks](../../archive/experiments/rt-live/image-intake-data/batch-19/retirement-checks.csv). All retained ZIP archives passed full CRC before retirement; no live reader referenced a removed path and no foreign path was removed. Two reusable RT roots remain below3GiB.

### Batch20:bounded BPF arrivals

**Whole image linked in place:2,336 together (+2),75 modules,
kernel/sched268;canonical BusyBox144/1,012.** The next bounded cut of12
fresh complete offers emits `bpf_map_put_with_uref` and `bpf_user_rnd_u32`.
2 arrivals link at the next switch point;the prior2,334 remain active.
The ten actual preparation refusals remain:two absent trace sites,one emitted
native-contract argument and seven source/logical/register ABI failures. These
are original failures,not missing verifier receipts or skipped offers. This is
not a whole-image compiler/admission batch.
[Functions](../../archive/experiments/rt-live/image-intake-data/batch-20/functions.csv),
[preparation](../../archive/experiments/rt-live/image-intake-data/batch-20/preparation.csv),
[actual offers](../../archive/experiments/rt-live/image-intake-data/batch-20/offer-receipts.csv).

Separate native,normal-switch and forced-rollback KVM boots complete their
exports. Both switched arms restore2,336 through20
journals with zero errors;168,692 entry-byte checks match.
Complete BusyBox bodies match separately booted native:normal
325 (full cohort2),
forced328 (full cohort0),
native2. The forced tail is
180 bytes and workload_ok=
False;it earns no complete-workload credit.
Binding restoration does not undo published effects;PoC5 is measured separately.
[Arms](../../archive/experiments/rt-live/image-intake-data/batch-20/arms.csv),
[journal parts](../../archive/experiments/rt-live/image-intake-data/batch-20/journals-parts.csv),
[byte checks](../../archive/experiments/rt-live/image-intake-data/batch-20/entry-byte-parts.csv),
[workload](../../archive/experiments/rt-live/image-intake-data/batch-20/workload.csv).

The existing automatic removable sampler records375,687 instrumented
body/callee spans across15 functions. Normal per-function/version
median deltas span0..+470ns;the upper row is `cputime_adjust`
version1,8192 compiled/453
native samples,median910.0/440ns,
p995030ns,max157113ns. These are unpaired,
state-dependent instrumented spans,not isolated binding cost or causal speed
comparisons. No targeted timing study runs;all new arrivals remain individually
unsampled,with unknown hit counts and per-call cost. Empty rows,attachment
exclusions and recursion misses remain visible.
[Costs](../../archive/experiments/rt-live/image-intake-data/batch-20/sampled-costs.csv),
[attachments](../../archive/experiments/rt-live/image-intake-data/batch-20/sampled-attachments.csv),
[exclusions](../../archive/experiments/rt-live/image-intake-data/batch-20/sampled-exclusions.csv),
[misses](../../archive/experiments/rt-live/image-intake-data/batch-20/sampled-misses.csv).

521 common scalar-input observations match across1
function(s),zero mismatches. Other2,335 individual source/effect
differentials remain unknown;aggregate workload equality is not their proof.
Static inspection retains2 new roots,679 instruction rows and
7 aligned native caller edges. These dumps are not complete transitive
closure or an execution trace.
[Differentials](../../archive/experiments/rt-live/image-intake-data/batch-20/sampled-differentials.csv),
[instructions](../../archive/experiments/rt-live/image-intake-data/batch-20/instructions.csv),
[counts](../../archive/experiments/rt-live/image-intake-data/batch-20/code-counts.csv),
[callers](../../archive/experiments/rt-live/image-intake-data/batch-20/native-callers.csv).

Exact frozen sources,authority,final triples,executables and controller/rollback
receipts pass full archive CRC readback. Canonical triples remain outside
prunable build leaves. The three guests use4 vCPUs/2GiB,TSC readback and the
actual retained runtime358 image,identified separately from the later gitlink.
LLVM18.1.3 and existing L1 extensions/inherited2,048-subprogram and1,000,000
processed-instruction limits remain. No kernel,verifier,JIT,budget,KOperation or
ordinary-call selector change;no upstream-stock whole-kernel claim.
[Archives](../../archive/experiments/rt-live/image-intake-data/batch-20/input-archives.csv),
[receipts](../../archive/experiments/rt-live/image-intake-data/batch-20/retained-receipts.csv),
[execution identities](../../archive/experiments/rt-live/image-intake-data/batch-20/images.csv).

Per-process PoC5 `0440b5070` independently adds the generic cold effect/result
handoff. Separate native/compiled KVM boots preserve exact AuvBC in32 protected
alias-graph cancellations;32 deliberately unsafe absent-result replays duplicate
BC. The source inverse consumes persistent receipts through EINVAL/ERANGE/EBADF,
with native owner and supplied lifetime/alias obligations. All33 prior regression
tables pass;four BPF sections exact,no new timing. Stateful scheduler algorithms,
worker/IRQ propagation and general compatibility inference remain open.
[Effect/result evidence](../pp-process-versions/effect-commit-analysis.md).

Cleanup `bb5359a96` removed3,700 completed PP files/417,132,544 allocated bytes
after the effect step pushed;38 CSVs reproduce and7,005 prior canonical reference
records stay hash-identical. Batch20 scratch retires after this evidence pushes;
two reusable RT roots remain below3GiB each.
Raw:`results/rt-image-intake-20261017-01/batch-20/{native,compiled,failure}/`.

After `1e2f0baaf` was pushed, [retirement](../../archive/experiments/rt-live/image-intake-data/batch-20/retirement.csv) removed 38,123 completed files/222,937,088 allocated bytes across 10 owned preparation,raw,dump and build paths. Inventory was persisted before deletion and each completion retained. Raw directory citations above are now historical. All 7,011 canonical cohort-plus-one-repair object/authority/final-IR references,current/previous/ready manifests,runtime quarantine,both execution-image pairs,source/executable/refusal/rollback archives and per-process replays remain hash-identical. [Readback checks](../../archive/experiments/rt-live/image-intake-data/batch-20/retirement-checks.csv). All retained ZIPs passed full CRC before retirement;no live reader or foreign path was removed. Two reusable RT roots remain below3GiB.

### Batch21:next independent BPF arrival

**Whole image linked in place:2,337 together (+1),75 modules,
kernel/sched268;canonical BusyBox144/1,012.** The next bounded cut of two
fresh complete offers emits `bpf_get_current_pid_tgid`.
1 arrival links at the next switch point;the prior2,336 remain active.
`set_task_work_schedule_callback_state` retains its actual
source-prototype-layout refusal. No per-function entry setup,ABI relaxation or
new boundary is added. This is not a whole-image compiler/admission batch.
[Functions](../../archive/experiments/rt-live/image-intake-data/batch-21/functions.csv),
[preparation](../../archive/experiments/rt-live/image-intake-data/batch-21/preparation.csv),
[actual offers](../../archive/experiments/rt-live/image-intake-data/batch-21/offer-receipts.csv).

Separate native,normal-switch and forced-rollback KVM boots complete their
exports. Both switched arms restore2,337 through20
journals with zero errors;168,714 entry-byte checks match.
Complete BusyBox bodies match separately booted native:normal
327 (full cohort2),
forced311 (full cohort0),
native2. The forced tail is
200 bytes and workload_ok=
False;it earns no complete-workload credit.
Binding restoration does not undo published effects;PoC5 is measured separately.
[Arms](../../archive/experiments/rt-live/image-intake-data/batch-21/arms.csv),
[journal parts](../../archive/experiments/rt-live/image-intake-data/batch-21/journals-parts.csv),
[byte checks](../../archive/experiments/rt-live/image-intake-data/batch-21/entry-byte-parts.csv),
[workload](../../archive/experiments/rt-live/image-intake-data/batch-21/workload.csv).

The existing automatic removable sampler selects four functions for this
single-arrival batch (previous batch16),reducing receipt volume without changing
its implementation or verification. It records138,874 instrumented
body/callee spans across4 functions. Normal per-function/version
median deltas span0..+10ns;the upper row is `_raw_spin_lock`
version2,6873 compiled/5385
native samples,median40/30ns,
p99590ns,max31681ns. These are unpaired,
state-dependent instrumented spans,not isolated binding cost or causal speed
comparisons. No targeted timing study runs;all new arrivals remain individually
unsampled,with unknown hit counts and per-call cost. Empty rows,attachment
exclusions and recursion misses remain visible.
[Costs](../../archive/experiments/rt-live/image-intake-data/batch-21/sampled-costs.csv),
[attachments](../../archive/experiments/rt-live/image-intake-data/batch-21/sampled-attachments.csv),
[exclusions](../../archive/experiments/rt-live/image-intake-data/batch-21/sampled-exclusions.csv),
[misses](../../archive/experiments/rt-live/image-intake-data/batch-21/sampled-misses.csv).

All four selected lock paths have scalar_eligible=false. No common scalar-input
comparison is possible in this batch;all2,337 individual source/effect
differentials remain unknown. Aggregate workload equality is not their proof,
and the changed sample scope cannot support a speed comparison with Batch20.
Static inspection retains1 new roots,45 instruction rows and
0 aligned native caller edges. These dumps are not complete transitive
closure or an execution trace.
[Differentials](../../archive/experiments/rt-live/image-intake-data/batch-21/sampled-differentials.csv),
[instructions](../../archive/experiments/rt-live/image-intake-data/batch-21/instructions.csv),
[counts](../../archive/experiments/rt-live/image-intake-data/batch-21/code-counts.csv),
[callers](../../archive/experiments/rt-live/image-intake-data/batch-21/native-callers.csv).
The actual new root is21 JIT instructions/72B versus12 native/52B.
The net nine extra instructions are two landing/scaffolding instructions,
three frame instructions,four callee-save push/pops,and one result move minus
one shared return. The current-task access is the same GS load;there is no
boundary call in this final root. The redundant pre-load bytecode guard is
absent from final machine code. No hot instruction is removed in this cold
ledger step. [Exact offset attribution](../../archive/experiments/rt-live/image-intake-data/batch-21/instruction-attribution.csv).

Exact frozen sources,authority,final triples,executables and controller/rollback
receipts pass full archive CRC readback. Canonical triples remain outside
prunable build leaves. The three guests use4 vCPUs/2GiB,TSC readback and the
actual retained runtime358 image,identified separately from the later gitlink.
LLVM18.1.3 and existing L1 extensions/inherited2,048-subprogram and1,000,000
processed-instruction limits remain. No kernel,verifier,JIT,budget,KOperation or
ordinary-call selector change;no upstream-stock whole-kernel claim.
[Archives](../../archive/experiments/rt-live/image-intake-data/batch-21/input-archives.csv),
[receipts](../../archive/experiments/rt-live/image-intake-data/batch-21/retained-receipts.csv),
[execution identities](../../archive/experiments/rt-live/image-intake-data/batch-21/images.csv).

Per-process PoC5 `4d02167a0` independently appends results and a completed
prefix together in one cold cancellation-disabled interval.32 protected cases
preserve AuvBC;32 deliberately split result/prefix controls retain both results
but prefix1,then an unsafe retry duplicates C. All38 earlier regression tables
pass;four policy sections unchanged,no new PP timing. Native source leases and
inverse semantics remain supplied;stateful scheduler algorithms,worker/IRQ
closure and automatic compatibility inference remain open.
[Effect-prefix evidence](../pp-process-versions/effect-prefix-analysis.md).

Cleanup for that pushed PP step reproduces43 CSVs before retiring completed
scratch. The preceding global cleanup `5bf0173bf` removed38,123 files/
222,937,088 allocated bytes while7,011 references remained exact. Batch21
scratch retires after this publication;two reusable RT roots remain below3GiB.

Raw:`results/rt-image-intake-20261017-01/batch-21/{native,compiled,failure}/`.

After `3a036088f` was pushed, [retirement](../../archive/experiments/rt-live/image-intake-data/batch-21/retirement.csv) removed 37,729 completed files/211,193,856 allocated bytes across 10 owned preparation,raw,dump and build paths. Inventory was persisted before deletion and each completion retained. Raw directory citations above are now historical. All 7,014 canonical cohort-plus-one-repair object/authority/final-IR references,current/previous/ready manifests,runtime quarantine,both execution-image pairs,source/executable/refusal/rollback archives and per-process replays remain hash-identical. [Readback checks](../../archive/experiments/rt-live/image-intake-data/batch-21/retirement-checks.csv). All retained ZIPs passed full CRC before retirement;no live reader or foreign path was removed. Two reusable RT roots remain below3GiB.

### Batch22:next independently prepared BPF counter arrival

**Whole image linked in place:2,338 together (+1),75 modules,
kernel/sched268;canonical BusyBox144/1,012.** A bounded cut of four fresh
complete offers emits `bpf_map_sum_elem_count`;1 newly links at the next
switch point,retaining all2,337 prior bindings. Three preparation refusals remain:
`bpf_enable_instrumentation.9758` lacks source/native entry identity;
`bpf_iter_get_info` has logical-result-layout mismatch;`bpf_link_is_iter` needs
register ABI lowering and retains its source-prototype-layout refusal. No entry
identity,physical ABI or return layout is guessed. No whole-image
compiler/admission batch or per-function entry setup is used.
[Functions](../../archive/experiments/rt-live/image-intake-data/batch-22/functions.csv),
[preparation](../../archive/experiments/rt-live/image-intake-data/batch-22/preparation.csv),
[offers](../../archive/experiments/rt-live/image-intake-data/batch-22/offer-receipts.csv).

Separate native,normal-switch and forced-rollback KVM boots complete their
exports. Both switched arms restore2,338 entries through
20 quiescent journals,with zero errors and
168,730 matching entry-byte checks. Normal
307 complete BusyBox bodies and forced
316 complete bodies match the separate native
run's2;full-cohort normal bodies
2,forced
0. Forced tail
160 bytes and workload_ok=
False earn no complete-body credit. Binding rollback
preserves previously published effects rather than reversing them.
[Arms](../../archive/experiments/rt-live/image-intake-data/batch-22/arms.csv),
[journals](../../archive/experiments/rt-live/image-intake-data/batch-22/journals-parts.csv),
[entry checks](../../archive/experiments/rt-live/image-intake-data/batch-22/entry-byte-parts.csv),
[workload](../../archive/experiments/rt-live/image-intake-data/batch-22/workload.csv).

The unchanged removable automatic sampler selects four existing functions;
it records140,390 instrumented body/callee spans across4 names.
Normal per-function/version median deltas span0..+10ns. The upper row is
`_raw_spin_lock` version2,
6596 compiled/5217 native samples,
median40.0/30ns,
p99550ns,max94552ns. These unpaired,state-dependent
instrumented intervals do not isolate binding overhead or support a causal
speed comparison. No new targeted timing study runs;the arrival's hit count,
per-call cost and individual differential remain unknown. Attach exclusions,
empty sample rows and recursion misses remain visible.
[Sample distributions](../../archive/experiments/rt-live/image-intake-data/batch-22/sampled-costs.csv),
[attachments](../../archive/experiments/rt-live/image-intake-data/batch-22/sampled-attachments.csv),
[exclusions](../../archive/experiments/rt-live/image-intake-data/batch-22/sampled-exclusions.csv),
[misses](../../archive/experiments/rt-live/image-intake-data/batch-22/sampled-misses.csv).

The automatic scalar-input differential has0 common observations across
0 eligible names and zero observed mismatches. Individual
source/effect differentials for2,338 other names remain unknown;
aggregate BusyBox equality is not their proof. Static inspection retains
1 new roots,178 instruction rows and0 aligned native
caller edges,with actual native/JIT code and KOperation payload attribution.
The actual root has78 JIT instructions/296B versus30 native/102B;two checked
read helpers each add20 static instructions/65B. Static code extents are not
per-call dynamic instruction counts. No hot instruction is removed. These
dumps do not establish the full transitive call path or actual per-member execution.
[Differentials](../../archive/experiments/rt-live/image-intake-data/batch-22/sampled-differentials.csv),
[machine instructions](../../archive/experiments/rt-live/image-intake-data/batch-22/instructions.csv),
[code counts](../../archive/experiments/rt-live/image-intake-data/batch-22/code-counts.csv),
[callers](../../archive/experiments/rt-live/image-intake-data/batch-22/native-callers.csv).

[Exact source/executable archives](../../archive/experiments/rt-live/image-intake-data/batch-22/input-archives.csv)
and[controller/refusal receipts](../../archive/experiments/rt-live/image-intake-data/batch-22/retained-receipts.csv)
pass full CRC readback. Canonical object/authority/final-IR triples remain outside
prunable build leaves. All three guests use4 vCPUs/2GiB and the retained
runtime358 image,with TSC read back before/after;native Linux boots separately.
[Actual image hashes/versions](../../archive/experiments/rt-live/image-intake-data/batch-22/images.csv) identify
execution independently of the later kernel gitlink. LLVM18.1.3,existing L1
extensions,inherited2,048-subprogram ceiling and1,000,000 processed-instruction
limit remain unchanged. No kernel,verifier,JIT,budget,KOperation or ordinary
call-selector change;no upstream-stock whole-kernel claim.

Per-process work committed independently in `20b30ea94`:six abrupt-death
native/compiled KVM guests pass84 functional/72 graph checks and12 exact calls.
Creator roots retire after actual SIGKILL while shared VMAs and peer roots
remain;the peer uses/removes those VMAs before restoring native selection.
Same-source specialization and two hint algorithms remain bounded over the
original allocator,not two stateful scheduler implementations or general
compatibility inference. Fresh exec regression51/44/nine calls;all16 selected
body sections exact,no new timing. Sleeping selected frames remain open.
[Per-process evidence](shared-mm/death-analysis.md).

Cleanup `fb70427f0` removed1,521 completed owned files/74,866,688 allocated bytes
after the per-process evidence push;18 functional CSVs reproduce and7,014 prior
canonical references stay exact. This global batch's completed scratch retires
after its own evidence push;two reusable RT roots stay below3GiB.

Raw:`results/rt-image-intake-20261017-01/batch-22/{native,compiled,failure}/`.

After `c72edcb48` was pushed, [retirement](../../archive/experiments/rt-live/image-intake-data/batch-22/retirement.csv) removed 37,815 completed files/212,193,280 allocated bytes across 10 owned preparation,raw,dump and build paths. Inventory was persisted before deletion and each completion retained. Raw directory citations above are now historical. All 7,017 canonical cohort-plus-one-repair object/authority/final-IR references,current/previous/ready manifests,runtime quarantine,both execution-image pairs,source/executable/refusal/rollback archives and per-process replays remain hash-identical. [Readback checks](../../archive/experiments/rt-live/image-intake-data/batch-22/retirement-checks.csv). All retained ZIPs passed full CRC before retirement;no live reader or foreign path was removed. Two reusable RT roots remain below3GiB.

### Batch23:apply retained source cohorts through the common runtime

**Whole image linked in place:2,375 active together (+37),kernel/sched271
(+3),canonical BusyBox146/1,012 (+2).** Both switched KVM arms independently
load,link and restore this common cohort,with zero load/cold/controller errors.
All2,338 prior bindings retain. Thirty-five prepared originals come from U's
published source cohorts;one fresh WK offer and WK's checked timer artifact
complete the37 arrivals. This is a bounded35+2-source preparation and one ready
artifact,not a whole-image compiler/admission batch.
[Functions](../../archive/experiments/rt-live/image-intake-data/batch-23/functions.csv),
[modules](../../archive/experiments/rt-live/image-intake-data/batch-23/modules.csv),
[every preparation](../../archive/experiments/rt-live/image-intake-data/batch-23/preparation.csv).

Do not add this gain to the named-workstream union:36 arrivals already had separate
workstream receipts. Relative to the committed2,377-name union snapshot,only
`bpf_cpumask_any_distribute` adds a distinct name,giving2,378 across historical
cohorts. That union is not jointly active. The measured common cohort is2,375;
its scheduler count is271 rather than the historical union274.
[Explicit counting scopes](../../archive/experiments/rt-live/image-intake-data/batch-23/coverage-scopes.csv).
`bpf_cpumask_set_cpu` retains its exact
`emitted_native_contract_argument_1` refusal;its stronger argument requirement
is not erased. No per-function ABI adapter or guessed native registration is
introduced.

The generic [source-cohort intake](ondemand_intake.py) now accepts existing
retained-unit ZIP manifests plus their producer field authorities. This lets
completed workstream rules reach RT without waiting for WK to recensus those bodies.
It copies exact source units and permissions,infers no new authority or
admission,and retains ordinary preparation,verification and cold entry checks.
Local unit indices from separate cohorts are not joined as diagnostic identities.
All35 source-unit digests and paired authorities retain;missing authority,
duplicate original definitions and changed retained bytes refuse.
[Actual input controls](../../archive/experiments/rt-live/image-intake-data/batch-23/host-checks.csv).

RT's retained publication/driver pair predates U's mixed object/sized-packet
contract rule. This run recovers the exact published matching binaries from
U's pushed replay archive;it does not guess contracts or call the older pair
current. Those binaries and all actual commands are archived. All35 originals
emit and then independently admit in both runtime copies. No isolated compiler
comparison is claimed;this applies the existing rule to the common resident
set. The timer artifact is independently loaded again alongside that set.

Separate native,normal and forced-rollback KVM boots pass the shared runtime
checks. Both switched arms restore2,375 through20 quiescent journals;
**169,106 entry-byte checks match**,including decoded jumps to
actual JIT exports. Normal325 and forced
327 complete BusyBox bodies match separately
booted native Linux;normal includes2
full-cohort bodies. The injected failure's384-byte
tail receives no complete-workload credit. Restoring bindings does not undo
previous state/effects.
[Arms](../../archive/experiments/rt-live/image-intake-data/batch-23/arms.csv),
[journals](../../archive/experiments/rt-live/image-intake-data/batch-23/journals-parts.csv),
[entry checks](../../archive/experiments/rt-live/image-intake-data/batch-23/entry-byte-parts.csv),
[workload](../../archive/experiments/rt-live/image-intake-data/batch-23/workload.csv).

## Observe new entries without another timing study

The generic runner can sample new arrivals round-robin over their actual
modules,instead of repeatedly selecting old resident locks. This run observes
16 arrivals across all seven arrival modules with removable entry-only counters.
All80 native/compiled/failure attachment attempts pass. Normal compiled counters
record **1,760 activate_task calls and329 __try_to_del_timer_sync calls** at their
real Linux entries. The other14 selected functions have observed zero hits;
the other2,359 functions are unsampled in this run. No test entry invokes the
selected bodies. Counters cover their attachment window,not all future calls.
[Per-CPU/version counts](../../archive/experiments/rt-live/image-intake-data/batch-23/sampled-entry-counts.csv),
[per-function observations](../../archive/experiments/rt-live/image-intake-data/batch-23/observed-arrivals.csv),
[attachments](../../archive/experiments/rt-live/image-intake-data/batch-23/sampled-attachments.csv).

The shared reader now joins the existing counter protocol into execution_hits,
keeping observed zero distinct from unknown. A retained real scheduler receipt
reproduces979 activate_task calls plus two zero-hit functions,without a new KVM
run or invented costs. All six legacy timing CSVs from Batch22's140,390 spans
remain byte-identical. Default spacing/history sampling also retains.
[Reader regressions](../../archive/experiments/rt-live/image-intake-data/batch-23/reader-regressions.csv).

**Zero new timing samples.** The most recent timing distribution remains
Batch22:four existing lock names,normal instrumented median deltas0..+10ns,
not isolated binding overhead or a causal speed comparison. All37 arrivals'
per-call costs remain unknown. Count-only data supplies no scalar differential;
all2,375 individual source/effect differentials remain unknown,with zero
function-level matches or failures established here. Aggregate BusyBox equality
is separate evidence. Static dumps retain37 new roots,10,822 instruction rows
and44 aligned native caller edges;no hot instruction is removed and these are
not full transitive call paths.
[Differential scope](../../archive/experiments/rt-live/image-intake-data/batch-23/sampled-differentials.csv),
[code counts](../../archive/experiments/rt-live/image-intake-data/batch-23/code-counts.csv),
[instruction parts](../../archive/experiments/rt-live/image-intake-data/batch-23/instructions-parts.csv),
[caller edges](../../archive/experiments/rt-live/image-intake-data/batch-23/native-callers.csv).

## Acceptance boundary and application

[PoC route review](poc-route-review.csv) records5 and6 as **not accepted** before
the21:26 UTC deadline,without an expired-deadline claim. Aliased inverse/effect
prefix cases retain their bounded result;general queued-descendant/sleeping
closure and automatically inferred inverse/lifetime obligations remain open.
The per-process fork/exec/SIGKILL tests retain their result,but distinct hint
policies over the same native allocator do not establish two stateful scheduler
algorithms or compositional worker/IRQ compatibility. Further fixture/hint
variants stop. This batch applies retained compilation/linking mechanisms to
whole-image functions the same day;it does not close those acceptance gaps,
add a per-process/agent demonstration or credit the historical union as a new
37-name coverage gain. Native layouts/state and Linux allocation/locking remain
in use. Representation,lock order,ownership,callbacks,in-flight calls,migration
and rollback require the existing explicit obligations rather than an ABI-only
compatibility claim.

Raw:`results/rt-image-intake-20261017-01/batch-23/{native,compiled,failure}/`;
source preparation:`application-23/` and `open-next27-prepare/` under that parent.
All three boots use4 vCPUs/2GiB and TSC before/after readback. The actual
runtime358 image,LLVM18.1.3,published U tools,existing L1 extensions and inherited
2,048-subprogram/1,000,000-instruction limits are recorded independently of the
later kernel gitlink. No kernel,verifier,JIT,budget,KOperation,program-flag or
ordinary binding-path change;no upstream-stock whole-kernel or compiled-boot
claim. [Execution identities](../../archive/experiments/rt-live/image-intake-data/batch-23/images.csv),
[exact archives](../../archive/experiments/rt-live/image-intake-data/batch-23/input-archives.csv),
[compact receipts](../../archive/experiments/rt-live/image-intake-data/batch-23/retained-receipts.csv).

Input and observation archives pass full CRC readback. Canonical triples stay
outside prunable build leaves. Previous cleanup `4e332f302` removed37,815 owned
files/212,193,280 allocated bytes after the Batch22 push,retaining7,017 canonical
references. This batch's completed scratch retires after its evidence push;
two reusable RT roots remain below3GiB.

After `89cbbe9b3` was pushed, [retirement](../../archive/experiments/rt-live/image-intake-data/batch-23/retirement.csv) removed 40,610 completed files/258,977,792 allocated bytes across 11 owned preparation,raw,dump and build paths. Inventory was persisted before deletion and each completion retained. Raw directory citations above are now historical. All 7,128 canonical cohort-plus-one-repair object/authority/final-IR references,current/previous/ready manifests,runtime quarantine,both execution-image pairs,source/executable/refusal/rollback archives and per-process replays remain hash-identical. [Readback checks](../../archive/experiments/rt-live/image-intake-data/batch-23/retirement-checks.csv). All retained ZIPs passed full CRC before retirement;no live reader or foreign path was removed. Two reusable RT roots remain below3GiB.

### Batch24: next bounded source arrivals, with L1 counts explicit

**2,382 entries linked together (+7); kernel/sched 271 and canonical
BusyBox 146/1,012 retained.** The common total includes
45 entries from the project's `kernel/ebpfos` source module
(+2). The count outside that module is **2,337
(+5)**, previously 2,332. The prior 2,375-entry
headline likewise included 43 L1 functions. These totals describe actual
bindings; the L1 subset is not original Linux coverage. Existing reports keep
their historical wording; this explicit split corrects the interpretation.
[Counting scopes](../../archive/experiments/rt-live/image-intake-data/batch-24/coverage-scopes.csv),
[all functions](../../archive/experiments/rt-live/image-intake-data/batch-24/functions.csv),
[modules](../../archive/experiments/rt-live/image-intake-data/batch-24/modules.csv).

Nine newly completed WK offers, frozen through open-image batch164, were
prepared independently using the exact published U publication/driver pair
retained by Batch23. Seven emit; the five original Linux bodies are
`perf_adjust_period`, `perf_ctx_unlock`, `perf_event_throttle`,
`perf_event_unthrottle` and `perf_sched_delayed`. The other two emitted
bodies are `ebpfos_admission_gate_lock` and `ebpfos_admission_gate_unlock`.
This is a bounded nine-source preparation, followed by linking in the common
runtime. No whole-image compiler or admission batch was run. The existing
feeder publishes the new snapshot after the resident offers are processed;
new eligible bindings join at the next switch point without waiting for a
module or another workstream.

Both remaining preparations retain their actual refusal:
`ebpfos_step_calls_native` lacks its source/native entry ABI, and
`perf_mux_hrtimer_restart` retains `physical_result_register`: its retained IR
has a physical `void` return, while its source signature is `int` and returns
zero. Recovering that logical value requires a compiler source/IR repair;
the entry checker does not invent it from a discarded return. The
[static audit](../../archive/experiments/rt-live/image-intake-data/batch-24/return-shape-audit.csv) records the
current source separately from the retained unit; no repaired execution is
claimed. No guessed ABI,
replacement body, registration, authority or relaxed contract supplies them.
The full nested diagnostics and both refusal logs remain in the input archive.
[Preparation](../../archive/experiments/rt-live/image-intake-data/batch-24/preparation.csv),
[runtime outcomes](../../archive/experiments/rt-live/image-intake-data/batch-24/candidates.csv).

Three separate real four-vCPU/2GiB KVM guests run native, normal switched and
forced-rollback arms on the retained runtime358 image. Both switched arms
restore all 2,382 bindings through 20 quiescent journals;
**169,398 entry-byte checks match**, including decoded jumps to
the actual compiled exports. Normal errors 0,
forced errors 0; load failures
0/0 and cold
failures 0/0.
Normal 329 and forced
326 complete BusyBox bodies match the separately
booted native oracle; normal includes
2 full-cohort bodies. The forced arm's
26-byte partial tail is excluded. Binding
restoration does not undo already committed state or effects.
[Arms](../../archive/experiments/rt-live/image-intake-data/batch-24/arms.csv),
[journals](../../archive/experiments/rt-live/image-intake-data/batch-24/journals-parts.csv),
[entry checks](../../archive/experiments/rt-live/image-intake-data/batch-24/entry-byte-parts.csv),
[workload](../../archive/experiments/rt-live/image-intake-data/batch-24/workload.csv).

The existing arrival sampler uses removable entry-only counters, with no clocks
or synthetic calls into selected functions. 7 new entries have actual
count receipts. All seven have observed zero hits, and 2,375 resident functions are
unsampled here. Installation is distinct from an observed workload invocation.
[Arrival observations](../../archive/experiments/rt-live/image-intake-data/batch-24/observed-arrivals.csv),
[counter receipts](../../archive/experiments/rt-live/image-intake-data/batch-24/sampled-entry-counts.csv),
[attachments](../../archive/experiments/rt-live/image-intake-data/batch-24/sampled-attachments.csv).

**Zero new timing samples and zero eligible scalar differential comparisons.**
All 2,382 individual source/effect differentials remain unknown; none is
promoted from aggregate BusyBox equality. Every new entry's per-call cost is
unmeasured. Last measured instrumented lock spans remain Batch22, with normal
median deltas 0..+10ns; those unpaired observations do not isolate binding
cost. The framework's ordinary binding path is unchanged. Static dumps retain
7 roots across 125 machine-body records and 21 call edges;
no hot instruction was removed, and these are not full transitive call paths.
[Differential scope](../../archive/experiments/rt-live/image-intake-data/batch-24/sampled-differentials.csv),
[code counts](../../archive/experiments/rt-live/image-intake-data/batch-24/code-counts.csv),
[instructions](../../archive/experiments/rt-live/image-intake-data/batch-24/instructions.csv),
[caller edges](../../archive/experiments/rt-live/image-intake-data/batch-24/native-callers.csv).

The historical named union is 2385 (+7) across
separate cohorts, including the L1 source subset; it is not jointly active.
The common cohort above is independently installed in each switched guest.
PoCs5/6 remain **not accepted** as recorded in the
[route review](poc-route-review.csv), before the 21:26UTC deadline. Further
fixture/hint variants remain stopped. Automatic joint rollback over sleeping
selected frames and queued descendants, two stateful scheduler algorithms,
and compositional worker/IRQ compatibility remain open. This increment
applies retained intake/linking to fresh source offers the same day; it adds
no per-process or agent-evolution acceptance claim.

Raw execution: `results/rt-image-intake-20261017-01/batch-24/`;
preparation: `open-next28-prepare/` under that parent. Exact retained source,
actual tool hashes, commands, executable objects, refusal logs, machine dumps
and all three guest output archives are preserved and CRC-read. Canonical
object/authority/final-IR triples stay outside prunable leaves. All boots keep
TSC before/after readbacks. The actual image and LLVM18.1.3 identities are
recorded separately from the later gitlink; existing L1 extensions and inherited
2,048-subprogram/1,000,000-instruction ceilings remain unchanged. No new kernel,
verifier, JIT, KOperation, program flag or per-call dispatch change.
[Images](../../archive/experiments/rt-live/image-intake-data/batch-24/images.csv),
[archives](../../archive/experiments/rt-live/image-intake-data/batch-24/input-archives.csv).

Previous cleanup `e54998d7c` removed 40,610 pushed files/258,977,792 allocated
bytes and retained 7,128 canonical references. This step's own duplicate raw
and build leaves retire after its analysis/CSV push; at most two RT build
roots remain, each below3GiB.

After `47b358f22` was pushed, [retirement](../../archive/experiments/rt-live/image-intake-data/batch-24/retirement.csv) removed 38,933 completed files/227,135,488 allocated bytes across 11 owned preparation,raw,dump and build paths. Inventory was persisted before deletion and each completion retained. Raw directory citations above are now historical. All 7,149 canonical cohort-plus-one-repair object/authority/final-IR references,current/previous/ready manifests,runtime quarantine,both execution-image pairs,source/executable/refusal/rollback archives and per-process replays remain hash-identical. [Readback checks](../../archive/experiments/rt-live/image-intake-data/batch-24/retirement-checks.csv). All retained ZIPs passed full CRC before retirement;no live reader or foreign path was removed. Two reusable RT roots remain below3GiB.

### Batch25: join a newly verified scheduler body and exercise real yields

**2,391 entries linked together (+9); kernel/sched 272 (+1),
canonical BusyBox 146/1,012.** The count outside project `kernel/ebpfos` is
2,346 (+9); its 45 L1 entries are
reported separately and receive no original-Linux credit. All 2,382 residents
retain. `do_sched_yield`, already checked separately by U, joins the common
cohort through the existing source-cohort importer and ordinary preparation;
its real entry records **1,152 compiled calls** during the
normal BusyBox workload. This is joint-residence growth, not another newly
verified name for U's compiler result.
[Counting scopes](../../archive/experiments/rt-live/image-intake-data/batch-25/coverage-scopes.csv),
[functions](../../archive/experiments/rt-live/image-intake-data/batch-25/functions.csv),
[modules](../../archive/experiments/rt-live/image-intake-data/batch-25/modules.csv),
[actual arrival calls](../../archive/experiments/rt-live/image-intake-data/batch-25/observed-arrivals.csv).

The bounded source cut contains one retained scheduler original plus eleven
fresh completed WK offers, frozen through batch168. Ten emit. Exact source,
producer authority and eighteen published preparation tools are retained from
U's checked compiler archive; other unchanged tools retain their actual hashes.
No new authority, contract, ABI adapter or admission is inferred by intake.
Distinct local unit indices from the two source selections are not used to
join their diagnostics. Both independent copies of every eligible function
face the ordinary replacement-entry checks again in KVM.
[Every preparation](../../archive/experiments/rt-live/image-intake-data/batch-25/preparation.csv),
[runtime outcomes](../../archive/experiments/rt-live/image-intake-data/batch-25/candidates.csv).

Two host refusals remain: `perf_get_event` needs register-ABI lowering, and
`uprobes_init` lies outside live core text. In each switched arm, both copies
of `perf_sample_event_took` refuse at zero processed instructions: BTF ID 41180
resolves in the actual execution image to
`bpf_ebpfos_kop_percpu_area_regstore64`, which is not registered as a KOperation
for this load. The existing operation is unavailable to this replacement; no
new KOperation, registration bypass or guessed contract is added. The original
function stays native. These are admission/entry barriers, not executed
differential failures. [Actual verifier stops](../../archive/experiments/rt-live/image-intake-data/batch-25/load-refusals.csv),
[BTF resolution](../../archive/experiments/rt-live/image-intake-data/batch-25/refusal-target-resolution.csv).
[Three blocked classes and owners](../../archive/experiments/rt-live/image-intake-data/batch-25/blocked-classes.csv)
count functions separately from the four failed load copies.

The shared [scheduler workload](scheduler_load.c) now checks 128 ordinary
`sched_yield()` calls in its parent and 32 in each of eight RR workers, alongside
the existing affinity, RR interval, pipe coordination and checksum checks.
Every complete block therefore checks 384 zero syscall returns. The BusyBox
workload runs this same binary in all three guests; no source-function address,
BPF test entry or function-specific runtime routing invokes the new body.
Native 3 complete blocks establish the matched
oracle. This broadens the exercised scheduler APIs; it is not a comparison with
old workload timings or a proof of every runqueue/task invariant.
[Checked workload calls](../../archive/experiments/rt-live/image-intake-data/batch-25/workload-yields.csv).

Separate native, normal switched and injected-failure four-vCPU/2GiB KVM boots
pass the shared controller checks. Both switched arms restore 2,391 entries
through 20 quiescent journals;**169,530
entry-byte checks match**, including decoded jumps to the actual JIT exports.
Normal/forced load failures are 1/1; cold failures and controller errors are zero.
Clean individual refusals leave their functions native while eligible arrivals
join the resident set. Normal 326 and forced
325 complete BusyBox bodies match native;
normal includes 2 full-cohort blocks.
The forced 205-byte partial tail is excluded.
Binding rollback does not reverse prior state/effects.
[Arms](../../archive/experiments/rt-live/image-intake-data/batch-25/arms.csv),
[workload](../../archive/experiments/rt-live/image-intake-data/batch-25/workload.csv),
[journals](../../archive/experiments/rt-live/image-intake-data/batch-25/journals-parts.csv),
[entry checks](../../archive/experiments/rt-live/image-intake-data/batch-25/entry-byte-parts.csv).

The existing removable entry-only sampler observes 9 successful new
bindings. Positive normal counts are 1,152 for `do_sched_yield`;
8 selected bindings have observed zero hits,
and 2,382 resident bindings are unsampled in this run. All
46 actual attachment attempts pass. Failed replacements receive
no compiled-execution credit. **Zero new timing samples or eligible scalar
differential comparisons:** all 2,391 individual source/effect differentials and
all arrival per-call costs remain unknown. Successful syscall returns and
complete-workload equality are narrower observations. Last lock-span timing
remains Batch22; it does not isolate binding overhead. Ordinary runtime binding
code is unchanged; observer counters are removable instrumentation.
[Counters](../../archive/experiments/rt-live/image-intake-data/batch-25/sampled-entry-counts.csv),
[attachments](../../archive/experiments/rt-live/image-intake-data/batch-25/sampled-attachments.csv),
[differential scope](../../archive/experiments/rt-live/image-intake-data/batch-25/sampled-differentials.csv).

Static dumps retain 9 roots, 5,189 instruction rows across 113 machine-body
records, and 8 aligned native caller edges. No hot
instruction is removed; these are not complete transitive call-path proofs.
The historical named union is 2,394 (+8) across
separate checked cohorts. The frozen prior 2,386-name union already includes
U's scheduler function, so joint growth of 9 must not be presented as
9 newly unique names.
[Code](../../archive/experiments/rt-live/image-intake-data/batch-25/code-counts.csv),
[instructions](../../archive/experiments/rt-live/image-intake-data/batch-25/instructions.csv),
[caller edges](../../archive/experiments/rt-live/image-intake-data/batch-25/native-callers.csv).

PoCs5/6 remain **not accepted** in the [route review](poc-route-review.csv), before
21:26UTC. Further fixture/hint-policy variants remain stopped. This step uses
retained compiler/runtime mechanisms to grow a common executing scheduler cut;
it supplies no new per-process or agent-evolution demonstration. Joint automatic
inverse/lifetime closure over queued descendants and sleeping selected frames,
two stateful scheduler algorithms, and compositional worker/IRQ compatibility
remain open. Source layouts and state stay in place; no layout migration is
claimed.

Raw: `results/rt-image-intake-20261017-01/batch-25/`, plus `application-25/` and
`open-next29-prepare/` under that parent. All three arms use the retained
runtime358 image with TSC before/after readbacks. Its exact identity is distinct
from the later kernel gitlink and P's later sleepability/RCU contract images;
these results do not establish admission or bare-entry compatibility on those
newer images. LLVM 18.1.3, existing L1 extensions and inherited 2,048-subprogram/
1,000,000-instruction ceilings remain. No kernel,verifier,JIT,budget,KOperation,
program flag or ordinary dispatcher change; no whole-image compiler/admission
batch. Exact inputs,commands,tools,objects,authorities,refusals and all guest
outputs are archived and CRC-read; canonical triples remain outside prunable
leaves. [Images](../../archive/experiments/rt-live/image-intake-data/batch-25/images.csv),
[archives](../../archive/experiments/rt-live/image-intake-data/batch-25/input-archives.csv).

Previous cleanup `f6abfb49c` removed 38,933 pushed files/227,135,488 allocated bytes
while preserving 7,149 canonical references. This step's duplicate raw and build
leaves retire after its evidence push; two RT roots remain below 3GiB each.

After `79214a4ea` was pushed, [retirement](../../archive/experiments/rt-live/image-intake-data/batch-25/retirement.csv) removed 39,245 completed files/238,624,768 allocated bytes across 11 owned preparation,raw,dump and build paths. Inventory was persisted before deletion and each completion retained. Raw directory citations above are now historical. All 7,176 canonical cohort-plus-one-repair object/authority/final-IR references,current/previous/ready manifests,runtime quarantine,both execution-image pairs,source/executable/refusal/rollback archives and per-process replays remain hash-identical. [Readback checks](../../archive/experiments/rt-live/image-intake-data/batch-25/retirement-checks.csv). All retained ZIPs passed full CRC before retirement;no live reader or foreign path was removed. Two reusable RT roots remain below3GiB.

### Batch26: drain workload descendants before executable retirement

**2,399 entries linked together (+8); outside project `kernel/ebpfos`
2,354 (+8), L1 remains45; kernel/sched272 and canonical BusyBox146/1,012
remain unchanged.** All2,391 previous residents retain, across75 modules.
The cold workload lifecycle repair is applied to this common cohort on the
same day. Coverage growth comes from eight independently completed source
offers; the drain repair itself does not create compiler admissions.
[Counting scopes](../../archive/experiments/rt-live/image-intake-data/batch-26/coverage-scopes.csv),
[functions](../../archive/experiments/rt-live/image-intake-data/batch-26/functions.csv),
[modules](../../archive/experiments/rt-live/image-intake-data/batch-26/modules.csv).

The old controller signalled its workload group and waited only for its
leader before restoring bindings and releasing program references. Leader
exit leaves orphan descendants alive. The controller now enables Linux's
child-subreaper ownership before forking, reaps its leader, and drains all
owned descendants to `ECHILD` before restoring bindings or releasing executable
programs. Cancellation completes group termination with SIGKILL; ordinary
completion waits for remaining work. A wait/signal error withholds retirement
and lets the independent owned-guest timeout fail the run. A detached group
must finish independently or likewise times out without retirement credit.
The controller owns no unrelated children. This changes cold test-workload
ownership, not the component call path or a kernel-stack quiescence primitive.
[Implementation](workload_processes.h), [controller](ondemand_switch.cpp),
[lifecycle receipts](../../archive/experiments/rt-live/image-intake-data/batch-26/workload-lifecycle.csv).

One separate four-vCPU/2GiB KVM control boot executes16 real Linux process
cases: eight normal completions and eight cancellations. In every case the
leader has exited while `/proc` witnesses an adopted descendant sleeping in
`read`; cancellation descendants ignore SIGTERM. The legacy release condition
is true while this process is alive in all16 cases. The shared drain helper
then reaps one descendant per case: normal status0, cancellation signal9,
with `ECHILD` and actual process disappearance before success. This is a
negative witness for the old release condition, not an unsafe-free execution
or evidence of a sleeping selected kernel frame.
[Control source](workload_processes_control.cpp),
[16 results](../../archive/experiments/rt-live/image-intake-data/batch-26/drain-controls.csv),
[40 journal events](../../archive/experiments/rt-live/image-intake-data/batch-26/drain-control-journal.csv),
[actual guest identity](../../archive/experiments/rt-live/image-intake-data/batch-26/drain-control-arm.csv).
Five host reader controls accept ordered actual receipts, reject reversed
release and failed/withheld drain, and give absent historical lifecycle files
no retroactive credit. These are host checks, not five additional KVM boots.
[Reader controls](../../archive/experiments/rt-live/image-intake-data/batch-26/reader-controls.csv).

The separate native, normal switched and injected-failure KVM workload boots
all return controller0/errors0. Both switched arms install2,399 entries together
and restore2,399 through20 quiescent journals. All169,664 entry-byte checks
match; both arms have zero load, cold-link and offered-link failures. Normal326
and forced331 complete BusyBox bodies match native's two complete oracle
blocks; normal includes two complete final-cohort blocks. The forced205-byte
partial tail is excluded. Workload failure is expected in the forced arm;
its leader exits with signal15, then two adopted descendants with signal15
are reaped before the empty-child-set receipt, binding restoration and program
release. Neither normal arm leaves adopted descendants. Binding rollback
retains shared state and does not undo previous effects.
[Arms](../../archive/experiments/rt-live/image-intake-data/batch-26/arms.csv),
[workload](../../archive/experiments/rt-live/image-intake-data/batch-26/workload.csv),
[drain summaries](../../archive/experiments/rt-live/image-intake-data/batch-26/workload-retirement.csv),
[journals](../../archive/experiments/rt-live/image-intake-data/batch-26/journals-parts.csv),
[entry checks](../../archive/experiments/rt-live/image-intake-data/batch-26/entry-byte-parts.csv).

The bounded fresh cut selects11 completed WK sources from batches169–173,
frozen while174 was the latest published batch. Eight emit and independently
load/link in both copies and both switched arms: `filemap_fdatawait_range`,
`filemap_flush_nr`, `filemap_invalidate_unlock_two`, `folio_end_private_2`,
`folio_end_read`, `folio_unlock`, `node_dirty_ok`, `noop_dirty_folio`.
Three real host refusals remain native: `__bpf_trace_reclaim_retry_zone` has
an eight-argument register ABI the emitter cannot lower; `ct_idle_enter` has
no entry trace site; `mempool_free_pages` retains its argument0 native-contract
refusal. Exact nested diagnostics are retained; these are not executed
source/effect differential failures. No per-function routing, new authority,
guessed ABI, KOperation or other workstream wait is introduced.
[Preparation](../../archive/experiments/rt-live/image-intake-data/batch-26/preparation.csv),
[barriers and owners](../../archive/experiments/rt-live/image-intake-data/batch-26/blocked-classes.csv),
[runtime outcomes](../../archive/experiments/rt-live/image-intake-data/batch-26/candidates.csv).

`noop_dirty_folio` records15,075 compiled entries in the normal BusyBox arm
and14,929 in the forced arm; the separate native window observes143. These
windows differ in length and do not imply a rate or speed comparison. The
other seven arrival bindings have zero observed hits;2,391 retained residents
are unsampled here. All40 actual observer attachments pass. The unchanged
ordinary scheduler workload checks384 successful yield syscalls per complete
block:768 native,125,184 normal and127,104 forced returns. No address-specific
test entry calls the arrivals. **Zero new timing samples or eligible scalar
differentials:** all2,399 individual source/effect differentials and arrival
per-call costs remain unknown. BusyBox equality and syscall returns are
narrower observations. Last Batch22 lock spans do not isolate binding overhead.
[Arrival calls](../../archive/experiments/rt-live/image-intake-data/batch-26/observed-arrivals.csv),
[counters](../../archive/experiments/rt-live/image-intake-data/batch-26/sampled-entry-counts.csv),
[attachments](../../archive/experiments/rt-live/image-intake-data/batch-26/sampled-attachments.csv),
[checked syscall returns](../../archive/experiments/rt-live/image-intake-data/batch-26/workload-yields.csv),
[differential scope](../../archive/experiments/rt-live/image-intake-data/batch-26/sampled-differentials.csv).

Static dumps retain eight roots,2,855 instruction rows across96 machine-body
records and one aligned native caller edge. No ordinary binding instruction
is added or removed: all7,173 previous canonical object/authority/final-IR
references retain their hashes. Removable observers remain instrumentation.
The historical named union grows2,394→2,402 (+8), not a jointly active2,402.
[Code](../../archive/experiments/rt-live/image-intake-data/batch-26/code-counts.csv),
[instructions](../../archive/experiments/rt-live/image-intake-data/batch-26/instructions.csv),
[caller edge](../../archive/experiments/rt-live/image-intake-data/batch-26/native-callers.csv).

PoCs5/6 remain **not accepted**, before the21:26UTC deadline recorded in
[the route review](poc-route-review.csv). This fixes an actual userspace
workload-owner gap and applies it to the common cohort; it does not close
source-supplied inverse/lifetime contracts, queued kernel effects, arbitrary
sleeping selected frames, two stateful scheduler algorithms, or compositional
worker/IRQ compatibility. Further hint-policy fixture variants remain stopped.
No new per-process/agent-evolution or layout-migration acceptance is claimed.

Raw: `results/rt-image-intake-20261017-01/batch-26/`, plus `application-26/`
and `open-next30-prepare/` under that parent. Four real KVM boots use the
retained runtime358 image, distinct from later P context-contract images;
newer-image admission/bare-entry compatibility is unmeasured. Limits remain
2,048 subprograms versus upstream256, and1,000,000 processed
instructions; this step changes neither. Eighteen exact published U producer
tools,38 base-tool references,actual source/authority,compiler identities,
commands,final objects,all guest outputs and failure journals are retained.
The independently built control source/header/binary and its actual build
command are archived separately; the final archived fixture source includes
the pre-run correction retaining its pipe writer until drain. No kernel,
verifier,JIT,program-flag,budget or ordinary-call code change, and no
whole-image compiler/admission batch. Archives passed full CRC readback;
all CSV extracts are at most1MB.
[Execution images](../../archive/experiments/rt-live/image-intake-data/batch-26/images.csv),
[replay archives](../../archive/experiments/rt-live/image-intake-data/batch-26/input-archives.csv).
Cleanup before this step: pushed `fe16bce91` removed39,245 completed files/
238,624,768 allocated bytes; this step's duplicates retire after publication.

After `50ffde116` was pushed, [retirement](../../archive/experiments/rt-live/image-intake-data/batch-26/retirement.csv) removed 39,300 completed files/240,857,088 allocated bytes across 11 owned preparation,raw,dump and build paths. Inventory was persisted before deletion and each completion retained. Raw directory citations above are now historical. All 7,200 canonical cohort-plus-one-repair object/authority/final-IR references,current/previous/ready manifests,runtime quarantine,both execution-image pairs,source/executable/refusal/rollback archives and per-process replays remain hash-identical. [Readback checks](../../archive/experiments/rt-live/image-intake-data/batch-26/retirement-checks.csv). All retained ZIPs passed full CRC before retirement;no live reader or foreign path was removed. Two reusable RT roots remain below3GiB.

### Batch27: link the next memory-management arrivals without a module wait

**2,411 entries linked together (+12); outside project `kernel/ebpfos`
2,366, L1 45; kernel/sched272 and canonical BusyBox146/1,012.**
All2,399 previous residents retain. This is a bounded16-source arrival cut,
frozen through WK batch180, not a whole-image compiler/admission batch or a
compiler-rule gain. The upper bound was32;only16 fresh offers remained after
the historical name cache. Batch28 below distinguishes unavailable sources from actual attempts. They come from batches175–180. Thirteen prepare for
independent replacement-entry checks in both copies and both switched arms.
[Scopes](../../archive/experiments/rt-live/image-intake-data/batch-27/coverage-scopes.csv),
[functions](../../archive/experiments/rt-live/image-intake-data/batch-27/functions.csv),
[modules](../../archive/experiments/rt-live/image-intake-data/batch-27/modules.csv),
[preparation](../../archive/experiments/rt-live/image-intake-data/batch-27/preparation.csv).

The three host refusals are the complete common entry-ABI class in this cut:
`__bpf_trace_mm_vmscan_lru_isolate` and
`__bpf_trace_mm_vmscan_lru_shrink_active` require eight native arguments;
`__bpf_trace_mm_vmscan_lru_shrink_inactive` requires seven. Their actual
register-ABI lowering refusals remain, with nested diagnostics;none is replaced
by a guessed argument adapter. These are not executed differential failures.
Normal/forced load failures are1/1,
cold failures0/0;all passing
arrivals join through the existing generic on-demand binding framework.
[Barriers and owners](../../archive/experiments/rt-live/image-intake-data/batch-27/blocked-classes.csv),
[all runtime outcomes](../../archive/experiments/rt-live/image-intake-data/batch-27/candidates.csv),
[actual load stops](../../archive/experiments/rt-live/image-intake-data/batch-27/load-refusals.csv).
`shmem_match` refuses in all four replacement load copies,rc−22 after three
processed instructions:its global caller has an UNKNOWN reference type with no
determined size. The existing argument check is retained;the function stays
native. This is not an executed differential failure.

Separate native,normal switched and injected-failure four-vCPU/2GiB KVM guests
return controller0/errors0. Both switched arms restore2,411 through
20 quiescent journals each;169,832 entry-byte checks match.
Normal337 and forced336
complete BusyBox bodies match native's2 oracle
blocks. Normal has2 complete full-cohort
blocks;the forced305-byte partial tail is
excluded. The shared scheduler workload and source are unchanged,including384
checked yields per complete block. Layout and shared state stay in place;
binding rollback does not undo previously completed effects.
[Arms](../../archive/experiments/rt-live/image-intake-data/batch-27/arms.csv),
[workload](../../archive/experiments/rt-live/image-intake-data/batch-27/workload.csv),
[checked yields](../../archive/experiments/rt-live/image-intake-data/batch-27/workload-yields.csv),
[journals](../../archive/experiments/rt-live/image-intake-data/batch-27/journals-parts.csv),
[entry bytes](../../archive/experiments/rt-live/image-intake-data/batch-27/entry-byte-parts.csv).

The Batch26 cold workload-owner drain is retained. All three actual lifecycle
receipts require `ECHILD` before binding restoration and executable release;
forced cancellation reaps1
adopted descendants. This reruns the deployed ownership fix,not the earlier16
standalone control cases. It establishes no arbitrary sleeping selected-frame,
kernel-worker or IRQ closure.
[Process retirement](../../archive/experiments/rt-live/image-intake-data/batch-27/workload-retirement.csv).

Positive real-entry counts for newly linked bodies in the normal BusyBox window:
**vmstat_cpu_down_prep: 3**. Other selected arrival counters are observed zeros;
2,399 prior residents are unsampled. All61 actual observer
attachments pass. The observer is removable entry-only instrumentation.
**Zero new timings or eligible observed scalar comparisons:** individual
source/effect differentials and per-call median/tail remain unknown for all
2,411 functions. Workload equality and checked syscalls are narrower evidence.
No near-native cost or algorithmic benefit follows from these counts.
[Arrival execution](../../archive/experiments/rt-live/image-intake-data/batch-27/observed-arrivals.csv),
[raw counter extracts](../../archive/experiments/rt-live/image-intake-data/batch-27/sampled-entry-counts.csv),
[attachments](../../archive/experiments/rt-live/image-intake-data/batch-27/sampled-attachments.csv),
[differential scope](../../archive/experiments/rt-live/image-intake-data/batch-27/sampled-differentials.csv).

Static dumps retain12 newly linked roots,9,134 instruction
rows,157 machine-body records and4 aligned native caller
edges. No hot instruction is changed or removed. All7,197 prior canonical
object/authority/final-IR references retain hashes. The frozen named historical
union moves2411→2415 (+4);it is distinct
from this jointly resident cohort and overlapping workstream receipts are not counted
as newly unique names again.
[Code](../../archive/experiments/rt-live/image-intake-data/batch-27/code-counts.csv),
[instructions](../../archive/experiments/rt-live/image-intake-data/batch-27/instructions.csv),
[caller edges](../../archive/experiments/rt-live/image-intake-data/batch-27/native-callers.csv).

PoCs5/6 remain **not accepted** before the21:26UTC deadline in
[the route review](poc-route-review.csv). Source-supplied inverse/lifetime
contracts,queued kernel effects,arbitrary sleeping selected frames,two genuinely
stateful scheduler algorithms and compositional worker/IRQ compatibility remain
open. Further hint-policy variants stay stopped. This step adds no per-process,
agent-evolution or migration acceptance. Inspection found a separate concrete
intake availability bug:historical source-missing rows could permanently
suppress later available offers. Its repair and recovered offers have their own
follow-up execution result;they receive no admission/link credit in this step.

Raw:`results/rt-image-intake-20261017-01/batch-27/` and
`open-next31-prepare/` under that parent. All three guests use retained
runtime358,not later P context-contract images. Existing L1 extensions and
inherited2,048-subprogram/1,000,000-instruction limits are unchanged. Eighteen
exact published U prep tools and38 unchanged base references retain actual
identities;source/authority,recipes,final objects,controllers and all guest
outputs are archived/CRC-read. No kernel,verifier,JIT,KOperation,budget,
program-flag or ordinary call-path change. Each committed CSV is at most1MB.
[Images](../../archive/experiments/rt-live/image-intake-data/batch-27/images.csv),
[replay archives](../../archive/experiments/rt-live/image-intake-data/batch-27/input-archives.csv).
Cleanup before this step:pushed `20e7e629e` removed39,300 completed files/
240,857,088 allocated bytes. This step's duplicates retire after publication.

After `f330903e9` was pushed, [retirement](../../archive/experiments/rt-live/image-intake-data/batch-27/retirement.csv) removed 39,759 completed files/239,476,736 allocated bytes across 11 owned preparation,raw,dump and build paths. Inventory was persisted before deletion and each completion retained. Raw directory citations above are now historical. All 7,236 canonical cohort-plus-one-repair object/authority/final-IR references,current/previous/ready manifests,runtime quarantine,both execution-image pairs,source/executable/refusal/rollback archives and per-process replays remain hash-identical. [Readback checks](../../archive/experiments/rt-live/image-intake-data/batch-27/retirement-checks.csv). All retained ZIPs passed full CRC before retirement;no live reader or foreign path was removed. Two reusable RT roots remain below3GiB.

### Batch28: retry sources that arrived after a missing-input census

**2,415 entries linked together (+4); 2,370 outside project
`kernel/ebpfos`, L1 remains 45; kernel/sched 272, canonical BusyBox
146/1,012.** All 2,411 preceding residents retain. This step repairs a real
arrival-selection defect, then applies it to the retained common cohort that
same day. These are existing completed source offers, not new compiler
admissions or per-process acceptance.
[Scopes](../../archive/experiments/rt-live/image-intake-data/batch-28/coverage-scopes.csv),
[functions](../../archive/experiments/rt-live/image-intake-data/batch-28/functions.csv),
[modules](../../archive/experiments/rt-live/image-intake-data/batch-28/modules.csv).

The bounded intake script formerly excluded every name in historical candidate
manifests. Batches05/06 contained eight names with status `missing`: their source
units had not been available, so no preparation had occurred. Once their actual
sources arrived, that name cache still excluded all eight. Sixteen real
historical rows witness this mistake, including `shmem_truncate_range`.
The shared [intake](ondemand_intake.py) now distinguishes materialized attempts
from `missing` and `source_refused` availability results. The optional
`--previous-intake` offer filter uses the same generic rule; no function name
or entry address is special-cased. Ordinary preparation and kernel checking
still decide admission. Actual materialized preparations, including refusals,
remain recorded and deduplicated.
[Historical counterexamples](../../archive/experiments/rt-live/image-intake-data/batch-28/history-counterexamples.csv).

Three host controls use actual manifests and the public CLI: the old missing
history permits all eight available offers; their new materialized history
suppresses all eight duplicates; all five emitted and three refused preparations
remain actual attempts. These are host controls, not additional KVM boots or
before-fix execution. Eight sources from completed WK offers are recovered;
five prepare. The other three retain actual diagnostics:
`bpf_ebpfos_effect_pkru_read` lacks an unambiguous native constant source symbol;
`bpf_ebpfos_effect_tsc` lacks its source/native entry ABI;
`mm_compute_batch_init` retains `physical_result_register`. No placeholder,
guessed physical result, new KOperation or contract relaxation is added.
[Host controls](../../archive/experiments/rt-live/image-intake-data/batch-28/history-controls.csv),
[all recovered offers](../../archive/experiments/rt-live/image-intake-data/batch-28/recovered-offers.csv),
[preparation](../../archive/experiments/rt-live/image-intake-data/batch-28/preparation.csv),
[blocked classes](../../archive/experiments/rt-live/image-intake-data/batch-28/blocked-classes.csv).

Separate native, normal switched and injected-failure four-vCPU/2GiB KVM guests
return controller0/errors0. Both switched arms install 2,415 together and restore
2,415 through 20 quiescent journals each; 169,944
entry-byte checks match. Normal/forced load failures are
1/1, cold failures
0/0; passing bodies join without
waiting for the other offers. Actual first-copy stock stops: __x64_sys_time: sleepable global function __x64_sys_time() called in non-sleepable prog (rc -22, processed 2).
[Full load failures](../../archive/experiments/rt-live/image-intake-data/batch-28/load-refusals.csv). Normal 337 and
forced 335 complete BusyBox bodies match native's
2 oracle blocks. Normal includes
2 full-cohort blocks; the forced
145-byte partial tail is excluded. The shared
scheduler workload stays unchanged at384 checked successful yields per complete
block. All three arms retain `ECHILD` before restoration/program release; forced
cancellation drains 5
adopted descendants. This retains the Batch26 process-ownership fix, without
claiming arbitrary sleeping selected-frame or kernel-worker closure.
[Arms](../../archive/experiments/rt-live/image-intake-data/batch-28/arms.csv),
[workload](../../archive/experiments/rt-live/image-intake-data/batch-28/workload.csv),
[yields](../../archive/experiments/rt-live/image-intake-data/batch-28/workload-yields.csv),
[process retirement](../../archive/experiments/rt-live/image-intake-data/batch-28/workload-retirement.csv),
[journals](../../archive/experiments/rt-live/image-intake-data/batch-28/journals-parts.csv),
[entry checks](../../archive/experiments/rt-live/image-intake-data/batch-28/entry-byte-parts.csv).

Positive newly linked real-entry counts in the normal BusyBox arm are
**shmem_truncate_range: 111**. Other selected arrival counters are observed zeros;
2,411 residents are unsampled here. All 21 actual attachments pass.
The entry observer is removable instrumentation. **No new timing samples or
eligible observed scalar comparisons:** all 2,415 individual source/effect
differentials and per-call median/tail costs remain unknown. Workload equality
and checked returns are narrower evidence; no general shared-state invariant,
near-native cost or algorithmic improvement follows.
[Execution](../../archive/experiments/rt-live/image-intake-data/batch-28/observed-arrivals.csv),
[counters](../../archive/experiments/rt-live/image-intake-data/batch-28/sampled-entry-counts.csv),
[attachments](../../archive/experiments/rt-live/image-intake-data/batch-28/sampled-attachments.csv),
[differential scope](../../archive/experiments/rt-live/image-intake-data/batch-28/sampled-differentials.csv).

The frozen named historical union moves 2415→2418
(+3), distinct from this common active cohort. Previous workstream
receipts receive no duplicate unique-function credit. Static dumps retain
4 newly linked roots, 3,457 instruction rows,
61 body records and 4 aligned native caller edges.
All 7,233 previous canonical object/authority/final-IR references retain hashes.
This repair changes cold host discovery only: zero ordinary component/binding
instructions are changed, and all code still undergoes the ordinary loader.
[Code](../../archive/experiments/rt-live/image-intake-data/batch-28/code-counts.csv),
[instructions](../../archive/experiments/rt-live/image-intake-data/batch-28/instructions.csv),
[caller edges](../../archive/experiments/rt-live/image-intake-data/batch-28/native-callers.csv).

PoCs5/6 remain **not accepted** under the [route review](poc-route-review.csv).
Source-supplied inverse/lifetime contracts, queued kernel effects, arbitrary
sleeping selected frames, two stateful scheduler algorithms and worker/IRQ
compatibility remain open. Further hint-policy variants stay stopped; this is
not a new per-process/agent-evolution or migration demonstration. Existing data
layouts and shared state remain in place. Binding rollback does not undo prior
effects. The acceptance deadline remains21:26UTC; no expired-deadline success
is claimed.

Raw: `results/rt-image-intake-20261017-01/batch-28/`, `application-28/` and
`open-next32-prepare/` under that parent. LLVM18.1.3 and retained runtime358
identities are recorded independently of newer P context-contract images.
Existing L1 rules and inherited2,048-subprogram/1,000,000-instruction limits
stay unchanged. Eighteen exact published U preparation tools plus38 unchanged
base references, source/authority, actual CLI commands, old candidate rows,
controllers, final objects, refusals and all three guest outputs are archived
and CRC-read. No kernel, verifier, JIT, KOperation, budget, program flag or
ordinary call-path change; no whole-image compiler/admission batch. Each CSV
is at most1MB.
[Images](../../archive/experiments/rt-live/image-intake-data/batch-28/images.csv),
[replay archives](../../archive/experiments/rt-live/image-intake-data/batch-28/input-archives.csv).
Cleanup before this step: pushed `8670c85b8` removed39,759 completed files/
239,476,736 allocated bytes, preserving the pending five-offer artifacts.
This step's duplicate raw/build leaves retire after evidence push.

After `1153e2dac` was pushed, [retirement](../../archive/experiments/rt-live/image-intake-data/batch-28/retirement.csv) removed 39,329 completed files/232,349,696 allocated bytes across 11 owned preparation,raw,dump and build paths. Inventory was persisted before deletion and each completion retained. Raw directory citations above are now historical. All 7,248 canonical cohort-plus-one-repair object/authority/final-IR references,current/previous/ready manifests,runtime quarantine,both execution-image pairs,source/executable/refusal/rollback archives and per-process replays remain hash-identical. [Readback checks](../../archive/experiments/rt-live/image-intake-data/batch-28/retirement-checks.csv). All retained ZIPs passed full CRC before retirement;no live reader or foreign path was removed. Two reusable RT roots remain below3GiB.

### Batch29: explicit cold load context, with four memory arrivals linked

**2,419 entries linked together (+4); 2,374 outside project
`kernel/ebpfos`, L1 remains 45; kernel/sched 272, canonical BusyBox
146/1,012.** All 2,415 preceding residents retain. A bounded 13-source
cut through completed WK batch187 emits four memory bodies; all four load
and join the retained cohort at the next switch points. This is a scoped
arrival preparation plus runtime replay, with no whole-image compiler or
admission batch. Existing admitted-source offers receive no new admission
credit. [Scopes](../../archive/experiments/rt-live/image-intake-data/batch-29/coverage-scopes.csv),
[functions](../../archive/experiments/rt-live/image-intake-data/batch-29/functions.csv),
[modules](../../archive/experiments/rt-live/image-intake-data/batch-29/modules.csv),
[preparation](../../archive/experiments/rt-live/image-intake-data/batch-29/preparation.csv).

The runtime [loader](ondemand_switch.cpp) now takes an explicit cold
`LoadContext`: native-entry remains the default; a syscall-context load uses
`BPF_PROG_TYPE_SYSCALL` and retains its sleepable flag. Native-entry loads
continue using `BPF_PROG_TYPE_TRACING`/`BPF_TRACE_REPLACE` with the existing
non-sleepable contract. No automatic retry changes a refused program's
execution domain. This separates verification context from publication
authority: each publisher still checks the program type and callable
requirements it accepts. The change adds no per-call work and changes no
ordinary component or binding instruction. No kernel code, verifier rule,
limit, native boundary or KOperation changes in this step.

The preceding real refusal was `__x64_sys_time`: a sleepable global called
from the non-sleepable replacement entry. The new generic
[cold diagnostic](load_context_control.cpp) reads its object/authority exports
from a manifest, tries both contexts, and asks the existing task-view service
to publish each accepted graph. It uses the exact previously refused time
object and the retained `__x64_sys_sched_get_priority_max` control, without
source edits, guessed arguments or weaker authority. A separate real KVM
boot returns controller0; all four diagnostic rows have errors0:

| Export | Native-entry load | Syscall-context load | Task-view publication |
| --- | --- | --- | --- |
| `__x64_sys_sched_get_priority_max` | accepts, actual type26/TRACING | accepts, actual type31/SYSCALL | native-entry accepts; syscall refuses −22 |
| `__x64_sys_time` | refuses −22 after2 processed instructions | accepts, actual type31/SYSCALL after21 processed instructions | syscall refuses −22 |

The time native-entry log retains both its UNKNOWN-argument diagnostic and
the final sleepability refusal; the syscall success is stock verification in
its actual sleepable context, not native-callable admission. The old task-view
service's accepted program type is the next observed publication boundary.
The accepted native-entry view retains its program after producer-FD close;
final view close releases it. Both refused publications release their programs;
all three loaded graphs disappear. **The diagnostic selects zero views and
invokes zero component bodies.** It therefore adds zero in-place, per-process
execution, shared-state compatibility, algorithm or agent-evolution credit.
[Full matrix](../../archive/experiments/rt-live/image-intake-data/batch-29/load-context.csv),
[actual diagnostic image](../../archive/experiments/rt-live/image-intake-data/batch-29/context-image.csv).

A read-only audit of current kernel `c2c1b1a72fe5` explains why dropping the
publication restriction is insufficient: native-callable closure checks
exclude private stacks, tail calls, exception callbacks, implicit-RCU duties
and unsupported helpers, while full native ABI and argument requirements must
also hold. Proper sleepable selected frames, their lifetime across sleeps,
and these entry-context obligations must compose before activation. Current
source observations are not evidence that an older boot contains the current
checks. The diagnostic boots the retained task-view image with SHA256
`4ef3acb80f7487bdcdb7d29b26ae2fd1288bae04d8332f98b935861ff806ba0c`,
distinct from primary runtime358 and newer P context-contract images. The
shared kernel checkout stays clean.
[Source audit](../../archive/experiments/rt-live/image-intake-data/batch-29/context-source-audit.csv).

Primary native, normal switched and injected-failure four-vCPU/2GiB KVM boots
all return controller0/errors0. Each switched arm has 2,419 entries active
together and restores all 2,419 through20 quiescent journals; **170,008 entry-byte
checks match**. Load and cold failures are0/0. Normal338 and forced336 complete
BusyBox bodies match native's2 oracle blocks; normal includes2 full-cohort
blocks. The forced451-byte partial tail is excluded. Complete scheduler blocks
retain384 checked successful yields. All three arms reach `ECHILD` before
restoration/program release; forced cancellation reaps2 adopted descendants.
The failed workload status in that arm records intentional interruption,
not a successful complete final block. This retains controller-owned process
drain, not arbitrary kernel-worker or sleeping selected-frame quiescence.
[Arms](../../archive/experiments/rt-live/image-intake-data/batch-29/arms.csv),
[workload](../../archive/experiments/rt-live/image-intake-data/batch-29/workload.csv),
[yields](../../archive/experiments/rt-live/image-intake-data/batch-29/workload-yields.csv),
[process retirement](../../archive/experiments/rt-live/image-intake-data/batch-29/workload-retirement.csv),
[journals](../../archive/experiments/rt-live/image-intake-data/batch-29/journals-parts.csv),
[entry checks](../../archive/experiments/rt-live/image-intake-data/batch-29/entry-byte-parts.csv).

Newly linked `mlock_drain_remote` has **3 observed compiled real-entry calls**
in the normal BusyBox window (generation1:1, generation2:2). The separate
native window observes2; different window lengths do not support a cost or
rate comparison. The other three new functions have observed zeros; all2,415
residents are unsampled. All20 observer attachments pass. **No new timing
samples or eligible observed scalar comparisons:** all2,419 individual
source/effect differentials and per-call median/tail costs remain unknown.
Workload equality and checked returns do not prove their shared-state
invariants or near-native cost.
[Arrivals](../../archive/experiments/rt-live/image-intake-data/batch-29/observed-arrivals.csv),
[counters](../../archive/experiments/rt-live/image-intake-data/batch-29/sampled-entry-counts.csv),
[attachments](../../archive/experiments/rt-live/image-intake-data/batch-29/sampled-attachments.csv),
[differential scope](../../archive/experiments/rt-live/image-intake-data/batch-29/sampled-differentials.csv).

Nine host refusals remain native: three trace callbacks exceed the native
entry register interface (7/6/6 arguments), four mmap helpers lack an entry
trace site, and two suffixed mmap aliases lack their source/native entry.
These are emission/link-eligibility refusals, not executed differential
failures. The shared ABI/entry class belongs to P/RT; no special-case stub,
address exception or arbitrary call adapter was added.
[Exact nested refusals](../../archive/experiments/rt-live/image-intake-data/batch-29/preparation.csv),
[classification](../../archive/experiments/rt-live/image-intake-data/batch-29/blocked-classes.csv).

The frozen named historical union moves 2422→2426
(+4), distinct from2,419 jointly active. Static extracts contain
4 new roots, 1,588 instruction rows, 37 body records
and 10 aligned native caller edges; no new timing inference follows.
All7,245 baseline canonical object/authority/final-IR references retain hashes,
and the executed main and diagnostic sources match their frozen copies.
[Code](../../archive/experiments/rt-live/image-intake-data/batch-29/code-counts.csv),
[instructions](../../archive/experiments/rt-live/image-intake-data/batch-29/instructions.csv),
[caller edges](../../archive/experiments/rt-live/image-intake-data/batch-29/native-callers.csv),
[baseline readback](../../archive/experiments/rt-live/image-intake-data/batch-29/baseline-readback.csv).

PoCs5/6 remain **not accepted** under the [route review](poc-route-review.csv).
The sleepable load result narrows a real blocker but does not finish either
acceptance experiment. Source-supplied inverse/lifetime contracts, joint
rollback across queued effects and real aliased objects, arbitrary sleeping
selected frames, two genuinely distinct stateful scheduler algorithms and
worker/IRQ compatibility remain open. Further fixture/hint-policy variants
stay stopped. The acceptance time-box ends21:26UTC; this checkpoint precedes that deadline and does
not claim an expired-deadline success. The separate four-arrival headline gain
does not turn this diagnostic into an accepted PoC. No layout migration or
state/effect rollback acceptance is claimed.

Raw: `results/rt-image-intake-20261017-01/batch-29/`, `application-29/` and
`open-next33-prepare/` under that parent. The three primary arms use retained
runtime358, hash/version in [images](../../archive/experiments/rt-live/image-intake-data/batch-29/images.csv),
LLVM18.1.3 source bodies and the inherited2048-subprogram/1m processing limits
unchanged. Exact source/authority inputs,18 published U tools plus38 retained
base-tool references, four new object/authority/final-IR triples, both control
objects, actual diagnostic executable/manager, logs, source audit and commands
are compressed in the [CRC-read archives](../../archive/experiments/rt-live/image-intake-data/batch-29/input-archives.csv).
The first diagnostic host build lacked transitive `function_views.h` and never
started KVM; its failed argv/output is retained separately. The corrected
source freezer copies that header in its original relative layout, before the
successful build and diagnostic guest. This repeats the existing frozen-header
lesson and grants no verifier credit. Previous pushed cleanup `f9892f917`
removed39,329 files/232,349,696 allocated bytes; this step's duplicate build and
raw paths retire only after this analysis and extracts are pushed.

After `439596064` was pushed, [retirement](../../archive/experiments/rt-live/image-intake-data/batch-29/retirement.csv) removed 39,631 completed files/248,147,968 allocated bytes across 11 owned preparation,raw,dump and build paths. Inventory was persisted before deletion and each completion retained. Raw directory citations above are now historical. All 7,260 canonical cohort-plus-one-repair object/authority/final-IR references,current/previous/ready manifests,runtime quarantine,both execution-image pairs,source/executable/refusal/rollback archives and per-process replays remain hash-identical. [Readback checks](../../archive/experiments/rt-live/image-intake-data/batch-29/retirement-checks.csv). All retained ZIPs passed full CRC before retirement;no live reader or foreign path was removed. Two reusable RT roots remain below3GiB.

### Batch30: three memory arrivals, one additional BusyBox-path member

**2,422 entries linked together (+3); 2,377 outside project
`kernel/ebpfos`, L1 remains45; kernel/sched272, canonical BusyBox147/1,012
(+1).** All2,419 preceding residents retain. A bounded ten-source cut through
completed WK batch193 emits six; three actually load and join the existing
cohort. The new canonical BusyBox member is `create_init_stack_vma`.
This is not a whole-image compiler/admission batch or new source-admission
credit. [Scopes](../../archive/experiments/rt-live/image-intake-data/batch-30/coverage-scopes.csv),
[functions](../../archive/experiments/rt-live/image-intake-data/batch-30/functions.csv),
[modules](../../archive/experiments/rt-live/image-intake-data/batch-30/modules.csv),
[all preparation](../../archive/experiments/rt-live/image-intake-data/batch-30/preparation.csv).

Separate native, normal switched and injected-failure four-vCPU/2GiB KVM boots
return controller0/errors0. Both switched arms install2,422 together and restore
all2,422 through20 quiescent journals each; **170,062 entry-byte checks
match**. Normal332 and forced335 complete BusyBox bodies equal native's2
oracle blocks. Normal includes2 final-cohort blocks; the forced26-byte
partial tail is excluded. Each complete block records384 successful checked
scheduler yields. All three arms reach `ECHILD` before restoration/program
release; forced cancellation drains one adopted descendant. This covers
controller-owned processes, not arbitrary sleeping kernel frames or workers.
[Arms](../../archive/experiments/rt-live/image-intake-data/batch-30/arms.csv),
[workload](../../archive/experiments/rt-live/image-intake-data/batch-30/workload.csv),
[yields](../../archive/experiments/rt-live/image-intake-data/batch-30/workload-yields.csv),
[process retirement](../../archive/experiments/rt-live/image-intake-data/batch-30/workload-retirement.csv),
[journals](../../archive/experiments/rt-live/image-intake-data/batch-30/journals-parts.csv),
[entry checks](../../archive/experiments/rt-live/image-intake-data/batch-30/entry-byte-parts.csv).

`create_init_stack_vma` records **389 actual compiled real-entry calls** in
the normal BusyBox window. `clear_vm_uninitialized_flag` and
`memalloc_restore_scope` have observed zeros; all2,419 residents are unsampled.
All18 observer attachments pass. No new timings or eligible observed scalar
comparisons are collected. All2,422 individual source/effect differentials
and per-call median/tail costs remain unknown; workload equality is narrower
evidence. [Observed arrivals](../../archive/experiments/rt-live/image-intake-data/batch-30/observed-arrivals.csv),
[counters](../../archive/experiments/rt-live/image-intake-data/batch-30/sampled-entry-counts.csv),
[attachments](../../archive/experiments/rt-live/image-intake-data/batch-30/sampled-attachments.csv),
[differential scope](../../archive/experiments/rt-live/image-intake-data/batch-30/sampled-differentials.csv).

Four host refusals retain their nested reasons: two trace callbacks need a
native register interface (7 and9 arguments), and two suffixed mmap aliases
lack their source/native entry. Three emitted functions remain native after
actual entry-load refusals, each reproduced in both copies of both switched
arms: `is_vmalloc_addr` and `is_vmalloc_or_module_addr` fail their diagnostic
caller's argument contract after2 processed instructions, before their own
body is independently checked; `mm_find_pmd` refuses the replacement hook's
scalar-or-void result requirement before instruction0. No NULL-argument
specialization, pointer contract or result-ABI exception is added. These are
caller/attachment eligibility stops, not executed differential failures or
three independently rejected source bodies. Normal/forced load failures3/3,
cold failures0/0; passing entries join without waiting for them.
[Full logs/PCs](../../archive/experiments/rt-live/image-intake-data/batch-30/load-refusals.csv),
[blocked classes and owners](../../archive/experiments/rt-live/image-intake-data/batch-30/blocked-classes.csv).

The frozen named historical union moves2,436→2,439 (+3), distinct from2,422
jointly active. Three new roots have2,894 static instruction rows,
56 body records and1 aligned native caller edge; this
is not a timing result. All7,257 preceding canonical object/authority/final-IR
references remain SHA256-identical. No ordinary component/binding instruction
or verifier rule/limit changes in this arrival step.
[Static extracts](../../archive/experiments/rt-live/image-intake-data/batch-30/code-counts.csv),
[instructions](../../archive/experiments/rt-live/image-intake-data/batch-30/instructions.csv),
[callers](../../archive/experiments/rt-live/image-intake-data/batch-30/native-callers.csv),
[baseline readback](../../archive/experiments/rt-live/image-intake-data/batch-30/baseline-readback.csv).

The three primary arms still boot retained runtime358, explicitly distinct
from the [new task-context image](task-syscall-context-analysis.md). No current
P context-contract or per-process acceptance claim is transferred to this
older image. PoCs5/6 remain not accepted under the existing
[time-box review](poc-route-review.csv); arbitrary sleeping selected frames,
queued effects, source inverse/lifetime obligations and two stateful scheduler
algorithms remain open. New timing studies remain stopped. Native source
callee coexistence uses the checked declared set; an all-eBPF kernel is not
established. LLVM18.1.3, inherited2048-subprogram ceiling and million processed
instruction budget remain unchanged.

Raw: `results/rt-image-intake-20261017-01/batch-30/`, `application-30/` and
`open-next34-prepare/` under that parent. Exact compiler/source/authority,
18 published tools plus38 retained base references, six emitted triples,
refusals, controllers, all primary outputs and commands are compressed in the
[CRC-read archives](../../archive/experiments/rt-live/image-intake-data/batch-30/input-archives.csv).
[Actual image identities](../../archive/experiments/rt-live/image-intake-data/batch-30/images.csv).
Previous pushed cleanup5913fc801 removed39,631 files/248,147,968 allocated bytes;
current duplicates retire only after their analysis and extracts are pushed.

After `4078c87b9` was pushed, [retirement](../../archive/experiments/rt-live/image-intake-data/batch-30/retirement.csv) removed 47,880 completed files/1,116,962,816 allocated bytes across 15 owned preparation,raw,dump and build paths. Inventory was persisted before deletion and each completion retained. Raw directory citations above are now historical. All 7,285 canonical cohort-plus-one-repair-plus-task-version object/authority/final-IR references,current/previous/ready manifests,runtime quarantine,both execution-image pairs,source/executable/refusal/rollback and new task/native replay archives and per-process replays remain hash-identical. [Readback checks](../../archive/experiments/rt-live/image-intake-data/batch-30/retirement-checks.csv). All retained ZIPs passed full CRC before retirement;no live reader or foreign path was removed. Two reusable RT roots remain below3GiB.

### Batch31: publish every passing source arrival with the retained cohort

**2,443 entries linked together (+21);2,398 outside project
`kernel/ebpfos`,L1 remains45;kernel/sched272,canonical BusyBox147/1,012
(+0).** All2,422 preceding residents retain. One bounded cut of
29 completed source offers through WK batch208 emits 21, and all 21 load at
their native entries. BusyBox membership is unchanged.
This consumes completed body admissions and is not another whole-image
compilation/admission batch. [Scopes](../../archive/experiments/rt-live/image-intake-data/batch-31/coverage-scopes.csv),
[functions](../../archive/experiments/rt-live/image-intake-data/batch-31/functions.csv),
[modules](../../archive/experiments/rt-live/image-intake-data/batch-31/modules.csv),
[preparation](../../archive/experiments/rt-live/image-intake-data/batch-31/preparation.csv).

Separate native, normal switched and forced-failure four-vCPU/2GiB KVM boots
return controller0/errors0. Both switched arms install2,443 together and
restore all2,443 through20 quiescent journals each;
**170,290 entry-byte checks match**. Normal 326 and forced 333 complete BusyBox bodies equal native's two oracle
blocks. Normal includes two complete final-cohort blocks; the forced
409-byte partial tail is excluded. Each complete block records384 successful checked
scheduler yields. All three arms reach `ECHILD` before binding restoration
and program release; descendant counts remain explicit. This controller-owned
process drain does not establish arbitrary sleeping kernel-frame quiescence.
[Arms](../../archive/experiments/rt-live/image-intake-data/batch-31/arms.csv),
[workload](../../archive/experiments/rt-live/image-intake-data/batch-31/workload.csv),
[yields](../../archive/experiments/rt-live/image-intake-data/batch-31/workload-yields.csv),
[retirement](../../archive/experiments/rt-live/image-intake-data/batch-31/workload-retirement.csv),
[journals](../../archive/experiments/rt-live/image-intake-data/batch-31/journals-parts.csv),
[entry bytes](../../archive/experiments/rt-live/image-intake-data/batch-31/entry-byte-parts.csv).

New-entry observations in the normal window total **14,955**:
`generic_write_checks` 14,951, `slub_cpu_dead` two, and `slub_cpu_setup` two.
Sixteen of the 21 arrivals are sampled; five are unmeasured. Zero counters
are observed zeros; the 2,422 residents are unsampled. All 80 observer
attachments pass with zero reported recursion misses. No new timings or
eligible scalar differentials. All 2,443
individual state/effect differentials and median/tail per-call costs remain
unknown; complete workload equality is narrower evidence.
[Arrivals](../../archive/experiments/rt-live/image-intake-data/batch-31/observed-arrivals.csv),
[counters](../../archive/experiments/rt-live/image-intake-data/batch-31/sampled-entry-counts.csv),
[attachments](../../archive/experiments/rt-live/image-intake-data/batch-31/sampled-attachments.csv),
[misses](../../archive/experiments/rt-live/image-intake-data/batch-31/sampled-misses.csv),
[differential scope](../../archive/experiments/rt-live/image-intake-data/batch-31/sampled-differentials.csv).

Eight host refusals retain their complete nested evidence: six logical
argument-layout stops,`count_strings_kernel`'s exported argument contract,
and `do_truncate`'s poison executable operand/source-prototype mismatch.
All 21 emitted arrivals load: normal/forced load failures 0/0 and cold
failures 0/0.
No per-function pointer/argument exception, bytecode concealment or verifier
relaxation is added. Passing functions join without waiting for refused
functions; caller/attachment stops are not individual source-body differential
failures. [Owners and full diagnostics](../../archive/experiments/rt-live/image-intake-data/batch-31/blocked-classes.csv),
[actual load outcomes](../../archive/experiments/rt-live/image-intake-data/batch-31/arms.csv).

The committed historical named table was frozen before these boots:
2457→2468 (+11) by union with
this common cohort. It already contains ten of the21 offered names from WK's
independent ready-entry round; those are not new unique credit here. This
historical union is distinct from2,443 active together. All7,266 preceding
canonical object/authority/final-IR references remain SHA256-identical.
Static new-root extracts retain15,272 instructions,324 body records
and26 aligned native caller edges; no performance inference.
[Readback](../../archive/experiments/rt-live/image-intake-data/batch-31/baseline-readback.csv),
[static code](../../archive/experiments/rt-live/image-intake-data/batch-31/code-counts.csv),
[instruction parts](../../archive/experiments/rt-live/image-intake-data/batch-31/instructions-parts.csv),
[callers](../../archive/experiments/rt-live/image-intake-data/batch-31/native-callers.csv).

These three common-cohort boots retain runtime358. The separately pushed
[observer-free task-only leases](task-only-leases-analysis.md) run the current
task-context image and do not add four new unique functions. Explicit
representation,synchronization/lock-order,ownership/lifetime,callback,
in-flight,migration and rollback obligations remain. PoCs5/6 are not accepted:
sleeping selected frames,queued descendant effects,two layout versions,
automatic inverse/lifetime composition and two genuinely different stateful
scheduler algorithms remain open. The21:26 UTC deadline has not expired at
this publication. No claim of zero call overhead or all-eBPF boot follows.
No compiler/verifier/JIT/budget/KOperation change is made; LLVM18.1.3 and the
inherited2048-subprogram/million-processed-instruction limits retain.

Raw:`results/rt-image-intake-20261017-01/batch-31/`, `application-31/`
and `open-next35-prepare/` under that parent. Source/IR/authorities,18 published
tools plus38 base references,controllers,refusals,all primary outputs and
actual commands retain in [CRC-read replay archives](../../archive/experiments/rt-live/image-intake-data/batch-31/input-archives.csv).
[Image identities](../../archive/experiments/rt-live/image-intake-data/batch-31/images.csv).
A host setup initially read the wrong next-batch baseline pathname and failed
before KVM;the corrected recipe explicitly uses the preceding2,422 manifest.
No guest receipt or admission came from that failed setup.
Prior cleanupf61b3e905 removed344 files/15,806,464 allocated bytes;this batch's
owned duplicate trees retire after analysis and extracts push.

After `51246a1f4` was pushed, [retirement](../../archive/experiments/rt-live/image-intake-data/batch-31/retirement.csv) removed 41,036 completed files/257,056,768 allocated bytes across 10 owned preparation,raw,dump and build paths. Inventory was persisted before deletion and each completion retained. Raw directory citations above are now historical. All 7,348 canonical cohort-plus-one-repair-plus-task-version object/authority/final-IR references,current/previous/ready manifests,runtime quarantine,all three execution-image pairs,source/executable/refusal/rollback and new task/native replay archives and per-process replays remain hash-identical. [Readback checks](../../archive/experiments/rt-live/image-intake-data/batch-31/retirement-checks.csv). All retained ZIPs passed full CRC before retirement;no live reader or foreign path was removed. Two reusable RT roots remain below3GiB.

### Batch32: seven filesystem arrivals,including one BusyBox-path member

**2,450 entries linked together (+7);2,405 outside project `kernel/ebpfos`,
L1 remains45;kernel/sched272,canonical BusyBox148/1,012 (+1).** A bounded
13-offer cut through completed WK batch212 emits seven;all seven bind at
their actual entries with every preceding2,443 resident. New BusyBox member
`generic_update_time` records552 actual compiled calls in the normal workload
window. The other six arrivals have observed zeros;old residents are
unsampled. This is linking of previously admitted originals,not another
whole-image compiler/admission batch.
[Scopes](../../archive/experiments/rt-live/image-intake-data/batch-32/coverage-scopes.csv),
[functions](../../archive/experiments/rt-live/image-intake-data/batch-32/functions.csv),
[modules](../../archive/experiments/rt-live/image-intake-data/batch-32/modules.csv),
[observations](../../archive/experiments/rt-live/image-intake-data/batch-32/observed-arrivals.csv).

Separate native,normal switched and forced-failure four-vCPU/2GiB KVM boots
return controller0/errors0. Both switched arms install and restore all2,450
through21 quiescent journals each;185,078 entry-byte checks match. Normal338
and forced332 complete BusyBox bodies equal native's two oracle blocks.
Normal includes two complete final-cohort blocks;the forced451-byte tail is
excluded. Every complete block checks384 successful scheduler yields.
All arms reach ECHILD before restoration and executable release;this covers
controller-owned processes,not arbitrary kernel sleeping-frame quiescence.
[Arms](../../archive/experiments/rt-live/image-intake-data/batch-32/arms.csv),
[workload](../../archive/experiments/rt-live/image-intake-data/batch-32/workload.csv),
[yields](../../archive/experiments/rt-live/image-intake-data/batch-32/workload-yields.csv),
[drain](../../archive/experiments/rt-live/image-intake-data/batch-32/workload-retirement.csv),
[journals](../../archive/experiments/rt-live/image-intake-data/batch-32/journals-parts.csv),
[entry-byte parts](../../archive/experiments/rt-live/image-intake-data/batch-32/entry-byte-parts.csv).

All35 observer attachments pass,with zero reported recursion misses. No new
timing samples or eligible scalar differentials. All2,450 individual
state/effect differentials and per-call median/tail costs remain unknown;
whole-workload equality is narrower evidence.
[Attachments](../../archive/experiments/rt-live/image-intake-data/batch-32/sampled-attachments.csv),
[misses](../../archive/experiments/rt-live/image-intake-data/batch-32/sampled-misses.csv),
[cost scope](../../archive/experiments/rt-live/image-intake-data/batch-32/sampled-costs.csv),
[differential scope](../../archive/experiments/rt-live/image-intake-data/batch-32/sampled-differentials.csv).

Six host refusals remain explicit: `__d_alloc` and `iput` retain poison
executable operands;`in_group_or_capable`,`mode_strip_sgid` and
`setattr_should_drop_sgid` fail logical argument layout;`inode_set_ctime_to_ts`
has a native entry that omits a used formal. None is bypassed. Actual load
and cold failures are0/0 in both switched arms. There is no verifier,JIT,
budget,KOperation or compiler rule change in this common-cohort step.
[Preparation](../../archive/experiments/rt-live/image-intake-data/batch-32/preparation.csv),
[classes and owners](../../archive/experiments/rt-live/image-intake-data/batch-32/blocked-classes.csv).

The frozen committed historical named union moves2,468→2,475 (+7),distinct
from2,450 active together. All7,329 preceding canonical object/authority/IR
references remain SHA256-identical. Seven new roots retain3,017 static
instruction rows and11 aligned native caller edges;not a performance result.
[Readback](../../archive/experiments/rt-live/image-intake-data/batch-32/baseline-readback.csv),
[static bodies](../../archive/experiments/rt-live/image-intake-data/batch-32/code-counts.csv),
[instruction parts](image-intake-data/batch-32/instructions-parts.csv),
[callers](../../archive/experiments/rt-live/image-intake-data/batch-32/native-callers.csv).

These three boots retain runtime358. The separately running task-entry type
retention/unused-formal repair is not used or credited here;its additional
checker binary in the input archive was diagnostic-only for this cut.
The original producer checker remains unchanged. Earlier observer-free
four-export task leases remain independently verified;PoCs5/6 still lack
selected sleeping-frame,queued-effect/two-layout and different stateful
scheduler-algorithm composition. No acceptance or expired-timebox claim.

Raw:`results/rt-image-intake-20261017-01/batch-32/` and
`open-next36-prepare/` under its parent. Exact compiler inputs,source,
authorities,tools,controllers,all three output tarballs and actual commands
remain in CRC-read [replay archives](../../archive/experiments/rt-live/image-intake-data/batch-32/input-archives.csv).
[Images](../../archive/experiments/rt-live/image-intake-data/batch-32/images.csv). Prior cleanup4dc367b56
removed41,036 files/257,056,768 allocated bytes;current owned duplicates retire
after this analysis and extracts are pushed. Two reusable RT build roots stay.

After `3c9559759` was pushed, [retirement](../../archive/experiments/rt-live/image-intake-data/batch-32/retirement.csv) removed 40,121 completed files/243,650,560 allocated bytes across 10 owned preparation,raw,dump and build paths. Inventory was persisted before deletion and each completion retained. Raw directory citations above are now historical. All 7,369 canonical cohort-plus-one-repair-plus-task-version object/authority/final-IR references,current/previous/ready manifests,runtime quarantine,all three execution-image pairs,source/executable/refusal/rollback and new task/native replay archives and per-process replays remain hash-identical. [Readback checks](../../archive/experiments/rt-live/image-intake-data/batch-32/retirement-checks.csv). All retained ZIPs passed full CRC before retirement;no live reader or foreign path was removed. Two reusable RT roots remain below3GiB.

### Batch33: twelve filesystem arrivals and live task composition

**2,462 entries linked together (+12);2,417 outside project `kernel/ebpfos`,
L1 remains45;kernel/sched272,canonical BusyBox149/1,012 (+1).** The bounded
23-offer cut through WK batch225 emits13 originals. Twelve bind with every
preceding2,450 resident;`m_start` keeps its native body after the entry-load
interface refuses a pointer result. New BusyBox-path member `sync_lazytime`
records780 actual compiled calls;the other eleven arrivals have sampled zero,
and old residents are unsampled. [Functions](../../archive/experiments/rt-live/image-intake-data/batch-33/functions.csv),
[scopes](../../archive/experiments/rt-live/image-intake-data/batch-33/coverage-scopes.csv),
[observations](../../archive/experiments/rt-live/image-intake-data/batch-33/observed-arrivals.csv).

Separate native,normal and forced-failure four-CPU/2GiB KVM boots return0/errors0.
Both switched arms install/restore all2,462 through21 quiescent journals each.
All185,240 entry-byte checks match. Normal339 complete BusyBox blocks and
forced349 equal native's two oracle blocks;normal includes two complete final
cohort blocks. The forced409-byte partial tail is excluded. Every complete
block checks384 successful scheduler yields. All three arms reach ECHILD
before restoration/release. [Arms](../../archive/experiments/rt-live/image-intake-data/batch-33/arms.csv),
[workload](../../archive/experiments/rt-live/image-intake-data/batch-33/workload.csv),
[yields](../../archive/experiments/rt-live/image-intake-data/batch-33/workload-yields.csv),
[drain](../../archive/experiments/rt-live/image-intake-data/batch-33/workload-retirement.csv),
[journals](../../archive/experiments/rt-live/image-intake-data/batch-33/journals-parts.csv),
[entry-byte checks](../../archive/experiments/rt-live/image-intake-data/batch-33/entry-byte-parts.csv).

The one entry-load refusal occurs in both O0/O2 copies in both switched guests:
`m_start`,EINVAL,`replacement requires a scalar or void result`,processed0.
This is an entry-interface refusal,not reversal of WK's own-body admission.
Ten host refusals remain:one nine-register entry,two init-text entries,two
emitted native argument-contract refusals,two source-prototype layouts,one
missing source/native entry,one absent trace site and one logical argument
layout. No per-function workaround or verifier relaxation. [Preparation](../../archive/experiments/rt-live/image-intake-data/batch-33/preparation.csv),
[classes/owners](../../archive/experiments/rt-live/image-intake-data/batch-33/blocked-classes.csv),
[exact entry failures](../../archive/experiments/rt-live/image-intake-data/batch-33/entry-load-refusals.csv).
Both switched arms report one load failure/zero cold failures.

All61 observer attachments pass and all reported recursion misses are0.
There are no new timing samples or eligible scalar differentials. Per-function
state/effect differentials and median/tail costs remain unknown;whole-workload
equality is narrower evidence. [Attachments](../../archive/experiments/rt-live/image-intake-data/batch-33/sampled-attachments.csv),
[misses](../../archive/experiments/rt-live/image-intake-data/batch-33/sampled-misses.csv),
[costs](../../archive/experiments/rt-live/image-intake-data/batch-33/sampled-costs.csv),
[differentials](../../archive/experiments/rt-live/image-intake-data/batch-33/sampled-differentials.csv).

The frozen prior named union plus this cohort,2,482→2,494(+12),is separate from2,462 active together.
Post-run readback checks all7,350 preceding canonical references against prior
pushed Batch32 goldens;it is not an invented pre-run capture. Twelve new roots
retain5,937 decoded instruction rows and19 aligned native caller edges. This
uses the previously verified unused-complete-object ABI audit binary,with its
exact earlier compiler/header closure retained;no new compiler,verifier,JIT,
budget or KOperation rule is introduced in this source cut.
[Readback](../../archive/experiments/rt-live/image-intake-data/batch-33/baseline-readback.csv),
[compiler identity](../../archive/experiments/rt-live/image-intake-data/batch-33/compiler-source-reference.csv),
[static counts](../../archive/experiments/rt-live/image-intake-data/batch-33/code-counts.csv),
[instructions](../../archive/experiments/rt-live/image-intake-data/batch-33/instructions.csv),
[callers](../../archive/experiments/rt-live/image-intake-data/batch-33/native-callers.csv).

The per-process step was separately pushed as16dbf159c:
[live task derivation](task-derive-analysis.md). Verified cold BPF merges a
base view plus sparse updates into11 actual syscall exports,without reloading
20 resident target graphs. Two native/compiled KVM guests pass114 functional
rows/eight BusyBox blocks/125 graph observations;one peer stays asleep while
the other selects its derived view. Four failures preserve source frames and
FD counts;source views retire independently and all21 target IDs disappear
before task exit. Actual new task-view munmap executes once,but already belongs
to this common cohort,so it adds no global name. No target hot instruction is
added by composition;existing task-table load/indirect dispatch remains and
per-call costs are unknown. PoCs5/6 remain unaccepted:two stateful algorithms,
queued two-layout effect inverses and worker/IRQ closure remain open. The fixed
21:26 UTC deadline is still future at this report;no acceptance or expired-time
claim. Runtime358 and the separate task image retain distinct identities.

Raw:`results/rt-image-intake-20261017-01/batch-33/` and its sibling
`open-next37-prepare/`. [Replay](../../archive/experiments/rt-live/image-intake-data/batch-33/input-archives.csv)
retains exact units,authorities,tools,controllers,all three output tarballs and
commands. [Images](../../archive/experiments/rt-live/image-intake-data/batch-33/images.csv). Prior live-derivation
cleanup removed461 files/69,697,536 allocated bytes,with7,412 canonical refs
unchanged. Current owned builds/raw retire after this evidence push;two RT
build roots stay. No whole-image compiler/admission batch ran.

After `4b6af6b90` was pushed, [retirement](../../archive/experiments/rt-live/image-intake-data/batch-33/retirement.csv) removed 40,915 completed files/256,114,688 allocated bytes across 10 owned preparation,raw,dump and build paths. Inventory was persisted before deletion and each completion retained. Raw directory citations above are now historical. All 7,448 canonical cohort-plus-one-repair-plus-task-version object/authority/final-IR references,current/previous/ready manifests,runtime quarantine,all four execution-image pairs,source/executable/refusal/rollback and new task/native replay archives and per-process replays remain hash-identical. [Readback checks](../../archive/experiments/rt-live/image-intake-data/batch-33/retirement-checks.csv). All retained ZIPs passed full CRC before retirement;no live reader or foreign path was removed. Two reusable RT roots remain below3GiB.

The [canonical readback](../../archive/experiments/rt-live/image-intake-data/batch-33/canonical-readback.csv) at2026-10-17T21:01:30Z records **2,538 named linked functions across checked workstream cohorts**,of which2,462 are the common RT cohort. Concurrent scoped workstream gains account for the additional44 names beyond the isolated2,482+12 comparison above. Scheduler286/827 and BusyBox151/1,012 are union counts;the common cohort remains272/149. No new compiler or KVM run was needed for this committed-table readback.

### Batch34: apply the next fifteen admitted entries; close the incomplete acceptance attempt

**2,477 entries linked together (+15);2,432 outside project `kernel/ebpfos`,
L1 45;scheduler 272,canonical BusyBox 149/1,012.** One bounded
cut of23 fresh completed WK offers emits15 originals and preserves all2,462
preceding residents. Eight host preparations refuse honestly:three init-text entries,three missing
source/native entries,one six-native-register entry and one logical argument
layout. [Class counts/owners](../../archive/experiments/rt-live/image-intake-data/batch-34/blocked-summary.csv).
This reuses the
existing generic on-demand linker and the unchanged checked native boundary.
[Functions](../../archive/experiments/rt-live/image-intake-data/batch-34/functions.csv),
[preparation](../../archive/experiments/rt-live/image-intake-data/batch-34/preparation.csv),
[refusal classes](../../archive/experiments/rt-live/image-intake-data/batch-34/blocked-classes.csv).

Separate native,normal and forced-rollback KVM boots all return0/errors0.
Both switched arms activate and restore 2,477 entries;normal uses21
quiescent journals,forced uses21;all185,462 entry-byte
checks match their actual resolved targets. Native runs separately with
no replacement targets. Normal completes358
BusyBox blocks,forced338;all complete bodies
match native's2 oracle blocks. Partial tails
(0 normal/205
forced bytes) are excluded. Each complete block checks384 successful scheduler
yields. ECHILD precedes code restoration/release in all arms.
[Arms](../../archive/experiments/rt-live/image-intake-data/batch-34/arms.csv),
[workload](../../archive/experiments/rt-live/image-intake-data/batch-34/workload.csv),
[yields](../../archive/experiments/rt-live/image-intake-data/batch-34/workload-yields.csv),
[drain](../../archive/experiments/rt-live/image-intake-data/batch-34/workload-retirement.csv),
[journals](../../archive/experiments/rt-live/image-intake-data/batch-34/journals-parts.csv),
[entry bytes](../../archive/experiments/rt-live/image-intake-data/batch-34/entry-byte-parts.csv).

New targets record276 actual normal-arm compiled calls,with every per-function
count retained. 75 observer attachments pass;all reported recursion
misses are0. Unobserved entries are linked-only evidence. Per-function semantic
differentials and median/tail costs remain unknown;whole-workload equality is
narrower evidence. No new timing study ran.
[Observations](../../archive/experiments/rt-live/image-intake-data/batch-34/observed-arrivals.csv),
[costs](../../archive/experiments/rt-live/image-intake-data/batch-34/sampled-costs.csv),
[differentials](../../archive/experiments/rt-live/image-intake-data/batch-34/sampled-differentials.csv).

All7,386 preceding canonical object/authority/final-IR references match prior
pushed Batch33 goldens on durable post-normal and post-run readbacks.
The setup also hashed them,but its first receipt was overwritten during the
post-normal comparison;no separate retained pre-run capture is claimed. Exact inherited compiler
binary/header closure remains retained;no compiler rule,kernel,verifier,JIT,
budget or KOperation changes. Frozen prior named union2538 plus this
cut becomes2544(+6 new names);9 of the new
common arrivals were already named in separate workstream cohorts. This is separate
from2,477 active together and from concurrent other-workstream additions.
[Reference checks](../../archive/experiments/rt-live/image-intake-data/batch-34/baseline-readback.csv),
[scopes](../../archive/experiments/rt-live/image-intake-data/batch-34/coverage-scopes.csv),
[compiler source](../../archive/experiments/rt-live/image-intake-data/batch-34/compiler-source-reference.csv),
[static counts](../../archive/experiments/rt-live/image-intake-data/batch-34/code-counts.csv).

The current six-hour acceptance attempt is closed at2026-10-17T21:14:43Z **without accepting
PoCs5/6**;its disposition was separately pushed as3bb070190 before the21:26
deadline. Existing [task derivation](task-derive-analysis.md) proves cold sparse
composition,selected sleeping frames and graph retirement. The effect-prefix,
alias/migration and sleeping-call pieces have not been composed with queued
descendants and two live layouts (#5). O0/O2 and hint policies are not two
stateful algorithms;worker/IRQ ownership and automatically derived common
writer invariants remain open (#6). ABI agreement does not establish those
semantic obligations. The request transport already requires serialized callers
or a manager per task;the last controller uses separate managers,so inspection
found no new race to claim or repair. No acceptance criterion is weakened.
[Timebox disposition](../../archive/experiments/rt-live/image-intake-data/batch-34/acceptance-timebox.csv).
This bounded arrival application moves the common headline by15;that gain
belongs to already verified functions,not to an unaccepted compatibility rule.
No whole-image compiler/admission batch ran and no other workstream was awaited.

Two host attempts failed before KVM:the first referenced the retired Batch33
workload binary;the retry encountered the first attempt's existing staging path.
The corrected command uses the retained Batch34 workload and a fresh owned work
path. Both failed commands/logs/build snapshots remain in executables.zip and
provide no execution credit.

Raw:`results/rt-image-intake-20261017-01/batch-34/` and sibling
`open-next38-prepare/`. [Exact replay archives](../../archive/experiments/rt-live/image-intake-data/batch-34/input-archives.csv)
retain units,authorities,tools,controllers,commands and all three output tarballs.
[Images](../../archive/experiments/rt-live/image-intake-data/batch-34/images.csv). Current completed raw and build
duplicates retire after this evidence push;two reusable RT roots stay.

After `7371ed47a` was pushed, [retirement](../../archive/experiments/rt-live/image-intake-data/batch-34/retirement.csv) removed 41,288 completed files/270,213,120 allocated bytes across 12 owned preparation,raw,dump and build paths. Inventory was persisted before deletion and each completion retained. Raw directory citations above are now historical. All 7,493 canonical cohort-plus-one-repair-plus-task-version object/authority/final-IR references,current/previous/ready manifests,runtime quarantine,all four execution-image pairs,source/executable/refusal/rollback and new task/native replay archives and per-process replays remain hash-identical. [Readback checks](../../archive/experiments/rt-live/image-intake-data/batch-34/retirement-checks.csv). All retained ZIPs passed full CRC before retirement;no live reader or foreign path was removed. Two reusable RT roots remain below3GiB.

The [committed canonical readback](../../archive/experiments/rt-live/image-intake-data/batch-34/canonical-readback.csv) at2026-10-17T21:32:06Z records2,548 named linked functions and an RT common cohort of2,477. Current verified Batch34 is2,477 jointly active. Includes current RT cohort:True. The named union combines separate checked image/cohort runs;it is not a common resident count. No new compiler/KVM run supplied this table readback.

Cleanup label correction:the title of `f695d8606` says Batch33;the committed [retirement inventory](../../archive/experiments/rt-live/image-intake-data/batch-34/retirement.csv) and its41,288 files/270,213,120 allocated bytes belong to **Batch34**,after `7371ed47a` was pushed. The inventory paths and retained-reference checks are correct;the prior Batch33 archives remain retained.

### Batch35: seven fresh arrivals linked; entry-site refusals remain explicit

**2,484 entries active together (+7); 2,439 outside project
`kernel/ebpfos`, L1 45; scheduler 272, canonical BusyBox
149/1,012.** This bounded preparation selects 32 previously unattempted,
completed WK offers from 37 fresh names (21 library functions first, then 11 ACPI
functions). Seven ACPI bodies emit. All 7 load at their real Linux entries
alongside the preceding 2,477 residents. No new compiler rule or native boundary
exception is introduced. There were no fresh offered scheduler or canonical
BusyBox names in this snapshot; 83 offered/unlinked scheduler names had already
been attempted, so this cut adds neither scheduler nor BusyBox names.
[Functions](../../archive/experiments/rt-live/image-intake-data/batch-35/functions.csv),
[preparation](../../archive/experiments/rt-live/image-intake-data/batch-35/preparation.csv),
[selection](../../archive/experiments/rt-live/image-intake-data/batch-35/selection.csv),
[scopes](../../archive/experiments/rt-live/image-intake-data/batch-35/coverage-scopes.csv).

The 25 host refusals are 20 `no_entry_trace_site`,three
`outside_live_core_text`,one `emitted_native_contract_result`,and one
`poison_control` (`__rhltable_init_noprof`:undefined executable operands caught
by the source-completion audit). They stay native. Earlier own-body admission
alone does not establish source-complete real-entry replacement. No untraced
entry prologue is relocated and no private trampoline/JIT is added to bypass
these refusals. [Class counts/owners](../../archive/experiments/rt-live/image-intake-data/batch-35/blocked-summary.csv),
[raw diagnostic extracts](../../archive/experiments/rt-live/image-intake-data/batch-35/blocked-classes.csv).

Separate native,normal and forced-rollback KVM boots return 0/errors 0.
Both switched arms activate and restore 2,484 entries;normal uses
21 quiescent journals and forced uses 21.
All 185,622 entry-byte checks match the actual resolved targets.
Native has no replacement targets. Normal completes
385 BusyBox blocks and forced completes
367;every complete body equals native's
2 oracle blocks. Partial tails
(0 normal/145
forced bytes) are excluded. Every complete block checks 384 successful scheduler
yields;the final normal cohort has 2
complete blocks. ECHILD precedes binding restoration and program release in all
arms. The oracle is a separate boot of the same L1-enabled Linux image,not a
separately built stock kernel.
[Arms](../../archive/experiments/rt-live/image-intake-data/batch-35/arms.csv),
[workload](../../archive/experiments/rt-live/image-intake-data/batch-35/workload.csv),
[yields](../../archive/experiments/rt-live/image-intake-data/batch-35/workload-yields.csv),
[drain](../../archive/experiments/rt-live/image-intake-data/batch-35/workload-retirement.csv),
[journals](../../archive/experiments/rt-live/image-intake-data/batch-35/journals-parts.csv),
[entry bytes](../../archive/experiments/rt-live/image-intake-data/batch-35/entry-byte-parts.csv),
[images](../../archive/experiments/rt-live/image-intake-data/batch-35/images.csv).

New arrivals record 0 normal-arm compiled calls,with per-function counts
retained. 35 removable observer attachments pass;all reported
recursion misses are 0. All seven new targets have zero calls and receive **linked-only** credit;
whole-workload equality does not establish their execution or semantic differential.
Per-function differentials and median/tail costs remain unknown. No new timing
study ran. Static JIT/native/caller instruction counts and disassemblies remain
in the replay output and CSVs;they are not latency evidence.
[Calls](../../archive/experiments/rt-live/image-intake-data/batch-35/observed-arrivals.csv),
[costs](../../archive/experiments/rt-live/image-intake-data/batch-35/sampled-costs.csv),
[differentials](../../archive/experiments/rt-live/image-intake-data/batch-35/sampled-differentials.csv),
[static counts](../../archive/experiments/rt-live/image-intake-data/batch-35/code-counts.csv).

All 7,431 preceding canonical object/authority/final-IR references match the
prior pushed Batch34 goldens on three separately retained receipts:before any
Batch35 boot,after normal and after forced rollback. Frozen compiler binaries
match the preceding archive. No kernel,verifier,budget,JIT,KOperation or hot-path
change. Frozen prior named union 2,555 plus this cut becomes
2,562 (+7);this historical union is distinct from the
2,484 jointly active cohort and excludes concurrent additions after the frozen
selection. [Reference checks](../../archive/experiments/rt-live/image-intake-data/batch-35/baseline-readback.csv),
[compiler references](../../archive/experiments/rt-live/image-intake-data/batch-35/compiler-source-reference.csv).

Per-process usefulness2 remains the earlier two SQLite clients with 5.58%/6.35%
gain over the best tested single global policy,and task-local trial rollback
remains 326 checks with a live peer. Those bounded results retain their own
[compatibility scope](policy-conflict/analysis.md) and
[rollback limits](policy-conflict/rollback-analysis.md);this arrival test neither
broadens them nor claims zero per-call dispatch overhead. General acceptance
PoCs5/6 remain **unaccepted**:queued two-layout inverse-effect closure,two
stateful implementations and worker/IRQ/common-writer obligations are still
open. Their prior closed timebox is not restarted. This headline gain belongs
to previously verified arrivals,not to an accepted new compatibility rule.
No whole-image compiler/admission batch ran and no workstream was awaited.

Raw:`results/rt-image-intake-20261017-01/batch-35/` and sibling
`open-next39-prepare/`. [Replay archives](../../archive/experiments/rt-live/image-intake-data/batch-35/input-archives.csv)
retain all selected units,source authorities,exact frozen tools/control closure,
commands,three output tarballs and static machine-code comparisons. Expanded
completed duplicates retire only after this evidence is pushed;canonical
artifacts and two reusable RT build roots stay.

After `58cd5cebc` was pushed,[retirement](../../archive/experiments/rt-live/image-intake-data/batch-35/retirement.csv) removed 41,637 completed raw/build files/251,547,648 allocated bytes across10 owned paths. Inventory was persisted before deletion. Raw directory citations above are now historical;all7,452 current canonical object/authority/final-IR references,prior/current manifests,quarantine,three before/after readbacks,two image pairs and all replay archives remain hash-identical. All21 retained ZIPs passed CRC. [Readback checks](../../archive/experiments/rt-live/image-intake-data/batch-35/retirement-checks.csv). No live reader or foreign path was removed;two reusable RT roots remain below3GiB.

### Batch36: apply the next bounded arrival cut after closing unsupported transport

**2,494 jointly linked entries (+10); 2,449 outside project
`kernel/ebpfos`, L1 45; scheduler 272, canonical BusyBox 149/1,012.**
A maximum 16-offer preparation freezes 14 fresh completed WK offers and emits 10.
Four init/exit-text entries refuse `outside_live_core_text` and are left unbound.
The earlier read-only diagnosis saw 11 fresh names;three arrived before the
preparation snapshot was frozen. There are no fresh scheduler or canonical
BusyBox names in this snapshot. All 2,484 preceding residents are preserved;
10 new originals link at their own real Linux entries with the existing
on-demand framework. Newly emitted but unlinked: 0,with actual load/cold
refusals retained in the arm tables. No function-specific adapter or new rule
is introduced. [Functions](../../archive/experiments/rt-live/image-intake-data/batch-36/functions.csv),
[selection](../../archive/experiments/rt-live/image-intake-data/batch-36/selection.csv),
[preparation](../../archive/experiments/rt-live/image-intake-data/batch-36/preparation.csv),
[host refusal classes](../../archive/experiments/rt-live/image-intake-data/batch-36/blocked-classes.csv).

Separate native,normal and forced-rollback KVM boots return 0/errors 0.
Both switched arms activate and restore 2,494 entries through
21/21 quiescent journals. All 185,764
entry-byte checks match their actual resolved targets. Native has no replacement
targets. Native/normal/forced complete 2/345/348 BusyBox blocks,with every complete body native-equal and 384 checked successful
scheduler yields per block. The final normal cohort has
2 complete blocks. Partial tails
(0 normal/139
forced bytes) are excluded. Observed ECHILD precedes binding restoration and
program release for the controller-owned workload in every arm. This is a
separate native boot of the same L1-enabled image,not a separately built stock
kernel. [Arms](../../archive/experiments/rt-live/image-intake-data/batch-36/arms.csv),
[workload](../../archive/experiments/rt-live/image-intake-data/batch-36/workload.csv),
[yields](../../archive/experiments/rt-live/image-intake-data/batch-36/workload-yields.csv),
[drain](../../archive/experiments/rt-live/image-intake-data/batch-36/workload-retirement.csv),
[journals](../../archive/experiments/rt-live/image-intake-data/batch-36/journals-parts.csv),
[entry bytes](../../archive/experiments/rt-live/image-intake-data/batch-36/entry-byte-parts.csv),
[images](../../archive/experiments/rt-live/image-intake-data/batch-36/images.csv).

New roots record 0 actual compiled calls across 0 of 10 arrivals
in the normal guest,which runs BusyBox and CPU-hotplug control. Counts do not
attribute a call to BusyBox alone. 10 new roots receive linked-only
credit. Per-function semantic differentials and median/tail costs remain
unknown;whole-workload equality is narrower evidence. No new timing study ran.
All 50 removable observer attachments succeed;all reported
recursion misses are 0. Static JIT/native/caller machine-code comparisons are
retained without a latency claim.
[Calls](../../archive/experiments/rt-live/image-intake-data/batch-36/observed-arrivals.csv),
[cost cells](../../archive/experiments/rt-live/image-intake-data/batch-36/sampled-costs.csv),
[differential cells](../../archive/experiments/rt-live/image-intake-data/batch-36/sampled-differentials.csv),
[static counts](../../archive/experiments/rt-live/image-intake-data/batch-36/code-counts.csv).

All 7,452 preceding canonical object/authority/final-IR references match pushed
Batch35 goldens before any Batch36 boot,after normal and after forced rollback.
The three receipts remain separate. Exact compiler binaries match the preceding
replay;kernel,verifier,JIT,budgets,KOperations and ordinary call paths are
unchanged. Frozen prior named union 2,576 plus this cut becomes
2,586 (+10);this combines separately checked cohorts,
is distinct from 2,494 jointly active here,and excludes concurrent publications
after selection. [Readbacks](../../archive/experiments/rt-live/image-intake-data/batch-36/baseline-readback.csv),
[scope counts](../../archive/experiments/rt-live/image-intake-data/batch-36/coverage-scopes.csv),
[compiler references](../../archive/experiments/rt-live/image-intake-data/batch-36/compiler-source-reference.csv).

The attempted queued task-view transfer was [closed unaccepted](policy-conflict/queue-attempt-analysis.md)
and pushed as `8d410ab3d` before this runtime result. Native setup stopped before
child launch or policy selection;an independent same-image KVM probe recorded
socketpair−1/ENOSYS38 on the retained NET-disabled image. No compiled guest or
SCM_RIGHTS graph lifetime is claimed. Its source was restored to the preceding
pushed runtime,and exact failed source/binary/raw remain archived. Repeating
already accepted pipe/pidfd/shared-file-table alternatives would not fill that
queued-message gap. Work moved directly to this independent 14-offer application;
no operator or workstream was awaited.

Per-process usefulness2 remains 5.58%/6.35% over the best tested global policy.
The [close-recovery fix](policy-conflict/close-analysis.md) remains 384 checks,
24 probe-free leases and 14 required peer overlaps,with no new hot instructions.
Both retain their own bounded compatibility contracts and existing task-table
load/indirect dispatch. General PoCs #5/#6 remain unaccepted;queued two-layout
state/effect inverse closure,two stateful implementations and worker/IRQ/common
writer obligations are still open. No acceptance criterion or closed timebox is
reset. This gain belongs to previously verified arrivals,not an accepted new
compatibility rule. No whole-image compiler/admission batch ran.

Raw:`results/rt-image-intake-20261017-01/batch-36/` and sibling
`open-next40-prepare/`. [Replay archives](../../archive/experiments/rt-live/image-intake-data/batch-36/input-archives.csv)
retain exact selected source,authority,tools,controller closure,commands,all
three output tarballs and machine-code dumps. Completed expanded duplicates
retire after evidence publication;canonical artifacts and two reusable RT roots
stay.

After `a9704de85` was pushed,[retirement](../../archive/experiments/rt-live/image-intake-data/batch-36/retirement.csv) removed 41,022 completed raw/build files/245,284,864 allocated bytes across10 owned paths. Inventory was persisted before deletion. Raw directory citations above are now historical;all7,482 current canonical object/authority/final-IR references,prior/current manifests,quarantine,three before/after readbacks,two image pairs and all replay archives remain hash-identical. All21 retained ZIPs passed CRC. [Readback checks](../../archive/experiments/rt-live/image-intake-data/batch-36/retirement-checks.csv). No live reader or foreign path was removed;two reusable RT roots remain below3GiB.

### Batch37: the next TTY, ACPI and PNP arrival cut

**2,517 jointly linked (+23);2,472 outside project `kernel/ebpfos`,
L145;scheduler272,canonical BusyBox149/1,012.**
This bounded preparation freezes31 completed WK offers,maximum32,and emits26.
Two init-only entries refuse outside live core text;one source-prototype layout
and two logical-argument layouts refuse native-entry ABI emission. These remain
unbound;no type or entry check is bypassed. There are no new scheduler or
canonical BusyBox names in this frozen cut. All2,494 prior residents stay linked.
Newly emitted but unlinked:3;actual load/cold refusals remain in the arm
tables. The two ACPI choice roots stop after3 processed instructions on
unsized references in the actual load caller (EINVAL);tty_unthrottle stops
after26 on missing eight-byte bitmap write authority (EACCES). Each refusal
is retained for both versions and both guests;these are not semantic
differential failures. [Runtime stops](../../archive/experiments/rt-live/image-intake-data/batch-37/runtime-refusal-classes.csv).
[Functions](../../archive/experiments/rt-live/image-intake-data/batch-37/functions.csv),
[selection](../../archive/experiments/rt-live/image-intake-data/batch-37/selection.csv),
[preparation](../../archive/experiments/rt-live/image-intake-data/batch-37/preparation.csv),
[refusal classes](../../archive/experiments/rt-live/image-intake-data/batch-37/blocked-classes.csv).

Separate native,normal and forced-rollback KVM boots pass with errors0.
Both switched arms activate and restore2,517 entries through
21/21 quiescent journals;all186,054 actual
target-byte checks match. Complete BusyBox blocks native/normal/forced:
2/359/
350. Every complete block body equals native,
with384 checked successful sched_yield calls. Final normal cohort complete
blocks:2. Partial tails
0/325
bytes are excluded. Controller-owned workload ECHILD precedes restoration and
program release. Native is a separate boot of the same L1-enabled image,not a
separately built stock kernel. [Arms](../../archive/experiments/rt-live/image-intake-data/batch-37/arms.csv),
[workload](../../archive/experiments/rt-live/image-intake-data/batch-37/workload.csv),
[yields](../../archive/experiments/rt-live/image-intake-data/batch-37/workload-yields.csv),
[drain](../../archive/experiments/rt-live/image-intake-data/batch-37/workload-retirement.csv),
[journals](../../archive/experiments/rt-live/image-intake-data/batch-37/journals-parts.csv),
[entry bytes](../../archive/experiments/rt-live/image-intake-data/batch-37/entry-byte-parts.csv),
[images](../../archive/experiments/rt-live/image-intake-data/batch-37/images.csv).

New roots record0 compiled calls across0 of23 additions in
the normal BusyBox/CPU-hotplug guest;these counts do not attribute a call solely
to BusyBox. The other23 receive linked-only credit. Counts cover14 additions;
9 unsampled additions retain an explicit unknown,not zero. Per-function
semantic differential and median/tail cost remain unknown. Whole-workload
output equality and static machine-code comparison do not establish either.
All72 removable entry observers attach;recursion misses0.
A separate [TTY-only workload](tty-analysis.md) runs15 of these same roots,
with335 compiled calls through tty_lock,tty_lock_interruptible,tty_unlock and
tty_unlock_slave. Its native/normal/forced boots pass and restore15. Those
four receive actual-entry execution credit in that distinct residency interval;
these15 names are already counted here and add no further links.
No new timing study ran. [Counts](../../archive/experiments/rt-live/image-intake-data/batch-37/observed-arrivals.csv),
[cost cells](../../archive/experiments/rt-live/image-intake-data/batch-37/sampled-costs.csv),
[differential cells](../../archive/experiments/rt-live/image-intake-data/batch-37/sampled-differentials.csv),
[code counts](../../archive/experiments/rt-live/image-intake-data/batch-37/code-counts.csv).

All7,482 preceding canonical object/authority/final-IR references match pushed
Batch36 goldens before any Batch37 boot,after normal and after forced rollback.
The initial receipt is preserved separately. Compiler binaries match the
preceding replay;kernel,verifier,JIT,budgets,KOperations and ordinary call paths
are unchanged. Frozen historical named union2593 becomes
2616(+23);it combines distinct checked cohorts and is
not2,517 joint residency or a readback of later concurrent workstream publications.
[Readbacks](../../archive/experiments/rt-live/image-intake-data/batch-37/baseline-readback.csv),
[scopes](../../archive/experiments/rt-live/image-intake-data/batch-37/coverage-scopes.csv),
[compiler references](../../archive/experiments/rt-live/image-intake-data/batch-37/compiler-source-reference.csv).

Before this intake,the generic cold [task-view effect composition](policy-conflict/effects-analysis.md)
was verified and pushed as25a0b4af7:502 checks/96 native-equal observations,
24 probe-free leases,14 required peer overlaps and179 compiled entry calls.
Partial apply/inverse and failed selector retain both code graphs;retry skips
completed inverse steps;commit keeps effects. It adds no linked names and does
not infer arbitrary stateful compatibility. General PoCs5/6 remain unaccepted,
with their previous closed timebox unchanged. Usefulness2 retains its earlier
5.58%/6.35% scope;existing task-table dispatch remains. This intake gain is
previously verified original functions,not acceptance of a new compatibility
rule. No whole-image compiler/admission batch ran or workstream was awaited.

Raw:`results/rt-image-intake-20261017-01/batch-37/` and sibling
`open-next41-prepare/`. Declared runtime UTC is2026-10-18 despite the retained
root's historical date. [Replay archives](../../archive/experiments/rt-live/image-intake-data/batch-37/input-archives.csv)
retain exact sources,authority,tools,control closure,commands,all output tarballs
and JIT/native/direct-callee/caller dumps. Expanded owned duplicates retire after
push;canonical artifacts and the two reusable RT build roots remain.

After `471b86deb` was pushed,[retirement](../../archive/experiments/rt-live/image-intake-data/batch-37/retirement.csv) removed 42,384 completed raw/build files/266,756,096 allocated bytes across10 owned paths. Inventory was persisted before deletion. Raw directory citations above are now historical;all7,551 current canonical object/authority/final-IR references,prior/current manifests,quarantine,three before/after readbacks,two image pairs and all replay archives remain hash-identical. All21 retained ZIPs passed CRC. [Readback checks](../../archive/experiments/rt-live/image-intake-data/batch-37/retirement-checks.csv). No live reader or foreign path was removed;two reusable RT roots remain below3GiB.


## Batch38:lowered locked-bit write discovery,2026-10-18

[Rule,KVM and CSVs](bit-writer-analysis.md):**2,518 jointly linked (+1)**,scheduler272/BusyBox149 unchanged. The unchanged tty_unthrottle object gains its exact existing locked-bit write declaration before load. Normal/forced21 journals restore all2,518;186,202 target-byte checks match and7,551 prior artifact references retain. A separate16-entry ordinary TCIFLUSH workload observes56 compiled calls plus32 native,without a second name gain or joint-hit interval claim. All complete blocks match native;forced rollback passes. Raw:`results/rt-bit-writer-20261018-01/` (batch-38 alias);canonical current-functions.json.gz exports the next cohort. Per-call cost unmeasured;no timing study,whole-image compiler batch or general PoC5/6 acceptance.
