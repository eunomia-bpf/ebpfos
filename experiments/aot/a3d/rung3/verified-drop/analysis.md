# Rung 3 verified-definition regression

## Finding

The regression is real in the retained artifacts and has two build causes. It is not caused by the manifest preferring trusted copies. Both user-named functions reproduce the failure in the matched export kernel. Repairing their global-import metadata reveals a second, independent native-entry verifier regression.

1. Native36 and its matched frozen-source export engine omit ordinary global-variable BTF. In kernel/scripts/Makefile.btf, pahole's global_var feature was conditional on CONFIG_EBPFOS_ENTRY_LINK=y. The retained passing rung 1 and rung 2 current-v6 configurations enable entry linking; frozen rung 3 does not. All use pahole 1.31 and BTF/DWARF4. Entry linking is unrelated to the need to type native data imports. The generic fix removes that conditional, preserving the pahole-version check.
2. The frozen source predates kernel commit 953da4cd2008ec28e3f56af89fba2a53941c5c8e (2026-10-31 04:58 UTC), which verifies native function entries under their C contracts. This admission comparison therefore also crosses engine revisions: matched frozen layout did not imply the same verifier support as the newer earlier-rung engines. Its process_bpf_exit_full checks entry zero as a main BPF program, rather than using check_global_subprog_return_code for bpf_native_func_entry. Consequently even an unchanged one-instruction void no-op fails R0 !read_ok. That published fix already exists in the current kernel; it must also be included in the matched frozen-source engine route.

## Setup and causal checks

Raw receipts, commands and verifier stderr are retained under results/rung3-filesystems/verified-drop/. config.json identifies exact inputs; results.csv records diagnostic loads, not a new coverage measurement.

- Manifest selection: manifest-selection.json compares every successful batch export against the selected manifest, both by name and native (section, offset). Neither comparison finds a trusted selection displacing an available verified copy. Raw export rows include repeated callable/subprogram bodies and native aliases; they are not the per-definition measurement population. Both user-named entries are already trusted in their raw functions.csv.
- Missing types: libbpf BTF lookup finds pcibios_max_latency, hpet_msi_disable and boot_cpu_data VARs in rung 1, but none in either original rung 3 native.vmlinux. The PCI program's .ksyms import is const void. Its retained compiler log explicitly says missing or ambiguous image VAR, then native symbol relocation. This is an address-only fallback, not a verifier state/size limit.
- Original production objects and the original retained exporter reproduce R1 invalid mem access 'scalar' in the matched engine. Those same objects also fail in rung 1's kernel: changing only the engine cannot repair already-typeless objects.
- Re-encode a copy of Native36 with the corrected Kbuild BTF flags. All native executable sections remain byte-identical. Restore only the two retained lowered modules, replay the existing generic kernel-global-storage pass, package with the original census-unit and providers, and use the same qualified BPF v4 backend. Both imports become typed kernel symbols, while their BPF instruction-section bytes remain identical. Both repaired objects verify in rung 1's kernel.
- A typed import alone in the old matched engine fails source BTF native extern requires the trusted tier: that engine also lacks the authoritative VAR. Relinking its same retained native.o with global_var restores those VARs but exposes R0 !read_ok in both repaired functions. This is a genuine second failure, not a successful matched verification.
- Independently, the original full-export batch013 stderr rejects x86_init_noop and x86_init_uint_noop with R0 !read_ok after one instruction. Their unchanged programs only exit; no global binding or compiler-profile change can explain those failures.

Cross-rung loads are diagnostics only, with no function execution or matched-layout acceptance claim. prot_none_test remains verified as the scalar-return control.

## Matched repair validation

PASS: the repaired matched engine verifies both user-named functions, unchanged x86_init_noop and x86_init_uint_noop, and the unchanged scalar-return control prot_none_test. Every final load has verified_error=0. The original exporter is unchanged. matched-final-status.json records returncode 0 in 30.711111 seconds; matched-final/run/objects/loads.csv.gz and export.stderr.gz retain the actual load decisions and logs. The engine uses the same frozen C source and exact Native36 configuration, the existing singleton-recursion JIT correction, the published complete 953da4cd20 change, and global_var encoding. direct-entry-engine-status.json records build returncode 0; its 1456.880870 seconds include the initial memory wait. direct-entry-engine-proof.json confirms exact Native36 configuration and the recovered authoritative global VARs. The original frozen source and passing rung 3 A/B artifacts are preserved. A Clang VFS input applies the published changes for this reproducible build; it is not a second verifier implementation.

## Consequences and IMAGE handoff

The published 744 describes the old artifacts and is not edited here. A repaired export can change the admitted definitions: the same previously rejected instruction streams pass with their correct native data and entry contracts. A new total must come from MEASURE, not extrapolation from these probes. These checks do not claim that every lost definition has no other verifier failure.

IMAGE's rung 4 uses the same frozen-source route. It needs BOTH global-variable BTF in the Source native metadata and export engine, AND the published native-entry verifier/JIT support. Rebuilding only the engine, recollecting the old manifest, or only re-encoding its vmlinux is insufficient. Existing address-only compiled objects must be regenerated/rebound from retained Source with corrected native metadata and exported afresh. Use the existing Source/census/export modules and qualified backend. A backend-only --reemit-codegen retry intentionally reuses lowered IR and cannot repair these imports: redo Source lowering/binding with the corrected native BTF. The existing compilation-result identity includes actual BTF/environment contents, so fresh lowering need not disable or duplicate the shared cache. Run one whole-kernel job at a time after the required memory/disk check. MEASURE then republishes from the regenerated inputs.

The published 744 would therefore change after input regeneration and a fresh export; it remains the correct published result for the old inputs. A full repaired production cohort and its A/B replay have not been run here. No verifier rule is weakened, no per-function exception or call-path check is introduced, and no coverage command is run. Rung 3's recorded A/B pass remains a distinct result for the original artifacts.

## Resource handling

The relink used the existing /workspaces/rung3-inputs/build/kbuild directory. The native-entry rebuild waits for at least 12 GB available before starting; it does not compete with another whole-kernel job from this workstream. Only selected retained IR members were restored. The completed plugin-build scratch released 9,465,856 allocated bytes (cleanup.json); the reusable plugin remains on the Workspace volume. Foreign scratch and all retained passing records are preserved. An initial selected-IR archive read failed on a tar hardlink after successful BTF encoding; the corrected hardlink-aware restoration completed successfully (restore-inputs-status.json).

Final cleanup released 192712704 allocated bytes in total: the completed plugin-build scratch, export caches, and completed Kbuild .tmp_vmlinux intermediates. No open file descriptor referred to a removed path. Final kernel images, original passing inputs, selected Source, verifier logs and receipts remain. See cleanup.json.

## Complete repaired cohort replay (2026-11-04)

The maintainer requested complete regenerated A and B after the focused repair.
The canonical recipe is results/rung3-filesystems/verified-drop/rebuild/function-check.json.
It freshly lowers retained Native36 source with global-variable BTF, then uses
the existing census, binding and complete export tools with qualified matched
Native52 engine containing 953da4cd20. It retains the original native oracle and
original A/B passing artifacts. Only one RUNG2 whole-kernel job runs; A precedes B.
Export guests use the existing 4096 MiB default and paired workload guests use
2048 MiB. Each A/B phase records current memory and disk before starting.
The orchestration control passed (1 test, 8.61 seconds). Full A/B remain pending.

Cleanup retired image/full-export-current-jit, image/full-export,
image/aot46-failed and image/aot47-failed after checking active file descriptors.
These were superseded inputs; all cited result files, failed-run logs, accepted
full-export-matched-jit and original AOT50 remain. Reclaimed allocated bytes:
583880704, with per-path values in the new raw cleanup.json.
MEASURE must republish from the repaired complete manifest after terminal A/B.
Its existing published numbers are unchanged. The requested recovery comparison
against the maintainer's 1448 lost definitions follows that regenerated cohort.

The inherited recipe's explicit provider map was found to name retired old
load.bc files before Source started. That input-copy attempt was intentionally
terminated (A -15, 514.686478 seconds), and its receipts are retained. The replay
now uses the shared census module's automatic provider derivation from this
fresh cohort, matching the current rung4 route. It does not import archived
providers. Sole replacement owner812620 starts at03:34:36 UTC. The original
published CSVs reproduce exactly the maintainer's 1448-function lost set;
lost-baseline.csv retains those identities for the requested recovery comparison.

Fresh Source exposed a second omitted prerequisite: no matching-native
feature-bits.tsv beside the corrected Native36 ELF. Driver0e737755f81 now discovers
that table next to the resolved ELF; original Native36 predates that input capture.
The actual HPET assembly input aborted with cannot read machine features. This
is a pre-backend input failure, not verifier rejection or native fallback.
The invalid attempt was deliberately stopped (Source-15/706.034831s;
outer A1/967.274947s). Its partial journal, input and error are retained in
the new raw missing-machine-features directory.

The existing sections capture-features command booted original Native36 with its
2 GiB guest and captured the actual boot CPU capabilities: pass0/116.254324s.
The exact failed assembly IR passes unchanged with that table
(assembly-after-features0/0.113421s). No compiler implementation or rule changed.
Both this capture and the published global-VAR correction now accompany Source's
native ELF. Owner891552 is the sole replacement; its preflight waits for at least
12 GB available before starting A, then runs B sequentially. Memory fell from
15 GB to2 GB between the latest observations, so no new heavy job starts then.

The related current-Source/census host control passed (1 test,88.77s).
Cleanup also retired the stopped Source extractor's own scratch after checking
its descriptors:22528000 additional allocated regular-file bytes.
Total reclaimed this turn is606408704 allocated regular-file bytes.
Full regenerated A/B, the 1448-function recovery result and MEASURE republication
remain pending; no published number was edited.

The coherent-input blocking check lasted1800.495373 seconds and ended04:30:01 UTC
with the same Source owner active. Its launch preflight records16 GB available.
Fresh HPET now reaches compiled with no earlier-stage pipeline error observed;
this does not complete the whole cohort or count recovered definitions.

A preflight of the next stage found a separate retained-tool mismatch:
published LIVE2904af5c26 census now passes --source-objects, which the retained
Nov1 packager lacked. The existing current census_unit.cpp was rebuilt; the fresh
HPET lower output was packaged with that option and emitted by the unchanged
qualified BPF v4 backend. Actual matched Native52 KVM verifies it and the retained
PCI/no-op/scalar controls (return0,29.129592 seconds). This is a focused load check,
not complete A or B. The existing shared packaging executable at
/workspaces/rung2-inputs/build/census-unit is refreshed after qualification.
Its exact earlier binary is preserved at
/workspaces/rung3-inputs/build/verified-drop/census-unit-before-source-objects.
The Source compiler profile and BPF backend are unchanged; no source implementation
was forked. IMAGE's current route names this same tool and gets that published
source-object option support. Raw shared-packager-refresh.json records the handoff.

Additional retirement removed the completed old source-lowered.tar.gz archive:
6643240960 allocated bytes. No current replay command, accepted manifest or open
descriptor reads it. The original full IR, accepted JIT export/AOT50, result files
and selected diagnostic IR remain. The finished focused packager cache released
65536 more bytes. Total reclaimed this turn:7249715200 allocated regular-file bytes.

MEASURE handoff remains pending terminal complete A/B: use the repaired manifest
/workspaces/rung3-inputs/image-repaired/full-export-matched-jit/manifest.json and
/workspaces/rung3-inputs/build/repaired/compiled, with the unchanged Native36
definition inventory and original workload oracle. Do not republish a focused
control as the cohort. The exact original1448 lost identities are retained in
raw lost-baseline.csv; their full recovery result is not available yet.
The original published744 is untouched. Rung5 follows this repaired cohort work
when IMAGE's corrected export and image exist.

## Continuation and disk headroom (2026-11-04)

The same coherent Source901604/controller891552 continues; no second full producer
or guest was started. The current census source-object option remains supported
by the already-qualified shared packager. Repaired export/image remain absent.

The completed old prepared Source BPF export payloads were superseded by the
accepted JIT manifest and image and are not consumed by the repaired recipe.
After checking current commands, open descriptors and diagnostic file maps,
their program.o payloads were retired. All current diagnostic inputs were
discovered from their file maps and preserved, together with the original
accepted JIT objects/manifest, AOT50, native oracle/full IR, metadata, frame tables,
logs and result receipts. The old metadata directories remain. New repaired
Source/prepared paths were untouched. This retired26878885888 allocated bytes
this turn in369.212639 seconds, with the candidate paths and preservation set
in superseded-prepared-candidates.json and superseded-prepared-retirement.json.
The Workspace volume then had47929540608 bytes available. This turn's cleanup
is separate from the7249715200 bytes reclaimed in the preceding turn.

During the check, Coder transport failed and the direct management path observed
will Ready=Unknown (kubelet stopped posting status; Lease04:46:17Z). The node
renewed its Lease again at04:48:18.911081Z and became Ready; real commands in
the same Workspace succeeded. The cgroup OOM-kill counter rose4->5; its victim
is unconfirmed. The same controller, Source and extractor survived, with no
earlier-stage pipeline error observed. No power, host/container/agent restart,
credential change or foreign-workload action was performed. The event is not a
new compiler/verifier or A/B verdict. Raw infrastructure-interruption-20261104T0447.json
retains timestamps and evidence.

The single blocking continuation check lasted1801.135699 seconds
(04:41:06-05:11:06 UTC), across the temporary management interruption. The same
controller891552 and Source901604 remain active. No Source, A or B terminal
receipt exists. The current journal has no pipeline-bug outcome or earlier-stage
failure. The live extractor scratch is15982592 allocated bytes; it remains an
active input and was preserved. Final disk observation leaves51641794560 bytes
available on the Workspace volume. IMAGE's corrected rung4 manifest/image are
also absent, so no duplicate rung4 producer or rung5 guest was launched.

Raw continuation-20261104T044106Z.json closes this check. Regenerated complete
KVM export/A, production link/B, the maintainer's1448-definition recovery result
and MEASURE republication remain pending. The accepted original rung3 A/B and
the published numbers remain unchanged.

Continuation 05:18:21-05:48:33 UTC lasted1812.508926 seconds. The same
controller891552 and Source901604 remain active; the repaired manifest/image
and Source/A/B terminal receipts remain absent. No preparation error is present
in the partial journal. Active extractor scratch remains preserved; no further
superseded payload was available in the checked directories, so this turn
reclaimed0 additional bytes. Workspace free space is38916714496 bytes and
available memory17GiB. IMAGE corrected rung4 manifest/image remain absent.
Raw rebuild/continuation-20261104T051821Z.json records this continuation.
Original rung3 A/B stays accepted; regenerated A/B, the exact1448 recovery
comparison, MEASURE handoff and rung5 remain pending.

Continuation 05:58:52-06:28:55 UTC lasted 1802.697720 seconds. The same
controller891552/Source901604 remain active; Source/A/B terminal receipts and
repaired manifest/image remain absent. No preparation error is present in the
partial journal. Active extractor scratch (22106112 allocated bytes) is
preserved. Retiring only unused failed AOT46/AOT47 initramfs/exporter payloads
reclaimed 4718592 allocated bytes; serial logs, receipts and current inputs
remain. Workspace free space is 31014539264 bytes; memory available
20GiB. IMAGE corrected rung4 manifest/image remain absent.
Raw rebuild/continuation-20261104T055852Z.json and failed-boot-payload-retirement.json retain
the evidence. Original A/B remains accepted; repaired A/B, exact1448 recovery,
MEASURE handoff and rung5 remain pending.

Continuation 06:32:14-07:02:14 UTC lasted 1800.068300 seconds. Controller891552
and Source901604 remain active; the extractor process has exited, with no
separate successful full Source receipt yet. Compiler children and the partial
journal continue advancing. Source/A/B terminal receipts and repaired export/image
remain absent; no per-unit preparation error appears in that journal.

Following IMAGE5a129aeefa, the existing measure.retire_build_outputs helper
retired only original emission program.o copies selected from flushed successful
Source records. Actual active references and diagnostic JSON inputs were excluded.
Census consumes retained source.bc/lowered.bc and emits its own packaged objects;
all IR, logs, receipts, exported objects/images and queued inputs remain.
The candidate snapshot and completed-source-object-retirement.json retain the
exact file set and link accounting. Reclaimed 7988899840 allocated bytes in
369.110720s; no Source restart, new build/guest, compiler change or
measurement was performed. Metadata scratch (22106112 bytes) remains preserved
while Source is active. Workspace free space is 37289402368 bytes, with
20GiB memory available. IMAGE corrected rung4 manifest/image
remain absent at the unchanged published paths. Repaired A/B, exact1448 recovery,
MEASURE handoff and rung5 remain pending; original accepted A/B is unchanged.

Continuation 07:10:32-07:40:35 UTC lasted 1803.008401 seconds. The same
controller891552/Source901604 remain active; Source/A/B terminal receipts and
repaired manifest/image are absent. The journal advances with no per-unit
preparation error observed. Available memory briefly reached2GiB during this
check. The cgroup OOM-kill counter was6 at07:24:26 UTC; the victim is unknown,
and group-kill count remained0. This is not a compiler/verifier or A/B verdict.
No restart, new whole-kernel job or foreign-workload mutation was performed.
Raw memory-pressure-observation-20261104T0723.json and continuation-20261104T071032Z.json
retain the evidence. Final Workspace free space is 36011466752 bytes,
with19GiB memory available. Active metadata scratch
(22106112 allocated bytes) is preserved; reclaimed0 additional bytes this turn.
IMAGE corrected rung4 manifest/image remain absent; full repaired A/B,1448
recovery, MEASURE handoff and rung5 remain pending. Original accepted A/B and
published measurement remain unchanged.

The subsequent completed-emission retirement at 2026-11-04 08:01:23 UTC
reclaimed an additional 3348643840 allocated bytes in 70.828218s, using the
same existing retirement helper and flushed successful Source records.
Candidate inode/link metadata and excluded active/diagnostic references are
retained in rebuild/completed-source-object-candidates-20261104T0759.json;
the matching retirement receipt records the removed paths. All source/lowered
IR, queued inputs, logs, receipts, original accepted export/image and foreign
scratch remain. The continuing Source producer was not restarted.

Corrected Source completed with returncode0 in 14673.569983s. Its durable
compilation manifest and Source0 receipt are retained; this is host completion,
not KVM A or B. The now-completed private Source scratch had no active
references and was removed (22142976 allocated bytes removed); cache and
current IR remain.

At 08:13:28 UTC Kubernetes records the Workspace container OOMKilled, exit1,
restart count2. Preparation1648132 and controller891552 were interrupted
without a preparation/A terminal receipt; no compiler or verifier verdict
is inferred. The interrupted preparation preflight recorded11GiB. The old
A interpreter predates the current per-stage12GiB memory check. After the
existing automatic package bootstrap completed, the existing venv and retained
compiler libraries were available again. The same canonical controller command
resumed as9108 with26GiB available, reusing the successful Source0 receipt;
its fresh A interpreter uses the current per-stage memory check. No Workspace
restart, host reset, new configuration, duplicate Source or foreign workload
mutation was performed by this workstream. Raw infrastructure-interruption-20261104T081328Z.json,
owner-after-oom-20261104T0819.json and the archived interrupted stage logs
retain this recovery. Complete regenerated export/A, link/B, exact1448
recovery and MEASURE handoff remain pending.

The resumed replay's blocking check ended at 2026-11-04T08:53:39.033376+00:00 after
1800.323936s. Controller9108/A9118/preparation9533 remain active;
preparation/A/B terminal receipts and the repaired manifest/image remain
absent. Source0 remains accepted; complete regenerated KVM A and B and
MEASURE handoff remain pending. Final Workspace free space is
24680370176 bytes, with14GiB memory available.
Raw continuation-after-oom-20261104T082339Z.json retains the check and postcheck.

The remaining completed Source0 emission copies were retired at 2026-11-04T09:04:30.998271+00:00,
reclaiming 425672704 allocated bytes in 56.429828s.
The same production census consumes retained source.bc/lowered.bc and emits
its own packaged objects; current IR/prepared inputs, receipts, original
accepted exports/image and foreign scratch remain. Candidate inode/link
metadata and active/diagnostic-reference checks are retained with the
completed-source-object-retirement-20261104T0859.json receipt.
At09:15:16 UTC the Workspace volume had17914183680 bytes free; current
Source/prepared IR remains queued input and is preserved. The checked older
prepared directories hold receipts and the retained diagnostic objects, with
no further large derived IR available for retirement there.

The blocking check 2026-11-04T09:00:04.577159+00:00 to 2026-11-04T09:30:04.577658+00:00 lasted
1801.568287s. Controller9108/A9118/preparation9533 remain active; the
first packaging pass has not published providers.json, and terminal
preparation/A/B receipts and the corrected export/image remain absent.
At09:27:12 UTC the census workers were observed in balance_dirty_pages;
this is a filesystem-writeback observation, not a compiler/verifier verdict.
The postcheck retains worker state, I/O pressure and cgroup memory events.
Final Workspace free space is14625148928 bytes, with
21GiB memory available. Current queued IR is preserved.
Complete corrected A/B, exact1448 recovery, MEASURE handoff and rung5 remain
pending; the original accepted A/B is retained. Raw continuation-20261104T090004Z.json.

The blocking check 2026-11-04T09:35:11.381992+00:00 to 2026-11-04T10:05:11.382260+00:00 lasted
1800.017233s. The same controller9108/A9118/preparation9533 remains
active, without providers.json, terminal preparation/A/B receipts, or a
corrected manifest/image. Source0 remains accepted. The checked rung2
prepared path resolves to the retained passing inputs; sampled loose
object paths resolve to the same files as the manifest inputs. These are
not reclaimable duplicates and were preserved. No additional bytes were
reclaimed this turn; current queued IR and foreign scratch remain.
Workspace free space fell during this check and then rose without a cleanup
by this workstream; final free space is27017052160 bytes, with
22GiB memory available. The postcheck records worker
state and I/O pressure. Complete corrected A/B, exact1448 recovery, MEASURE
handoff and rung5 remain pending. Raw continuation-20261104T093511Z.json.

The blocking check 2026-11-04T10:11:41.012485+00:00 to 2026-11-04T10:41:41.012685+00:00 lasted
1800.003250s. The first packaging pass completed and published providers.json
at 2026-11-04T10:14:23.049959+00:00; the check first observed it ready at
2026-11-04T10:15:03.599209+00:00. This is host preparation
progress, not a KVM verdict. The same controller9108/A9118/preparation9533
continues the second packaging pass. Fresh census-unit children were observed;
the final sampled workers were waiting in folio_wait_bit_common, and the
cgroup records no OOM kill since recovery. No terminal preparation/A/B receipt
or corrected manifest/image exists at the end of this check.
Final available memory is20GiB and Workspace free space is
22680313856 bytes. Current queued IR and foreign scratch remain;
no additional bytes were reclaimed this turn. Complete corrected A/B,
exact1448 recovery and the MEASURE manifest handoff remain pending.
IMAGE's corrected rung4 manifest/image remain absent, so rung5 waits.
Original accepted rung3 A/B and MEASURE's published numbers are unchanged.
Raw continuation-20261104T101141Z.json retains the observations and postcheck.

At11:10 UTC the maintainer deliberately SIGSTOPped the corrected replay for
Workspace disk pressure. This is not a crash or an A/B failure. The copied
pause receipt records every listed PID in State T. This workstream sends no SIGCONT;
the maintainer owns resumption after at least40GB free, with rung4 first.

The paused tree contains8215478272 allocated bytes of prepared program.o and
18375901184 bytes of load.bc. The passing rung3's final prepared objects
occupied26879397888 bytes (the prior retirement plus preserved controls), an
object gap of18663919616 bytes. Its bound-input cleanup observed52928253952
bytes more free space after retiring load.bc and unbound compiled.o.
Subtracting the old object footprint gives an approximate26048856064-byte
load-IR footprint, or7672954880 bytes more than the paused tree.
Thus plan for about26.3GB (26336874496 bytes)
of additional live output before the next consumer boundary.
This is an estimate, not an upper bound or a total-I/O measurement: the old
df delta can include other-workstream activity, bound and unbound object sizes can
differ, and corrected BTF/imports can change output sizes. Binding re-emits
objects and may write more bytes than its net space growth.
The passing composition completed before its first Source-IR retirement;
load.bc/program.o remained needed by binding. The current Source originals
alone occupy10840354816 allocated bytes, but remain queued inputs now.
Existing post-pools retirement is a later boundary. No paused input is deleted.

Before cleanup, actual command/FD/mapping readers and resolved Source,
engine, linker and workload inputs were checked. Tracked citations to old
Native48/49/51 engines are historical diagnostics; their configs/flags/link
records, committed frozen kernel provenance and all raw results remain.
Rebuildable binaries/objects from export-kernel-current, export-kernel-matched
and export-kernel-global-vars were retired, reclaiming938713088 allocated
bytes. Failed AOT46/47 image payloads were already retired. Remaining unused
failed-boot filesystem copies and Native52 capture native.o/native.vmlinux
were also retired after inode/protected-input checks, reclaiming405356544
bytes. Native52 native.bzImage, corrected Native36 metadata, original oracle,
passing AOT50/JIT manifest and every stopped-job input remain.
Total reclamation this turn is1344069632 allocated bytes (1.34GB).
Immediate free-space snapshots are8289783808->9228488704 and
27315007488->27719749632 bytes. Larger intervening volume changes are not
attributed to this cleanup. Latest recorded free space is27719749632 bytes,
below40GB. No compiler/build recipe, MEASURE number or acceptance verdict changes.
Raw paused-input-disk-20261104T1115.json, paused-preparation-disk-estimate.json,
paused-engine-cleanup-candidates.json and both retirement receipts retain
the evidence. Complete corrected A/B and MEASURE handoff remain pending.

During the blocking check 2026-11-04T12:44:37.708149+00:00 to 2026-11-04T13:14:32.838656+00:00
(1800.010245s), the retained controller9108/A9118/census9533 resumed
externally, first observed at2026-11-04T12:47:58.666751+00:00. RUNG2 sent no SIGCONT and
started no replacement Source or controller. Fresh packaging workers remain
active at the postcheck; the preparation log has no error output and the
cgroup records no OOM kill since recovery. Source0 remains accepted.
No terminal preparation/A/B receipt or corrected manifest/image exists yet.
Final available memory is24GiB and Workspace free space
is35971145728 bytes. No bytes were reclaimed this turn; volume changes
are not attributed to this workstream. All queued inputs remain.
Complete corrected A/B, exact1448 recovery and MEASURE handoff remain pending.
IMAGE corrected rung4 manifest/image remain absent, so rung5 waits.
Original accepted rung3 A/B and published measurement are unchanged.
Raw maintainer-pause-watch-20261104T124432Z.json and external-resumption-20261104T1247.json retain the evidence.

After consumed-payload retirement faef246cd8 (recorded in the rung2 analysis), the same controller 9108/A 9118 resumed externally. The post-retirement blocking check lasted 1800.008881s. Fresh whole-cohort preparation exits 0/37702.762701s elapsed, including maintainer pauses; binding IDs exit 0/0.069341s. Pool binding 1089186 is active. Source0 remains accepted and no compiler/backend/engine input changed during cleanup. This is host preparation progress; full matched KVM export, corrected A/B, the exact 1448 recovery comparison and MEASURE handoff remain pending. Original accepted Native36/AOT50 and its published measurement facts remain. No current prepared LLVM input was retired; load.bc is still consumed by pool binding. Raw results/rung3-filesystems/verified-drop/rebuild/post-retirement-watch-20261104T181942Z.json, compile-03-filesystems/1-status.json and 2-status.json.
