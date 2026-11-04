# Runtime fallback did not supply static admission

A runtime branch that validates arguments and otherwise calls native Linux does not prove that the translated source is statically safe for the intended complete caller protocol.

## What happened

The C5 storage recurrence inserted an encoding comparison and a `bpf_throw` exit after proving matching native and source value expressions. This added a run-time check and incorrectly required an exception unwinder and a non-callback frame. The compiler now retains the original low-bit load and zero-extended store, with no new branch or call. The [C5 configuration](../../experiments/p-compiler/c5/encoded-values-config.json) separates native-allocation binding on the host from the KVM comparison using independent fixture cells; it claims no Linux in-place execution or whole-image gain.

The [checked bounded root](../history/runtime-before-end-state/checked-bounded-root-main.md), [checked output root](../history/runtime-before-end-state/checked-output-root-main.md) and [BusyBox checked-entry default](../history/runtime-before-end-state/busybox-checked-entry-default.md) preserve the checked-entry experiments. The [native cohort archive](../history/runtime-before-end-state/NATIVE-COHORT.md) reports fallback and observed provider counts separately. On 2026-10-06 [4fc6ead1](https://github.com/eunomia-bpf/ebpfos/commit/4fc6ead1) excluded runtime-checked fallback; [the removal record](../history/2026-10-06-transitional-removal.md) inventories its deletion.

The October 1 [whole final W record](https://github.com/eunomia-bpf/ebpfos/blob/03319dab/experiments/w-blocking/STATUS.md), after [6521a243 added the oracle](https://github.com/eunomia-bpf/ebpfos/commit/6521a243), separates a native eventfd smoke from compiled behavior. In four-vCPU KVM, `results/w-blocking-20261001/eventfd-linux-oracle-final/guest.log` recorded zero milliseconds of reader CPU in each 250-ms wait window, read value seven, EINTR on SIGUSR1 and three Linux entries. The no-provider component-mode negative control at `.../eventfd-no-provider-final/guest.log` also counted three native fallback entries and correctly failed. Z's provider still stopped at libbpf before verification. The pending component oracle required an actually published handle/role; neither successful native sleeping nor the route-mode label proved compiled wait/signal execution.

The October 3 [composed ABI report](https://github.com/eunomia-bpf/ebpfos/blob/224850648cf93b363641dd8b6f2b77a7f5e71bdb/runtime/composed-abi-check.md), committed at 20:00 UTC, describes an earlier 52-admission cohort: eleven providers admitted, ten exercised and 699 compiled calls with matching BusyBox output. The recovered [provider table](../history/data/r-composed-wide-20261003.tar.gz.providers.csv) keeps actual per-symbol use: `rw_verify_area` has 39 compiled calls and seven fallbacks; `sigaction_compat_abi` has zero compiled calls, thirteen fallbacks and provider/epoch zero. Thus output agreement did not mean every selected source body ran compiled. The completed `admitted11` guest is Linux 7.1.8 #15 with Clang/LLD 18.1.3 in real four-vCPU KVM. Raw: `results/r-composed-wide-20261003/admitted11/console.log`; [whole recovery analysis](https://github.com/eunomia-bpf/ebpfos/blob/023b40a00634323a79504b4bb8c17dd8254dbf72/docs/history/data/r-composed-wide-20261003.tar.gz.md).

The archive's wider `all43-strict` attempt reports 43 selected, eleven substituted and 716 compiled calls with `first_divergence=-1`, yet explicitly fails for incomplete admission and records guest exit one. Entry assembly failures, pointer refusals and missing symbols remain in the [diagnostic extract](../history/data/r-composed-wide-20261003.tar.gz.diagnostics.csv). A host `done_second` observation is neither an independent workload oracle nor a provider count. The later four-provider ABI control reused its old entries and is a separate run; its 142 calls and the 999-function synthetic-load census must not be merged into this experiments. [Original scope distinctions](../history/runtime-before-end-state/composed-abi-check.md).

## Root cause

Inference: runtime checks made one tested input path usable while leaving the static proof and native implementation dependency intact. Zero observed fallback only describes that workload window.

Inference from [the native and negative controls](https://github.com/eunomia-bpf/ebpfos/blob/03319dab/experiments/w-blocking/STATUS.md): output and blocking behavior can look correct because the existing Linux implementation still performs them. Counting the actual execution path prevents treating compatibility as completed translation.

## Options and trade-offs

Fallback protects compatibility for a mixed-runtime prototype but adds checks, double implementations and unpredictable overhead. Specializing a genuinely fixed source assumption can be valid if recorded and retired when it changes, but cannot invent stronger pointer authority. Static idiom lowerings and compiled caller protocols take more effort; they fit P1/P3/P4 and give the stock verifier the actual program to check.

The native smoke cheaply validated the harness's wait, wake and signal observations. The no-provider negative control added evidence that fallback could not pass the compiled-mode test. A real source-provider differential required migration, queue/lock mapping, publication and stock acceptance at much greater effort; [W reported that path as pending](https://github.com/eunomia-bpf/ebpfos/blob/03319dab/experiments/w-blocking/STATUS.md). Busy polling would alter scheduling/CPU behavior even if values matched. The recorded zero-ms native sample is bounded and rounded, with no compiled CPU-cost or speed claim. Today [Design Compilation and Not part of the design](../../docs/design.md) requires complete compiled operations without native fallback.

Requiring every selected body to execute would cost a workload that exercises those paths and cannot be satisfied by a correct-looking output block alone. Permitting native fallback helped the historical compatibility trial finish while leaving admission, pointer ownership and compiled coverage unresolved. Honest per-provider call/fallback counts retain that useful bounded observation without adding an artificial admission gate. Today's all-eBPF kernel instead requires complete compiled source dependencies and faithful caller/state protocols; no native route or measured native-like speed is inherited from the 699 calls. [Retained comparison and failures](../history/data/r-composed-wide-20261003.tar.gz.md), [Design End state and Measurement](../../docs/design.md).

## Decision and rule location

[Design P3 and Not part of the design](../../docs/design.md) exclude runtime checks as an admission path and native fallback. Source-required guards remain part of faithful compilation.

The historical mixed route was removed on October 6; complete compiled caller/state closure remains **open** in [implementation.md](../../docs/implementation.md). Matching output with native fallbacks is a scoped differential observation, not all-eBPF BusyBox boot. [Removal](../history/2026-10-06-transitional-removal.md).

## Notice it early

Look for a runtime escape to native code or a test argument standing in for an unknown caller. Report zero fallback as a scoped observation, never a complete closure proof.

Run the same oracle with no provider and require the compiled-path check to fail. Observe actual path counters alongside blocked task behavior, CPU time, values and signal result. Name native smoke and compiled execution separately in the report. [Whole W oracle record](https://github.com/eunomia-bpf/ebpfos/blob/03319dab/experiments/w-blocking/STATUS.md).

## Related lessons

[native imports](native-imports.md), [source less admissions](source-less-admissions.md), [typed memory model](typed-memory-model.md).

## A registered instruction still has an execution-context contract, October 15

The [pending-signal candidate/CSVs](../../experiments/rt-component-runtime/native-entry/pending-analysis.md) selects WK-admitted recalc_sigpending_tsk. Its existing locked byte OR descriptor is present in L1 BTF, but actual TRACING replacement refuses before instruction verification. A BTF descriptor name is not permission to call it in a different context. Private SYSCALL preparation is distinct from publishing or executing the Linux entry; this source also needs its original signal lock, so the diagnostic never invokes the private entry. Native observations in both guests receive no compiled-source credit. The retained link archive additionally has39 missing inputs, including adjusted native interfaces; no original object is guessed or substituted, and the recorded filter stays unchanged.


The October16 [pointer-field boundary readback/CSVs](../../experiments/p-asm-files/native-pointer-fields-20261016/analysis.md) initially leaves the measured caller in its native catalog. Import exit0 therefore removes that body and cannot count as caller progress. That result is withdrawn. Excluding the root and reading its actual surviving definition and both typed calls recovers the intended scoped importer result; original admission and execution still wait for WK/RT. The [SCH37-caller replay](../../experiments/sch-file-link/callee-closure-20261016/analysis.md) repeats this setup error at the final native-reconcile stage: the full catalog replaces three recovered roots with declarations, and llc exits0 with no root code. The retained failed replay receives no compilation credit. Replaying WK’s recorded scheduler cut and checking the actual object definitions recovers the three real bodies; subsequent KVM results remain separate from compilation and linking.

## RT loaded bodies and unavailable entries, 2026-10-16

The [cold-entry check and CSVs](../../experiments/rt-live/period-arrival-analysis.md)
loads282 logical bodies but links281. replenish_dl_new_period passes the actual
replacement-context verifier, then cold resolution refuses its absent ftrace
site with ENOENT and no lease. Both resident switch/rollback arms succeed and
complete BusyBox output matches native; the unlinked body gets no execution,
individual differential or cost credit. The old reader's zero-cold-failure
assertion was a reporting failure, not a controller error. A second reader
looked for that unlinked body in the canonical binding manifest and raised
KeyError. Read its actual loaded-object receipt and label its code jit-unlinked;
keep admission, availability and actual binding counts distinct. Exact before/
after readers and failure receipts remain in the cited raw run.

The [independent-version control/CSVs](../../experiments/rt-live/second-arrival-analysis.md)
then reproduces a refused first load discarding an independently admitted second
version:280 bindings before,281 after selecting the admitted graph through the
unchanged cold callable checks. Raw first-load failure remains−22 at0 processed
instructions because its older catalog names a non-function BTF ID; it does not
inherit its historical pointer-trust diagnosis. Both journal slots retain the
actual admitted second graph. All281 prior canonical triples remain identical;
this recovers a control's dropped binding, not a new distinct function or an
execution, equivalence or cost observation.

The [cold-version successor/CSVs](../../experiments/rt-live/cold-choice-analysis.md)
then finds both graphs can load while the first lacks the requested export.
The old control discards its callable second and keeps280; independent pair,
first-only and second-only cold checks recover281 while retaining the reverse
control's first. No missing-export lookup acquires a lease. Actual no-ftrace
and pointer-trust negatives stay refused. The code reader follows the actual
second export/input as jit-unlinked before the fix; a loaded graph or a JIT
dump still supplies no binding, source equivalence or timing credit by itself.

The [pending-offer successor/CSVs](../../experiments/rt-live/pending-arrival-analysis.md)
keeps all281 names and reports0 errors before the fix, but drops2 offered
versions and acknowledges281/283. Installed-name counts and native-equal BusyBox
output do not prove an offered replacement reached publication. Record every
distinct offer, including one selecting an already-active graph; verify and
queue pending replacements, publish their first journal, then apply accepted
updates. Corrected streamed KVM acknowledges284/284, applies the valid unchanged
entity graph, preserves unlock after its missing-export refusal and restores281.
The before final-snapshot control completes; its short receipt establishes a
false feeder threshold, not an observed infinite wait. No new name, body
optimization, per-function equivalence, hit or timing credit follows. The
[WK independent readback/CSVs](../history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-201949/pending-arrival-readback.md) checks all4,431 before/current entry receipts and decodes3,588 compiled targets and reads the actual replacement bodies:the negative unlock offer verifies lock,then refuses its absent export locally with0 L1 requests. Keep offer delivery,named-body verification and callable publication separate.

The [coherent-catalog runtime/CSVs](../../experiments/rt-live/catalog8459-analysis.md)
relinks the existing RT substrate into SC's8459-interface/final-storage image,
then actually admits and switches all281 retained names. The ten older native-
boundary stops advance, but five new emitted graphs fail at one common typed-
memory caller obligation, while four source-ABI and one result-ABI refusal
remain. check_same_owner is already linked independently and has the same
emitted task pointer type in each refused graph; that fact does not permit a
typed caller to cross a writable byte-memory boundary and erase field authority.
Keep the actual caller scope, PC and20 load receipts, not just the root name.
Fresh-image links and prior-image observations/prices stay separate. The prior
pending-offer report's boot-image hash was mislabeled ELF; correcting the label
and recording both actual hashes changes neither files nor guest evidence.


The [37-caller corrected-storage readback/CSVs](../history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-211428/callee-closure-readback.md) repeats the full-catalog trap:an initial llc0 replaced __schedule/set_rq_online/set_rq_offline bodies with native declarations. Corrected cut and actual definitions recover3 real unverified providers,not3 admissions. Actual37 attempts then give28 missing-real-dependency libbpf stops,8 named-root rejects,1 unchecked entry failure;0 new links. The22 observed sched_balance_rq first stops and545 overlapping source closures measure different scopes.


The [coherent8459 runtime readback/CSVs](../history/wk-runs/wk-runtime-progress-20261015/catalog8459-readback.md) retains the same281 names on new boot image1f87687bce82/ELF5ed9d92306ca. Its2810 entry-byte receipts prove selected targets,not the older EV28192 hit observations or two prices;current hit/cost cells stay unmeasured. Five simple FIFO/setter roots admit,but their real _sched_setscheduler caller cannot erase typed task_struct write authority at independently linked check_same_owner. A linked callee and equal2368-byte size do not close its caller contract;20 load refusals issue0 cold requests and add0 links.

The [admitted runtime frontier/CSVs](../../experiments/rt-live/admitted-refresh-analysis.md)
then replays17 prior own-admitted load/image refusals on the coherent8459
runtime. One new graph links (set_task_cpu), raising281→282/237→238 scheduler;
16 refuse. Seven old processed-zero opaque rows and the previously unjoined
pick_task_stop explicitly require a scalar/void replacement result; the eighth
old opaque row is a tracing attach-policy refusal. Keep those pre-body interface
stops separate from named-body admission and do not infer a verifier cause from
the processed-count footer. A host extract again indexed an unlinked name in
an accepted-only manifest; the corrected reader retains its real load result
and marks it unlinked. Exact failed reader/error remain; no guest rerun or
pointer-result contract waiver supplies the correction.


The [admitted-frontier WK readback/CSVs](../history/wk-runs/wk-runtime-progress-20261015/admitted-refresh-readback.md) resolves set_task_cpu's later arrival using actual journal and linked ledger,not the earlier candidate table's linked=0. It adds1 logic link while all281 prior records remain unchanged.4506 entry-byte matches still give no individual execution hit or per-call cost. The initial reader wrongly required every journal result0;both arms correctly retain wave0-invalid/wave1-invalid selector refusals−91 with transport0. The corrected reader requires those exact controls and zero for other steps. Another initial assertion generalized all load refusals to−22;actual receipts retain44 EINVAL,20 EACCES and4 successes. Join function/arm/copy codes rather than erasing the distinction. The initial frontier reader also assumed source-blocker leaders stayed545 after removing the new link;exact traversal reduces them to544 among571 remaining roots. Runtime graph closure and conservative source reach remain different scopes. Failed readers/diagnostics are compressed with the readback;no guest rerun or safety relaxation.

The [complete admitted BusyBox intake/CSVs](../../experiments/rt-live/busybox8459-analysis.md)
then links40 of123 nonresident own-admitted source names,raising282→322 and
238→239 scheduler/73→113 canonical BusyBox. Current source verdicts and older
residents are different cohorts; exclude9 extra archived source rows lacking
current admission,without dropping old accepted graphs. Sixteen other graphs
load but the cold context guard rejects their diagnostic entry's bpf_find_vma.
The guard scans every subprogram;source-export reachability and callback/private
stack obligations need a real generic proof before narrowing it. A seventeenth
uninstalled graph returns logging ENOSPC with a full16MiB buffer and a named
safe footer;it has no loaded descriptor and gets no binding/admission credit.
The actual root/body check,load interface,callable context and observed execution
remain distinct. Complete native-equal BusyBox output establishes none of the
unmeasured individual equivalences or per-call prices.


The [BusyBox8459 WK readback and eight CSVs](../history/wk-runs/wk-runtime-progress-20261015/busybox8459-readback.md) verifies40 new links using final linked ledgers and journals:the earlier candidate functions.csv retains linked=0 after successful arrival and cannot be used as final membership. All16 cold-refused graphs contain bpf_find_vma in diagnostic __wk_load_component;that whole-graph observation does not establish selected-export/callback reachability or authorize bypassing the context guard. Retain the guard and require a generic reachability/context proof. Aggregating the producer's missing_compiled_dependency label as26 missing-body cases would also erase real poison/dispatch obligations:14 roots actually lack bodies,9 have undefined executable operands,6 lack native target sets,with overlap. The later successful idle graph uses real rq where the earlier variant used a stack address;do not claim an isolated compiler fix.6598 matching entry-byte checks and equal complete BusyBox blocks provide no individual function-hit or per-call timing sample. All272 exact load receipts and96 actual cold-refusal requests are compressed alongside executed checks;there is no new WK guest run or safety relaxation.


The [selected-export context WK readback/CSVs](../history/wk-runs/wk-runtime-progress-20261015/context8459-readback.md) confirms one generic cold-link closure rule clears16 actual−95 refusals,with3 safe/4 still-refused cases in the patched half of14 controls. All6998 byte receipts decode actual direct E9 targets and the retained322 object/authority pairs are identical,while function hits and prices remain unmeasured. A newly published [EV282 raw readback/CSVs](../history/wk-runs/wk-runtime-progress-20261015/catalog-evaluation-readback.md) supplies93 observed entries,61 scheduler/60 BusyBox and7808 instrumented spans,but on preceding image1f rather than the new9fee image. Do not inherit those samples merely because executable/authority bytes remain exact across the cold-guard change. Matching manifest subsets establish which functions were measured;the changed image/cohort still requires separate observations.


The [two memory views KVM follow-up/CSVs](../../experiments/rt-live/memory-shared-analysis.md) retains an actual linked-but-stubbed madvise candidate: native machine code and compiled body both return ENOSYS. Each rejected guest has512 failed memory expectations plus two BusyBox setup failures, although the old controller summary counted only two failed child exits. Inspect per-check rows and the actual body before crediting a stateful operation; the fixed controller propagates child check counts. The accepted replay uses real mseal on shared-page VMAs instead, with explicit native mprotect and checked native do_mseal boundaries. Twelve bindings, five witnessed exports and three executed memory exports remain separate counts; no new global function or general mixed-algorithm proof is claimed.


## Named-interface replay retains scope, October 18

[P/SC’s common-runner replay/CSVs](../../experiments/p-asm-files/named-pipeline-20261018/analysis.md) offers all63 retained binding-tail candidates to RT’s public named service. Fresh running-image verification admits45, cold checks link37, and named unlink/rollback gives37→0→37→0 with185 matching entry-byte reads. Six workload windows match, but only mmap_action_prepare has944 observed compiled calls; pcpu_chunk_refresh_hint has0 and the other35 are unobserved. These37 already belonged to the headline. The shared runner therefore records0 new admissions/links, preserves26 refusals, and checks active sets against applied-transition history. Named multi-function commands use separate journals/switch points, not the earlier single-wave atomicity claim. Output equality and an interface migration alone add no per-function execution, composed-context, retirement or speed proof.


The same replay’s final host controls encountered the concurrent runtime module move: `ondemand_run.py` became a compatibility entry without exporting `check_named`, yielding an actual ImportError. The controls now use the shared `runtime.link.batch` implementation when the shim exposes no reader. All seven protocol/differential controls pass again; this is host integration, not another KVM run or new admission. [Checks](../../experiments/p-asm-files/named-pipeline-20261018/checks.csv).


The October19 [shared-source refusal replay/CSVs](../../experiments/p-asm-files/native-permissions-20261019/analysis.md) observes a requested runtime phase being skipped when preparation emits0,despite a nonempty refusal catalog. Explicit runtime inputs now forward that catalog to RT's existing named service. Actual before/after KVM pairs preserve every refusal and genuine empty-history rollback errors;12 native-equal workload windows with0 active entries prove stability only.26 host checks include the explicit all-refused handoff.

The [October27 V BPF API execution/CSVs](../../experiments/v-linking/bpf-execution-20261027/analysis.md) exercise native BPF subsystem versions with ordinary map operations and two tiny verifier fixtures. A two-instruction program loads/JITs/runs; a one-instruction uninitialized return receives EACCES, with actual logs retained. These fixtures prove their API observations, not admission of translated Linux bodies. Exact native alias mapping observes 1,153 distinct source bodies, while 13,374 requested selections still lack retained own/containing entries. Keep fixture load verdicts, native body observations, containing-only observations and Linux-source proof counts separate; a containing caller cannot show that an inlined verifier branch executed.
