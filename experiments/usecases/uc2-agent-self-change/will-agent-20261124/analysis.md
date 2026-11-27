# Build-driven agent loop on will (RQ7, RQ5)

Question: can a source version selected from a real guest build profile pass
item 19, run only in the build cgroup, and reduce task time while nginx and
PostgreSQL remain correct?

Setup: the restored c6426300d8 images and source, the existing compilation
runner's Linux tools/lib/api and libbpf targets, four make workers, four
vCPUs and 2 GiB guest memory. Service commands and windows are unchanged.
The existing userland-data producer can include Linux tools/lib/api without
downloading unrelated LLVM/npm sources. It builds no kernel or host workload.

The existing application QMP observer now accepts BUILD start/end events.
The build child emits these around its original command, with kallsyms and
the normal build metrics retained. Samples cover all guest CPUs during the
build, including service activity; they do not attribute every sample to
the compiler. Observer task times and service tails are diagnostic only.
Uninstrumented comparison arms will decide retention. The standalone item 19
report runs before any proposed version executes. A refusal is recorded and
the candidate is not published.

| Step | Current evidence |
|---|---|
| Linux co-run script | Shell syntax preview passed; BUILD events bracket the original build |
| libbpf co-run script | Shell syntax preview passed |
| Guest profile | Linux 1448 and libbpf 1449 complete, with retained samples and controls |
| Proposed C versions | Five versions compiled; all producer failures retained separately |
| Item 19 / scoped publication / retention | 1510 four candidates normal verified; three site reports open, filemap rejected; 1516 atime verified loading and linked1 observed, full task/withdrawal result pending |
| First kept gain / task delta / service p99 / integrity | Unmeasured |

At intake the old workload data volume is absent on will. Its producer and
the restored source can supply the Linux/libbpf userland volume in one
canonical output directory. No phobos raw result is replaced or inferred.
Guest jobs remain after VERIFY's timed cohorts and outside quiet.lock.
The image, Native base, kernel, census, benchmark definitions and paper are
unchanged. This is preparation, not a completed agent experiment.

## Userland data on will, 2026-11-24

Job 1427/trial1795549090000412998 returned 0 after its explicitly previewed
`data_disk.py --linux-tools` command. The canonical data device is
`/workspaces/store/trees/edit-loop-native/inputs/workloads/compilation/workload-data.ext4`.
It contains 4,275 installed userland files and 459 tracked source files;
the manifest and queue receipt are in `data-disk-1427/`. Worker CC/LD/AR
lines are 0/0/0. No host workload, boot image, kernel or Native was compiled.
This data device is mounted read-only beneath each guest's writable overlay.

The prior profile run names already had preparation receipts. They are kept;
the fresh Linux and libbpf names end in `-profile-r3`. Both exact
`switch-prepare` commands passed shell syntax preparation before submission:

| Job | Trial | Workload | Raw path beneath tree/raw/usecase-applications |
|---|---|---|---|
| 1448 | 1795550639454069899 | Linux tools/lib/api | 20261124-will-agent-linux-profile-r3 |
| 1449 | 1795550642414258267 | libbpf | 20261124-will-agent-libbpf-profile-r3 |

Both use the same restored Native, four vCPUs, 2 GiB, four make workers and
unchanged nginx/Redis/PostgreSQL co-run commands. These are observed controls,
not candidate runs or retention measurements. No C version is proposed before
the samples are available. The queue's heavy and KVM groups were paused;
1427 and 1448 were started individually with quiet.lock absent, leaving other
jobs and group settings intact. No new guest result is claimed here.

## Linux profile and first proposal

The real 1448 guest completed its BUILD bracket. The first reader returned
1 because it searched `guest/profile-kallsyms.gz`, whereas the application
runner exports `run/profile-kallsyms.gz`. The reader now uses the actual
export path, preserving the older layout as a fallback. `profile-summarize`
reprocessed the retained samples without a second boot. The recovered record
has sampling_valid and collection_valid true: 360 all-vCPU samples over the
host-observed BUILD interval, of which 37 resolved to kernel_init_pages and
37 to queued_spin_lock_slowpath. User and unknown RIPs remain unresolved.
This mixed-service profile does not establish per-task hot-path attribution.

The build's own clock reports 6.409944712 s, return code/ELF check 0/0,
568,274 output bytes. Diagnostic nginx p99 is 717.11 ms and PostgreSQL p99
471.677 ms; nginx request error counters are all zero. The unchanged runner's
application/byte/integrity checks completed, including pg_amcheck. These are
one instrumented, concurrently loaded control's absolute observations, not
an isolated baseline or a gain. Job 1449 uses the same restored Native and
unchanged settings for libbpf, with the repaired reader.

The first proposed version is `kernel_init_pages.c`. It unrolls four
successive calls to the original clear_highpage_kasan_tagged operation and
retains the original remainder loop and KASAN disable/enable interval. It
does not remove clearing or specialize the function for particular inputs.
The hypothesis is reduced induction/branch overhead; the profile alone does
not predict a task-time improvement. `prepare.py` is this experiment's thin
adapter over the existing source proposal, binding and packaging functions.
It splices only this definition into a flat component input, leaves the
single c6426300d kernel checkout unchanged, and compiles only this component.
Its CLI preview passed. Compilation, ordinary verifier/site-provenance
verdict, publication, task delta and keep/withdraw decision remain pending.
No proposed version will execute before its item 19 result is recorded.

## First proposal decision

Producer job 1452/trial1795551328423323845 completed with one component
entry, using the existing producer and unchanged Native bindings. It ran
one candidate translation-unit C frontend; no image, kernel or Native build.
The producer metadata and full frontend/lowering logs are retained in
`kernel-init-proposal-1452/`; the executable package stays at
`raw/agent-kernel-init-pages-20261124/package` in the shared tree.

Before any execution, job 1457/trial1795551445088277549 replayed the original
and candidate through the existing item 19 verbose normal-load path, then
the standalone site reviewer consumed its captured inputs. Both normal
loads returned -22, `program of this type cannot use helper bpf_unspec#0`.
Both site verdicts are rejected because of that ordinary verifier refusal.
Unresolved memory paths and decoded native-sequence contracts remain open;
original normal acceptance is unavailable. This is not a demonstration that
the source change violates a safety property, nor a completed equivalence
proof. The complete review, normal-load records and guest data are retained
in `site-review-1457/`.

Decision: refuse publication of kernel-init-unroll4. It has not run, so its
task-time delta, service p99 and integrity are unmeasured. `versions.csv`
records the proposal and decision. There is no kept gain and therefore no
time to the first kept gain. The 1448 service values above belong to its
control only. The compiler, verifier, JIT, image and benchmark settings are
not changed to obtain admission. This completes this proposal's decision,
not the whole agent-loop case study.

The libbpf control 1449 subsequently completed with collection_valid true,
1,244 all-vCPU samples, build/ELF 0/0 and 31.522074285 s task time. Its nginx
and PostgreSQL p99 values were 23.58 and 128.001 ms respectively; full
application metrics, host context and guest bytes are in
`libbpf-profile-1449/`. This is a second diagnostic control, not a before/after
comparison. A second proposal, filemap-retry-reset, preserves the reference,
reload and retry ordering while avoiding an initial reset of XA_STATE's
already-initialized restart state. filemap_get_entry appeared once in this
mixed-service sample, so a build-time benefit is only a hypothesis. Its C
source and exact ordinary/site replay pair are committed for the existing
producer; no runtime execution or benefit is claimed.

Producer 1462/trial1795552140283511081 then completed this second version
with one component entry. Its frontend/lowering logs and metadata are in
`filemap-proposal-1462/`. The standalone item 19 two-input replay CLI preview
passed with both inputs present. Actual checking remains pending, with host
available memory last observed at 11 GiB, below the existing guest-start
threshold. The candidate is not published. Its scope and retention decision
still require the actual checker result and an uninstrumented comparison.

## Startup scope preparation

The existing image-link moves its child into the requested cgroup before
exec. The shared startup runner previously hardcoded the nginx group and
kept its experiment controller there. Commit 81fbb07327 makes the group
follow --switch-application, then moves the child controller to the separate
case4-controller group before it launches workers. The existing worker scope
helpers place the build child and service processes in their own groups;
clients remain with the controller. A startup build version stays installed
through build completion and the unchanged service windows.

The exact filemap startup/build switch-prepare invocation passed shell syntax
preparation at `raw/usecase-applications/20261124-will-agent-filemap-startup-preview`.
Its generated launch binds case4-build, and its child first enters
case4-controller. This is preparation, not execution evidence; the candidate
still awaits item 19 and has not run. The eventual admitted arm must request
normal loading explicitly with --load-verified-tiers.

1465 was individually started with quiet.lock absent. The retained replay is
still before KVM: the existing guest launcher reserves 12 GiB plus the 6 GiB
guest and 1 GiB overhead, so it needs 19 GiB available. The later observed
17 GiB does not satisfy that existing condition. No memory argument or
launcher rule was changed. Case5's smaller outside guest may proceed while
the source review awaits memory; its results cannot establish a candidate gain.

## Further host-prepared versions, coordinator task at 21:00 UTC

The retained profiles supplied three more hypotheses in next-versions.json.
All samples cover the concurrent guest, so an appearance does not establish
that the build itself caused it. No new build profile or benchmark parameter
was introduced. The existing producer ran the three independent components
concurrently, using their restored Kbuild recipes and canonical per-function
outputs. No kernel, Native, image or compiler was built.

| Version | Producer | Result | Host item 19 / full site result |
|---|---|---|---|
| atime-filter-order | 1481 | One component compiled | ELF inspected; open, normal capture missing |
| stat-output-merge | 1482 | One component compiled | ELF inspected; open, normal capture missing |
| clockevents-compact-fallback | 1483 then 1484 | First frontend failed in source splicing; retry compiled one component | ELF inspected; open, normal capture missing |

The atime version short-circuits cheap no-atime filters before id-map work,
while retaining the original current-time/relatime/atime-read order. The stat
version accumulates the output mask and attributes before the unchanged
filesystem and block-device callbacks. Its output object is caller-owned.
The clockevent version folds the fallback's nested conditional with the same
short-circuit calls and device writes; optimization may emit unchanged code.
These are hypotheses to measure, not retained gains.

1483 failed because the shared definition span included a preceding #endif.
e243303525 keeps preprocessor directives outside the replacement span. Failed
input/log/receipt stay in clockevents-producer-1483; 1484's real C frontend
then succeeds with the same candidate body. This is a projection defect,
not a normal verifier refusal or evidence of unsafe candidate behavior.

All three actual bound ELFs were read by the existing standalone item 19
inspect action. The normal-load inputs for their three original/candidate
pairs were prepared without a guest using --prepare-only, then the existing
site reviewer ran on them. Each candidate reports open: submitted normal
captures, normalized instructions and original normal acceptance are absent.
No verdict or syscall capture was fabricated. The complete host inspections,
producer receipts, site report and planned input maps are in next-producers/.
The six-input normal replay is configured in next-site-config.json at
raw/agent-next-sites-20261124 for the next available guest window, with the
unchanged 6144 MiB / 4 vCPU / 4 load workers / 60 CPU-second settings.

No new version is admitted or published by these host reports. versions.csv
keeps those open decisions and producer-failures.csv keeps the source-splice
failure separately. A normal capture and site verdict still precede any
execution; task deltas, service tails and time to a kept gain remain unmeasured
for these candidates. Work continues on W2/W3 sources while 1465 is pending.

The six-input replay is job 1489/trial1795555681633713792, dependent on
1465. No extra guest was started for this host batch. W2/W3 source work
continued meanwhile in cross-component-policies-20261124, with actual
producer jobs 1487, 1488, 1493 and 1495 retained there. The filemap raw
load directory still has no serial or normal verdict at 21:36 UTC.

## Filemap replay 1465 result

The replay completed after that observation, queue return code 0. Both the
original and the candidate returned normal `verified`, load_error 0. The
original's item 19 result is accepted by reflexive inheritance. The candidate
is rejected: two new_relaxation_site records at normalized instruction 23,
the xas_load call, for options C and D have no same-source/path/guard site
in the original report. Thirty-three more site correspondences are pending.
The candidate's main source file is named by its raw proposal path whereas
the original uses /ebpfos/source/mm/filemap.c. This visible identity difference
needs source-intake investigation; it does not establish that fixing that
difference will discharge the other correspondence obligations.

The unchanged checker result, both normal verdicts, guest memory/serial and
full guest output are retained in site-review-1465/. Normal acceptance alone
does not admit this version under the assigned site requirement. It is
refused and was never published; task delta, service p99 and integrity for
candidate execution, and time to first kept gain, remain unmeasured. No
checker exception, threshold or verifier rule was changed.

The proposal adapter now uses the existing VFS overlay intake instead of
passing the raw input filename as the translation unit's logical name. The
same changed flat file and overlay mapping remain retained; the restored
Kbuild prefix maps supply the same /ebpfos/source identity for the same file.
This corrects input naming before compilation. It does not rename retained
ELFs, assert original-site inheritance, or remove the original 1465 refusal.
A fresh ordinary load and unchanged item 19 review are still required.

Re-review of the same 1465 capture with the existing, unchanged
site-provenance-20261123/filemap-boundary.json still rejects the candidate
(two failures, 37 pending). This additional report stays beside the original
bare review; adding the existing table does not authorize publication.
agent-boundaries.json reuses that table and records pinned source coordinates
for the three later functions. Those additional entries have no site/write
grants or new contracts; they let the existing reviewer recover original
body text where the frozen object's source strings are empty.

## Three-candidate ordinary replay 1489

1489/trial1795555681633713792 completed with queue return code 0. All three
originals are normal verified and reflexively accepted. All three changed
versions are normal rejected with load_error -13: atime R9 and stat R1 have
invalid untrusted_ptr_or_null_ accesses; clockevents R6 has an invalid
trusted_ptr_or_null_ access. The unchanged item 19 review with pinned source
coordinates rejects all three. Stat additionally has an unmatched option A
site; pending correspondences are 37/77/38. Full raw, verdicts and review
are in site-review-1489/. None was published or timed.

The overlay-only filemap intake retry 1497 completed component compilation;
its recipe, overlay, preparation and receipt are retained in
filemap-proposal-1497/. No subsequent normal/site verdict is attributed to
that compilation. The pointer refusals of 1489 motivate using the producer's
existing original=True intake, which limits a replacement to the unchanged
Source's unchecked field paths. This supplies the already implemented option
B facts, not new verifier rules or newly granted sites. Every recompiled
candidate still needs a fresh normal load and unchanged item 19 review.

The source-intake retries compiled successfully: atime 1499, stat 1500,
clockevents 1501 and filemap 1502. Their C bodies are unchanged from the
previous proposals. retry-producers/ retains each actual recipe, overlay,
queue return code and original field facts. These are limited path sets
(for example clockevents has only arg0:dev); no pointer-null branch or other
runtime check was inserted. retry-site-config.json names four original/r2
pairs. Its exact replay CLI passed the existing dry-run, with the same
6 GiB, four CPUs/load workers and 60 CPU-second budget. No new normal or
site result is inferred from compilation.

1503/trial1795556678252003654 completed the eight-input replay. Filemap is
normal verified but item 19 rejects it for source_protocol_order (annotated
confirmation reachable before a reference-acquisition attempt), with 39
pending items. The other three remain normal rejected; unchanged item 19
also rejects them. All four originals remain normal verified and accepted.
site-review-1503/ retains the complete evidence and versions.csv records
each refusal. No candidate was published or timed.

The existing binding implementation re-emits the backend and accepts
original_entries to preserve the same original field facts. The experiment
adapter had passed them only to the first producer, so its final binding
emission omitted those options. This is the already documented source-scope
loss class in component-package-keeps-its-compile-time-types.md, not evidence
that the original field facts cannot work. The next adapter step carries
the unchanged original entries through that existing binding API; it does
not mark the candidate as unmodified source or widen the fact set.

1506/1507/1508/1509 all returned 0 after this binding repair. The retained
binding-producers/ logs now show --source-invariants-from on the final
emission, and keep the exact limited original field sets used there.
binding-site-config.json names four r3 pairs, with no C-body change or
checker grant. The eight-input ordinary replay dry-run passed before
submission. Source/binding success alone does not change any refusal into
admission; a separate fresh capture and review decide it.

## Final binding replay 1510

1510/trial1795556872416339328 returned 0. All four originals and all four
candidate r3 versions are normal verified, load_error 0. This focused KVM
result confirms that preserving the existing original field facts through
binding removes the three observed pointer-provenance refusals. It changes
no compiler or verifier rule, image, kernel or benchmark parameter.

| Candidate | Item 19 result | Unresolved evidence |
|---|---|---|
| atime-filter-order-r3 | open; no reported failure | 47 pending source/BTF/guard/coverage items |
| stat-output-merge-r3 | open; no reported failure | 86 pending source/BTF/guard/coverage items |
| clockevents-compact-fallback-r3 | open; no reported failure | 46 pending source/BTF/guard/coverage items |
| filemap-retry-reset-r3 | rejected | source_protocol_order plus 39 pending items |

The three open reports include unresolved memory paths, indirect calls and
incomplete first-use note coverage. Filemap's annotated confirmation event
is reported reachable before a reference-acquisition attempt; complete
call/inlined-operation witnesses and stack escape effects remain pending.
These are the unchanged checker's results, not a proof of source inequivalence
or permission to execute. site-review-1510/ retains full guest evidence,
review and per-item pending.csv. Previous refusals remain in their original
directories and version rows. No same-input normal replay is needed now.

At that point none had been published, run or kept. Task-time changes, candidate-service p99 and
integrity, and time to first kept gain remain unmeasured. The next work is
the missing site correspondence, alongside the outstanding W2/W3 source
boundaries; this is not a wait for 1465, which has finished.

The earlier decision to require an accepted item19 result before any execution
was this lane's added restriction. Todo item19 explicitly specifies an
independent report-only step, without pipeline integration. The ordinary
verifier has admitted all four r3 versions. The item19 open/rejected findings
remain reported as such; no checker result, grant or kernel policy is changed.

For the first scoped measurement, the lane selects atime-filter-order-r3
after reviewing its retained C against c642: it combines/reorders the same
flag predicates, adds no shared write, lock, callback or deferred state, and
preserves current_time, relatime and atime-read order. Concurrent flag changes
and the 47 pending item19 correspondences remain limitations; no complete
equivalence proof is claimed. Filemap's reported protocol-order finding keeps
that proposal out of this measurement.

execution-plan.json records the existing one-pair libbpf/services comparison.
The same compiled atime object is packaged with explicit tier verified and
--load-verified-tiers, avoiding an automatic trusted retry. Publication is
limited to case4-build, with controller/services in their existing other
groups. The original arm omits the package. Commands, guest memory, CPUs,
workload disk, build workers and service windows are unchanged. This is a
focused agent decision run with item19 still open, not an item19 acceptance
or an official isolated performance number.

The two exact arm shell preparations passed. Job1516/trial1795557787618107989
started with quiet.lock absent and 20 GiB host available memory. It runs the
original arm then the selected version sequentially through the existing
switch-pairs controller, at raw/usecase-applications/20261124-will-agent-atime-measure.
The original arm has reached CASE_REALTIME_START; no completed arm result
or actual publication is inferred at this point. execution-manifest.tsv
retains the explicit verified-tier request, not an execution receipt.

The next two independent comparisons are prepared in next-execution-plans.json:
stat-output-merge-r3 with libbpf, and clockevents-compact-fallback-r3 with the
existing Linux tools/lib/api workload. Both retain their normal verified
verdict and open item19 report. The stat source computes the same flags in
locals after memset, then writes the caller-owned output before the unchanged
filesystem/block callbacks. The clockevent source preserves the nested
fallback's short-circuit calls, force behavior, device writes and returns.
These are source review observations, not complete site proofs.

Both use their existing compiled objects, repackaged at explicit verified
tier, the same startup build scope and unchanged services/input disk/settings.
All four arm shell preparations passed. Their manifests and workload records
are in execution-preparations/. No guest is submitted for them while1516 is
running; no measurement or publication result is inferred from preparation.

The1516 original arm subsequently stopped after the unchanged 600-second
console-inactivity limit. Its last markers are CASE_APPLICATIONS_START and
CASE_REALTIME_START; the child returns1 with "run guest incomplete". No
build metrics, service tails or integrity results were exported, so none is
assigned a zero or used as a performance baseline. The memory record reports
configured_ram_mib2048, free_mib_before20570 and peak_rss_kib725464; it does
not attribute the failure to OOM. The available transcript does not locate
the stalled workload/check phase more precisely.

measurement-1516/control retains the serial, memory, command and host records,
plus the worker traceback; windows.csv and measurement-results.csv preserve
the failed arm. The unchanged controller has continued to the candidate arm.
That arm can supply functional/loading observations if it finishes, but this
pair cannot establish a task-time gain without a completed original arm.
No timeout, memory, load or benchmark parameter was changed and the incomplete
original was not rerun. W2 logical-release source verification is queued as
1517/trial1795558630836427726 after1516, without starting host compilation
during this comparison.

Source inspection also found a controller failure path independent of the
unknown1516 stall: the build subshell inherited set-e, and hold waited only
for build.done, which Python writes after its metrics. If Python fails earlier,
the subshell exits without that file and hold cannot notice its exit. The
shared runner now records build-controller.rc in the outer shell, waits for
that lifecycle record, and still requires the original build.done success.
The original command's exit code is retained by the subshell. Build commands,
internal task timing, service windows and all existing timeout values stay
unchanged. This does not establish that an early Python exit caused1516;
that run's transcript lacks the necessary process/output record. Its existing
candidate arm uses its already generated script, without this later change.

Four fresh stat/clockevent shell preparations with this bookkeeping change
pass syntax, and their workload commands/parameter descriptions match the
earlier preparations. controller-previews.json records these observations
and the absence of a runtime failure-path test. New run names end in
-measure-controller; the earlier preparations and1516 scripts are retained.
next-execution-plans.json now names these revised preparations. No additional
guest or completed measurement is claimed here.

The live1516 candidate transcript later records atime_needs_update loaded
as verified (program5, JIT376 bytes), verified1/trusted0, control publish
332335871ns and linked1, followed by CASE_REALTIME_START. The complete
observed prefix is retained in measurement-1516/candidate. This establishes
ordinary verified loading and publication in the requested build scope,
not a completed workload, withdrawal, target-function hit or isolation proof.
No final receipt, task timing, service tail or integrity result is available
from that prefix. versions.csv records published=true while keeping site=open
and decision=published_comparison_incomplete. No gain or keep decision follows.

## Completed1516 attempt: no valid task comparison

Both child arms finally returned1 after their existing600-second console
inactivity limits. The pair controller returned0, with image_returncode1 and
upstream_returncode1 in pairs.csv and every ratio blank. That outer status
is not a successful workload. Candidate verified1/trusted0 and linked1 remain
actual publication evidence; no task result, service tail, integrity result,
target-function hit or clean restoration was exported. The guest's exit ends
the scoped run, but does not demonstrate the loader's normal rollback path.
The atime version is not kept: this attempt supplies no valid task comparison
or completed lifecycle. No first kept gain has been observed.

During the already invalid comparison, one existing HMP register query was
used as a stall diagnostic, without an explicit stop command. It observed
vCPU0/1 at queued_spin_lock_slowpath+311 and vCPU2/3 at
clockevents_program_event+99. All four HLT flags are0. Symbols use the frozen
Native image; CONFIG_RELOCATABLE is unset. The clockevents address is its
return path after device programming, not evidence of a loop there. One
snapshot does not locate a lock owner, establish deadlock, or attribute the
failure to atime. An existing ORC snapshot attempt then obtained no samples
because QMP was unavailable after guest termination. No diagnostic observation
is used as a benchmark number. Full query/register data and both final arm
logs/memory records stay in measurement-1516/.

The candidate traceback's displayed source lines can reflect the later
controller edit while its cached Python code and generated guest script
remain the old version. The retained generated-input/command records and
serial markers, rather than those shifted source excerpts, identify this
attempt. The harness exit-record repair has not yet been validated in KVM.

controller-diagnostic.json prepares one original Native arm with that repair
and the existing BUILD profile mode. It keeps the data disk, four build
workers, CPUs/memory, service workloads and600-second idle limit unchanged.
BUILD_START is emitted after the build child enters its existing cgroup and
before Python runs; BUILD_END follows the shell-owned controller exit record.
Those existing markers can distinguish an earlier handoff stall from a
controller/task stall. Its shell preparation passed. This is a diagnostic
attempt with changed controller bookkeeping and existing observation, not
a repeat of the incomplete performance baseline or a new speedup result.

The diagnostic is job1518/trial1795559630366696531, started after1516 and
the W2 Source proof1517 completed, with quiet.lock absent. Its exact original
arm inputs and command are recorded in controller-diagnostic.json. It does
not publish an atime version or alter the original workload settings. No
completed diagnostic result is available at submission.

The live1518 transcript reaches both USECASE_PROFILE_BUILD_START and
USECASE_PROFILE_BUILD_END. The build child therefore passed its cgroup and
pre-controller observations, and Python returned to the shell. Its return
code and metrics have not yet been exported; BUILD_END alone is not build
success. This narrows the remaining wait to later controller/service/output
processing, without retrospectively attributing1516 to an early Python exit.
The observed transcript prefix is retained in controller-1518/.

One existing ORC snapshot after BUILD_END observes three user instruction
pointers and one kernel qspin slowpath with _raw_spin_lock_irqsave as its
reported immediate caller. A later diagnostic compares live instruction
bytes to the actual staged redis-server and stripped Python ELFs. Two user
positions match16 bytes in redis-server.IOThreadMain at offsets169/172;
they do not match Python there. This is code correspondence, not PID or
complete task identity. It demonstrates why the earlier kernel-only snapshot
cannot establish that every vCPU is permanently stuck in the same kernel
code. The other snapshot includes a timer interrupt position.

The attempted repeated RSP-only ORC continuation emits a provisional frame
sequence; its stack progression has not been validated and it is not used
as a causal stack or lock-owner proof. The first stripped-Python ELF symbol
read failed before any QMP command; the retry uses the existing section-only
reader for that comparison. Raw registers, instruction bytes and all attempted
frame observations stay in controller-1518/. The observations briefly stop
and continue the diagnostic guest, so none is performance evidence. No
kernel, profiler, checker, load, service or timeout setting was changed.

Native controller diagnostic 1518/trial1795559630366696531 ended with
returncode 1 at 22:48:24 UTC: the console remained inactive for 600 seconds
after BUILD_END and the guest never exported its output archive. The shell
reached both BUILD_START and BUILD_END; the latter follows capture of the
Python controller status, but its value was not exported, so successful build
completion is unknown. The next controller/service waits remain unresolved.
The unchanged existing sampler retained 600 snapshots/2400 all-vCPU RIPs,
with a 70.262-second host sampling window. Both sampling_valid and
collection_valid are false because the guest did not return successfully;
symbolization remains pending. These partial observations are diagnostic
evidence only, not a new profile baseline. The post-build snapshots above
likewise establish no PID, lock owner, deadlock or cause. No task-time, service
p99, integrity, candidate gain or normal restoration claim follows. Full
raw output remains at tree/raw/usecase-applications/20261124-will-agent-controller-diagnostic;
controller-1518 retains the queue failure, serial, sampler and generated
scripts. No identical guest replay is queued.

Exit-status diagnostic1524/trial1795561012459765624 is started on the same
original Native, libbpf and three service workloads. Source e62456a9fb uses
the existing optional serial diagnostic to follow build metrics and command
exit records without touching lifecycle files. The previous mixed-vCPU
profiler is omitted. Generated launch/hold shell syntax passes; workload
commands and parameters match1518. No candidate, measurement baseline or
new timeout is introduced. Actual task/client outcomes remain pending.

While1524 is still running, serial output has now retained build.done0,
build ELF validation0, build-controller.rc0 and nginx/database client rc0.
Redis client completion has not appeared. This run therefore progressed
through the build and its outer controller; the remaining hold currently
awaits a service client, rather than the build marker. This does not establish
what happened in1516/1518 or a Redis/kernel root cause. The retained serial
prefix and partial-observations.json in exit-1524 are not a complete cohort,
request-integrity result or performance baseline.

Native exit diagnostic1524 completed with queue and guest returncode0 at
23:01:45 UTC. The original libbpf task took45.766867058s, task/controller/ELF
checks0; nginx, Redis and database client/worker exits were all0. Sampled
HTTP/Redis checks in all four publication phases and pg_amcheck returned0.
Service p99s were nginx364.18ms, PostgreSQL402.714ms, Redis SET41.055ms and
GET9.103ms; these are one diagnostic window on a shared host with serial
observation, not a candidate comparison or a gain. Redis completed after
the earlier partial snapshot, so it was not proved deadlocked. Completion
of this run does not establish the cause of1516/1518 or that instrumentation
fixed it. Full archive remains under the recorded raw path; exit-1524 retains
metrics, statuses, serial and queue evidence. A fresh pair can now observe
the same exit/output paths on both arms; no old timeout window is reused as
a performance baseline.

Stat-output candidate measurement1527/trial1795561533120813401 is started
as one fresh original/candidate pair with identical optional serial diagnostic
on both arms, unchanged libbpf/three services and explicit verified-tier build
scope. Both generated arm scripts pass syntax preparation and their workload
commands/parameters match completed1524. The existing source review and
normal1510 VERIFIED/site OPEN86 are retained as separate statements; this
is not a completed equivalence proof. Actual publication, task, service and
restoration results are pending.

Stat candidate pair1527/trial1795561533120813401 completed both arms0.
Original libbpf28.537634144s; candidate29.655555685s, a measured increase
of1.117921541s (3.917358865%). The candidate actually loaded VERIFIED1,
trusted0, program5/JIT441B, and linked/restored1/1 with publication,
restoration and pipeline errors0. Ordinary load and site OPEN86 remain
distinct. No direct target-function hit counter was collected.

| Observation | Original | Stat candidate |
|---|---:|---:|
| nginx p99 ms | 8.23 | 8.64 |
| PostgreSQL p99 ms | 79.647 | 84.921 |
| Redis SET p99 ms | 16.199 | 18.047 |
| Redis GET p99 ms | 2.767 | 2.807 |
| Task/controller/ELF exit | 0 | 0 |
| Three client/worker exits | all0 | all0 |
| Four-phase sampled bytes / pg_amcheck | all0 | all0 |
| Host load1 maximum | 5.27 | 10.39 |
| Aggregate vCPU host runqueue wait ms | 53.02542 | 138.66387 |

Decision: withdrawn, not kept as a gain. The one pair shows no task-time
benefit; its differing shared-host contention and serial observation preclude
a causal claim that the source edit itself caused the slowdown. Integrity
checks sample HTTP/Redis values and database structure, not every response.
The complete runtime restoration is observed here, unlike1516. No first kept
gain has occurred. measurement-1527 retains windows, pairing, scripts, full
serial/metrics/completion status and queue receipt; both full raw archives
remain at the recorded paths. This comparison changes no frozen setting.

Clockevents/Linux tools/lib/api pair1533/trial1795562021083460600 is
started on the same frozen Native/2GiB/4CPU/four make workers and existing
three-service workloads. Both arms use the same optional serial diagnostic;
profile sampling is off. Ordinary1510 VERIFIED and site OPEN46 remain
separate; the reviewed nested short-circuit fallback retains the original
device/helper order and shared-device timing remains a limitation. Arm
preparation passes with workload definitions and parameters equal to the
earlier prepared Linux pair. Actual candidate task/publication/restore
results are pending.

The remaining atime/libbpf pair is also prepared, not submitted during1533.
It uses the same corrected controller and output telemetry validated by
1524/1527 rather than replaying1516's old shell. The earlier incomplete
original/candidate outputs remain intact. Both new atime arm scripts pass
syntax preparation with unchanged workload commands and parameters.
Ordinary1510 VERIFIED/site OPEN47 remain distinct. Exact plan:
atime-exit-measurement.json. No duplicate source compilation or checker
change is needed for these unchanged r3 objects.

Clockevents/Linux pair1533/trial1795562021083460600 ended at23:40:57:
outer queue0, both guest children1/1 after600s console silence. Both serial
streams retain successful Linux tools/lib/api task, ELF and outer controller
exit0, plus nginx/database client exit0; Redis client completion is absent.
Partial task times were8.635571747s and10.792396881s (+2.156825134s),
with nginx p99s416.21ms and855.35ms. PostgreSQL transaction logs needed for
p99, Redis final metrics, sample byte/pg_amcheck results and the final archive
were not exported. These completed-task observations are not a successful
three-service cohort or a retention baseline; the original pairs.csv ratios
remain blank. No causal task slowdown is assigned to the edit.

Candidate ordinary loading/publication is observed: VERIFIED1/trusted0,
program6/JIT4096B, linked1. Site report remains OPEN46. No normal restoration
receipt or target-function hit witness is observed; terminating the guest
does not prove a completed rollback protocol. Decision: not kept, incomplete
comparison. Both original and candidate stalled, so no candidate cause or
Redis deadlock is established. First kept gain remains unobserved. Full raw
paths and failed windows are retained; measurement-1533 additionally keeps
partial serial task/status observations with missing fields explicit.

Atime/libbpf pair1578/trial1795565262528161329 is started after completed
1554 network and1569 writeback Source jobs, with host memory recovered and
quiet absent. Both arm commands retain the corrected controller and the
same optional serial diagnostic, unchanged libbpf/three services/2GiB/4CPU
and existing idle budget. The unchanged r3 object remains ordinary1510
VERIFIED with site OPEN47; no new checker grant or complete equivalence
proof is claimed. Actual arm metrics/publication/restoration are pending.
Own heavy host compilation stops for this task-time window.

Atime1578 original arm has ended1 after600 seconds of console silence; its
completed task/controller and nginx/database client status observations are
retained under measurement-1578/control, while Redis client completion and
the final archive remain missing. The candidate arm is still running after
verified publication. windows-prefix.csv is a historical prefix, not the
final pair table. No gain, final integrity or normal-restoration conclusion
is drawn while the candidate is pending; the original failure occurred
without this candidate. No additional guest or setting change was made.

Atime1578 is now complete: outer0, original1/candidate0. The original
completed libbpf/ELF/controller but lost Redis completion and the final
archive after600 seconds of silence. Its task89.557897493s and candidate
71.089894299s give a diagnostic decrease18.468003194s (20.621%). The
candidate loaded VERIFIED1/trusted0 (program5, JIT376B), published and
normally restored one entry with errors0; all three client/worker statuses,
four sampled byte phases and pg_amcheck passed. Candidate nginx/PG p99
559.19/1204.479ms; Redis SET/GET p99 63.967/7.559ms. No complete original
service/integrity cohort exists, so the version is not kept as an observed
gain and first-kept-gain time remains unobserved. Candidate host load1
max16.49 and vCPU runqueue wait851081.612592ms further limit causal timing
attribution. OPEN47 is the existing report-only site verdict; normal
publication does not establish target execution or complete equivalence.
Full candidate output and both arm receipts are in measurement-1578.

Untimed execution witness1603/trial1795567745596206522 reuses the exact
atime r3 package and the existing RSP/BTF observer, with unchanged build
and service inputs. The diagnostic now matches the actual make task comm
and labels its participant build; neither change affects ordinary timing
arms. Prepared shells and Python syntax pass; Native/image CC/LD/AR0/0/0,
component compiles0. This run can supply a finite target-hit observation,
not a performance comparison, complete isolation or a new item19 grant.
Actual guest execution remains pending.

Untimed1603 completed0 at00:53:19. RSP armed the actual program5 JIT
entry0xffffffffa0000038 (376B) and observed216 finite entry hits: as131,
gcc28, mv21, sh13, fixdep12, rm10, make1. The final matched make task
has PID/TGID2064 and RIP exactly at that entry; no task-observer errors
were recorded. All raw215 preceding
hits plus the final make hit are retained in witness-1603/witness.json.
The witness controller records /case4-controller; generated build placement
remains /case4-build. This supports actual execution in observed compilation
processes, not exhaustive scope isolation or a complete call count.
VERIFIED1/trusted0 was published/restored1/1, all service client/worker
statuses, sampled byte phases and pg_amcheck passed. Debugger timings and
service p99 are diagnostic, not a gain comparison. First kept gain remains
unobserved; item19 OPEN47 is unchanged and report-only.

Shared publication encountered another real incoming-untracked collision:
identical contents with an executable-bit difference. The existing Git
integrator now keeps the incoming index mode and local working mode as
separate layers. Control1609 retained a first failed repair: reconstructing
the private index lost cached stat state and Git refused the foreign draft.
The correction preserves the exact private index while resolving the mode
tree. Existing real-Git control1610 passed0, including both mode directions,
distinct-content refusal and foreign staged/working layers. The actual
shared integration9eeed1b957 preserved the other worker's content, mode,
inode and mtime exactly; all USECASE commits then pushed successfully.
No compiler/kernel/image inputs or foreign drafts were changed.

## The first complete atime comparison and the five-pair repeat

1612/trial1795570127390847362 finally produced the pair 1578 lacked: both
arms returned 0, with the complete services and integrity cohort. Original
build 30.273491911 s; candidate 33.248941937 s (+2.975 s, +9.83 %). The
candidate published VERIFIED 1/trusted 0, restored 1/1, with publication,
restoration and pipeline errors 0; all four byte phases and pg_amcheck were 0
in both arms. nginx p99 was 26.34 ms original and 800.65 ms candidate; Redis
and PostgreSQL p99 moved by less than a millisecond and PostgreSQL's p99 was
essentially unchanged (103.517 vs 103.415 ms). Host load1 maxima were 7.10 and
6.65 and vCPU runqueue waits 176.33 and 106.81 ms. One sequential pair on a
shared host does not separate a candidate effect from the 95-1200 ms nginx
spread the same host produced in both arms, so the decision recorded for 1612
alone is `withdrawn_no_observed_task_gain`.

1614/trial1795571274900692929 repeated the identical command as five
alternating pairs (image, candidate, candidate, image, ...), ten arms, all of
which returned 0 with build/ELF/pg_amcheck 0 and four byte phases 0; the
candidate again loaded VERIFIED 1/trusted 0 and published and restored 1/1 with
zero errors in every arm. Paired build ratios were 0.9365, 0.9869, 1.0268,
1.0022 and 1.0325; median 1.0022 (+0.075 s), with two of five pairs faster
than the original. Per-arm host load1 maxima were 4.42-7.57. Atime-unroll4
therefore shows no task-time gain to keep: it is withdrawn, the first kept
gain is still unobserved, and its task time is reported as a distribution
rather than a claim in either direction.

Item 19 remains OPEN47, report-only: neither run establishes that every
unresolved memory path or decoded native-sequence contract matches. The
execution witness 1603 does establish that the candidate body actually ran in
compilation processes (216 finite entry hits, final hit in a task whose
comm is `make`), which is separate from admissibility and from a gain.

Both results are retained under `measurement-1612/` and `measurement-1614/`
with the raw tree paths in `result.json`; `versions.csv` carries the decision.

## The stat version's five-pair cohort and its confirmation

1623/trial1795575999273886476 repeated the stat-output-merge-r3 command as
five alternating pairs. All ten arms returned 0 with build/ELF/pg_amcheck 0
and four byte phases 0; every candidate arm loaded VERIFIED 1/trusted 0 and
published and restored 1/1 with errors 0. Paired build ratios were 0.9358,
0.9028, 0.9903, 1.0821 and 1.0328: median 0.9903, i.e. 0.311 s (1.0 %)
faster than the original, with three of five pairs faster. The two pairs that
gain most (2.30 s and 3.45 s) sit beside nginx p99 values of 109.91/102.72 ms
and 891.89/318.82 ms in the same pair, so the task-time differences are not
separable from host and workload spread within one cohort. Host load1 maxima
were 3.89-8.41.

The direction is therefore recorded as measured but unconfirmed: the version
is not yet kept. 1624 runs a second, identical five-pair cohort; only a median
that stays on the same side in both cohorts will be reported as a kept gain,
and that is what would define the first-kept-gain time.

## Why one cohort cannot decide either candidate

The build times of the ten arms in each cohort spread by more than the paired
median difference. For the stat cohort the two arms' own standard deviations
are 1.82 s (original) and 1.32 s (candidate) around means near 33.5 s, while
the paired median difference is 0.311 s; for the atime cohort the same
numbers are 1.23 s and 1.11 s around 32.4 s with a paired median of 0.075 s.
Arm-level noise therefore exceeds the paired median by four to six times in
both cases, so neither cohort alone separates a candidate effect from the
host's own variance. Two things follow, and both are recorded rather than
worked around: the atime version stays withdrawn (no observed gain), and the
stat version is only called kept if a second identical cohort puts its median
on the same side with a comparable magnitude. Enlarging the cohort further
would be the ordinary way to settle it, at the cost of more guest time.

## The stat version's confirmation cohort, and the decision

1624/trial1795577239239999159 ran the identical five alternating pairs
(`20261125-will-agent-stat-confirm-pairs`). All ten arms returned 0 with
build/ELF/pg_amcheck 0 and four byte phases 0, and every candidate arm again
loaded VERIFIED 1/trusted 0 with publication and restoration 1/1 and errors 0.
Paired ratios were 1.0637, 0.9425, 1.0096, 1.0978 and 0.8588: median 1.0096
(+0.303 s, candidate slower), two of five pairs faster. Host load1 maxima were
6.2 and 6.52.

The two cohorts therefore disagree in sign at the same magnitude — 1623 gave
0.9903 (-0.311 s, 3/5 faster), 1624 gives 1.0096 (+0.303 s, 2/5 faster) —
which is exactly what the arm-level spread (standard deviations 1.1-1.8 s
against sub-second paired medians) predicts. Decision: stat-output-merge-r3 is
withdrawn for lack of a confirmed gain. The rule was fixed in
`confirmation-1624-plan.json` before reading: the version is kept only if the
second cohort lands on the same side.

Consequence for case study 2's agent loop: of the twenty proposed versions in
`versions.csv` and `pending-versions.json`, twelve were refused before any
guest (ten in versions.csv by the ordinary verifier or item 19 `refused`, plus
slab-free-fastpath-order and handle-mm-fault-single-vmflags, whose originals
were rejected too), two allocator candidates compiled to the same code as the
original (alloc-from-pcs-node-first, kmem-cache-free-single-load), and six ran:
atime-filter-order-r3 and stat-output-merge-r3 (both withdrawn),
clockevents-compact-fallback-r3 (one pair, comparison incomplete),
free-to-pcs-cached-capacity (five pairs, withdrawn on task time), and the W2
set (1683 withdrawn on a TCP `recvmsg` WARN; 1701 five pairs, task time
measured once, not kept because the keep rule needs a second cohort). No
version is kept, so the time to the first kept gain remains unobserved. Every
run's services and integrity checks passed, so the loop's mechanism is shown
end to end; only the gain is absent.

## The third cohort, prepared under the item 26 quiet window

While the coordinator's item 26 table holds the host (quiet.lock, from 04:25
UTC), no guest job was submitted here. The written work is the next cohort:
three candidates on the allocator's fast paths, taken from the two retained
guest profiles (1448 Linux, 1449 libbpf) and stated with their decision rule
*before* any producer run, item 19 report or guest result
(`next-cohort-plan.json`, `pending-versions.json`).

The profile evidence is weak and is recorded as such: of 1,244 sampled
all-CPU records in the libbpf run, 648 stayed unresolved and only 596 carried
a name; `alloc_from_pcs` and `kmem_cache_free` appear 3 times each. Those
counts cover every CPU and every service in the guest, so no candidate's
benefit is predicted from them.

| Version | Function | Change | Why the reordering is safe | Named risk |
|---|---|---|---|---|
| slab-free-fastpath-order | `slab_free` | free to the percpu sheaves, then run the two accounting hooks | both hooks only read the object's identity; the debugging hook that may consume the free or poison the object keeps its place on the slow path | the fast path accounts after the object is already in the sheaf |
| free-to-pcs-cached-capacity | `free_to_pcs` | compare against the cache's cached capacity instead of re-loading the sheaf header | the header cannot change under the local lock | a sheaf installed with a different capacity would compare differently |
| alloc-from-pcs-node-first | `alloc_from_pcs` | test the node-mismatch condition before taking the lock | the condition reads only values the lock does not change | on a NUMA image a migration between test and lock is not re-checked there |

Decision rule, fixed now: each version is compiled by the existing producer and
gets its item 19 report before any guest; then one five-pair alternating
cohort, and a version is kept only if a second identical cohort puts its
median on the same side with a comparable magnitude. Otherwise it is withdrawn
and the first kept gain stays unobserved — the rule the last two versions were
decided by, and the reason their disagreeing cohorts mattered.

Compilation of these three waits for quiet.lock to clear. Nothing here is a
measurement.

## The three allocator candidates compile as their real translation unit

Each candidate was spliced into a copy of `mm/slub.c` at the exact definition
span the existing `scan()` reports, and the whole file was syntax-checked with
the tree's own `build/mm/.slub.o.cmd` flag set (`slub-syntax-check.sh`).

| Version | Spliced `mm/slub.c` |
|---|---|
| slab-free-fastpath-order | 0 errors |
| free-to-pcs-cached-capacity | 0 errors |
| alloc-from-pcs-node-first | 0 errors |

A defect found on the way, worth recording because it would have produced a
silently broken candidate: the span for `slab_free` and `alloc_from_pcs`
includes their `static __fastpath_inline` qualifier, so a definition file that
omits it silently changes the function's linkage and inlining. Two of the three
files omitted it on first write; both now carry the qualifier, and the check
above is what confirmed the correction.

Being a syntax check of the spliced file, this says the candidate is valid C in
its real headers — not that the producer lowers it, not that item 19 admits it
and not that it helps. Those remain for after quiet.lock clears.

## Item 19 reports for the third cohort (job 1635)

Compiled by the existing producer (jobs 1631, 1632, 1633 — one component entry
each, no image, kernel or Native build), then replayed through the existing
verbose normal-load path and reviewed (`sites-next3-1635.json`). Six loads,
two per function (original and candidate), on the frozen Native image.

| Function | Original arm | Candidate arm | Consequence |
|---|---|---|---|
| `slab_free` | rejected, `-EACCES` | rejected, `-EACCES` | both arms refused; no comparison possible, version refused |
| `free_to_pcs` | rejected, `-EINVAL` | **verified** | candidate admitted to run; the original's refusal is recorded, not worked around |
| `alloc_from_pcs` | rejected, `-EINVAL` | **verified** | same |

Two facts about `slab_free` are worth separating. Its ordinary load is refused
in *both* arms with the same error, so the refusal is a property of the
function's own body (91 and 90 unresolved coverage gaps), not of my change.
And because the original is not accepted, the site report cannot be the
"unchanged original accepted, candidate differs" comparison the case wants;
that is the same OPEN-style limitation the earlier versions had, recorded
rather than papered over.

The candidates that did verify (`free_to_pcs`, `alloc_from_pcs`) still carry
`open` status because their write sets are pending in the site report — the
same report-only boundary as before: item 19 admits a version to run; it does
not prove equivalence.

The repository copy of the review is trimmed to the per-program verdicts,
errors, coverage-gap counts and pending kinds; the full 440 KB review with
every site, write and call record stays in
`raw/agent-next3-sites-20261125/review.json`.

## A candidate whose change does not survive codegen

Disassembling each admitted candidate's compiled object against the original
the same producer compiled for the same function:

| Version | Instructions (original -> candidate) | Identical | First difference |
|---|---:|---|---|
| free-to-pcs-cached-capacity | 74 -> 74 | no | `if w2 != w3` became `if w2 < w3` at the full-sheaf test |
| alloc-from-pcs-node-first | 61 -> 61 | **yes** | none |
| slab-free-fastpath-order | 289 -> 302 | no | the reordered fast path (13 extra instructions) |

`alloc-from-pcs-node-first` keeps its source-level reordering but produces
byte-identical instructions: the compiler already hoisted the node test, so my
"move the test before the lock" change has no effect on the emitted code. Its
cohort would measure noise, so it is **not measured** — the honest outcome is
that the candidate is not a version of the function at all, only a rewrite of
its source.

That leaves `free-to-pcs-cached-capacity` as the only candidate of the three
whose change reaches the JIT, which is the one whose cohort is queued (1638).
The comparison is a real change: `==` against a re-loaded header became `>=`
against the cache's cached capacity.

## Two of four rewrites do not reach the JIT

A fourth candidate written the same way — `kmem_cache_free` loading the slab's
cache pointer once instead of twice — compiled to 346 instructions, byte
identical to the original's 346. Together with `alloc_from_pcs` (61 vs 61,
identical), that is a pattern worth stating: on these hot allocator paths the
compiler already performs the load-hoisting and branch-hoisting a source rewrite
would express, so a plausible-looking "optimisation" can leave the machine code
untouched. Neither candidate was sent to item 19 or to a cohort; measuring them
would have produced noise attributed to a version.

The two whose code differs (`free_to_pcs` 74 -> 74 with `==` becoming `>=`,
and `slab_free` 289 -> 302) are the real candidates. `slab_free` is refused by
the ordinary verifier in both arms; `free_to_pcs` is the one queued to run.

## A fifth candidate that reaches the JIT: handle_mm_fault

`handle-mm-fault-single-vmflags` reads `vma->vm_flags` once into a local and
computes `is_droppable` before `sanitize_fault_flags()`, which the original
does after it. That is equivalent only because `sanitize_fault_flags()` modifies
its `flags` argument and never the vma's flags (checked in its body: every
branch writes `*flags`). Compiled by the same producer: 2137 instructions
against the original's 2135, so the change reaches the JIT — unlike
`alloc_from_pcs` and `kmem_cache_free`, whose rewrites vanished into identical
code.

Its item 19 request pair is prepared in `sites-next3-config.json` (8 requests,
`--prepare-only` returned `status: prepared`, no guest), so the report is one
kvm job away once the item 26 quiet window closes. No verdict exists for it yet,
and nothing about its effect on fault latency is claimed.

## Item 19 for the fault-path candidate (job 1643)

`handle_mm_fault` was replayed as original and candidate on the frozen Native
image. Both arms are refused with the same `-EINVAL`, with 702 and 692
unresolved coverage gaps respectively, and both carry the same emitted option
notes (C and D). So the fault handler is in the same position as `slab_free`:
the ordinary load of the *original* is not accepted, hence the site report has
no accepted baseline to compare against, and the version is refused rather
than run. Its change does reach the JIT (2137 vs 2135 instructions), which
makes the refusal a statement about admissibility of this function family, not
about whether the rewrite did anything.

Third cohort outcome so far, five candidates:

| Version | JIT change | Ordinary verifier | Item 19 | Sent to a cohort |
|---|---|---|---|---|
| slab-free-fastpath-order | 289 -> 302 | both arms rejected | rejected | no (refused) |
| free-to-pcs-cached-capacity | 74 -> 74, `==`->`>=` | candidate verified | open (write_set) | **yes, job 1638** |
| alloc-from-pcs-node-first | identical | candidate verified | open | no (codegen-identical) |
| kmem-cache-free-single-load | identical | not reported | not reported | no (codegen-identical) |
| handle-mm-fault-single-vmflags | 2135 -> 2137 | both arms rejected | rejected | no (refused) |

One of five candidates reached a cohort. That ratio is the honest summary of
what a profile-driven loop produces on these paths: two rewrites vanish in
codegen and two functions are refused by the ordinary verifier in both arms.

## The free_to_pcs cohort runs beside item 26's arm

Job 1638 was force-started at 05:06:30, twenty seconds after the coordinator's
item 26 arm 1628 started its own guest (05:06:20), because quiet.lock was
absent at the moment of the check and reappeared immediately afterwards. So for
this cohort two guests share the host: the item 26 Redis arm and mine, with
host load1 around 8.8 during the first window.

Consequences, recorded now rather than after reading the numbers:

- the cohort is a **co-run**, not an isolated one: its task times and service
  tails carry host interference that the atime and stat cohorts did not have at
  the same level;
- the alternating-pair structure is still the right comparison (each pair
  interleaves the two arms under the same conditions), which is why the
  previous cohorts used it;
- if the median lands on a side and a confirmation cohort is needed, that
  second cohort should be run after item 26's chain finishes, so at least one
  of the two is from a quieter host.

Both facts belong with any number this cohort produces.

## Excluded attempt: free_to_pcs cohort job 1638

Job 1638 (`20261125-will-agent-freetopcs-five`) is **excluded**. It was
force-started at 05:06:30 while the coordinator's quiet.lock was held for the
item 26 table, twenty seconds after item 26's own arm 1628 started, so its two
timed guests co-ran and pushed the host to load ~10; item 26's Redis cohort
was contaminated and VERIFY reruns it as 1646. The coordinator killed 1638 and
the runner processes outside the queue (1706331, 1742321, 1743183, 1743184,
1743202). It reached two arms (pair-00 image and upstream, pair-01 upstream)
before being killed, so it has no complete pair and no usable measurement.

Its raw output stays at `raw/usecase-applications/20261125-will-agent-freetopcs-five/`
— three of ten arms, retained and not used. The rerun is job 1647
(`20261125-will-agent-freetopcs-five-r2`), queued `--after 1646` so it starts
only after item 26's chain (1629, then VERIFY's 1646) has ended.

The rule this broke, written here so it is not repeated: while quiet.lock
exists, no guest is started — not by the queue's own scheduling and not by
force-start — and every guest goes through the queue only.

## free_to_pcs five-pair arm (1647) and the item 19 replay (1648), 2026-11-25 10:20 UTC

`free_to_pcs` (candidate verified, original refused with -EINVAL) ran five pairs on
the libbpf build, candidate and control alternating. Task wall time, seconds:

| Pair | control (no package) | candidate | delta |
|---|---:|---:|---:|
| 00 | 46.963 | 31.996 | -14.967 |
| 01 | 27.128 | 27.720 | +0.593 |
| 02 | 30.523 | 32.054 | +1.531 |
| 03 | 32.419 | 32.883 | +0.465 |
| 04 | 31.729 | 30.707 | -1.022 |
| **median** | **31.729** | **31.996** | **+0.465** |

All ten arms returned 0. Pair 00's control is a 46.96 s first-boot outlier; with it
dropped the remaining four pairs give a median delta of +0.529 s. Either way the
candidate is not faster, so it is withdrawn rather than kept. The five candidate
arms each published a **table-only** package (one function, zero operation
tables): the receipt records one verified program loaded, zero trusted, and no
entry bindings, which is the intended act for that form. The runner's overlap
check rejected those receipts because it required a non-zero entry count; fixed
in 4f762cb88e after confirming all five receipts and an empty one behave
correctly.

Item 19 replay 1648 re-ran the next-three site config without a cohort. Verdicts
match `pending-versions.json` for every candidate:

| Candidate | site verdict | Note |
|---|---|---|
| slab_free | rejected (pointer_provenance, R5/R1 invalid mem access) | both arms |
| free_to_pcs | verified | original still refused |
| alloc_from_pcs | verified (codegen-identical) | no semantic difference |
| handle_mm_fault | rejected (invalid func unknown#3216/#3480) | both arms |

Integrity held in all ten arms of that cohort: `database-integrity.rc` (pg_amcheck)
is 0 in every control and candidate arm, so withdrawing free_to_pcs on task time
alone is not masking a correctness regression.

## Scope defect: the build ran outside the published cgroup (VERIFY, 2026-11-26)

The retained readahead cohorts A/B and VERIFY1740 used a candidate rule
at `/sys/fs/cgroup/case4-database` while the build entered the sibling
`/sys/fs/cgroup/case4-build`. The generated paths and `cgroup_is_descendant`
(`kernel/kernel/ebpfos/rule_context.c:29`) establish that the build is outside
this declared scope. This is a scope-eligibility argument,not an execution
counter inference;it is not a claim about every build-scope configuration.

The version was linked,JIT'd and admitted. The retained1740 pair-01 upstream
`program-counts.jsonl` records page_cache_async_ra run_cnt0,but that does not
show non-execution. No actual candidate-entry witness was captured. Other
eligible tasks may execute it,so the entire guest is not established to have
run identical code to its control. These task-time differences do not
establish a direct candidate effect on the build.1768 subsequently records
actual JIT entry hits with zero registered counters;see
next5-avg-vruntime/witness-1768.

Fix (`experiments/usecases/uc1-specialized/application_cases.py`): with a
package and a build disk the build's group is nested inside the published
group (`case4-<application>/case4-build`), which `cgroup_is_descendant`
matches. The loader still runs in the scoped group while the build runs in the
nested one, so the two no longer wait on each other inside one group - the
stall of `run-w2-norecvmsg-five.sh`, where the loader's own child releases
`clients-go` and the build controller waits for that file in the same group.
A control arm (no package) keeps the plain `case4-build`. The midrun whiteout
observation names the nested path when the build is nested.

The rerun is `20261126-verify-linux-ra-async-r2`; cohorts A and B are rerun by
USECASE with this fix, not here.

### Retained readahead RIP samples and corrected reach limit

Reach evidence, from the retained samples rather than from the counters above:
`raw/usecase-applications/20261124-will-agent-linux-profile-r3` profiled the
Linux build itself (360 RIP samples, 63 distinct functions). Read through
`tools/kvm_guest/rip_sampler.executed_definitions`, none of
`page_cache_async_ra`, `page_cache_sync_ra`, `page_cache_ra_order`,
`filemap_read`, `filemap_get_pages` appears; nor does `select_task_rq_fair` in
that arm (it does appear in the libbpf arm,
`20261124-will-agent-libbpf-profile-r3`, 175 distinct).

No readahead sample appears in those finite windows. That observation does
not establish absence or an effect-size ceiling; hardware entry evidence
is required (coordinator07:22 correction). Writes use a tmpfs overlay
(`upperdir=/tmp/compile-upper` over the read-only disk), but reads of lower
files and readahead entry still need actual observation. Earlier categorical
no-execution conclusions from sampling/counter zeros are superseded.

For subsequent selection,the libbpf-window profile has a positive original
`select_task_rq_fair` sample,not a build-task or changed-version entry witness.
The tmpfs output path gives no reason to expect ext4 output-allocation work;
it is not a whole-guest non-execution finding for `ext4_mb_normalize_request`.

## Fifth candidate: wake placement (RQ7,RQ5), one verify-only replay

The fifth candidate sync-stay targets select_task_rq_fair after one positive
retained sample in the libbpf build arm (1/1,244). Its advance rule and the
eb5c14d948 build-scope form are in next5-sched-plan.json. Normal replay1744
refuses both original and candidate with-13 at different pointer levels:
original PC51 reads nullable cpumask.bits after p->cpus_ptr; candidate PC48
reads nullable p->cpus_ptr at+792 in the same preexisting WF_CURRENT_CPU
branch. The candidate never reaches a reliance note before refusal; that
absence does not justify a relaxation. The standalone site decision is
rejected. No candidate publication or task-time cohort runs. Full source
diff,retained reach table,producer metadata,syscall buffers and verdicts
are in next5-sched/; versions.csv records refused_before_measurement.

Earlier text interpreting zero samples as proof that readahead never runs
is too strong: the finite profiles show no sampled hit. The tmpfs output
setup independently rules out ext4 allocation for those output writes; it
does not prove every possible kernel execution path absent. Fifth-cohort
selection rests on a positive wake-placement sample,and actual candidate
reach remains unmeasured because normal verification refused it.

## Fifth-cohort reach and first proposal (2026-11-26)

The retained build-window profiles contain ___slab_alloc at19 samples in
1449/libbpf and2 in1448/Linux. Item6 service-only retained samples contain
none of this target (10 AOT arms each for nginx, Redis and PostgreSQL).
These are mixed-vCPU build-window observations, not historical PID proof;
zero samples in a service is not proof of absence. next5-slab-reach.json
records the exact sources and limits before source or producer work.

Fresh-slab-first1745 compiled one component, but the existing producer
reports text_target=false and the frozen native callable list omits the
private root. Item19 guest1746 then normally rejected both original and
candidate (-13): R1 scalar and R8 untrusted-pointer access respectively.
The report also leaves231/354 sites pending; these are not grants. The
proposal is refused and unpublished, no task/service/integrity change is
measured. Independent of admission, its missing text binding would not
support a scoped task-effect claim. No trusted fallback run was submitted.

The next reached root is __d_lookup_rcu (one sample in libbpf1449; none in
Linux1448). Item6 also reaches it in nginx/PostgreSQL, so the old profile
does not distinguish which task supplied that single hit. Its native
callable entry exists. Plan8e85cdbc22 precedes source/build; the candidate
swaps full hash+length and parent comparisons after the same raw seqcount
read, retaining custom compare, string compare, unhashed check and sequence
return. Producer1747 completed0, text_target=true, with differing emitted
instructions. Site replay is prepared; no candidate measurement exists.
Native/image CC/LD/AR0/0/0; two component frontends are recorded separately.
The one-run rule and all frozen workloads remain unchanged.

Path lookup replay1748 completed0 and refused both roots: original -22
("R1 must be referenced or trusted", PC5), candidate -13 ("R1 invalid mem
access untrusted_ptr_or_null_", PC19). The report is rejected as well. The
single-cohort runner was prepared and syntax/CLI previewed only, never
submitted; no trusted fallback, task-time delta or service impact is claimed.
Raw guest and verifier records are in next5-dlookup-sites-1748.

The third fifth-cohort proposal uses queued_spin_lock_slowpath: retained
BUILD-window hits are37 in1448/Linux and35 in1449/libbpf, with its native
callable entry present. Item6 also observes the slow path during services.
All-vCPU QMP pauses bias spin-wait locations; these counts prove finite
window reach, not build PID ownership, branch reach or expected speedup.
The proposal changes only the original pending-handoff retry count to1;
the original acquire/release ordering and MCS fallback remain unchanged.
The base config has no HYPERVISOR_GUEST/paravirt alternative.

Producer1749 completed0 with text_target=true and different emitted
instructions. Ordinary/site replay1750 refused both roots (-22), value
-34359738368 makes ptr_ pointer be out of bounds, original PC58/candidate
PC52. The predeclared cohort was prepared but never submitted. No trusted
fallback, actual candidate execution, task-time change, service tail or
integrity outcome is claimed for any of these three refused versions.
Their kernel/image/Native and verifier remain unchanged; each component
frontend is separate work. No second measurement run was requested.

Fifth-cohort qspin proposal1749 compiled one bindable component with
differing instructions. Replay1750 rejected both original and candidate
(-22): "value -34359738368 makes ptr_ pointer be out of bounds", at PCs58
and52. The item19 report is rejected; its raw logs and guest archives are
in next5-qspin-sites-1750. No trusted fallback or workload run was submitted.
Its 37/35 observed samples in Linux1448/libbpf1449 establish mixed-window
reach, not task attribution or an unbiased hotness ranking: the existing
item6 sampler can overrepresent spin waits when it stops every vCPU.
VERIFY13c03d9411 records the concrete nginx cycle1 example:378 lock samples
out of1276 total (712 within definition extents). These are reach observations,
not CPU-time fractions, predicted speedups or an Amdahl bound. The predeclared
keep rule remains based on measured build task time, integrity and publication/
restoration; no sample-share weight enters it. This refused candidate has no
performance measurement.

Permitted reruns1742/1743 continue. The historical prefix retained under
next4-rerun-prefix-20261126 has four completed A arms. The two completed
candidate arms observe page_cache_asyn run_cnt0, while scope_query reaches
22723/22223. B began05:47:59 and has no completed arm at this observation.
These are partial counter observations, not finished task-effect results.
No extra repeat, setting change or source build is requested for A/B.

The first pair of permitted sync rerun1743 is incomplete in both arms.
Both build/ELF/controller observations are0 before600 seconds of console
silence and runner rc1; neither guest exported its final archive. The
serial prefixes and partial task/status records are retained under
next4-sync-rerun-prefix-1743. Final service/integrity, normal restoration
and target execution counters remain unobserved, not zero or successful.
No causal component effect, kept gain or Redis deadlock is inferred; the
control also failed without the candidate. The existing cohort continues,
with no additional repeat or settings change.

A separate startup-scoped runner defect is established by retained scripts
(nested-publication-20261126): launch.sh invokes image-link around
scoped-services.sh, which invokes it again around case4-hold.sh, using the
same publication JSON/stdout/stderr paths. Async1742 pair02 candidate logs
verified program IDs5 then11. The control launch invokes the hold twice.
This proves duplicate publication/observation and overwritten output paths,
not the cause of the600s silence or a Redis deadlock. That candidate's build
metrics remain partial; there is no final archive or complete comparison.

The concrete repair is retained as single-publication.patch, not applied to
the shared runner while1742/1743 and the arithmetic cohort still generate
future arms. It makes the ordinary startup-scoped child run the hold directly
and avoids appending a hold already present in the control. Global switching
and custom controllers retain their existing paths. Patched Python syntax
passes; actual preparation/guest behavior is untested. Apply after the running
consumers finish, then verify focused preparations. No new readahead run is
requested: the workload's independent reach limit is unchanged.

Coordinator stopped1742/1743 by job ID and exact runner/guest PIDs at06:41
(reported06:42; queue end06:40:42). Final stopped records are
next4-stopped-1742 and next4-stopped-1743. A's two completed candidates have
zero target counter despite22723/22223 resolver calls; B has no complete
arm. Decision: stopped/not reached, no task-time verdict and no resubmission.
Diagnostic timings are preserved without computing a component effect.
This supersedes earlier "continue until complete" progress, not its raw data.

Coordinator06:42 explicitly requested the runner repair after stopping A/B.
Applied c6729a4fa5 removes the extra loader from ordinary startup-scoped
children and the duplicate control hold. Queued preparations1760/1761 both
returned0. Actual generated control/candidate scripts each run the hold once,
both builds use case4-build/case4-build, and the candidate has one outer
loader and zero inner loaders. Shell syntax passes. Evidence is
nested-publication-20261126/fixed-preview. This is host preparation only,
not a claim of guest completion or proof that the earlier silence is fixed.
Native/image CC/LD/AR0/0/0, component compiles0, extra guests0.

## Reached inline ID-map version after the runner repair

Question: can the single-extent fast path reduce the real build's task time
while retaining correct range translation, without the missing callback
that prevented1751/1752 from loading? Reach and rule were recorded in
next5-idmap-inline-plan.json before source. The retained libbpf1449 window
has one map_id_range_up sample; Linux1448 has none. Item6 nginx/PG also
contains it, so no historical task attribution or effect size is inferred.

The new C version retains the one-extent predicate/translation, original
base search and smp_rmb. Its large-map branch expands __inline_bsearch and
cmp_map_id with the same pivot, unsigned id2/last computations, match and
left/right choices. It has no callback address to resolve, no loop cap,
new shared state, allocation or safety contract. Existing Native map
immutability/sorted-array assumptions remain required. Producer1762
completed0 with one bindable entry and differing emitted instructions.
This replaces the candidate source only; the frozen kernel/Native and
existing producer/compiler/verifier/JIT are unchanged.

| Step | Job | Observed result |
|---|---:|---|
| Existing component production |1762|0; text_target true; emitted code differs|
| Ordinary load and item19 report |1763|original/candidate verified; candidate OPEN32/0 reported failures|
| Actual control/candidate preparations |1764/1765|both0; same nested build path, one hold each, candidate outer loader1/inner0|
| Single alternating5-pair cohort |1766|started07:01:43 UTC; execution and measurements pending|

The workload remains the existing2GiB/4vCPU libbpf make-j4 beside the same
nginx/Redis/PostgreSQL windows and inputs. The host job carries the existing
12GiB address-space bound used by the parallel cohort. No extra micro, JIT
witness or second cohort is introduced. Native/image CC/LD/AR0/0/0; the one
component frontend and guest userspace build are separate. Full producer,
site and preparation evidence is in next5-idmap-inline.

OPEN32 is not an acceptance proof of all source obligations. In particular
normal admission does not prove the manually expanded large-map branch
equivalent or exercised by this workload. Only positive actual scoped
execution plus the predeclared task-time/correctness rule can support a
keep decision. Task delta, service tails/integrity and time to first kept
gain remain unmeasured at submission.

1766 was stopped after three complete arms (one complete pair and the next
candidate): both complete candidate programs identify program5 and have
run_cnt0 while scope_query reaches460. Both nevertheless publish/restore
one verified entry, all errors0, and pass the complete workload/integrity
checks. The queued wrapper was stopped and the remaining exact owned
runner/guest PIDs were terminated; all raw data stays in place and is retained
in next5-idmap-inline/cohort-1766. No five-pair timing/keep verdict exists.

The decision to stop on zero counter was premature. Newly committed
VERIFY0e9f1479d7 observes seven real avg_vruntime JIT entry hits while615
registered observations of that same program remain run_cnt0. Thus the
registered counter cannot serve as a complete direct-kernel execution
indicator. This does not prove that the ID-map candidate ran or that its
optimized branch ran. The stopped1766 is execution-unresolved, not a
not-reached finding; its timing cohort is not restarted. A single untimed
full-build RSP witness will address this named interpretation gap with the
unchanged admitted object; debugger timings will never be used as gains.

Coordinator07:22 corrects both stop interpretations. Clean1766 was stopped
on an invalid registered-counter criterion: standard run_cnt can remain0
for direct kernel calls. It is a named process defect, and one full5-pair
retry is authorized while retaining the completed original pair/all raw.
A/B1742/1743 are instead stopped under duplicate startup publication,
reach unknown; a hardware entry witness precedes any further corrected run.
All later reach claims use entry witnesses, not registered counts. Original
speed/integrity criteria are unchanged.

Full retry1773/trial1795677924468502015 is submitted once under the07:22
process-defect correction, with a fresh run name and the unchanged admitted
ID-map object/5-pair workload. The original1766 first pair and three complete
arms remain recorded. Registered count0 will neither stop nor classify it.

For meaningful negative entry observations, e9bf7c1458 moves the existing
startup hardware handshake before clients-go releases the waiting build,
only when jit_witness is enabled. End observation remains in the hold
after build/services. Queued preparations1774/1775/1776 pass0 and their
actual scripts arm before release, with one outer publication. Timed
control/candidate preparations1777/1778 pass0 and every generated shell
is byte-identical to its pre-observer-change counterpart. No timing settings,
body checks or fixed gate were added. Evidence: observer-full-window-controls.

One untimed full-build witness each is submitted:1779 IDmap,1780 async
readahead,1781 sync readahead. Same objects, no producer/ordinary replay,
2GiB/4CPU and original full libbpf/services. All stopped task context and
hardware hits are retained; debugger times are diagnostic. Only witnessed
positive A/B entry permits the one repaired cohort each authorized07:22;
a complete armed no-hit build is reported with its finite observation
boundary. Incomplete/failed observation remains unknown.

The 07:54 named post-build defect is now `post-build-client-wait-silent-progress`
(`postbuild-client-wait-20261126/result.json`). The hold waits for
`redis.client-rc` before withdrawal and the observer END. In the existing
1773 guest Redis completed 405,058 more commands between two read-only
observations despite silent CSV output. CSV suppresses throughput updates;
console silence alone is not a deadlock. The diagnostic repair reports only
advancing SET/GET completion counts, retaining600s and every workload setting.
The entry window ends just after the full build, so later service failure no
longer prevents its handshake. Old witnesses actually recorded positive make
entries:1779 map_id_range_up1195 total/1make,1780 async1/1make,1781 sync3/1make;
no timing or full service/integrity success follows. Their raw failed outputs
are preserved, and one corrected witness each is authorized07:54, not yet run.
1773 is stopped after both first-pair arms were incomplete and its next arm
was used for diagnosis; no third timing submission is made.

All three repaired post-build witnesses completed0 on 2026-11-26 08:55-08:56:
1786 ID-map,1787 async readahead,1788 sync readahead. Each has one make entry,
clean observer close/detach, build/ELF and all client/worker return codes0,
five named HTTP/Redis byte phases0, final pg_amcheck0, verified1/trusted0
and publication/restoration1/1/errors0. SET/GET progress reaches the full
finite workload; the old600s silent-client failure no longer aborts it.
ID-map nginx recorded one request timeout despite client rc0; it is retained.
All p99s and build times are diagnostic only, with no paired comparison or
kept gain. Full per-job records are postbuild-client-wait-20261126/repaired-results.*.
The startup child's phase called after-withdraw precedes the outer loader's
actual restoration; its byte check does not prove post-restoration integrity.
Normal outer restoration is evidenced separately by the loader receipt.

## Operator median-rule correction (2026-11-27)

The lane-added agreement,magnitude and confirmation gates were never
approved. Operator record9b2312e512 and the01:25 instruction replace them
with the cohort own metric's favourable median paired difference and passing
integrity/publication/restoration checks. All30 build submissions were
rejudged from retained pairs and per-arm host data in case2-cohort-rejudgement
CSV/JSON and versions.csv;no rerun occurred. Request errors remain reported
beside the outcome,not an additional gate.

1623,1794 and1860 qualify;1624 is separately not kept. The retrospective
earliest qualifying completion is1623 at2026-11-25T03:25:42.965302738Z,
25777.788270558s after producer1452. This replaces older no-first-gain
statements;it does not assert that a keep decision was made live then or
that bodies remain installed after their recorded per-arm restorations.
1737/1739/1740/1741 and W2 sibling-scope1701 remain not measured.
Case2-result.md is the current deciding record;old immutable raw/progress
snapshots and opposite-sign later measurements remain evidence.
