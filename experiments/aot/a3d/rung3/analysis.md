# Cumulative filesystem rung native inputs

## Question

Does the filesystem rung retain the preceding network features and support ext4, overlayfs, procfs and sysfs with a matching native image and configured source capture?

## Setup

The existing `tools/aot/rung.py` composes tinyconfig with the BusyBox, AOT, network and new shared `configs/aot-filesystems.config` fragments. The filesystem fragment adds ext4 and overlayfs; the boot fragment already supplies procfs, sysfs and tmpfs. Real Kconfig tests cover the cumulative boot, network and filesystem variants, including Unix sockets in the latter variants.

The retained Linux 7.1.8 source includes the published dynamic native-callee storage fix, as in the matching minimal and network inputs. The existing builder uses IMAGE's single KBuild directory and retains the native image, native object, optimized LTO IR and non-LTO modules together at `/workspaces/IMAGE-inputs/03-filesystems-dynamic-matched`. This is the recorded retained source with published repairs, not a clean pinned snapshot. The compiler snapshot in config.json is supplied for MEASURE's later complete compilation; this native input test does not compile filesystem functions to eBPF.

The guest uses the existing static BusyBox, virtio console, block and network devices. A separate read-only ext4 virtio block image contains the known file `oracle.txt`. The filesystem workload reads it, mounts a tmpfs overlay upper/work area, checks copy-up without changing the lower file, creates an upper file, removes the lower-visible file through a whiteout, and unmounts the stack. The workload also checks procfs and sysfs. No host filesystem is mounted and the canonical block inputs remain read-only.

The earlier supplied filesystem image passes this filesystem-only workload, but its saved configuration lacks Unix sockets. The new cumulative image additionally runs the inherited BusyBox, virtio and network workload, including device packet exchange, loopback TCP and Unix-socket log delivery. The existing guest and workload-script helpers run this native input control. Output comparisons use the previous corrected native network reference for inherited cases, and the earlier native filesystem control for the filesystem case.

## Results

| Check | Result | Raw output |
| --- | --- | --- |
| Earlier filesystem native control | Ext4 and overlay operations, procfs and sysfs pass | `results/rung3-filesystems/before-kvm` |
| Cumulative real Kconfig units | Requested features and their preceding rung features remain enabled | `results/rung3-filesystems/focused-unit.log` |
| Matching native/source capture | Complete through ordinary Kbuild, with configured IR/modules retained | `results/rung3-filesystems/native-capture.log` |
| Fresh native BusyBox and virtio | Both output streams match the preceding native reference | `results/rung3-filesystems/native-control-kvm/comparison.csv` |
| Fresh native networking | Device traffic, TCP and Unix sockets pass; both streams match | `results/rung3-filesystems/native-control-kvm` |
| Fresh native filesystem stack | Ext4 and overlay copy-up/removal pass; both streams match the filesystem reference | `results/rung3-filesystems/native-control-kvm` |

## Limits

This prepares a native input and workload. It establishes no AOT rung 3 execution, verifier admission or coverage result. The native functional references come from earlier configurations; the eventual AOT comparison must use this new capture's own native image. MEASURE owns complete source compilation and build-time verification through the supplied recipe. AOT boot comparisons remain ordered from rung 1, whose complete source image is still pending.

The ext4 lower image is immutable and overlay changes live only in guest tmpfs. The control exercises ordinary copy-up and whiteout behavior, not every filesystem feature or failure mode. Raw earlier snapshots remain separate. Working link products are retired after the saved native/source capture and KVM control; the generated SDK and saved target objects remain available for later links.

## Conclusion

The shared filesystem fragment preserves the cumulative feature set, and the matching native/source capture passes the filesystem and inherited workload checks. It is ready for MEASURE's complete compilation and verification; later AOT boot acceptance remains open.

## Priority continuation: 2026-11-03 01:22 UTC

Rung2 now passes both complete KVM load/export and Native42/AOT45 boot comparison (8124df8b52). RUNG2 continues with this rung's own retained Native36 image, object, LTO IR and startup modules. The original native workload/control evidence above remains unchanged.

Source owner1903045 runs the existing compile-source command in /workspaces/repository on main, using the qualified global-type profile at /workspaces/asm-inputs/build/rung2-compiler-global-types and the shared cache /var/tmp/ebpfos-source-cache. There is one build at /workspaces/rung3-inputs/build. Exact command and owner are retained under results/rung3-filesystems/full-source/; compile-03-filesystems/0-command.json and 0-status.json record the actual stage. The process has created unit outputs and remains active. Source completion, A and B are pending; this is no admission, coverage or boot claim. After Source, continue standalone preparation, derive providers and native function names from the actual census/ELF, compose with the qualified callback-identity packager, bind, perform complete KVM export and run the rung's own full native comparison.

### Source recovery after PVC exhaustion: 2026-11-03T03:05:34.682835+00:00

Original Source1903045 ends while the Workspace PVC is full. Its controller records OSError ENOSPC while writing the final status; that status file is empty and compilation.json is absent. This is an interrupted run with unknown compiler verdict. It is not a compiler refusal or completed A/B result. The original controller log and source-interrupted-status.empty preserve the evidence.

After confirming no process reads the ended Source outputs, reproducible source.bc and program.o copies are retired (about14.1GB), retaining lowered.bc, per-unit logs, Native36 input/source captures and the shared cache. source-interruption.json records the mutation; the observed PVC subsequently has71GB free. Existing compile-source code already restores extracted units and terminal outcomes from this cache. Recovery owner2382450 runs the exact original command with the same frozen profile and options. The requested blocking check waits for its actual final receipt; no second active Source or new compilation mechanism is introduced.

The requested 1800-second blocking check completes with Source still pending. Observation at 2026-11-03T03:36:55.299618+00:00 confirms owner2382450 and its units extractor remain active; no final Source status receipt exists. The build occupies17GiB, and both PVC and node storage have ample free space. source-recovery-check.json records the observation. The read-only check ends while the original compiler continues; no timeout or compiler failure is inferred, and rung3 A/B remain pending.

### Independent link preparation: 2026-11-03T03:51:22.730493+00:00

While the sole Source recovery continues, its future image inputs are staged at /workspaces/rung3-inputs/image from the authoritative Native36 native.o, native.vmlinux and captured compiler flags. A private KBuild cache is prepared under the same build directory at /workspaces/rung3-inputs/build/kbuild from the existing rung2 prepared cache, preserving rung2 read-only. Superseded top-level vmlinux outputs are not copied. This prepares existing build prerequisites; no native frontend object is substituted for Native36 and no AOT image or acceptance is claimed. Exact paths and scope are recorded in results/rung3-filesystems/full-source/build-inputs.json. The eventual link-only command must restore the requested rung3 configuration and consume the completed rung3 manifest.

The existing Native36 binding-ID command finishes with exit0 (0.072227s), retained as full-source/compile-03-filesystems/2-status.json. The complete existing-tool function-check recipe is prepared at full-source/function-check.json, with the exact active Source command, required binding/export stages and the rung3 Native36 image/config paths. Its KVM exporter and callback-identity packager are the qualified rung2 binaries; the export guest retains the rung2-tested 8GiB setting. Link uses the retained rung3 source and requested configuration, with the build tool default job setting. The existing compile-to-load recipe focused test passes (recipe-focused-unit.log). This prepares continuation only; Source completion and rung3 A/B remain pending.

The continuation check runs for the full requested1800seconds, from2026-11-03 04:18:24 to04:48:24UTC. Owner2382450 remains alive with no Source0 status; the extractor is running and its log was updated0.27seconds before the04:47:49 observation. The build is31GiB, with73.1GiB free on the PVC and128.6GiB on the node. source-current-turn-check.json retains this dated observation. The compiler is preserved, not timed out or restarted; full Source, A and B remain pending. Binding-ID completion and the complete continuation recipe were pushed in6f0a2653b9.

### Complete extraction and shared-container OOM recovery

The requested blocking check ends early on the actual Source0 receipt at2026-11-03 05:05:34UTC: exit0 after7183.579998s. The complete actual manifest still contains types-stage failures restored from the original ENOSPC cache; the observed log says No space left on device. The running process predates LINK6b4063c650, whose generic transient-cache fix already addresses this class. This is not usable complete compilation or an A/B pass. Full prior Source metadata and pre-backend logs are retained in full-source/source-before-transient-retry-compilation.json.gz and source-before-transient-retry-failures.tar.gz.

Kubernetes subsequently records this Workspace container OOMKilled at05:10:37UTC and automatically restarted at05:10:39UTC. RUNG2 issues no container or node restart. The PVC inputs survive, while the overlay source cache and extraction scratch disappear. Existing envbuilder startup restores the environment; real Workspace execution returns. The queued Source retry survives local connection cancellation and starts on reconnect as14959. Its cold extraction is explicitly interrupted (actual Source receipt-2,213.479721s), with cancellation evidence retained; no duplicate Source is launched.

Owner36236 now uses the existing compile-source --resume-extracted option with the unchanged Native36/profile cohort. Only extraction manifest metadata is reconstructed from the complete actual Source records; every recorded unit consumes its retained source.bc or lowered.bc. No IR or function selection is generated, and no unit lacks both inputs. The full function-check recipe consumes this exact resumed Source command. Recovery metadata and owner receipts are full-source/retained-extraction-recovery.json and source-retained-recovery-owner.json. Full usable compilation, KVM export, B and A remain pending.

The retained-input recovery completes Source0 with exit0 in613.589135s (observed05:32:26UTC). The final actual manifest has no pre-backend failure; existing cached_failure validates its backend-refusal receipts. This is usable Source completion, not KVM admission or A/B. After the Source controller ends, reproducible source.bc (10,764,484,796bytes) and program.o (11,777,073,640bytes) are retired, retaining every lowered.bc input, compilation metadata and logs. source-complete-retention.json records the exact mutation. Existing full standalone preparation now runs as83969 with the qualified callback packager; standalone-owner.json and standalone-status.json own that phase. Provider composition, binding, complete KVM export and B/A remain pending.

The full standalone preparation check waits the entire requested1800seconds (05:36:05-06:06:05UTC) with owner83969 still active and no terminal receipt. Its package/codegen workers remain present. The completed directory-size probe observes32GiB under the single build directory,43GiB available on the PVC,109GiB on the node and26GiB available RAM. standalone-blocking-check.json records the observation; no timeout, compiler refusal, partial AOT image or A/B pass is inferred. Preserve this preparation, then derive providers from its completed actual entries, compose, bind, export and run B/A.

Full standalone preparation finishes with exit0 in2372.848342s (observed2026-11-03 06:14:08UTC). Its actual complete entries provide the provider mapping, with native function names derived from the matching Native36 ELF. standalone-retained-metadata.json preserves the completed CSV, pool/export metadata and image table before composition replaces them. No KVM admission or boot result follows from this host preparation.

After both standalone processes end, free -g reports26GiB available. This satisfies the maintainer requirement to wait when less than12GiB is available before a job likely to exceed8GiB. Full provider composition starts as280048, using the existing census command, qualified callback packager, all actual providers/native symbols and default jobs. full-composition-owner.json and compile-03-filesystems/1-status.json own the phase. RUNG2 has one active whole-kernel job; binding, full KVM export and B/A remain pending.

The full composition check waits the entire requested1800seconds (2026-11-03 06:17:26-06:47:26UTC); original owner280048 remains active with no final receipt. Its workers are still processing new packages. Before launch26GiB RAM was available; the later observation has22GiB available. full-composition-blocking-check.json and full-composition-resource-observation.json retain the observations. This is pending work, not a timeout or compiler verdict.

The active build reaches50,054,090,752bytes (about46.6GiB), above the approximate40GB target. Its Source IR and in-place provider modules/objects are active inputs, so they are preserved; the Workspace PVC still has62,160,252,928bytes available at the observation. After composition ends, retire/compress superseded regenerable intermediates before proceeding to binding/export, retaining all current consumers and small evidence. No second whole-kernel job or new runtime limit is introduced.

The next requested check also waits the full1800seconds (2026-11-03 06:50:53-07:20:53UTC), with composition280048 still active and no terminal receipt. New census-unit/codegen workers at07:09:52 confirm continued processing, with26GiB available RAM and50,623,565,824bytes available on the PVC. full-composition-followup-check.json and full-composition-progress-20261103T0709.json preserve these observations. Existing binding code consumes load.bc and compiler objects, so completed Source IR can be compressed after composition ends while retaining the next consumer inputs. No second whole-kernel job starts, active IR is preserved, and A/B remain pending.

Full provider composition finishes with exit0 in4723.517707s, observed
2026-11-03 07:33:58UTC by the existing blocking check. Its complete entries,
preparation CSV and export plan are published. This is host composition,
not a KVM load or AOT boot verdict. The original controller and census have
ended. Raw compile-03-filesystems/1-status.json and
full-composition-current-check.json retain the result.

The completed build occupies about65GiB. The Source lowered IR and its
prepared source.bc hard links account for about13.3GB; prepared load.bc
and program.o remain live binding inputs. Archive the completed Source IR
with ordinary tar/gzip, retain its restore recipe and small evidence, and
remove both plain hard links only after the archive is readable. This
temporarily exceeds the approximate40GB build target; binding still needs
the retained load.bc/objects. Further retirement follows the consumer
stages rather than deleting their active inputs.

Completed Source IR archive verification and retirement finishes
2026-11-03 07:57:35UTC. source-lowered-retention.json records the
6,643,162,955byte tar/gzip archive and removal of both plain hard-link
names. The archive retains compiled lowered.bc and prepared source.bc
aliases; restore with its recorded tar command before an intentional
Source/composition rebuild. Binding/export inputs remain present.

Existing stage3 binding starts as469251 at07:57:58UTC after free -g
reports26GiB available, with full composition ended. The exact canonical
command is binding-command.json, and compile-03-filesystems/3-status.json
will own its verdict. No KVM guest or second whole-kernel job starts.
After successful binding, unbound compiled.o and composed load.bc are
rebuildable intermediates with no export consumer: census_export consumes
the bound objects, frames, image plan and pools. Retiring those ended
inputs can bring the single build back toward40GB before export. A
future compiler replay must restore Source IR, run the retained standalone
command to regenerate provider inputs, then composition and binding.

The binding check waits the full requested1800seconds
(2026-11-03 07:58:21-08:28:21UTC). Original owner469251 and child469254
remain active without a terminal stage3 receipt. Fresh codegen workers at
08:28:32 show continued processing; available RAM is26GiB and PVC
space38GiB. binding-blocking-check.json and binding-progress.json retain
these observations. No binding failure, KVM verdict or boot pass is
inferred. Preserve the live load.bc and objects; after binding completes,
retire superseded intermediates before full export and B/A.

The next requested binding check waits the full1800seconds
(2026-11-03 08:37:11-09:07:11UTC). Owner469251 and child469254
continue without a terminal stage3 receipt. Fresh codegen workers at
09:07:38 confirm progress. binding-followup-check.json and
binding-followup-progress.json retain the observations. Available RAM
briefly reaches11GiB during the wait and recovers to14GiB at the final
snapshot; no new memory-heavy job starts. The PVC has25GiB free then.
Binding remains pending; preserve its load.bc and objects until it ends,
then retire superseded intermediates before complete KVM export/B/A.

Full binding finishes with exit0 in6329.352465s, observed2026-11-03
09:44UTC. Codegen workers ended and entries/pools were published09:23;
final image/export plan generation completes09:43. The full stage3
receipt is compile-03-filesystems/3-status.json. No KVM load/boot verdict
follows from this host result.

The requested current check waited the full1800seconds09:11:06-09:41:06
before that completion; binding-current-check.json retains its pending
observation. The existing metadata finalizer reads bound program.o and
pools, so ended load.bc/compiled.o inputs are eligible for retirement.
The cleanup preserves candidates sharing bound-object identities or open
file descriptors, all bound outputs, results and the Source IR archive.
bound-rebuildable-retention.json will record completion. At09:45,
available RAM is6GiB; export-memory-check.json owns the in-turn wait for
the maintainer requirement of at least12GiB before the next heavy job.
No export guest or second whole-kernel job has started.

Ended-input retirement completes09:59:26UTC. The initial per-file
identity scan was unnecessarily slow and is terminated143 before any
retired-path list or deletion; bound-retirement-scan-cancellation.json
retains that observation. Ordinary find/gzip/xargs remove only load.bc
and compiled.o under the owned prepared directory after binding0 and
an open-reader check. Bound objects, pools, frames, all results and the
Source IR archive remain. bound-rebuildable-retention.json retains the
path receipt and disk observations: PVC available space goes from
28,344,651,776 to81,272,905,728bytes. The one build directory measures
36,838,723,584bytes before export, within the approximate40GB target.
Restore the Source IR archive and replay the retained standalone,
composition and binding commands before an intentional compiler rebuild.

The in-turn memory wait finishes09:51:08 with23GiB available after
330.095338s. A later fresh prelaunch check finds8GiB and launches no
guest. At10:03:42, the next fresh check has13GiB available, satisfying
the maintainer requirement. The sole full KVM export starts as983363
with the canonical stage4 command and qualified8192MiB export setting.
export-owner.json and compile-03-filesystems/4-status.json own the phase.
No partial batch, host binding result or running process is an A/B pass;
complete KVM export, production link, B and canonical A remain pending.

The full KVM export check waits the requested1800seconds in its original
window2026-11-03 10:04:29-10:34:29UTC. SSH disconnects with255 and
ws.sh reconnects through its fallback; only a replayed read-only monitor
is stopped143. The export controller983363 is neither restarted nor
duplicated. export-monitor-reconnection.json and
export-first-window-check.json retain that recovery and original window.

At10:34:59, the original controller and a subsequent QEMU guest remain
active. The completed earlier guest has published its batch manifest;
transport-failures.json is empty at this observation. No final stage4
receipt or full manifest exists yet. export-current-progress.json records
the current process tree,9GiB available RAM and71GiB free PVC space.
Full export remains pending, and no canonical A or B pass is inferred.
Continue the sole export, then production link/B and canonical A.

The operator requests another cleanup before other work2026-11-03
10:37UTC. This turn reclaims0bytes: owned input roots contain the
current prepared/census/Kbuild/exporter paths, with no older trial/profile
directory left. Current configs and the running full export name those
inputs. The current rung2 A command names its function-check result root;
the remaining larger native-storage diagnostic IR is cited by committed
analysis/results and is retained. No active/config-named input or cited
result is deleted. disk-cleanup-20261103T103709.json records protected
references, zero deletions and live disk space; the previous successful
retirement remains a separate event and is not counted again.

The initial live volume observation is85% used with75,154,804,736bytes
available, rather than the stale94% figure in the cleanup request.
Coder agent connectivity briefly drops and recovers. Read-only checks of
the original Pod show no new restart (restartCount1 is still the earlier
05:10 OOM), nodeReady, and the original export983363 remains active.
No Workspace/node/service restart or configuration mutation is issued.

The initial0-byte cleanup record covers the protected input-tree review.
A later ownership cross-check of the shared transport output identifies
superseded auxiliary console transcripts from this workstream's completed
rung2 guests outside those roots. These are reproducible by replaying
retained input/command recipes; byte-identical reconstruction is not an
maintainer requirement. With no current/cited reference or open reader,
the old auxiliary logs are retired. Original caller transcripts,
receipt.json metadata, all active rung3 data and current config/script
inputs remain. Validation confirms every retired path is absent and its
retained caller/receipt still exists. The current-turn final total is
35,442,017 file bytes and35,479,552 allocated bytes reclaimed. It does
not include the earlier large retirement.
superseded-transport-retirement-20261103T1037.json records the exact
paths and storage observations.

The export followup waits the full1800seconds10:52:42-11:22:42UTC.
Original owner983363 continues, with a subsequent QEMU guest active at
11:27:10 and no final stage4 receipt/full manifest. Successful guest
manifests are retained. batch-001 is a transport-incomplete result:
RESULTS_BEGIN appears, END/COMPLETE do not. Frozen Native36 disables
PROC_PAGE_MONITOR; the RAM helper reports open ENOENT and the existing
serial fallback transmits results until the transcript stops. There are
no Oops/panic/OOM markers. This does not assign a compiler/verifier/JIT
refusal. Preserve the run, finish the sole export, then resume its
incomplete guest through the existing recipe before B/A.
export-followup-20261103T1053-check.json,
export-followup-20261103T1053-progress.json and
export-batch001-incomplete-observation.json retain the evidence.

The next requested blocking check runs for1800.605398seconds from
11:34:28 to12:04:29UTC on2026-11-03. Original export983363/983375
continues; batch-007 completes and batch-009 is active at12:04:40.
Incomplete guests001/006/008 remain transport failures, without a
complete result archive or a compiler/verifier/JIT verdict. Guest001
begins serialization; guest006 stops before result framing. Raw serials
and the marker observations are retained in
export-incomplete-followup-20261103T1157.json. The final manifest and
stage4 terminal receipt remain absent, so A and B stay pending.
No second whole-kernel job, changed configuration, or code patch is
started. Available memory is7GiB at12:04:40. After this export ends,
resume unfinished guests through the existing command, then run the
canonical A/B checks. Fetched origin/main contains no IMAGE commit
after the requested2026-11-04 login switch; rung4 is next after rung3
acceptance, with ownership checked again before launch. No files are
retired in this followup: reclaimed bytes this turn are0.

The requested followup waits1800.000342seconds12:07:05-12:37:05UTC
on2026-11-03. Original controller983363/census983375 remains active.
batch009 and010 complete; batch011 is active at12:37:18. No terminal
stage4 status or final manifest exists, so canonical A/B are not run
and remain pending. The original failed transports001/006/008 remain
preserved; no compiler/verifier/JIT failure is inferred from them.
Process evidence at12:17:45 shows guest009 had exited and its export
controller was in disk I/O; the subsequent completed batch confirms
progress. Raw export-progress-20261103T1218.json and
export-followup-20261103T1208-{check,progress}.json retain observations.
The fetched IMAGE history still has no post-login-switch rung4 start;
finish rung3 then recheck ownership and take rung4 unless IMAGE owns it.
No new whole-kernel job or product-code change is made. No artifact is
retired in this followup; reclaimed bytes this turn are0.

The original full export ends1 after11065.224592seconds, observed
13:08:28UTC2026-11-03. Only guests001/006/008 have incomplete
transport; the other guest outputs are complete. A final manifest is
not published. export-first-attempt-terminal.json preserves the
terminal failure classification. The earlier owner has exited.
Canonical A starts at13:09:17 as sole owner1467208 with17GiB available.
All expanded stage0-4 commands match existing receipts, so successful
Source/preparation/binding stages are reused. Existing run_step moves
the first stage4 attempt into4-previous-000 before retry; census_export
preserves batch001.incomplete-000 and reruns only unfinished guests.
No compiler, verifier, JIT, cohort, timeout or guest memory change is
made. The unchanged batch001 retry completes: guest782.891787s,
finish136.758696s. This is a real recovered KVM export, not a new
compiler/verifier mechanism or a full A/B pass. By13:40:05 completed
results through batch005 are collected and retry006 is active.
The requested new-owner blocking check waits the full1800seconds,
13:09:54-13:39:54UTC, and remains pending. A-recovery-{owner,command,
blocking-check,progress}.json retain the continuation. Full A waits for
all guests/final manifest; then run B. functions.md records these states.
No post-login-switch IMAGE rung4 commit is present in fetched history;
recheck ownership after rung3 acceptance before taking rung4 or rung5.
No artifact is retired this turn; reclaimed bytes are0.

Rung3 check A now passes. Canonical A exits0 after3731.260162s; its
complete resumed KVM export exits0 after3684.755780s and publishes
/workspaces/rung3-inputs/image/full-export/manifest.json. Completion is observed at14:11:36UTC2026-11-03. The requested followup
returns on completion after1770.075656s. Original incomplete guests
001/006/008 all complete with unchanged inputs and budgets; their
original transcripts and first attempt receipts remain preserved.
Guest006 takes888.240089s plus46.345039s finishing; guest008 takes
900.507239s plus33.421944s finishing. The original authoritative full A/export receipts now live in
native36-original-acceptance/{A-status,complete-export-status}.json;
top-level A/stage4 paths belong to the current-JIT refresh. No coverage or verifier-admission total is claimed.
Canonical B owner1635527 starts14:12:05UTC with22GiB available, using
the existing production link and Native36 workload recipe. B is pending.


Canonical B first links AOT46 successfully (371.565804s), while B exits1
after564.954467s. Native36 completes; AOT46 emits no Linux serial before
its incomplete timeout. QMP snapshots locate CPU0 halted in
early_fixup_exception. Its saved exception frame has RIP0 and a return
into sized_strscpy. The exported caller retains its relocation to the
compiler-created scalar helper, and that helper is present in the full
manifest. In vmlinux.o its symbol instead names an emptied old section;
the final kernel resolves it to absolute0. This is an ELF section-move
defect, not a missing compiled body or a compiler/verifier refusal.

ELF.move_sections now classifies ordinary section references from the
symbol's encoded st_shndx, rather than its already resolved numeric
section index. Newly added helpers use the separate symbol_sections
array before write, so their high section indices must move as well as
existing SHN_XINDEX symbols. The production change is one line, applies
to all ordinary symbols and preserves absolute symbols. The existing
helper-chain placement regression now pads its native input into the
extended-index range. It fails before the repair in every source-family
case; after repair all nine focused checks pass, including the existing
extended-index control. A small independent ELF reproduction fails
before and passes after with an unchanged absolute symbol.

The same complete canonical B after repair links AOT47 (400.596844s)
and exits1 after415.139903s on a later real boot exception:
virtqueue_add+0x56 reads address0x48 during virtio console initialization.
This proves the original early helper call now executes beyond
setup_arch, but does not pass B. AOT46 images and original guest data
are preserved by aot46-failure-retention.json; QMP snapshots, object
relocations and before/after focused logs are under
full-source/aot46-exception-debug/. Continue the new failure class;
do not advance the ladder until B passes. No coverage totals are reported.

The AOT47 device fault is traced with real KVM hardware breakpoints
through vp_find_vqs/request_threaded_irq/__setup_irq/IRQ activation.
__irq_domain_activate_irq calls bpf_jit_alloc_exec_limit+5 instead of
itself, returning0x5f000000 as an invalid positive error result. The
retained BPF ELF has an ordinary self-call relocation, but its exported
object has PLT32 bpf_jit_alloc_exec_limit+1. This is the already repaired
singleton-recursion JIT class: kernel2145f9d7f (parent f6a3ba4677)
runs subprogram address fixups for a sole self-calling function.
Frozen Native36 and the retained aotinit source predate that repair.
No per-function workaround or new call implementation is introduced.

A native export engine is built from the shared current kernel in the
same rung3 build/kbuild directory, using the retained rung configuration
and existing native-only builder. It exits0 in942.537004s, observed
15:36:33UTC, actual guest version48. Shared kernel revisions/drafts before
and after the build are retained; this is not a clean snapshot claim.
Current Kconfig adds default CONFIG_EBPFOS_ENTRY_LINK=y. The actual
difference is recorded in export-kernel-config-comparison.json; the
frozen Native36 source/AOT target configuration remains the object
finishing contract. The new kernel supplies the export JIT only; it
does not replace Native36's source, comparison oracle or native link
object.

The exact retained Native36 __irq_domain_activate_irq program and frame
record load/export successfully in the new guest (56.420000s).
Its self-call is now PLT32 __irq_domain_activate_irq-4. This is focused
load/export qualification, not body execution or full B acceptance.
recursive-current/{export-status,self-call-relocations}.json records
the new guest identity and actual relocation.

A fresh complete canonical A owner1877325 starts15:39:45UTC with21GiB
available. Successful Source/preparation/binding commands remain
unchanged; stage4 uses Native48 and fresh verification-kvm-current-jit
and full-export-current-jit outputs so no old successful-but-misbound
object is silently collected. Original full export, A0 and AOT46/47
failure evidence remain. Complete new export and B are pending; then
the next rung ownership is checked. No artifact is retired this turn.
The current-JIT followup waits the full1800seconds, ending16:10:12UTC.
Owner1877325 remains active and no complete manifest or new A receipt
exists. Guest stderr reveals a real pipeline failure, rather than the
census driver's generic transport label: strong source externs such as
.str.26.13229 cannot resolve and image_export exits1. The original
Native36 guest rejected the same trace_raw_output_mm_migrate_pages
object for unsupported variable arguments before reaching this binding.
Thus the focused recursion success does not qualify all retained
Native36 private bindings against a newer native engine. The precise
binding repair remains unresolved; no native retention or body
substitution is used to hide the loader error. A-current-jit-progress.json
preserves the actual guest diagnostics and blocking receipt. Concurrent
completion of the retained and resumed monitors produced a malformed
receipt; its exact text is retained separately and the observed JSON
receipt is restored. The export itself was not interrupted.
Original canonical A stays pass; refreshed A is incomplete with observed
pipeline failures; B stays failed AOT47. Rung4/5 is not started before B
passes. No artifact is retired in this followup; reclaimed bytes are0.
The Native48 whole refresh is stopped for a confirmed binding failure at
16:17:30UTC. Its A receipt exits1 after2266.461065s; the owned census
and descendants are stopped, with commands and reason preserved in
A-current-jit-stop-for-binding-repair.json. This is not a transport
retry and no failed program is silently retained natively.

The repair uses the frozen aotinit source and Native36's original
frontend/LTO plugins and flags, retaining private symbol identities.
Only the already published2145f9d7f singleton function-address/direct-call
fixup block is applied to a generated compiler input, adapted to the
frozen baseline without the later native-entry API. Clang's file mapping
reads this input at the original source path; the retained source itself
is unchanged. Normal Kbuild and the existing AOT native-capture linker
run in the same build/kbuild directory. No source clone, product wrapper,
new call implementation or ordinary-call-path check is introduced.
The initial generated command has a newline syntax error before Kbuild;
its receipt is retained, and the corrected command is syntax-checked.
The actual build exits0 in779.100761s, yielding guest Native49.
The actual configuration equals Native36 byte for byte, and the observed
missing private externs are present in its native symbol table.

Real KVM exports the unchanged recursive object and the original
trace_raw_output_mm_migrate_pages private-string object successfully
in16.585236s. Both load through the existing trusted tier. The recursive
call is PLT32 __irq_domain_activate_irq-4; the private-string object now
exports without a loader pipeline failure. matched-current/qualification.json
retains the actual guest version, verdict and relocation. This is focused
load/export evidence, not body execution or full rung acceptance.

Fresh complete canonical A owner2013850 starts16:37:36UTC with18GiB
available. Source/preparation/binding commands are unchanged and reused;
the final export gets fresh verification-kvm-matched-jit and
full-export-matched-jit directories. Original passing A and failed
Native48/AOT46/AOT47 receipts remain. Full A then B are still required.

After active-reader/current-config checks, superseded Native48 native.o
and native.vmlinux captures are retired. Native48's actual guest image
and all cited raw receipts remain. The matched engine and original
Native36 oracle remain. This followup reclaims434663424 allocated bytes;
superseded-native48-captures-retirement.json records the exact paths.

The matched-engine full A check waits1800seconds, ending17:07:47UTC.
Its owner2013850 remains active; the final manifest and terminal A
receipt are absent. Guest batch000 completes successfully:
guest669.833736s and finishing165.738807s. No source-extern pipeline
error is observed in completed guest stderr; this does not imply a full
cohort verdict. The continuation, process commands, guest timing and
actual memory/disk state are retained in A-matched-jit-progress.json.
B remains the last failed Native36/AOT47 run. Rung4/5 is not started.

The followup waits the full1800seconds and ends17:41:09UTC.
Owner2013850 remains active; batch000 through batch004 complete with
no observed source-extern pipeline error in their guest stderr.
The final manifest and refreshed canonical A receipt are still absent.
The recorded guest/finishing timings and actual resource state are in
A-matched-jit-followup-20261103T1710-progress.json. No full A/B pass
is inferred from this partial continuation.

The original AOT47 image/debug image and both boot result/work
directories are preserved before the next B retry. The raw guest
directory is now boot-03-filesystems-aot47-failed and its work directory
is build/boots-aot47-failed. aot47-failure-retention.json maps the old
paths and preserves the terminal B1 receipt. Canonical B output/work
paths are now available for a fresh run after full A completes.
No B retry or rung4/5 build starts while full A runs. This followup
reclaims0 bytes; the earlier434663424-byte retirement is not recounted.

The next matched-engine followup waits1800seconds from17:44:04 to
18:14:04UTC. The original deadline is retained across a user continuation.
Owner2013850 remains active; batch000 through batch006 complete and
no source-extern pipeline error is observed in their completed stderr.
The final manifest/refreshed A receipt remain absent; B is not retried.
A-matched-jit-followup-20261103T1743-progress.json retains actual
guest/finishing times and resource state. Original A0 and B47 failure
retention remain intact. Shared-main IMAGE history still has no later
rung4 start; recheck fetched history/ownership after rung3 acceptance.
No further build starts and no artifact is retired; reclaimed bytes0.

The matched-engine followup waits1800seconds and ends18:47:06UTC.
SSH fallback replays only the monitor, retaining its original deadline;
the same canonical A owner2013850 continues. Batch000 through batch008
complete. The batch008 guest returns0 and finishes normal host collection;
no source-extern pipeline error is observed in completed guest stderr.
The final manifest and refreshed A receipt remain absent. Actual guest/
finishing timings and shared memory/disk observations are retained in
A-matched-jit-followup-20261103T1816-progress.json.
B remains the last failed AOT47 run, with its images/boot data retained
and fresh output/work paths prepared. No new B or rung4/5 build starts.
No artifact is retired in this followup; reclaimed bytes0.

The followup waits1800seconds and ends19:30:56UTC. Same owner2013850
remains active, with batch000 through batch011 complete and batch012
running. Batch011 returns0 and completes host collection; its timing
and actual shared resource observations are retained in
A-matched-jit-followup-20261103T1900-progress.json.
The final manifest and refreshed canonical A receipt remain absent.
Original A0 is retained; B remains the last failed AOT47 run and is
not retried before complete export. No rung4/5 build starts and no
artifact is retired in this followup; reclaimed bytes0.

The matched-engine attempt ends A1 after12409.842282s, rather than
remaining active. Its retained followup receipt ends20:04:50UTC:
batch012 has incomplete output capture and no final manifest. TEST's
retained partial-output diagnostic recovers exporter rc0 but lacks the
output frame end and guest completion marker. This is a failed full A
attempt; it does not establish a compiler or verifier refusal.
Raw A-matched-jit-followup-20261103T1939-check.json retains the terminal
status and census failure text. Original Native36 A0 remains separate.

TEST resumes the same checkpoints with its existing serial capture
window3600, then Workspace replacement interrupts that recovery without
a terminal numeric exit. The old pod is Evicted for ephemeral-storage
pressure; its current replacement starts21:26:44UTC. This later eviction
does not explain away the earlier terminal A1. The same retained source,
prepared objects, Native36 oracle and matched Native49 engine survive.
RUNG2 resumes canonical A at21:34:23UTC as owner12559, using the existing
TEST retry recipe under the shared test lock, with27GiB available.
Direct execution inside the replacement Workspace bridges the stale
SSH-agent startup; normal Workspace SSH is restored at21:38UTC.
workspace-eviction-20261103-recovery.json and
A-post-eviction-owner.json retain the event and exact continuation.
The new A result remains pending; B remains failed AOT47. No rung4/5
acceptance is inferred. No owned artifact is deleted; reclaimed bytes0.

The checkpoint recovery completes at21:59UTC. Full export exits0 in
1499.245969s and canonical A exits0 in1515.801019s; the final
full-export-matched-jit/manifest.json is published. The retained source,
prepared bodies and Native36 oracle are unchanged. This is the complete
load/export check using the corrected matched engine, not just the
focused recursive-call fixture. A-post-eviction-blocking-check.json
retains its terminal result. Previous incomplete capture remains raw.

The next canonical B is ready but does not launch with only6GiB
available. The existing12GiB-before-large-job instruction requires
waiting; no competing job is stopped. B remains the prior failed AOT47
until the corrected complete image is actually linked and compared.
Shared-main IMAGE commits213b544594/cabc44d1c0/ebcd4cd388 establish
rung4 ownership and Source/export preparation. RUNG2 takes rung5 after
rung3 acceptance, preserving IMAGE's rung4 work. Reclaimed bytes remain0.

B first stops before guest launch: link1/164.462435s and B1/164.654283s
because the recorded frontend path in Native36 KCFLAGS is missing.
The retained network frontend plugin is byte-identical to Native36's
retained LTO plugin and rung1-current's frontend plugin. Copying those
same bytes back to the recorded path restores this build input; no
compiler flag, source, prepared body or oracle changes. A focused Clang
load and explicit init-section placement check passes. Raw
missing-init-plugin-recovery.json retains the failure and restoration.

The same canonical B retries with25GiB available. Production link0
takes183.939855s; B0 takes194.592367s. The final image is AOT50,
compared against Native36. BusyBox, virtio/block, TCP/Unix networking,
ext4/overlay/proc/sysfs stdout and stderr match, and console bytes match.
rung3-acceptance.json retains the terminal A/export/link/B receipts,
actual ELF version strings and comparison rows. Earlier AOT46/AOT47
and missing-plugin failures remain raw. This completes both priority
checks for rung3; it is not a coverage or all-body-execution measurement.
No artifact is deleted in this turn; reclaimed bytes0. IMAGE's rung4
Source/export work remains its own; RUNG2 proceeds to rung5.

REVIEW-081: export_engine.source_input now records the pushed kernel commit
on the frozen-baseline branch instead of the untracked diff path. Its parent
is the retained source-pin.txt revision; its sole changed file exactly matches
the Native49 VFS fixups.c input. The existing recursive-call KVM qualification
passed in16.585236s, and the original complete A/B receipts remain applicable.
Raw results/rung3-filesystems/full-source/review-081.json records the object
comparison and remote branch verification. No rebuild, new guest, replay-input
change, kernel checkout switch or parent gitlink change was performed.
