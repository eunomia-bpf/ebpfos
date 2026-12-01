# One process OOM killed the whole Workspace

The [November 12 per-unit controls](../../../experiments/verifier/2026-11-08-raise-verified/analysis.md#recorded-per-unit-compiler-memory-2026-11-12)
separate ordinary compiler units from 17–40 GiB whole-chain units. Applying the
chain's 4.5 GiB estimate to every unit left a 16-core, 32 GiB VM at three workers.
The shared units/preparation/proposal paths now record each unit's actual command
peak, use the historical median for a new unit, and reserve those individual costs.
The queue retains a hard per-job limit, capped by available host headroom. Live
peak samples survive an interrupted compiler; stale process reservations do not
block the next build. A real make control reaches 16 simultaneous children under
a simulated 27 GiB available-memory budget, and mixed-cost controls stay within
their aggregate estimate. The ongoing filesystem build remains untouched; its
next build supplies the corresponding wall-time result.

The file systems retry, job 551 on November 12, was stopped by the fallback
job supervisor during extraction, before lowering. Its receipt records a
12 GiB limit and 16,471,257,088 bytes of summed process RSS. The extractor
parses one module and forks workers over its copy-on-write pages; summed
RSS charges each shared page to every worker. The fallback now uses summed
PSS for its resident charge, conservatively using a process's RSS when PSS
cannot be read, and retains both observations. Address-space and delegated
cgroup limits remain. The original receipt did not record PSS, so it does
not establish how much physical resident memory that attempt actually used.
The existing queue control covers shared fork pages fitting the budget and
two private allocations exceeding it; both and the real parallel make
controls pass in queued job 555. No new host test is added.

Changing an extractor's worker count also changes its shard partition. The
driver must merge the actual count used for each module, not the requested
CPU maximum: extra shard files from an earlier attempt can otherwise enter
the new index, or a nonexistent shard can stop it. Extraction now reuses
the common measured-cost/host/job worker allocator and reads exactly that
module's current partition. The existing extraction control varies two
workers to one and back, retaining stale shards while requiring identical
unchanged units and one row per function. No output deletion is needed.

On November 15, job 734 hit its actual 11 GiB queue PSS limit during
16-worker extraction, despite declaring 20 GiB: the host reserve reduced the
admitted budget. Workspace OOM counters stayed zero. The lowering worker
model used small per-unit costs, while extraction forked the complete module;
these costs did not justify that width. The make recipe also omitted the
extractor's existing `--jobs` argument, so choosing fewer make workers could
not bound extraction. The recipe now forwards `JOBS` to the existing
allocator. The retry requests eight workers without changing its hard memory
limit. Its resource result remains separate from compiler/verifier refusals;
the [KOPS report](../../../experiments/verifier/2026-11-08-raise-verified/kops/analysis.md#current-source-extraction-resource-failure-job-734)
retains the failed run and its dependent job that never started.
Job 740 passes the existing focused make/memory controls, and its producer
log confirms eight actual extraction workers. Its full Source step then
completes in 14,506 seconds, with peak aggregate PSS 9,050,470,400 bytes under
the admitted 15 GiB budget. That is recovery of the producer, not an additional
verifier-admission count.

KOPS's November 16 Lean check separates address-space failure from resident
memory exhaustion. Job 840 actually receives 12 GiB yet fails thread creation
below 1 GiB PSS. Job 842 traces 179 successful clones despite `-j 2`, ending
at an 8 MiB MAP_STACK allocation returning ENOMEM. The sizes of transient
mapped regions do not establish peak virtual memory. Lean's official
`Elab.async=false` option bounds declaration scheduling separately from the
parallel import pool: job 843 checks the unchanged graph successfully under
the same actual 12 GiB, with 871,166,976 bytes peak sampled PSS. NumericAddress
takes 56.765 seconds; six modules are newly checked and 156 reused. The
[KOPS report](../../../experiments/verifier/2026-11-08-raise-verified/kops/analysis.md)
retains both failures, the complete axiom log and the conditional model scope.
This recovery changes scheduling, not statements, trust settings, kernel
semantics or normal-verifier admission.

The [November4 retained-runtime batch](../../../experiments/aot/runtime-rungs/retained-components/analysis.md#recheck-available-memory-for-each-actual-component-compile-2026-11-04)
shows that an initial memory check does not cover heavy compiler jobs started
hours later. Its linker receives SIGKILL while cgroup OOM counters are present;
without accessible kernel logs, preserve both observations rather than infer
a per-process cause or a native exception. The existing shared memory helper
now accepts an explicit host-job minimum, and runtime compilation rechecks12GB
before each actual component. Completed same-run results skip that wait and
launch no compiler. Focused host and matching Native1 KVM controls pass. A
start-time sample does not reserve memory against later peer growth.
TEST's rung4 continuation repeats the stage-boundary issue: Source completes
while shared available memory fluctuates below the operator prerequisite.
The existing stage runner accepts an explicit minimum for full-rung A/B
stages and reuses the shared wait helper after the completed-receipt check.
Completed Source work is reused; new heavy stages request12GiB. The existing
receipt/retry control retains the small-stage default. An actual finite2GiB
compile/load/run KVM check passes through the explicit12GiB stage option and
its completed receipt resumes without another guest. Raw qualification is
`results/test-20261104T091612Z/`. The separate full rung4 attempt still loses
its controller during the recorded08:13:28 Workspace OOM restart after a20GiB
preflight; no exact first victim or test exit is inferred. Raw interruption
is retained under `results/test-20261104T084325Z/`. These availability samples
are not reservations; complete A/B verdicts remain separate.

The same-input retry retains completed results, then another linker receives
SIGKILL despite that prerequisite. Preserve its actual terminal failure and
retire only its identified speculative successor; the global OOM counter
increase still supplies no per-victim attribution.

The [October31 independent-source extraction control](../../../archive/experiments/p-compiler/module-extraction-isolation/analysis.md)
finds that the source driver raised immediately after one extractor exit,
preventing later independent modules from reaching compilation. It now retains
the first process failure, attempts subsequent modules, and leaves the source
set incomplete. Partial rows survive, and only complete splits enter the cache.
Controlled nonzero exits and child SIGKILLs pass host isolation controls; a
real KVM control executes the later module's compiled programs after actual
LLVM input errors. This does not attribute or recover MEASURE's interrupted
filesystem/isolation runs, change workers, or establish a full-rung memory bound.

The October27 [terminal host-command readback/CSV](../../../archive/experiments/compiler/p-verifier-scope-20261026/current-source/host-preparation-stops/results.csv) independently confirms 86 killed compiler tools and ten host timeouts in the completed baseline. Their earlier batch_process/batch_timeout classes already left these bodies unchecked; explicit host categories establish no new failure or verifier result, and the command logs identify no OOM cause. All 3,376 body proofs, 3,180 successful loads and both frozen proof sets remain unchanged. None of the currently observed A21/B4/C11 gains has such a baseline host stop. Ninety-two host controls preserve default output and separate later loads and independent body proofs from earlier host commands; no compiler/guest run, timeout change or worker restart follows. The [later complete first-pass retry class/CSV](../../../archive/experiments/compiler/p-verifier-scope-20261026/current-source/host-retry-resume/failure-classes.csv) has 239/101/340 compiled-dependency timeouts for A/B/C, with no killed-tool or OOM finding. Resuming the recorded retry membership retains 49 terminal outcomes and starts only 631 unfinished members; changing the host worker split does not grant a third attempt or change verifier semantics. All existing inputs/outcomes and the three complete frozen compiled-name lists remain intact.

The [October25 frozen-name replay/CSV](../../../archive/experiments/p-asm-files/preserve-native-imports-20261025/analysis.md) loses its twelve-worker controller with exit 137 after 683 completed preparations. The 31-GiB host reports cumulative `oom_kill=2`, but no per-process OOM record identifies this kill. This is a host interruption, not a verifier refusal. Shared census preparation now resumes its retained, already-aligned providers and complete per-function rows; missing generated objects or field tables are prepared again. The continuation starts with four workers, then uses eight after the separate entry-check cut finishes; compiler/image and verifier limits stay unchanged. Partial preparations alone establish no new binding or no-loss result.

The [October19 finished-diagnostic cleanup](../../../archive/experiments/wk-whole-kernel/scheduler-loss-refresh/analysis.md) distinguishes another process-loss scope: the prior managed exec session is no longer registered and its worker is absent at the next continuation, before the queued publication deadline. No retirement occurred, and no exit/OOM evidence identifies the cause. The replacement uses Popen with start_new_session=True, null stdin and a durable append log; independent subsequent commands observe PPID1 and its own session. [Process observations](../../../archive/experiments/wk-whole-kernel/scheduler-loss-refresh/cleanup-worker.csv). Do not turn this housekeeping loss into a compiler/verifier failure or assume a managed interactive session proves cross-turn survival. The sole census was never restarted. The [October21 resident CRC study/CSV](../../../archive/experiments/eval/git-crc-resident-20261021/analysis.md) retains another absent managed publication session and PID before its commit deadline, with no exit receipt or known cause. Independent observations confirm replacement publication, cleanup and study workers at PPID1 with their own sessions after Popen(start_new_session=True); no KVM work was repeated for publication recovery.

The October27 U [budget-loader controls/CSV](../../../archive/experiments/u-verifier/budget-log-controls-20261027/analysis.md) repeat this managed-session loss: two owners and their guests disappear without exit receipts, leaving nine complete candidate records and four complete baseline controls. Cumulative `oom_kill=9` has no starting counter and kernel logs are denied, so no OOM cause is assigned. Incomplete guests receive no verifier credit. A detached replacement with null stdin and file-backed output is observed at PPID1 with its own session after later commands; completed per-guest archives are reused and only unfinished loads resume. The subsequent smaller-budget experiment retains each root separately.

The [scan-heavy SQLite continuation](../../../archive/experiments/eval/sqlite-scan-heavy-agent-20261019/analysis.md) repeats owner loss during an actual primary trial. All four recorded driver/runtime/QEMU PIDs disappear, without an exit receipt or exported workload tables. [Interruption evidence](../../../archive/experiments/eval/sqlite-scan-heavy-agent-20261019/owner-interruption.csv) retains unchanged cumulative OOM kills28/group kills0; neither these counters nor the partial boot serial identifies a cause. The incomplete first copy receives no price or verifier credit and is never repeated. Only the two untouched predeclared copies proceed, under detached file-backed owners, with the entire lost-attempt/recovery prefix charged before their timing. The common reader counts the interrupted boot separately; eleven packed-output table parts reproduce with zero new compiler/KVM calls. Missing completion is a measurement failure, not a negative application result or an observed OOM kill.

The standing TEST [function-check report](../../../experiments/testclean/analysis.md)
records another owner loss: the `20261031T185015Z` minimal-rung attempt left a
command receipt and an empty stage log, but no matching TEST process or saved
exit status remained. Its actual signal and cause are unknown; infrastructure
status 125 was assigned explicitly, without calling it a compiler rejection
or an OOM kill. Inspection also found IMAGE's matching source compilation
already active, so TEST did not launch another copy. Later focused runs used
detached, file-backed owners observed at PPID 1 with their own session and
process group, and completed their exit receipts. Raw interruption records
remain under `results/test-20261031T185015Z/`.

A memory-heavy LLVM or guest process can destroy every lane’s session if the Workspace cgroup is configured to kill the entire group on OOM.

The [retained-module control](../../../experiments/aot/runtime-rungs/retained-components/analysis.md#transfer-a-complete-selected-module-without-cloning-2026-11-04)
separates avoidable compiler allocation from signal diagnosis. A complete
selected module can move into the existing component pipeline instead of
keeping both source and cloned IR alive. Partial selections still need the
existing clone. The finite control retains identical IR, source metadata and
emitted BPF ELF, and focused host and matching Native1 KVM checks pass. This
does not establish a whole-rung memory bound or explain a prior SIGKILL;
do not merge distinct Source types or strip debug contracts to obtain a
smaller diagnostic.

## What happened

The starting lessons attributes whole-Workspace kills to cgroup v2 kubelet `memory.oom.group` and the fix to `singleProcessOOMKill`, spark-manage commit `398111ce`. This is preserved as an inherited operator/infrastructure report in [the review record](../../../archive/history/2026-10-10-lessons-review.md); that external commit and deployment were not verified by this lane. Repository [implementation](../../implementation.md) and [WK history](../../../archive/history/2026-10-10-wk-whole-kernel-rounds.md) address duplicated runs and bounded readers separately.

The October 11 [early WK checkpoint and CSV](../../../archive/history/wk-runs/wk-early-ready-20261011T0326.md) observed its diagnostic at 4,507,864 KiB RSS while retaining complete previous per-function rows from a 294-MiB gzip table. WK voluntarily terminated only that diagnostic (143); no OOM or interruption of the sole full controller was observed. The corrected reader streams eight comparison fields for its 32 selected names and stops once found. Its completed KVM output is distinct from the aborted attempt. Large compressed rows can expand to substantial retained state even without a second compiler/image reader; compact projections reduce that avoidable pressure without changing verifier limits.

The [streamed first-table publication control and CSV](../../../archive/history/wk-runs/wk-streamed-rows-20261011T0344.md) found another complete-table allocation in `finish_run`: joining serialized rows before encoding and compression. The revised writer emits one row at a time. A host readback of all 20,965 already published originals preserves every decoded byte of the 1,471,593,930-byte table, including complete dependency arrays and named verdict evidence. Its process peaks at 23,932 KiB RSS; serialization/compression takes 59.013 seconds, plus 5.447 seconds of decoded-byte audit. There is no timed before arm, new KVM run or full incremental latency measurement. All 154 host tests pass, including a check that compression receives the current row before the iterator advances. The active controller's loaded orchestration adopts the fix only at its completed boundary.

P's [completed WK readback/CSV](../../../experiments/p-asm-files/BATCH.md) recurred
on retaining both complete per-function tables: `ps` observed 8,386,020 KiB
RSS before that diagnostic finished. A subsequent query also assumed an
absent `stage` field. The corrected reader streams rows, retains admitted
names and compact selected records, and uses WK's cause/owner classifier;
its recorded peak is 50,132 KiB. It finds 414 losses (393 U, 21 V, none P).
Raw `results/p-wk-readback-20261011.tar.gz` retains the reader, classifier,
output and recovered initial diagnostic observations. No OOM or new KVM run
occurred; this is host report memory, not kernel runtime cost.

## Root cause

The [October 12 full-run guest recovery/CSV](../../../archive/history/wk-runs/wk-20261011T235356Z-guest94-recovery.md) distinguishes another scope: batch 94’s four-CPU/4-GiB Linux guest kills a loader with signal 9, then panics with `System is deadlocked on memory`. Neither the sole controller nor the Workspace is lost. The serial cannot identify the exhausting allocation. The existing missing-record retry recovers all 128 triplets in individual guests with the same kernel, CPUs, RAM and verifier limits; the full 17,869-record audit passes. This is resource/transport recovery, not 128 verifier rejections. The saved-output observer starts no compiler or guest. The [October15 guest32 recurrence/CSV](../../../archive/history/wk-runs/wk-20261014T114931Z-guest32-memory-20261015.md) records the same panic even though QEMU returns0. Its first pass leaves131 loads without completed records; the existing single-load retry proceeds with unchanged configuration and budgets. Neither the host exit code nor a partial results marker supplies a body verdict; completed readback now confirms all131 retries, including all128 guest32 loads, and the17,602-record whole-run audit passes. The original panic remains non-verdict evidence.

The reported group policy, rather than just a single process’s allocation, explains the broad kill scope. Inference: duplicate full batches increased the chance of triggering it.

## Options and trade-offs

Increasing all guests’ memory can move pressure to the host and does not solve repeated parsing. Single-process OOM policy limits collateral damage but cannot make a failed run complete. Bounded readers, one full batch and resumable compressed evidence reduce peak usage with orchestration effort. These preserve stock limits and source semantics; there is no runtime kernel performance claim.

## Decision and rule location

[Implementation lane rules](../../../archive/history/2026-10-25-implementation-before-organization.md) reserves full runs to WK. Raw failures remain part of the recorded evidence. The external kubelet setting remains infrastructure evidence, not a repository rule.

## Notice it early

The [orphaned KVM guest lesson](../../../archive/lessons/orphaned-kvm-guests.md) records the October 12
operator incident and scoped ownership repair. A live QEMU with PPID 1 can
retain memory after its controller's OOM death; controller cleanup alone
cannot reclaim it. Inspect guest ownership alongside cgroup kill scope.

Inspect cgroup memory events and kill scope after failure. Distinguish compiler rejection from host/Workspace resource loss and retry only missing measurements.

## Related lessons

[duplicate image batches](duplicate-image-batches.md), [workspace dev image](../../../archive/lessons/workspace-dev-image.md), [guest output attribution](../../../archive/lessons/interleaved-serial-records.md).

The [October 12 controller continuation/CSV](../../../archive/history/wk-runs/wk-20261012T032234Z-controller-recovery.md) records two full-controller disappearances before summary/audit. Cumulative OOM kills rise 13→25 between observations, with zero group kills, but no matching per-PID event establishes either cause. Recovery restores frozen compiler/prepared objects and exact verdicts, then reduces host concurrency from sixteen to four guests while each guest retains four CPUs/4,096 MiB and identical verifier limits. Distinguish host scheduling pressure from per-program verification budgets and from measured verifier rejection; partial transport and missing records remain unmeasured.

## Sized-buffer recurrence, 2026-10-12

[Sized-buffer controls/CSV](../../../experiments/v-verifier/BUFFER-CONTRACT-20261012.md) retains an LTO link killed with exit 137 and changed cumulative cgroup OOM counters; no group kill or per-PID event is claimed. Retrying with one host LTO worker produces the completed image with an empty configuration delta. This changes build concurrency, no verifier budget.

The [WK pinned-image linker control/CSV](../../../archive/history/wk-runs/wk-typed-store-image-e538a77cc-link-threads.md) confirms LLD 18 defaults to all hardware threads even when Make uses two jobs. Pass and record an explicit one-thread LD setting for future host image builds. A real Kbuild target accepts the option; this does not prove immunity to OOM. The first image completed before an attempted stop, so no builder was interrupted. Its unused refresh request is withdrawn for a corrected-recipe rebuild; existing source, objects, logs and hashes remain. Guest CPUs, RAM, verifier limits and the active whole-image guest are unchanged.

The [actual completed-observer retirement readback/CSV](../../../archive/history/wk-runs/wk-retirement-refresh-20261015.md) initially stops before any signal because `ps --ppid PID` returns1 when it selects no children. An empty selection is not evidence of a process failure or OOM. The corrected observer check retains that exit status and empty output, confirms completed/pushed results, and replaces only the waiting publisher.

## Initramfs transport expansion, 2026-10-16

The October 26 [ready-object recovery](../../../archive/experiments/wk/wk-guest-transport-20261026/analysis.md) observes gzip ENOSPC while expanding authority in a four-CPU/4-GiB guest. Two fresh guest groups have no complete exported archives when stopped; neither a verifier rejection nor an OOM cause follows. The existing individual-guest API recovers 32 selected interrupted loads with identical objects, image, loader, authority and CPU/RAM/verifier settings: 7 own-body admissions and 6 complete loads. This changes objects per guest, no target function or verifier rule. Partial serials and source-key comparisons remain in the cited raw directories; the remaining 1,024-program snapshot is incomplete.

The [scheduler transport recovery and CSV](../../../archive/history/wk-runs/wk-sched-compiler-refresh-20261016T121809Z/transport-recovery.md) records four four-CPU/4-GiB guests returning QEMU0 while initramfs unpacking reports `write error` before `/init`; none produces a loader verdict. A128-object file tree repeats roughly19.8MB of authority per object and reaches2.685GB. Guest root-filesystem exhaustion from duplication is an inference, not an observed OOM kill or allocation errno. Keeping the exact per-object authority gzip-packed until each worker loads it reduces expanded archive files to286,130,142 bytes. The real128-object retry completes128 triplets with unchanged object/authority/loader/image/configuration/budgets;69 host controls include concurrent distinct tables and corrupt gzip refusing to invoke a loader. This is transport recovery, not admission or runtime-speed credit; the joined full cohort remains separately audited.

The [October17 bulk-scheduler host interruption/CSV](../../../experiments/wk-whole-kernel/scheduler-bulk-bindings/analysis.md) loses the controller and parent after500 preparation reports,with578 retained load objects and all814 compiled bodies,but no final exit/cache-close snapshot. Cumulative OOM kills28/group kills0 and denied dmesg do not identify its cause. The generic checkpoint resume treats cache accounting as optional,while retaining exact input/ID/edge and real-body requirements;17 controls still refuse changed inputs or a missing callee unit. Report resumed-operation counts separately from the unavailable interrupted-attempt accounting. No pending body verdict is promoted,and the same frozen compiler/preparation inputs resume through P9 without copying canonical inputs.


The [October17 register-interface audit/CSVs](../../../archive/experiments/p-asm-files/native-register-objects-20261017/analysis.md) repeats guest memory exhaustion:4-GiB baseline batches lose loader receipts and one guest panics with System is deadlocked on memory. Actual ELF NOBITS argument maps can be536870912 bytes despite tiny on-disk objects. Replay complete triplets and retry only missing measurements;completed8-GiB retries recover509 baseline admissions with unchanged image/prototypes/verifier budgets. Nine large-map candidate objects load in separate fresh guests. This changes diagnostic transport resources,not proof budgets,and incomplete output never supplies a verifier verdict.


The [RT404-root paired replay](../../../experiments/rt-live/unused-marker-analysis.md)
completes its KVM transports with several bitmap loaders reporting Killed but
no complete JSON/verifier triplet. A completed guest is not a completed load.
The source orchestrator previously indexed absent records and crashed.
Individual-guest retries recover16 missing records at unchanged4-vCPU/4-GiB
settings;all20 actual admission guests and1,333 complete receipts are retained.
Still-missing records now stay measurement_incomplete and cannot create offers.
The kill text alone does not establish a guest or host OOM cause. Also keep
WK's own-body admitted flag separate from load_verification:79 actual census
roots have successful own checks but refused complete objects. The source
pipeline requires both,with the real flag combination covered by its control.

The [RT scheduler private-import run/CSV](../../../archive/experiments/rt-linking/scheduler-private-imports-20261026/analysis.md) confirms a controller OOM in a 512-MiB guest while processing an 8,211,090-byte complete source contract. The kernel identifies controller PID64 with 396,856KiB anonymous RSS; status137 and only one exported baseline event supply no linked execution result. The same library completes its unchanged-source comparison with 2GiB of guest RAM. Object sessions now expose guest RAM through the existing library and command; source contracts remain complete and target code, kernel configuration and verifier limits do not change. A separate command attempt reaches result export but its 180-second watchdog cuts the archive; a 600-second watchdog completes the same comparison. Both resource failures remain distinct from successful results and change no verifier limit.

The [October26 V resident-entry relink/CSVs](../../../archive/experiments/v-linking/f1-resident-entries-20261026/analysis.md) retains two full native LTO failures at status -9 with empty stderr under `results/v-f1-source-types-20261026/versions{,02}/`. The 32-GiB host had no swap and concurrent compiler/guest memory use; cgroup OOM-kill counters rose, but no victim record establishes exact attribution. Serializing the lane's own readback did not make the retry complete. The accepted step instead reuses the stock compiled object and changes ELF binding/type metadata, with every allocated code/data section compared unchanged. Neither failed build supplies a KVM result or a source-type gain. The original host failures and their evidence remain in the cited report.

The [October26 V data-only source-type route/CSVs](../../../experiments/v-linking/f1-source-types-20261026/analysis.md) completes the missing-type class without retrying the two killed full-LTO builds. Reuse the stock machine aggregate, retain actual matching C declaration types in a side object with zero defined functions, and compare every original executable section exactly after the stock relocatable link. The successful KVM replay follows serial image/readback stages and records available memory before each heavy job. The 56 added data bytes and seven recovered source bindings do not change or excuse the earlier -9 failures.

The [October26 V native LTO0 control/CSVs](../../../archive/experiments/v-linking/f1-native-lto0-20261026/analysis.md) completes the same-entry-list native build and KVM run with stock LTO level 0 after the two earlier level-2 attempts ended at -9. This is a compiler-profile control, not evidence that either kill was caused by OOM. The running LTO process was sampled near 4.8 GiB RSS; no peak measurement follows. Available host memory fell below 6 GiB during the existing job, so subsequent heavy work waited for recovery, and kernel links stayed serial. Complete current units gain thirty historical selections because the optimization profile changes surviving code copies; default compilation remains level 2, no verifier setting changes, and no causal per-call timing comparison follows.

The [U wave24 scope-record class and CSVs](../../../archive/experiments/u-imports/wave24-20261027/analysis.md) distinguish a preventive host stop from an OOM or verifier failure. Two broad extractors grow to 7,674,544 and 6,935,320 KiB RSS while processing one 8,538-function source class. The agent sends SIGTERM, retaining both failed phase receipts; no OOM is attributed. Flushed output IDs, emitted only after each bitcode file closes, establish 4,436/3,894 completed writes and 3,894 complete pairs. One extra after file lacks that receipt and receives no completion credit. Paired 256-function batches finish the remaining class while keeping the stopped files and commands. Separate earlier six-object KVM loads are already complete and unchanged; extractor resource management cannot add or withdraw their admissions. The eventual full source comparison checks every selected function and both frozen lists, rather than counting partial output directories as completion.

The [October27 V streaming trace readers and CSVs](../../../experiments/v-linking/trace-stream-20261027/analysis.md) find a 3,689,635,895-byte retained trace consumed through whole-file decompression, line splitting and a duplicate-entry list. Shared host trace readers now iterate gzip lines, count exact alias occurrences and keep only distinct providers. Seven complete saved legacy tables reproduce byte-for-byte; six reader controls retain duplicate counts, appended headers, concatenated/final lines and refusal of corrupt/truncated or invalid-UTF-8 input. The fresh six KVM phases and twelve frozen source-plan comparisons pass without Linux-body, compiler or verifier changes. No OOM is observed or attributed, and unpaired host process RSS does not establish an isolated parser or kernel speedup. Guest archive export and other report allocations remain outside the fix.

The [V entry-link build and five KVM attempts](../../../experiments/v-linking/entry-link-20261027/analysis.md) expose a separate limit-setting mistake: assigning `LDFLAGS_vmlinux=--threads=1` discards x86's `-z max-page-size=0x200000` and other Kbuild defaults. The first guest halts in the decompressor before any controller runs; its serial has only BIOS text, while an owned QMP/VGA snapshot gives the exact LOAD-alignment error. Preserve architecture flags and pass the thread bound through `LD="ld.lld-18 --threads=1"`. The rebuilt ELF has 2-MiB LOAD alignment, and two final guests complete; no OOM or verifier-budget cause is attributed.

The U extracted-call contract validation repeats managed-session loss: the prior make test session is unknown, no matching process remains, its log is empty and there is no completion receipt. Neither a running suite nor a pass follows, and no OOM cause is established. The replacement stays in the active turn until its real exit receipt is written; its full Python and compiler suites complete. The later explicit-contract retry repeats the loss even while its turn is active: its owner and make processes disappear without a receipt, leaving a partial log. No cause is attributed. A replacement detached with null stdin and file-backed output is independently observed at PPID1 in its own session and completes the full suite; staying in the active turn alone is insufficient. The later partial log and final result remain distinct under `results/u-x4-explicit-contracts/`. The failed shared-tree attempts and abandoned session remain distinct from that pass ([lane CSV](../../../experiments/u-verifier/runs.csv), raw `results/u-x4-declaration-contracts/make-test.log`). The unread-pointer argument step repeats the missing-session/absent-process case without exit receipts. Its partial logs stay separate under results/u-x4-unused-arguments; detached runners resume the same kernel build and retain explicit final KVM and test receipts. No OOM cause follows from the cumulative host counter.

The [VERIFY3 scalar-context validation](../../../archive/experiments/u-verifier/x4-scalar-context/analysis.md) retains transient low-memory failures without an OOM claim. Configured source intake raised before the compiler could run, while dummy host lifecycle commands were delayed by a guest-only memory policy. Source intake now waits on the existing shared memory guard; the guest owner separately restricted guest waiting to actual QEMU commands. A stale packed control used the dummy command unused when asserting that guard; the corrected fixture carries its real timeout/QEMU command. Failed full suites, focused recovery and the final pass remain separate in the raw results.

The [network Source checkpoint recovery](../../../experiments/aot/a3d/rung2/checkpoint-recovery/analysis.md) retains an actual extractor SIGKILL9, producer exit1, and an OOM-kill counter delta0→1. It assigns no compiler-code regression or Native-tier decision and preserves the original partial products and cache. An explicit retry after the separate catalog ended exposed two host recovery problems: the A runner could not reopen its retained directory, and the shared step helper refused a failed same-command receipt after an external repair. The existing functions now reuse successful checkpoints and archive failed receipts before explicit retry. Existing host items fail before/pass after; a focused actual Native42 KVM load/export passes after a controlled host failure, without body invocation or a full-rung claim. The complete network recovery remains separate.

The [November4 full Native2/AOT5 transaction](../../../experiments/testclean/analysis.md#full-native2aot5-live-transaction-lost-before-result-export-november-4) ends with VM SIGKILL and no completed RAM export. Its current-container OOM counter increases, and the retained node log identifies a Workspace QEMU victim in the same interval. The original host/container PID mapping was not retained. These records support resource-loss diagnosis but supply no publication, rollback, body-admission or breaking-code verdict. Earlier finite controls remain separate passes; retained prepared inputs allow the owner to recover without recapturing native Source.


## 2026-11-16: virtual allocation can fail below the resident limit

KOPS's upstream Lean model DAG (759–764) ran under the queue's admitted
4 GiB `RLIMIT_AS` and aggregate PSS supervision while the census ran beside
it. NumericAddress could not reserve a 1 GiB virtual arena and then failed
an 8 MiB thread stack; the scoped `mmap`/`mprotect`/`clone` trace records
`ENOMEM`. Resident usage stayed below the aggregate limit, and the pid
controller had ample capacity. This is an address-space allocation failure,
not a verifier refusal or evidence that the whole Workspace exhausted RAM.
Allocator-option trials and a narrower worker trial did not solve it; the
ineffective settings were removed. Independent module successes are retained
in the DAG results while the failed import and its dispatcher dependent stay
incomplete. No memory guard or theorem was relaxed.

Evidence: `raw/kops-ud2-model-source740-reference-thread-trace-20261116/threads.log`
and `raw/kops-ud2-model-source740-reference-width8-20261116/threads.log` in the
persistent tree, with [the scoped report and module table](../../../experiments/verifier/2026-11-08-raise-verified/kops/analysis.md).

## A declared queue budget can exceed the admitted budget (2026-11-16)

Isolation producer 1109 requested 40 GiB, but the queue admitted only 11 GiB
while earlier guests still occupied host memory. Its memory-limit.jsonl
records 11,811,160,064 admitted bytes and aggregate PSS 11,813,038,080 bytes
at termination during Source extraction, with aggregate_budget_exceeded=true
and exit137. That is the queue's process-group limit, not evidence of a
Workspace OOM or a compiler refusal. The requested size alone does not state
what the job received. Raw request, receipt, partial products and memory log
remain under queue/job-1109/trials/1794786696233613490 and its tree step path.

When 55 GiB was available, incremental retry1125 reused the same persistent
tree and config/boot targets. Its start record confirms the full requested
40 GiB. The retry and dependent measurements remain pending; a larger admitted
budget alone does not establish a successful rebuild. No output was removed.
