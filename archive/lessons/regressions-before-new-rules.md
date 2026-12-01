# New rules accumulated while old admissions regressed

A compiler that gains functions while losing previously admitted ones needs explicit regression ownership. Net improvement alone can hide a damaged common-kernel path.

EXTRACT's required full tests exposed bounded-reader inference replacing a
writer's argument description with a smaller read footprint. Preserve an
existing writer span, and combine pending complete writer and reader spans
before replacing the description. The output-loop fixture now requires the complete
write span, including its terminator, rather than only the prefix read for its
result. Its controls retain identical executable bytes and reject incompatible
source types and literal NULL. Raw repair evidence is in
`results/extract/writer-contract-completion.log`; it is a compiler metadata
regression repair, not a new whole-image admission measurement.

The [additional October26 paired replay and CSVs](../archive/experiments/u-imports/more-loss-inputs-20261026/analysis.md)
reproduces ten more selected losses with nineteen fresh loads: nine baseline
objects admit, eight A and two B objects reject. Five A failures concern
untrusted write destinations before field permission lookup; three concern
untrusted/non-null formals whose map-backed caller lacks a matching BTF
pointee. The two B failures preserve real trusted/nullability obligations.
All actual common/local authority bytes match; F cannot make an untrusted
destination writable. Five pairs preserve instructions and non-tag BTF
records, including a second trusted-tag-only B pair. Keep the generic read,
write and argument-transport contracts distinct; do not infer a causal
compiler commit or repaired binding from these selected rejections.

The [October26 A/B input comparison and CSVs](../archive/experiments/u-imports/loss-inputs-20261026/analysis.md)
replays all fifteen known selected loss pairs: eleven baseline objects admit,
while nine A and six B objects refuse. Fourteen pairs change instructions.
The remaining B pair has identical instructions, data, relocations and field
authority; its BTF changes only `arg:nonnull` to `arg:trusted`, rejecting the
same generated map-pointer caller. Preserve that stronger contract while
resolving source-derived argument transport; equal instructions alone do not
establish equal entry obligations. The first replay's duplicate suffix
headers stop eighteen objects before verification. Only the corrected
full-table replay establishes the matched outcomes. No Linux body runs,
and these selected results supply no whole-image gain or causal compiler commit.

The [October 19 scheduler loss readback](../experiments/wk-whole-kernel/scheduler-loss-refresh/analysis.md) locates actual pointer poison at three callers' checked native boundaries: `switch_mm_irqs_off` argument 0 and `pick_task_fair` argument 1. Debug-only poison is excluded from its [three source-unit extracts](../experiments/wk-whole-kernel/scheduler-loss-refresh/native-undefined-operands.csv). An unobserved source formal does not satisfy the selected native BTF contract; removing the undefined-pointer refusal or filling an arbitrary address is not recovery. Real callee composition must also satisfy the callee's own storage and global pointer-return obligations. The readback adds no compiler/KVM verdict; the independently frozen four-name scoped check reports its actual result separately. These are admission losses, not evidence that four live links were removed.

The [October 15 walk-interface readback/CSV](../history/wk-runs/wk-walk-admission-regressions-20261015.md)
finds two lost own-body admissions while the closure total stays 78. Actual
saved ELF BTF changes each generated step's `nameidata *` requirement from
`arg:nonnull` to `arg:trusted`; the outer root still receives bounded memory.
Current KVM logs reject that caller before reaching the older step-body
failures. Preserve the stronger obligation and repair source-derived argument
transport; an unchanged closure count neither cancels the loss nor isolates
its causal compiler commit. The four-object/log readback adds no new load.

The [October 13 loss attribution/CSVs](../history/wk-runs/wk-admission-losses-20261013.md)
reproduces all 88 admission losses and 63 closure losses in the changed
compiler/image context. Sixty-four bodies now stop before checking at an
entry argument contract; 24 have named nullable-pointer rejections. V owns
cause-based triage, not a proven causal commit. The two BusyBox closure losses
are named separately. A different verifier image makes the prior 17,222
content-keyed verdicts ineligible; zero expected reuse does not mean the
offline cache is disabled. Preserve the added checks when fixing the causes.

The [automatic loss-feedback control/CSV](../history/wk-runs/wk-automatic-loss-feedback-20261013.md)
reproduces those same 88/63 named sets and both BusyBox closure losses from
retained tables. Full reports now carry current diagnostics and triage owners
through their archived summary into committed CSV parts, each below 1 MB.
Twenty-six host controls preserve pre-body stops and closure-only losses as
separate states. Reporting a net delta must not replace named regression
triage; these readbacks add no compilation, KVM verdict or causal commit.

SC's [completed `032234` readback/CSVs](../archive/experiments/sc-static-calls/WK-032234-READBACK-20261012.md)
finds four delay-path admission/closure losses even though the earlier fourteen
compilation losses had zero prior admissions. These four stop at missing
callable BTF before their bodies are checked. Both delay slots retain identical
targets/readers/writers but change from closed/encoded to open/unencoded;
symbolic assembly effects remain unresolved. Restoring the old encoding without
those effects would undo the safety repair. Saved full verdicts and slot rows
are evidence; there is no new compiler/KVM run or isolated rule attribution.

P's [October 11 readback/CSV](../../experiments/p-asm-files/wk-readback-111520-20261011.md)
corrects its earlier arithmetic report's zero-loss claim for WK `081925Z`.
The corrected complete named comparison has four U-owned registration stops,
not zero global losses; no P-owned loss is listed. The following `111520Z`
single-loop-plugin replay gains six admissions and loses `tk_xtime_add`.
Neither replay contains P's queued exchange, XOR or register-result repairs.
Pending rule acceptance and regression ownership must be stated separately
from the whole-image net delta. This readback runs no new compilation or KVM.

The [October 11 prepared loss-cohort replay/CSV](../history/wk-runs/wk-early-losses-20261011T0630.md)
borrows every complete prepared object then available among 414 earlier
admission losses: 140 fresh KVM loads yield 136 named internal-map recoveries
and four remaining pointer-access rejections. It repeats no compiler or
preparation calls. All 140 raw triplets, 221 named subprogram checks, complete
object/protocol keys and the 113-root partial closure lower bound match an
independent readback. This bounded feedback populates exact-object verdict
caches while the sole whole-image controller continues; it neither establishes
absence of other regressions nor replaces the full admission/closure delta.
The changed guest and multiple compiler artifacts prevent isolated rule
attribution. Raw: `results/wk-early-losses-20261011T0630/`.
The [disjoint newly prepared tail/CSV](../history/wk-runs/wk-early-losses-20261011T0634.md)
then loads 74 additional actual objects in 16.44 seconds: 71 internal-map
recoveries, two named nullable-pointer rejections and one still-unchecked
`set_sched_topology` metadata stop (guest kernel BTF missing, -ESRCH).
Together 207/214 prior losses recover; the remaining 200 are unmeasured.
All 74 raw triplets, 95 named checks and the 65-root partial closure bound
match independent readback. A short selected feedback clock must not replace
the whole-image incremental clock or treat an empty verifier log as a body
rejection. Raw: `results/wk-early-losses-20261011T0634/`.
The [29-root mounted tail/CSV](../history/wk-runs/wk-early-losses-20261011T0642.md)
recovers 25 more map-stopped bodies plus `bpf_prog_load_check_attach` and
`bpf_dynptr_from_skb_rdonly`, both closed by selected named source-member
coverage; two pointer-access rejections remain. All 29 actual parent objects,
raw triplets and 51 named records pass independent readback. Its repaired
sysfs protocol differs from the prior 214-root cohorts and active parent;
its short 10.58-second load window cannot be combined into a same-protocol
whole-image or single-rule claim. Raw: `results/wk-early-losses-20261011T0642/`.
The [next 21-root mounted tail/CSV](../history/wk-runs/wk-early-losses-20261011T0704.md)
recovers 18 previously map-stopped bodies; two old pointer rejections remain,
and `btf_member_is_reg_int` now reaches its named bounds rejection
(`mem_size=0 off=0 size=248`). All 21 actual ELF/log keys, 37 named records
and the selected 15-root closure lower bound pass independent readback.
This recurrence makes the first-stop distinction concrete: removal of an
internal-map loader barrier can expose a later body failure rather than
supply admission. It is selected load feedback, not a full-image delta.
The [49-root filesystem/memory tail/CSV](../history/wk-runs/wk-early-losses-20261011T0716.md)
recovers 44 more map-stopped bodies and V's `bad_inode_rename2` argument-ABI
failure. Its real whole-source body independently admits and is selected-closed;
four named nullable-pointer rejections remain. All 49 actual objects/raw
triplets, 103 named checks and the 34-root selected closure bound match
readback. This supplies the prepared-source counterpart to the scoped ABI
repair, without turning multiple compiler/image changes into isolated rule
credit or aggregating differing sysfs protocols into a whole-image verdict.
The [next disjoint tail/CSV](../history/wk-runs/wk-early-losses-20261011T0730.md)
measures 37 further real prepared originals: 35 named admissions and
27 selected closed roots. Every raw triplet, 58 named records and
complete loaded-object/protocol key passes independent readback. Prior
first-stop causes and current failures remain in the CSV; recovery cannot
be inferred from object readiness or a previously removed loader barrier.
This continues early regression feedback without substituting its selected
clock or incomplete source-member coverage for whole-image completion.
The [42-root driver/terminal tail/CSV](../history/wk-runs/wk-early-losses-20261011T073114Z.md)
recovers 41 more map-stopped bodies, while `screen_glyph` retains its R3
scalar-pointer rejection. All 42 complete raw triplets, 77 named records
and the 34-root selected source-closure lower bound pass independent
readback. This body still rejects after independent compilation and complete
callee preparation; ready objects do not supply admission or full closure.

## What happened

The [October 11 changed-ready leaves/CSV](../history/wk-runs/wk-20261011T210138Z-changed-ready-regressions.md)
finds a selected current regression while the full batch prepares loads:
`llc_count_cores` shrinks 173→91 instructions but its own named global body
rejects for an infinite loop at insn 35. Its previous direct admission is
reparsed from the actual old archive, not inferred from another callee check.
Six other changed leaves retain admission. Seven fresh KVM loads, all real
compiled helper bodies and complete cache receipts remain compressed under
`results/wk-20261011T210138Z/changed-ready-regressions/`. This scopes one
U loop-lane regression; changed artifacts/authority prevent isolated-rule
credit, and the whole-image admission/closure delta remains pending.

The [132432 changed admitted-leaf checkpoint and CSV](../history/wk-runs/wk-20261010T132432Z-early-regression-leaves.md)
provide a bounded regression check while the full batch prepares loads.
`intel_pt_validate_cap`, `intel_pt_validate_hw_cap`, `mp_find_ioapic_pin` and
`trace_find_mark` have changed loaded ELF hashes but retain all four named
stock admissions and complete source closures in four fresh KVM loads.
Actual preparation is borrowed, not rerun; the 14.344307-second selected
clock excludes the full-image phases. Raw triplets, global root-body bytes
and complete verdict keys are audited. No source execution or absence of
regressions outside these four prepared leaves is claimed; the complete
whole-image comparison and changed-rule timing remain pending.

WK run `wk-20261009T121314Z` lost 18 formerly admitted bodies, recorded by [61fca246](https://github.com/eunomia-bpf/ebpfos/commit/61fca246) and the starting lessons. [U history](../history/2026-10-10-u-imports-rounds.md) identifies unconditional late LCSSA introducing pointer PHIs even when no loop was unrolled; `rcu_segcblist_advance` then failed its write proof. [3155a6aa](https://github.com/eunomia-bpf/ebpfos/commit/3155a6aa) confirms recovery of all fourteen U regression bodies in completed stock batches; [9fc9ee5b](https://github.com/eunomia-bpf/ebpfos/commit/9fc9ee5b) records V recovery. Attribution overlaps concurrent changes.

On 2026-10-10 [0da8e37c](https://github.com/eunomia-bpf/ebpfos/commit/0da8e37c) publishes the completed `wk-20261010T001808Z` batch: 13,851 compiled original bodies, 2,813 own-body admitted and 2,605 closure-complete, each out of 20,965. On the same IR/BTF/stock guest cohort, compilation changed by -42 (17 gained/59 lost), admission by -16 (37 gained/53 lost) and closure-complete by +3 (23 gained/20 lost). The closure increase does not erase the admission losses. No per-rule attribution is available. Raw named rows and summary remain under `results/wk-20261010T001808Z/`; [the committed status](https://github.com/eunomia-bpf/ebpfos/blob/0da8e37c/experiments/wk-whole-kernel/STATUS.md) keeps source execution and all-eBPF boot untested.

October 3 U records three unestablished regression causes. In 0163df21 the 993-root multiply run emitted 229→228 objects: `_raw_read_lock` failed code generation on `incl %gs:` despite having no `mull %edx` form. In 9904142a five path-related roots gained objects while `___task_rq_lock` and `get_fs_type` lost code generation on other forms, for a net 238→241; stock admissions stayed 61. In 4be10083 the 999-root nested-alternative run emitted 260→257 objects with admissions unchanged at 94. The three losses—`___task_rq_lock`, `down_read_trylock`, `_raw_read_lock`—had no nested alternatives, and supporting plugins were byte-identical. Raw: `results/u-busybox-mul32-20261003/full/`, `results/u-busybox-inc32-20261003/{baseline-full,candidate-full}/`, and `results/u-sections-20261003/canonical-nested/`. These reports retain losses without assigning them to the new form rule. [MUL32 whole report](https://github.com/eunomia-bpf/ebpfos/blob/0163df21/archive/experiments/u-imports/BUSYBOX-MUL32.md), [INC32 whole report](https://github.com/eunomia-bpf/ebpfos/blob/9904142a/archive/experiments/u-imports/BUSYBOX-PERCPU-INC32.md), [nested-alternatives whole report](https://github.com/eunomia-bpf/ebpfos/blob/4be10083/archive/experiments/u-imports/SECTION-CONVENTIONS-NESTED-ALTERNATIVES.md).

On 2026-10-02 the constant-callback trial started from 104 emitted/13 admitted out of 1,021 matching-image roots. Applying specialization to every selected unit produced 115/14, but changed five unrelated verifier outcomes, including three losses. Raw: `results/m2-busybox-constant-callbacks-20261002/full/`. [8356d63d](https://github.com/eunomia-bpf/ebpfos/commit/8356d63d169ebf04311ccbd29fbdef478538b021) added the count of copied constant callback arguments; f0f03ab5 limited the extra internalization/IPSCCP specialization stage to units with a copied constant callback or an indirect call in the selected function. The final same-image, same-selection run emitted 115 and admitted 15, with no losses in two completed four-vCPU KVM batches. All eleven changed roots previously stopped at indirect-call code generation; do_output_char and __uart_start gained admission, while nine reached ordinary verifier failures. Raw: `results/m2-busybox-constant-callbacks-20261002/full-final/`. These were synthetic-entry loads, with no source execution or runtime timing claimed. [Whole October 2 report](https://github.com/eunomia-bpf/ebpfos/blob/f0f03ab54963bff31c44119721d7e46eb4a6a911/experiments/m2-busybox-set/constant-callbacks.md), [actual scoped driver change](https://github.com/eunomia-bpf/ebpfos/commit/f0f03ab54963bff31c44119721d7e46eb4a6a911).

On 2026-10-03 be605af8 reported the 999-root combined U section-convention/P MC-lifting round falling from 260 to 258 emitted objects while admissions stayed 100. A same-revision two-function comparison without section lowering emitted _raw_read_lock and get_fs_type (two/two, neither admitted); enabling sections stopped both at BPF code generation. Raw: `results/m2-lifter-attribution-20261003/` and `results/m2-canonical-lifter-sections-20261003/work/{5056,13456}/`. The option remained opt-in. A subsequent sections-off combined snapshot lost uprobe_munmap too, relative to the earlier 260-object arm. In 46f68317 the feature-aware section pass restored these three objects, while ___d_drop, __d_rehash and d_make_persistent reverted to unmapped operations. The total stayed 260; __hrtimer_setup supplied one admission, for 101 including six dead-entry retries. Raw: `results/m2-canonical-u-feature-20261003/`. The equal emitted totals conceal different selected roots and do not demonstrate that every earlier loss was repaired. [Whole matched section record](https://github.com/eunomia-bpf/ebpfos/blob/be605af82a13f2d7e7aeee9fdcf8d83cb874519e/experiments/m2-busybox-set/STATUS.md), [later feature-aware record](https://github.com/eunomia-bpf/ebpfos/blob/46f683172b1855625859a7f240a821516be6a955/experiments/m2-busybox-set/STATUS.md).

The [current U fourteen-name checkpoint](../archive/experiments/u-imports/wk-regression-checkpoint-20261010.md)
reads the later completed `035509Z` rows: twelve remain named-body admitted,
while `init_cea_offsets` and `nr_processes` reject for unbounded map offsets,
already recorded in the `001808Z` loss ledger. All fourteen compile in active
`073245Z`, whose loads remain pending. Historical recovery of the original
loop/store causes does not imply every target remains admitted after other
rules change. The adjacent 31-row CSV retains exact current causes/source
hashes; no new compiler/KVM run or admission gain is claimed.

The [paired stock/L1 image CSV](../history/wk-runs/wk-20261010T201109Z.csv),
published on 2026-10-10 in [8af90cb1](https://github.com/eunomia-bpf/ebpfos/commit/8af90cb1c89fd0e0de6e49d866b246ec0281e880),
retains 34 gained and nine lost own-body admissions, net +25; closure gains
are 18 with one loss, net +17. Its lost bodies are `find_pid_ns`,
`find_task_by_pid_ns`, `incomplete_read_marks`, `pagemap_scan_pte_hole`,
`rt_mutex_init_proxy_locked`, `trace_ctxwake_bin`, `trace_fn_bin`,
`trace_fn_hex` and `trace_print_printk_msg_only`; the mutex body also loses
closure-complete. This changes image/BTF with a frozen compiler, so those
losses are not by themselves compiler regressions or evidence that the
typed-store check alone caused them. The
[paired analysis](../history/wk-runs/wk-20261010T201109Z.md) retains the full
comparison, missing dependencies and unmeasured bodies without causal guesses.

On 2026-10-11, [b4031cb4](https://github.com/eunomia-bpf/ebpfos/commit/b4031cb4b4857581012f99b6457a415a33dc4e64)
published the next [same-L1 round and CSV](../history/wk-runs/wk-20261010T222602Z.md):
14,198 compiled / 2,958 admitted / 2,737 closed originals of 20,965.
Compilation loses 29 bodies while admission gains 11 and closure gains nine,
with no admission/closure losses. The aggregate publication does not name
those 29 compilation losses or isolate a rule; its complete saved function
table is the next diagnostic input. A higher admission total does not repair
that separate compilation loss. Test entries are never executed.

## Root cause

The [completed `073245` named delta and CSV](../history/wk-runs/wk-20261010T073245Z-delta.md)
adds +10 compiled/+16 admitted/+11 closure-complete on the same canonical
stock cohort, yet `init_scattered_cpuid_features` loses both admission and
closure with `R2 bitwise operator |= on pointer prohibited`. It still
compiles and its own body is rejected; this differs from a load stopping
before the body is checked. All ten compilation gains remain outside
own-body admission (eight dependencies, one nullable-pointer rejection,
one entry-budget stop). The full 14,037-load audit and saved-name join
retain these distinctions; concurrent compiler changes prevent isolated
rule attribution. Raw: `results/wk-20261010T073245Z/`, with analysis/CSV
pushed before payload retirement. Net gains do not close this regression.

On 2026-10-10 [9cb9fd7d](https://github.com/eunomia-bpf/ebpfos/commit/9cb9fd7d)'s
[completed `035509` delta](../history/wk-runs/wk-20261010T035509Z-delta.md)
retains all gains and losses despite net +24 compiled/+27 admitted/+34
closure-complete. SHA loses compilation at the backend stack limit; its
earlier body was already unchecked after a driver instruction-budget stop.
`btf_resolve_size` and `calculate_node_totalpages` lose measured own-body
admission because their loads stop before those bodies at instruction/jump
limits. `inat_get_avx_attribute` instead has an actual own-body map access
rejection (`value_size=1024 off=8160 size=8`), also the sole closure loss.
These are distinct failure stages, not four equivalent rejected bodies.
Raw named rows and `whole-run-audit.json.gz` remain under
`results/wk-20261010T035509Z/`; the adjacent delta CSV keeps both snapshots.

[9b59fc20](https://github.com/eunomia-bpf/ebpfos/commit/9b59fc20)'s
[saved U comparison](../archive/experiments/u-imports/wk-035509-effects-20261010.md)
confirms `copy_irq_alloc_info` restored from a store rejection to named global
admission and closure-complete, with its existing 512/512 complete 72-byte
native/BPF outputs. Scalar packet lifetime repairs restore two compilations
but leave both bodies unchecked on externs. Later SHA/subtraction repairs
remain for the next frozen WK snapshot; scoped static SHA execution cannot
repair the original global result retroactively. Full-round totals span
multiple changes, so they supply no exclusive rule attribution. Limits and
load ordering stay unchanged rather than recovering counts by hiding stops.

These current diagnoses extend the existing [implementation regression rule](../../docs/implementation.md).
Inspecting each named loss and its first failure stage costs modest saved-row
analysis and focused compiler work; accepting only the net gain would lose
real regressions. Faithful source lowering and unchanged stock proof remain
required by [design P3/P4/P9](../../docs/design.md), with no execution-speed claim.

The recorded loop defect came from cleanup applied beyond the transformation’s actual scope. Inference: pass-local success and net counts were insufficient to detect changed pointer facts across the pipeline.

The reports explicitly leave the compilation regression causes unresolved. Unchanged support plugins and absence of the new form narrow attribution; they do not prove that the broader pipeline or compilation environment was unchanged in every relevant respect. Inferring a particular optimizer, race or stale object would go beyond this evidence. [MUL32 whole report](https://github.com/eunomia-bpf/ebpfos/blob/0163df21/archive/experiments/u-imports/BUSYBOX-MUL32.md), [INC32 whole report](https://github.com/eunomia-bpf/ebpfos/blob/9904142a/archive/experiments/u-imports/BUSYBOX-PERCPU-INC32.md), [nested-alternatives whole report](https://github.com/eunomia-bpf/ebpfos/blob/4be10083/archive/experiments/u-imports/SECTION-CONVENTIONS-NESTED-ALTERNATIVES.md).

The report attributes the unrelated changes to optimization of units outside the callback transformation's needed scope. The inspected final driver enables the extra stage only when constant-callback mode is requested and the inventory reports a copied callback or selected-root indirect call. That bounds which units receive it; the report does not retain the specific lost-function names or individual optimizer facts, so those details remain unknown. This earlier scoped repair must not be conflated with the unexplained October 3 failures below. [Whole October 2 report](https://github.com/eunomia-bpf/ebpfos/blob/f0f03ab54963bff31c44119721d7e46eb4a6a911/experiments/m2-busybox-set/constant-callbacks.md), [actual scoped driver change](https://github.com/eunomia-bpf/ebpfos/commit/f0f03ab54963bff31c44119721d7e46eb4a6a911).

The two-function matched comparison isolates enabling the section pipeline as the cause of those two emission losses in that measured recipe. The retained record does not isolate an individual instruction rewrite or backend defect. Later feature selection changed which roots could compile, so net totals hid exchanged successes. This has stronger attribution than the separate unexplained October 3 losses recorded above, and neither diagnosis should be substituted for the other. [Whole matched section record](https://github.com/eunomia-bpf/ebpfos/blob/be605af82a13f2d7e7aeee9fdcf8d83cb874519e/experiments/m2-busybox-set/STATUS.md), [later feature-aware record](https://github.com/eunomia-bpf/ebpfos/blob/46f683172b1855625859a7f240a821516be6a955/experiments/m2-busybox-set/STATUS.md).

## Options and trade-offs

Adding more rules may raise totals quickly but compounds uncertainty about losses. Restoring affected bodies first costs time up front and stabilizes the baseline. Restricting cleanup to actual transformed loops preserves original scalar facts; increasing verifier limits would hide the problem and is forbidden. Compare the same source and stock image, then test source behavior; no regression recovery alone is a performance claim.

Reporting per-function gains and losses exposes the regression even when the net count rises or stock admissions stay level. Replaying the named lost roots with frozen actual inputs costs focused compiler work and can locate the first divergence; net totals or first-form counts alone cannot. Disabling a whole new rule may recover a baseline but need not repair an unrelated failure. Source fidelity and stock verification still require the emitted body and complete closure; these synthetic loads measured no source execution or runtime speed. [MUL32 whole report](https://github.com/eunomia-bpf/ebpfos/blob/0163df21/archive/experiments/u-imports/BUSYBOX-MUL32.md), [INC32 whole report](https://github.com/eunomia-bpf/ebpfos/blob/9904142a/archive/experiments/u-imports/BUSYBOX-PERCPU-INC32.md), [nested-alternatives whole report](https://github.com/eunomia-bpf/ebpfos/blob/4be10083/archive/experiments/u-imports/SECTION-CONVENTIONS-NESTED-ALTERNATIVES.md).

Running whole-unit specialization everywhere is simple and may discover more constant calls, but its unrelated code changes also move stock proof shapes and obscure attribution. Restricting the extra stage to units with the relevant source edges costs an inventory count and a compiler scheduling choice; it retained the observed +11 emitted/+2 admitted without those losses. Turning off specialization avoids that perturbation but leaves constant callback targets as unsupported indirect calls in the measured example. Today a C++ LLVM compiler can use source-proven targets with explicit transformation scope; this preserves Linux callback behavior and stock obligations at compiler-analysis effort. The historical Python driver is orchestration evidence for the defect and repair, not a supported product generator. No execution-speed comparison was made. [Whole October 2 report](https://github.com/eunomia-bpf/ebpfos/blob/f0f03ab54963bff31c44119721d7e46eb4a6a911/experiments/m2-busybox-set/constant-callbacks.md), [actual scoped driver change](https://github.com/eunomia-bpf/ebpfos/commit/f0f03ab54963bff31c44119721d7e46eb4a6a911). [Current compilation design](../../docs/design.md).

Leaving the historical section option off recovered the measured two objects but did not establish faithful compilation of configured alternatives or section metadata. Feature-aware lowering preserves the actual configured machine path at greater compiler/MC effort, while retained gains and losses reveal which bodies remain unsupported. Comparing all root names and failure stages costs small report effort; treating equal totals as no regression loses that information. Today C++ lowering must implement the configured Linux effects and leave stock checks unchanged; ignoring section behavior or raising verifier limits would not repair source fidelity. These loads measured no original source execution or runtime performance. [Whole matched section record](https://github.com/eunomia-bpf/ebpfos/blob/be605af82a13f2d7e7aeee9fdcf8d83cb874519e/experiments/m2-busybox-set/STATUS.md), [later feature-aware record](https://github.com/eunomia-bpf/ebpfos/blob/46f683172b1855625859a7f240a821516be6a955/experiments/m2-busybox-set/STATUS.md). [Design Compilation and Measurement](../../docs/design.md).

Inference from these two [completed comparisons](../history/wk-runs/wk-20261010T222602Z.md):
retaining the compilation, own-body and closure lost sets separately costs
saved-row analysis but catches different failures hidden by net totals.
Investigating the same-L1 lost bodies first can locate a changed compiler
fact; blaming the stricter verifier from the headline cannot explain a
body that no longer compiles. Returning to an older image may recover counts
while changing the measured contracts. Repair requires faithful generic
lowering under [Design P3/P4/P9](../../docs/design.md#required-properties);
no source execution, runtime benefit or causal repair is established here.

## Decision and rule location

[Implementation lane rules](../history/2026-10-25-implementation-before-organization.md) says owners fix regressions before new rules. [Design P4](../../docs/design.md) requires semantic fidelity; the [WK archive](../history/2026-10-10-wk-whole-kernel-rounds.md) records gained/lost functions.

The historical reports retained the raw losses and withheld causal attribution; those earlier diagnoses remain unestablished. [Implementation lane rules](../history/2026-10-25-implementation-before-organization.md) now requires fixing regressions before adding rules, while [AGENTS.md](../../AGENTS.md) owns honest failures and [Design P4/P9](../../docs/design.md) owns faithful whole-image compilation. [MUL32 whole report](https://github.com/eunomia-bpf/ebpfos/blob/0163df21/archive/experiments/u-imports/BUSYBOX-MUL32.md), [INC32 whole report](https://github.com/eunomia-bpf/ebpfos/blob/9904142a/archive/experiments/u-imports/BUSYBOX-PERCPU-INC32.md), [nested-alternatives whole report](https://github.com/eunomia-bpf/ebpfos/blob/4be10083/archive/experiments/u-imports/SECTION-CONVENTIONS-NESTED-ALTERNATIVES.md).

The historical driver applied callback specialization only in the recorded relevant units; the matched final run had no losses. [Implementation lane rules](../history/2026-10-25-implementation-before-organization.md) owns regression repair before new rules, and [Design P2–P4/P9](../../docs/design.md) owns source-faithful C++ compilation and whole-image stock accounting. The observed October 2 scope regression was repaired; complete current callback/effect closure remains **open**. [Whole October 2 report](https://github.com/eunomia-bpf/ebpfos/blob/f0f03ab54963bff31c44119721d7e46eb4a6a911/experiments/m2-busybox-set/constant-callbacks.md), [actual scoped driver change](https://github.com/eunomia-bpf/ebpfos/commit/f0f03ab54963bff31c44119721d7e46eb4a6a911).

The recorded two-function comparison kept section lowering opt-in, followed by a feature-aware round with explicit named gains and losses. [Implementation lane rules](../history/2026-10-25-implementation-before-organization.md) owns regression repair before new rules; [Design P2–P4/P9](../../docs/design.md) owns configured source fidelity and whole-image stock accounting. The earlier two emission losses were isolated and later restored in that scope; faithful current section/closure compilation remains **open**. [Whole matched section record](https://github.com/eunomia-bpf/ebpfos/blob/be605af82a13f2d7e7aeee9fdcf8d83cb874519e/experiments/m2-busybox-set/STATUS.md), [later feature-aware record](https://github.com/eunomia-bpf/ebpfos/blob/46f683172b1855625859a7f240a821516be6a955/experiments/m2-busybox-set/STATUS.md).

## Notice it early

The [matching-L1 remote replay/CSV](../archive/experiments/u-imports/remote-regressions-matching-L1-20261011.md)
repeats only the two outstanding U bodies using actual frozen WK `175901Z`
units and the matching pre-load authority transport. Both fresh KVM loads
retain their exact scalar-delta rejections (98/99 processed instructions).
An image/library refresh did not repair the producer obligation; neither
index bounds nor field authority proves a live remote destination.

Inspect the lost-function set, not just the net total. Replay old and new passes on frozen input and find the first changed IR fact or verifier diagnostic.

Compare the named lost bodies and their actual form inventories, not just the rule’s target count. Preserve controls that emitted a body even if that body later rejected, and keep code-generation losses distinct from admission losses. [MUL32 whole report](https://github.com/eunomia-bpf/ebpfos/blob/0163df21/archive/experiments/u-imports/BUSYBOX-MUL32.md), [INC32 whole report](https://github.com/eunomia-bpf/ebpfos/blob/9904142a/archive/experiments/u-imports/BUSYBOX-PERCPU-INC32.md), [nested-alternatives whole report](https://github.com/eunomia-bpf/ebpfos/blob/4be10083/archive/experiments/u-imports/SECTION-CONVENTIONS-NESTED-ALTERNATIVES.md).

Compare every root's admission outcome before and after a newly inserted optimization, including units with no source edge that needs the transformation. Keep the baseline lost set beside the gained set and inspect whether the extra stage actually ran. A net gain of one in the first October 2 run hid three losses; the final scoped run supplies the relevant bounded repair evidence. [Whole October 2 report](https://github.com/eunomia-bpf/ebpfos/blob/f0f03ab54963bff31c44119721d7e46eb4a6a911/experiments/m2-busybox-set/constant-callbacks.md), [actual scoped driver change](https://github.com/eunomia-bpf/ebpfos/commit/f0f03ab54963bff31c44119721d7e46eb4a6a911).

Hold the compiler, source image and selected functions fixed while changing one section option. Retain objects from the control even if they later reject, then compare the exact emitted-root sets when totals match. The 260-object feature round exchanged three recovered bodies for three lost ones. [Whole matched section record](https://github.com/eunomia-bpf/ebpfos/blob/be605af82a13f2d7e7aeee9fdcf8d83cb874519e/experiments/m2-busybox-set/STATUS.md), [later feature-aware record](https://github.com/eunomia-bpf/ebpfos/blob/46f683172b1855625859a7f240a821516be6a955/experiments/m2-busybox-set/STATUS.md).

## Related lessons

[Actual image/BTF comparison scope](measurement-identity-drift.md) and
[unmeasured bodies versus verifier rejections](partial-stock-cohort-scope.md).

[loop scalar range](loop-scalar-range.md), [shared state extraction](shared-state-extraction.md), [duplicate image batches](../../docs/dev/lessons/duplicate-image-batches.md).

The [October15 complete first-stop comparison/CSVs](../history/wk-runs/wk-busybox-open-scope-20261015T003254Z-result/first-stop-analysis.md) distinguishes18 new admissions,127 later-phase stops without admission and145 earlier-phase/admission regressions, including15 lost admissions. Another60 class changes and52 position changes within a phase have unestablished direction: changed bytecode positions cannot establish progress. All1,012 pairs retain both causes, positions and failing subprograms; phase movement does not remove remaining body/closure obligations. Four focused and23 existing publisher controls pass.


## BusyBox190→187,October16

The [complete180014 comparison/CSVs](../history/wk-runs/wk-busybox-open-scope-20261016T180014Z-result/admission-losses.md) has1 own-body gain and4 losses despite unchanged928 compilations and18 closures. cputime_adjust,has_pid_permissions,irq_can_handle_pm and task_dump_owner all change both actual ELF and authority protocol and reject named pointer/type checks at18/21/117/35. Retain all4 exact current diagnostic inputs;704 unchanged verdict keys reuse and exactly223 changed keys recheck. The separately measured RT281/EV281 has_pid_permissions version does not replace this rejection or supply its missing proof. Report named losses before net change;no single-rule attribution or retroactive runtime loss is inferred.

The [October18 NULL-adapter repair](../../experiments/wk-whole-kernel/null-adapter-repair/analysis.md) identifies three lost scheduler admissions with intentional literal-NULL cpu_util calls. A retained scalar's closed-image bound caused the existing checked NULL adapter to be skipped;asserting non-NULL would be false. The generic projection transports the known scalar obligation unchanged and still refuses unknown/pointer annotations (32 host controls). Triage must inspect the executed argument producer before calling a NULL stop hint-able. The scoped replay also retains its initial host refusal:using the full native catalog tried to import the measured root's packet ABI;reuse the census per-root exclusion metadata instead. The paired KVM/cache replay recovers three admissions with zero losses;trust controls remain rejected. A fixed814-unverified checkpoint contains42 such executed-zero stops:their conditional hint ceiling falls328→286 without any verdict/PC change. The analysis distinguishes host preparation from actual KVM verdicts and linked evidence;three recovered names were already linked,so their repair adds no duplicate headline credit.

Reapplying the same producer classification to the [complete historical census](../history/wk-runs/wk-open-image-hint-triage-20261017/literal-null-readback.csv) finds142 actual-zero stops among6,732 unverified originals. Every proof replays,with0 verdict/PC changes;its conditional additional ceiling falls2,882→2,740. The historical prediction-interface and current published-interface scopes stay separate. A single NULL cause label cannot by itself establish that a non-NULL fact can be supplied.
