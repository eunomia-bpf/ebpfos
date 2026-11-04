# A successful callee was mistaken for the named root

A BPF load may contain many global functions, check some successfully and then reject another. Neither the load return code nor an aggregate success count identifies the named root’s verdict.

The [October 12 byte forwarding control/CSV](../../experiments/v-verifier/RECORD-BYTE-FORWARDING-20261012.md)
loads four functions but stops before eBPF execution when the harness requests
the unencoded source name. Its raw `differential-driver/stock-verifier.log`
already contains three encoded named successes. Selecting the actual encoded
observer completes 8,192 separate-native pairs with zero differences; both
attempts remain in `results/v-record-byte-forward-20261012/raw.tar.gz`.

The [printk retry prototype](../../experiments/proto/archive/loops/printk-sequence-verified-steps/analysis.md)
retains an LLVM-cloning recurrence: attempt `-05` loads and executes both
forms, but the cloned primitive inherits the kernel's hidden visibility and
has no independent success marker. Its group does verify independently.
Default visibility on the existing record interface in `-06` makes both
primitive and group receive named independent checks. All 320 comparisons
and loaded/JIT sizes match; sixteen-call proof work falls 6,460→756 processed
instructions. An accepted caller-context check was real admission, but not
independent primitive verification. No verifier rule or budget changes.

## What happened

The [numeric-index reader control/CSV](../../experiments/v-verifier/NUMERIC-INDEX-READERS-20261011.md)
selected the program entry as the independent global target. All four functions
admitted, but the entry has no separate global-body success line, so the harness
stopped before eBPF execution. Selecting the actual encoded reader success
completes 8,192 separate-native pairs with zero differences. The missing-packet
ABI refusal is a separate earlier attempt; both remain compressed and excluded.

The [175901 ready gain/CSV](../history/wk-runs/wk-20261011T175901Z-ready-gain.md) repeats aggregate-count confusion in a saved-output audit: `amd_fill_cpuid4_info` has one named Linux-body success and a complete one-member source graph, but the successful load's BTF function-info count is two because it also includes `__wk_load_test`. The initial assertion expecting one is retained in `results/wk-20261011T175901Z/ready-gain-175901/audit.initial.{py,log}.gz`; the corrected audit compares the named check, exact 2,232-byte compiled root body/global binding, selected fixed point and raw cache triplet. The initial CSV also guessed dotted cache counters, displaying zero fresh loads while the actual ledger records `stock_load_executed: 1`; original result/CSV remain compressed and saved-ledger correction makes it one fresh KVM load, zero reuse, without another guest. The selected result is 1 compiled / 1 admitted / 1 closed, with 12 gains excluded for uncompiled dependencies. Full-image admission/closure stays pending; no entry runs. Actual fields and named checks, not guessed counter spelling or aggregate globals, define each count.

The [bounded-memory candidate/CSV](../../experiments/v-verifier/BOUNDED-BTF-MEMORY-20261011.md)
repeats the inverse lookup failure: the frozen compiler emits an encoded
`bounded_memory_update` name. The plain-name attempt admits but executes zero
eBPF cases; the corrected lookup matches 8,192 separate-native pairs. The
candidate is still withheld because it does not repair the original failures.

The [October 11 nonnull-call control/CSV](../../experiments/v-verifier/NONNULL-CALL-PROOF-20261011.md)
shows the converse name mismatch: this compiler emits plain `memory_call_update`,
so a guessed encoded name finds no root after a successful load. The initial
attempt executes zero eBPF cases. Using the actual emitted name matches 8,192
separate native/eBPF pairs. Read the emitted BTF/verifier name for each compiler;
neither the source spelling nor an older compiler's encoding is universal.

The [2026-10-11 byte-address ABI control](../../experiments/v-verifier/BYTE-ADDRESS-ARITHMETIC-20261011.md)
repeats the emitted-name lookup trap: `differential-name-attempt/` retains a
successful load and independently safe encoded `adjust_address_pair` body,
but `MISSING_GLOBAL_ROOT` stops all eBPF execution. The corrected query uses
the actual emitted BTF name. This attempt is not a verifier rejection or a
completed differential; the corrected paired result is recorded separately.

[9a1fbcb4](https://github.com/eunomia-bpf/ebpfos/commit/9a1fbcb4), 2026-10-07, corrected WK to count only the named root. The [WK archive](../history/2026-10-10-wk-whole-kernel-rounds.md) records canonical KVM control `results/wk-subprogram-controls-20261008/`: caller global admitted, real callee rejected scalar-to-pointer access, closure-complete withheld. Stock log level 1 could discard earlier success messages; level 2 retains named checks. Actual callee bodies remain required by BPF_PROG_LOAD.

The 2026-10-10 [a028b3bf varargs control](https://github.com/eunomia-bpf/ebpfos/commit/a028b3bf5333fa8f5cfb7bcfefa9a62418ddd11b) repeats the source/emitted-name mismatch. The initial guest loads successfully but reports `MISSING_GLOBAL_ROOT` and executes zero BPF cases; 4,096 native cases remain saved. The corrected emitted-BTF-name run independently validates the scalar root and matches 4,096 separate native/BPF cases. Its missing-root attempt is not a verifier rejection or executed comparison. Both attempts remain in `results/v-varargs-results-20261010.tar.gz`, `generic/` and `generic-final/`. [Analysis/CSV](../../experiments/v-verifier/VARARGS-RESULTS-20261010.md).

The [saved-read call control](../history/data/v-saved-read-calls-20261009.tar.gz.md) is another recurrence: its initial stock load admits the representative globals, but a plain-name query finds no encoded BTF root and completes no comparison. Correcting the query produces the saved final 4,096 matching native/eBPF pairs; the old-type-pass nullable-memory refusal is a separate control. The adjacent source and case extracts preserve those attempts without treating a harness-name failure as a verifier rejection or crediting the whole-image writer comparison with an admission.

The 2026-10-11 [five-register constant control](../../experiments/v-verifier/FIVE-REGISTER-CONSTANTS-20261011.md) again loads with
independent named global successes but executes zero eBPF cases when the
runner queries `memory_step` instead of its emitted BTF name. The retained
`loaded-only-differential/` attempt is a successful load, not a rejection or
completed comparison. Correcting the query leaves the object and verifier
rules unchanged. Its earlier nullable-pointer refusal also retained an
incomplete type/argument pipeline; the successful load uses the existing
passes, without a new pointer contract.

## Root cause

The [core integer-return execution and CSV](../../experiments/v-verifier/CORE-TIME-RESULT-20261010.md)
repeat the emitted-name trap for `ns_to_timespec64`: the initial load and named
encoded global succeed, but the source-name harness executes zero BPF cases.
The corrected run compares both returned words in 4,224 separate native/BPF
KVM cases with zero differences. Both attempts remain in
`results/v-core-time-result-20261010.tar.gz`; the initial attempt is neither
a verifier rejection nor an executed differential result.

The [132432 changed-leaf checkpoint and CSV](../history/wk-runs/wk-20261010T132432Z-early-changed-leaves.md)
add a related capacity case: twelve changed prepared leaves yield four named
admissions and four closed source graphs, but only two whole-load successes.
`get_MP_intsrc_index` and `find_irq_entry` retain named success markers despite
ENOSPC; five raw records retain the frozen log-capacity label, including three
entry jump-budget stops whose named bodies are unchecked. The saved audit
checks all twelve raw/cache triplets and real global root-body bytes. Neither
the 32.510685-second selected clock nor its positive-only baseline selection
supplies whole-image timing, losses or per-rule attribution. No test entry
executes and no missing check is inferred from the limited log.

The [132432 closed-nonleaf checkpoint and CSV](../history/wk-runs/wk-20261010T132432Z-early-closed-nonleaf.md)
repeat this distinction with two newly compiled original roots and three real
callees. Both roots admit independently, but `inode_set_ctime_deleg`'s load
later rejects its global `ktime_get_coarse_real_ts64_mg` callee for an infinite
loop, so that closure stays incomplete. `timespec64_add_safe` and its real
callee both admit. Five selected bodies give four own-body admissions and
three complete closures, not five successful loads. The saved-output audit
reparses all five raw triplets and finds every source-body instruction stream
equal to its independently compiled parent body, with global linkage. The
32.120803-second selected control excludes the full-image phases and supplies
no new whole-image or isolated-rule timing; entries are never executed.

The completed 2026-10-10 [9cb9fd7d](https://github.com/eunomia-bpf/ebpfos/commit/9cb9fd7d)
[full-run delta](../history/wk-runs/wk-20261010T035509Z-delta.md) supersedes
earlier pending/selected counts only for its own complete cohort: 14,028
loads and 206 failed loads with named global successes pass the independent
stock-log/closure audit. The 20,965-original denominator yields 2,840 own-body
admissions and 2,639 closure-complete. Two prior admitted roots,
`btf_resolve_size` and `calculate_node_totalpages`, now stop before their bodies
at driver instruction/jump budgets; they are unchecked, not root rejections.
`inat_get_avx_attribute` is a real own-body map-bounds rejection and the sole
closure loss. Entries are never executed. Raw:
`results/wk-20261010T035509Z/{whole-run-audit.json.gz,delta-control.json.gz}`;
the neighboring delta CSV retains every named gain/loss. The earlier reused
10,849-object subset remains its own evidence and does not define these
whole-image counts.

The 2026-10-10 [99d46c39](https://github.com/eunomia-bpf/ebpfos/commit/99d46c39)
[verdict-reuse control](../history/wk-runs/wk-20261010T035509Z-verdict-reuse.md),
raw `results/wk-20261010T035509Z/verdict-reuse/`, reused 10,849 exact stock
records with no new KVM loads. Its first diagnostic summary counted
`row['admitted']` as whole-load success, but this field already represents
named own-body admission. Reparsing unchanged raw triplets yielded 2,517
own-body admissions, 749 own-body rejections, 7,583 unchecked roots and
2,458 successful `rc=0` loads: 60 named roots admitted in failing loads and
one successful load without named admission. The dependency counter also
used an underscored predicate instead of the stored `dependency not compiled`
label; corrected accounting finds 7,340 such stops and 110 unresolved compiled
bindings. [0dfee9b5](https://github.com/eunomia-bpf/ebpfos/commit/0dfee9b5)
checks every selected root exactly once and reconciles cause totals in the
adjacent CSV. The first script, summary and table remain compressed beside
the corrected audit. Actual load return codes, named verdicts and dependency
classification remain separate fields when evidence is reused. The cohort
includes auxiliaries and excludes cache misses; its overlapping callee ranks
are neither original-only compiler failure counts nor new whole-image gains.

The verifier’s global checks are prototype-based and independent, but loading still supplies a complete object. Inference: whole-load status was conflated with the individual function’s check.

The completed October 10 [065157 comparison and CSV](../history/wk-runs/wk-20261010T065157Z-comparison.md) report a diagnostic prior-loop-plugin variant: 13,875 compiled / 2,846 own-body admitted / 2,639 closure-complete out of 20,965 originals, net +0/+6/+0 versus frozen `035509`. The canonical current-plugin headline remains 13,875/2,840/2,639. The six gains (`early_memblock`, `err_pos`, `filter_assign_type`, `init_rootfs`, `regex_match_middle`, `strict_iomem`) were previously unchecked at load instruction budgets; each now has named admission but remains outside closure-complete. There are no original compile or closure gains/losses. Its 13,397 reused and 631 new stock loads sum to 14,028, not 14,028 new executions; [203 unchanged-object exclusions](new-stock-loads-versus-changed-objects.md) explain part of the new-load count. Entries remain unexecuted and missing bodies/bindings unmeasured. Raw: `results/wk-20261010T065157Z/`. The repaired report resolves the earlier generic multiple-changes sentence: one plugin changed, supplying two passes, so no isolated-heuristic claim or attribution to the separate port probe follows.

The completed October 10 [035509 delta](../history/wk-runs/wk-20261010T035509Z-delta.md), raw `results/wk-20261010T035509Z/`, has three lost own-body admissions. `btf_resolve_size` and `calculate_node_totalpages` now stop at load-entry instruction/jump budgets before their bodies are checked; only `inat_get_avx_attribute` has a named root rejection (map value size 1024, offset 8160, access size 8). The independent saved-table join and stock-log audit preserve this distinction. A decline in the admitted count alone does not establish a rejection of each formerly admitted root.

## Options and trade-offs

Counting load success is simple and sufficient for that whole load, but loses independently admitted roots when later callees fail. Counting any success inflates roots. Named log attribution costs parsing and complete logs, preserves stock semantics, and fits the two-level design metric. Static functions still need caller-context evidence. None of these load metrics establishes execution or performance.

## Decision and rule location

[Design Measurement](../../docs/design.md) separates own-body and closure-complete; the [WK measurement protocol](../history/2026-10-10-wk-whole-kernel-rounds.md) records named checks and actual load results.

## Notice it early

Match every reported admission to its Validating/success section by name. Keep rejected and not-yet-checked bodies distinct.

The emitted BTF name can differ between compiler snapshots and from the source name.
The initial controls in `results/v-register-results-20261010.tar.gz` and
`results/v-packed-tables-20261010.tar.gz` loaded but stopped before execution on a wrong expected name; the corrected separate-KVM runs are distinct evidence.

U's packet-lifetime control repeated this diagnostic mismatch: stock logs
admitted `__wk_btf_7061636b65745f6e6573746564`, but the execution runner
expected source name `packet_nested`. The first run executed zero BPF cases.
Supplying the actual emitted BTF name completed 256 matching native/BPF cases;
both attempts remain in `results/u-packet-lifetimes-20261010.tar.gz`.

U's original SHA differential initially searched for `sha256_blocks_generic`
while its retained BTF names the root
`__wk_btf_7368613235365f626c6f636b735f67656e65726963`.
The diagnostic deliberately stopped before load instead of dropping the BTF
requirement. Correcting the expected emitted name yielded the final 256 matching
static caller-context cases; the global object still rejects. Both attempts
are retained in `results/u-sha-source-control-20261010.tar.gz`,
`btf-name-failure/` and `stock-btf/`;
[analysis/CSV](../../experiments/u-imports/sha-source-control-20261010.md).

V's [record-array control/CSV](../../experiments/v-verifier/RECORD-ARRAY-BOUNDS-20261010.md)
also loaded successfully but executed zero BPF cases when its runner requested
the source name. Supplying the emitted name completed 4,096 matching pairs;
both runs remain in `results/v-record-array-20261010.tar.gz`.

## Related lessons

[per function compilation](per-function-compilation.md), [pointer return globals](pointer-return-globals.md), [guest output attribution](interleaved-serial-records.md), [hot functions without executable closures](hot-functions-without-executable-closures.md).

The [integer-field ABI control/CSV](../../experiments/v-verifier/INTEGER-FIELD-OBSERVATIONS-20261010.md)
loaded twice without executing cases: first it requested the source name,
then the encoded syscall entry, whose entry check has no independent global
success line. The final runner checks the actual `address_capture` export and
executes 4,096 matching pairs. All attempts remain compressed separately.

The [wide/NULL sentinel control and CSV](../../experiments/v-verifier/RECORD-ZERO-SENTINELS-20261010.md)
repeat the source-name query mistake: the first load admits both encoded
exports, but `MISSING_GLOBAL_ROOT zero_record_lookup` prevents BPF execution.
The corrected encoded-name run executes 4,096 matching pairs. Separately,
the actual Linux register lookup gains named independent success while its
whole load rejects later in `strcmp`. Both distinctions are retained in
`results/v-record-sentinel-20261010.tar.gz`.

The [constant-pointer ABI control/CSVs](../../experiments/v-verifier/CONSTANT-POINTER-ABI-20261011.md)
first asked for independent global success for its syscall driver. That load
succeeded, but `MISSING_GLOBAL_ROOT` prevented eBPF execution. Checking the
actual encoded `constant_first` export fixes attribution: the final separate
guests execute 8,192 matching pairs. Both attempts remain in the archive;
six ordinary exports have independent success and four private bound helpers
are checked in caller context.

The [memory-call ABI control/CSVs](../../experiments/v-verifier/MEMORY-CALL-ABI-20261011.md)
repeat the opposite name mismatch: its retained ordinary global is
`memory_step`, without the encoded spelling used by other prepared controls.
The first stock load independently accepts all three ordinary exports but
`MISSING_GLOBAL_ROOT` stops execution. Supplying the actually emitted name
allows the final separate native/eBPF comparison. Both attempts are retained
under `results/v-memory-call-abi-20261011/`; successful loading alone is not
an executed case, and naming conventions are not BTF evidence.

The [implicit-result comparison/CSV](../../experiments/v-verifier/IMPLICIT-INTEGER-RESULTS-20261011.md) repeats the plain-name lookup mistake: both encoded globals are independently safe, but `MISSING_GLOBAL_ROOT implicit_result_control` stops execution. Reusing the same control and checking its emitted BTF name yields 8,192 matching native/eBPF pairs. The first admitted load retains zero executed eBPF cases.

The [matching-L1 regression checkpoint/CSV](../history/wk-runs/wk-20261011T175901Z-regression-checkpoint.md)
first equates a one-member original source graph with root-plus-entry ELF.
That host audit stops on `nr_processes`: both its independent and loaded
objects contain the real weak global `__ebpfos_read_64_a8`, with identical
16-byte bodies. Comparing the complete actual compiled function set fixes
the audit without deleting that helper or supplying a placeholder. All four
root bodies also match byte-for-byte; four named global checks retain one
admission and three rejections. The failed audit and corrected readback remain
under `results/wk-20261011T175901Z/regression-checkpoint/`; no second guest or
new helper admission is inferred from ELF binding or whole-load aggregates.

The October 12 [copy-count differential/CSV](../../experiments/v-verifier/UNSIGNED-COPY-COUNT-20261012.md) admits three globals, including the copy body and scalar-count helper, but its initial source-name query reports `MISSING_GLOBAL_ROOT copy_clear_suffix` and executes zero eBPF cases. The corrected emitted BTF-name query checks the named global success before execution. Preserve the successful load and failed harness record separately from the completed paired comparison.

## ChaCha clone visibility recurrence, 2026-10-13

The [ChaCha arithmetic prototype](../../experiments/proto/archive/native-abi/chacha-round-verification/analysis.md)
loads and executes three returning forms, but `CloneFunctionInto` copies the
source's hidden visibility. The generated step is `GLOBAL HIDDEN`; libbpf
checks it in caller context, with no named independent step success. Raw:
`results/proto-chacha-rounds-20261013/`.

Explicit external/default visibility on the generated record interface repairs
that boundary in `results/proto-chacha-rounds-20261013-global/`. All executable
sections, native oracles and 1,824-case/read/call streams are identical.
One/sixteen-step work changes 1,308/18,895→1,307/1,370; the outlined group
changes 13,668→1,073. Loaded/JIT sizes stay equal. The corrected logs name the
step, both groups and four rotate helpers independently. The first admission
and execution remain real, but do not establish the intended independent
step contract. No instruction, verifier semantics or budget is changed by
this visibility repair. Adjacent metadata, symbol and code CSVs retain the
actual boundary comparison.

## Loader process completion is not its load verdict, 2026-10-14

The [P checker refresh and CSV](../../experiments/p-asm-files/native-strict-frontier-20261014.md)
retains both loader processes exiting0 while JSON reports valid load0 and
invalid caller−22. The initial observer assertion mistakes process completion
for admission; saved JSON and the typed-pointer caller rejection correct the
readback without another guest. Raw `results/p-native-strict-frontier-20261014/`
keeps both recipes/results. Read the loader’s reported load result and named
verifier diagnostic; process completion establishes only transport completion.

## Compiled-but-unlinked worklist scope, October16

The [current572-function gap table and scope counts](../history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-121809/analysis.md) originally labels all454 nonadmitted names as a WK own-body stop. Actual retained verdicts split333 named-body rejections and121 unchecked loads;118 other names are own-admitted but unlinked. Of66 reference-extent stops,62 are unchecked and4 are named-body rejections. Correcting only the report label adds explicit own verdict, load PC and failed-subprogram fields, preserving all572 memberships and cause/admission/closure counts. The earlier110548 worklist receives the same scope correction against its own source table. Prior extracts and executed reader remain in the cited raw readback; no new KVM/compiler call or verifier change.


The [RT278 native-entry stop readback](../history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-121809/linked-278/rt-update-deadline.md) initially assumes the last named validation identifies the function owning the failing PC. All4 logs actually validate update_deadline while executing imported avg_vruntime (static subprog2, PC90) inside that root check. Keep the named validation root and PC-owning subprogram separate; no independent avg_vruntime check is implied. The root's native-entry graph refuses, while its older WK own-body admission belongs to a different recipe. An earlier host-reader assertion also expectsTrue for entry-byte matches; the source schema uses1 in all4,442 records. Both failed readers stop before publication and remain raw, without inventing producer KVM failures.


The [BusyBox113039 full readback](../history/wk-runs/wk-busybox-open-scope-20261016T113039Z-result/joined-readback.md) repeats the scope-label trap in a counts key: failed_own_bodies=845 actually includes592 named rejections,167 unchecked and86 uncompiled roots. Rename it roots_without_own_body_admission and expose those three actual populations; no verdict changes. Its closure loss also differs from admission: native_smp_send_reschedule remains admitted while two newly recorded exception-handler dependencies keep closure open. Exact old/new graph edges and callee states remain beside the same analysis. The first closure reader assumes every external edge has a verdict row and stops before writing; the assembly entry lacks one, while the C handler is compiled but unchecked. Preserve unavailable body/binding rather than inventing a compilation failure.


## Context errors before named-body verification, October16

The [provider-offer readback/CSVs](../history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-151203/context-diagnostic-readback.md) finds two actual attachment errors hidden behind processed0 statistics and one sleepable-global error at instruction2 reported as no terminating diagnostic. Recognize the complete context-error forms after the final instruction; normalize function names without discarding the original error or PC. All3 have no named global check,so no own-body rejection or budget exhaustion is inferred.86 focused/batch host controls preserve unchecked flags and later-error precedence. Old/new parsers and actual KVM logs are retained; no verdict,limit or execution claim changes.


## Failed first and admitted second are different graph verdicts,October16

The [independent-version readback/CSVs](../history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-151203/second-version-readback.md) retains sched_domains_mutex_lock's actual first-load native-catalog refusal at0 instructions and its independently admitted second graph. Final binding rows select that second target in both journal slots;the earlier raw load row's linked0 is not the later publication outcome. The corrected selector recovers1 binding in the control without adding a new name to canonical281. WK's parser also retains the explicit kernel-BTF-ID-is-not-a-function diagnostic before processed0 statistics;87 controls preserve unchecked flags. Count actual selected bindings,not successful copies or an earlier stage flag.


## A failed-load status is not a cold-link request,October16

The [BusyBox arrival readback/CSVs](../history/wk-runs/wk-busybox-open-scope-20261016T180014Z-result/runtime-arrival-readback.md) independently checks all4 i8042_command logs:each names its real body and rejects lock-pointer trust at instruction17. The raw cold_link−22 repeats that prior failed-load result;the actual resolver journal has0 candidate requests. Calling it a linker refusal would assign the wrong owner and imply a stage never reached. All281 final bindings remain exact. Retain the named body rejection(U/V/P),the unissued link stage and the separate WK own-body recipe rather than collapsing them into one admission funnel.


The [both-loaded cold-choice control/CSVs](../history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-201949/cold-choice-readback.md) extends the independent-version case:the requested unlock's first graph really verifies lock,its second verifies unlock. Both load0 and share void(void) ABI,but only the second exports the requested ID. Keep named-body attribution and final target selection separate. Pair/first-only local−ENOENT issues0 kernel requests;one successful second-only request binds the second graph. Three offered pair-resolution failures do not mean three kernel refusals or lost names. The corrected281-name binding set is unchanged from the predecessor.


The [31-caller provider readback/CSVs](../history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-201949/boundary-provider-readback.md) keeps44 refused loads separate:36 reject their actual named root,4 stop at wake_up_var's entry caller arguments,and4 have empty sugov_init verifier logs with a real missing-sugov_work libbpf error. The11 newly offered entries and10 body-only providers add0 admissions/links. Preserve the unchecked scopes and the different SCH7369 versus WK8459 graphs rather than overwriting WK's frozen572 primary causes with fresh runtime diagnoses.


The [seven C-import readback/CSVs](../history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-201949/c-input-readback.md) attributes28 refused graph loads:20 already admit the requested root and fail their real _sched_setscheduler callee at check_same_owner's typed write authority;4 reject the named sched_set_stop_task root;4 refuse do_sched_setscheduler's entry context before named validation. Five refused graphs therefore do not mean five own-body rejections. Those five roots already passed the separate frozen WK census;only their later runtime closure obligations advance. Keep actual per-subprogram attribution and both context diagnostics.


The [211428 complete gap/CSVs](../history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-211428/analysis.md) moves force_compatible_cpus_allowed_ptr past duplicate-storage linking to guest libbpf missing extern __schedule. Its new graph is one of37 fresh KVM load attempts,but named validation has not run. Count dependency37→38 and duplicate-symbol1→0,not a root rejection or admission gain;separate the prior SCH graph's trust refusal. Thirty-six changed ELFs plus1 newly prepared graph require fresh attempts;770 unchanged object/protocols reuse receipts.


The [221501 current scheduler gap/CSVs](../history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-221501/analysis.md) separates one named admission loss(dequeue_task_fair at49,passing an untrusted task-derived pointer to real dequeue_entities)from five earlier diagnostic-entry failures at2. The latter roots become unchecked,not five more named rejections. The lost WK admission is already bound under RT's different admitted graph/image;it is not an in-place loss. All827 fixed-point flags and810 fresh physical attempts match the new guest. An initial function export duplicated conservative blocker arrays into every row and reached7.44MB;the corrected271KB table keeps source_blocker_count with a separate complete blocker ranking,without discarding raw arrays. Both readers and the refused export receipt remain beside the analysis.


The [BusyBox205113 independent stop readback/CSVs](../history/wk-runs/wk-busybox-open-scope-20261016T205113Z-result/joined-stop-changes.md) keeps irq_can_handle_pm's new real-unit ABI refusal as a phase regression before named checking,not a new verifier rejection or admission loss. handle_edge_irq changes write cause andPC12→161 but remains rejected;the direction is unestablished. Counts928/187/18 and both admitted/closed sets stay exact. Of916 reused physical verdicts,2 have changed ELF/protocol relative to the immediate baseline but match older exact cache entries;914 immediate pairs stay unchanged. Do not equate relative-baseline movement with a cache miss or call both reused records newly verified.

The October17 [WK234507 readback/CSV](../history/wk-runs/wk-sched-compiler-refresh-20261016T234507Z/joined-readback.md) gains17 named logic admissions with0 losses,butclosure stays81. Nine gains already execute through a separately admitted RT graph;only8 are newly own-admitted and unlinked. Their actual loads reject real compiled callees (`__schedule`,scheduler trace providers,or affinity/migration helpers). The [current573-function frontier/CSV](../history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-234507/analysis.md) records355 named rejects/94 unchecked/124 own-admitted runtime obligations. Attribute the callee stop separately from root admission;17 own gains are not17 complete graphs or new native links. Raw:results/wk-sched-compiler-refresh-20261016T234507Z/sched/,including actual per-subprogram triplets and joined/linked-gap readbacks.
