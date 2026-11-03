# Crossing failure causes with idiom sets hid the largest cluster

Grouping each failure by both its cause and the entire idiom set makes one common problem appear as many small unrelated clusters.

## What happened

On October 30, an all-source export stopped at `bpf_stream_stage_printk`
with `-EOPNOTSUPP`, alongside messages that native callees required a complete
memory contract. COMPILER initially treated those messages as the cause and
changed the contract guard. Its unchanged-guest control already loaded and
executed the trusted call successfully, with the same messages in its verifier
log. The guard change and the incorrect test assertion were removed before
publication. In [the CFG walk](../../kernel/kernel/bpf/cfg.c), a failed
`bpf_fetch_kfunc_arg_meta` lookup can leave a diagnostic without terminating
trusted preparation. The actual export failure was the variadic entry's fixed
tracing model; the existing shared native-prefix planner fixed that class.
Preserve the syscall result and executed control separately from nearby log
text. Raw controls remain in
`results/asm/trusted-native-before-kvm/trusted-native-memory/run/` and
`results/asm/trusted-native-after-kvm/trusted-native-memory/run/`; the original
export failure is in `results/rung1-minimal/full-source-ramfs-kvm/`. The initial
control's overall failure came from a wrong expectation about trusted registered
calls, not from the successful memory call. This supplies no contract-relaxation
or compiler-admission gain. IMAGE's variadic before/after controls are in
`results/rung1-minimal/native-prefix-before-kvm/` and
`results/rung1-minimal/native-prefix-after-kvm/`.

The [October 19 complete pipe cut](../../experiments/wk-whole-kernel/pipe-current-refresh/analysis.md) catches two dependency-reporting traps. Its saved `blocking_callees` includes transitive source reach beyond failed bodies; labeling that list as emitted load blockers produces 599 ranked names. The corrected observed-load ranking contains only `do_pipe2`, blocking two syscall wrappers, and preserves their original libbpf BTF failures. Separately, the shared dependency screen skipped every object containing exception metadata or a native-import section. Both wrappers contain event metadata **and** a genuine unresolved ordinary call. Inspect executable direct-call relocations within those objects; retain event-only obligations for closure and satisfy only actual declared native edges. Eleven host controls and a readback of all 40 compiled objects distinguish both cases without another KVM run or changing bytecode, own admission or closure counts. The initial observer and corrected screen evidence remain compressed under the cited raw run.

The [native argument register readback/CSV](../../experiments/v-verifier/NATIVE-ARGUMENT-REGISTERS-20261014.md) finds six producer states behind the same 70 scalar-only-pointee errors: scalar 30, bounded memory 20, stack 14, map value 3 and qualified untrusted memory 3. Read the actual argument state immediately before the rejected kfunc call. A nominal struct description cannot recover a pointer loaded as scalar from map storage, and a typed incoming-object contract does not describe a stack constructor. An unrelated atomic differential supplies no validation of these producer repairs; defer differential work until the group gains admissions. No new execution or admission gain follows from this saved-log audit. The [October 19 pipe recurrence](../../experiments/wk-whole-kernel/pipe-current-refresh/native-pointee-producers.csv) retains another six actual stops: three stack wait-queue entries, one stack varargs object, and scalar inputs to `fput`/`kfree`. Callees, argument registers and instruction positions remain a breakdown of one normalized class, with zero additional compiler/KVM calls.

The [stricter-image prepared batch/CSV](../history/wk-runs/wk-busybox-prepared-20261014T103220Z/analysis.md)
contains one `no_diagnostic` row whose actual tail says `callback function not
static` after instruction48 in `__hrtimer_setup`. The generic reader now
recognizes this terminal message and records the callback's checked BTF
linkage requirement as `global_linkage`, owned by V. A later instruction still
makes an earlier message nonterminal. All64 named-body/compilation flags and
ten admissions remain unchanged; 63 host controls pass, with no new KVM or
compiler invocation. The original triplet, earlier extracts and corrected
readback remain in that run's compressed `terminal-diagnostics/` directory.

The [October 14 scoped BusyBox terminal readback/CSV](../history/wk-runs/wk-busybox-open-scoped-20261014-result/analysis.md)
recurs with 86 `no_diagnostic` roots. Actual retained KVM tails contain 85
`arg#... pointer type ... must point to scalar, or struct with scalar`
refusals and one nonzero-count/non-NULL-buffer refusal; the whitelist missed
both. Match those terminal messages after the last instruction, retain named
load/subprogram evidence, and group the scalar-pointee requirement independently
of BTF record spelling. Earlier notes followed by later instructions remain
nonterminal. All admission/closure flags and 86 evidence positions agree;
no compiler or KVM replay occurred. The first observer also detects the
full-run refresher's `not_compiled` default applied to 6,272 metadata-only
dependencies. Excluding unattempted dependencies preserves their unchecked
state rather than inventing compilation failures. The original observer
refusal, prior extracts and corrected readback remain compressed under
`results/wk-busybox-open-scope-20261014/terminal-diagnostics/`.

The [October 14 whole-image compiler regression triage/CSV](../history/wk-runs/wk-20261014T025937Z-compiler-regressions.md)
finds eleven losses with `llvm::SplitEdge` under
`ebpfos::FiniteMemoryLoopIterators::lower`. Progress-log preambles split this
host compiler crash into eight apparent causes and sometimes assigned V.
The observed stack now defines one U cause, retaining every full named
diagnostic and earlier semantic-error precedence. Fourteen reporting controls
pass. Six lost bodies had prior complete admission; new KVM/closure verdicts
remain pending. Raw compiler outputs and the eleven-stack readback are under
`results/wk-20261014T025937Z/`; no compiler or verifier repair is claimed.
The same [projection readback](../history/wk-runs/wk-20261014T025937Z-compiler-regressions-projection.csv)
first fed `compiler_diagnostic` back to the raw-log classifier. Assembly
diagnostic detail can already be normalized, so that comparison produced
184 differences across 47 keys and stopped before writing a table. Re-reading
the actual compressed stage logs changes only the eleven crash rows/eight
old preamble keys. Preserve the distinction between raw log input, retained
diagnostic detail and normalized cause; they are different schema fields.
The subsequent [landed-U recovery readback](../history/wk-runs/wk-20261014T025937Z-compiler-regressions.md#landed-u-repair-awaiting-containing-full-run)
also stops before extract output after requesting an assumed
`busybox_source_functions_blocked` field. The retained reach CSV actually
uses `busybox_source_roots`; reading that column preserves the one recorded
BusyBox source reach. All eleven focused compiler recoveries remain host
evidence, with new KVM admission and closure pending. Raw initial observer,
refusal and corrected checks are retained beside the active run's evidence.

The [October 14 open-boundary compilation checkpoint/CSVs](../history/wk-runs/wk-busybox-open-scoped-20261014-compilation.md)
finds 105 original BusyBox roots refused for the same source/BTF prototype
mismatch across 55 named callees. The normalizer retained bare native-set
callee names, splitting this common cause just as the callback addresses
below had done. One normalized ABI cause now retains all named diagnostics
as breakdown; thirteen reporting controls pass. The 757 compiled and 255
uncompiled roots remain unchanged, and caller KVM admission is still pending.
Raw compiler rows and controls are compressed under
`results/wk-busybox-open-scope-20261014/`; reporting movement supplies no
compiler, verifier or closure gain.

The [October 13 compiler-context readback/CSVs](../history/wk-runs/wk-20261013T084455Z-compile-context.md)
finds native callback symbols embedded in the cause key and a debug-emitter
crash grouped by LLVM's generic bug-report preamble. Normalize native address
materialization by the cause alone, retaining each symbol in diagnostics.
An observed DWARF-finalization stack is a host compiler crash, not an opcode
refusal or verifier rejection. Forty-nine host controls preserve the full
crash diagnostic and semantic-error precedence; compilation/verdict counts
are unchanged by this reporting repair.

The [completed `145603Z` named delta/CSV](../history/wk-runs/wk-20261011T145603Z-completed-name-delta.md)
retains an observer mistake: passing the successful label “own-body admitted”
to the failure-owner classifier assigned SC to three admissions. The original
source/rows/CSV remain compressed as `*.initial.gz`; the corrected projection
leaves successful ownership empty and reports the preceding V nonnull-ABI
barrier separately. All gradient counts and names match. Failure ownership
does not assign causal credit for an admission, especially across ten changed
compiler artifacts and a changed verifier context. Its full cause-only ranking
still partitions all 17,987 nonadmitted originals with idioms only as breakdown.
The following extract check catches an omitted zero-opcode row: saved full
clusters contain observed causes, while the page renderer inserts that required
zero row. The final CSV retains it explicitly; the preceding table and expected
failure remain compressed. A display-only zero row changes no verdict or
partition count.

The [October 14 scoped CSV correction/CSV](../history/wk-runs/wk-required-cause-csv-20261014.md)
repeats that omission in the separate scoped writers: both the current root
checkpoint and preceding completed result lack two required zero rows while
the page displays them. Reusing the page's category helper with a full-length
limit retains every observed cause and owner count. The initial root-writer
control fails; all35 scoped-consumer tests pass after the fix. Saved-table
readback adds only the two zero rows to each CSV; the root/function tables
and all compilation/admission/closure flags stay unchanged. No KVM replay
or new admission is claimed.

The [completed `175901Z` named delta/CSV](../history/wk-runs/wk-20261011T175901Z-completed-name-delta.md)
retains another display/record distinction: saved normalized keys start with
`assembly:`, while the one-page renderer displays `inline assembly:`. An
extract check mistakenly required the displayed prefix in the raw table and
failed after the full KVM audit had passed. The actual failed host recipe and
output remain as `verify-control.py.initial.gz` and `verify-initial.log.gz`
under `results/wk-20261011T175901Z/completed-name-delta/`. Correcting only that
check preserves the cause-only 17,953-function partition and all verdicts;
the passing check also retains the mandatory separate zero-opcode row.
Compare raw normalized keys with the raw schema, and displayed labels with
the page; a reporting spelling cannot establish a compiler or verifier gain.

[45aaf968](https://github.com/eunomia-bpf/ebpfos/commit/45aaf968) fixes cause-first ranking; the starting lessons records roughly 4,800 unlifted-inline-assembly functions obscured by crossed sets. The [WK archive](../history/2026-10-10-wk-whole-kernel-rounds.md) preserves normalized causes, raw diagnostic breakdowns and candidate idioms separately. [Idiom census history](../history/m2-busybox-native-route-measurements.md) documents candidate/first-failure disagreements.

The distinct October 10 [raw-row enrichment failure](report-enrichment-after-load.md) stopped checkpoint reporting after guest loads; recovery retained those load verdicts without repeating KVM.

The separate [cached binding-report lesson](cached-source-binding-reports.md) records missing source target-set evidence and its host recipe/output repair. Both reporting defects differ from crossing a common failure cause with candidate idiom sets.

The 2026-10-10 [181917 compilation checkpoint/CSV](../history/wk-runs/wk-20261010T181917Z-compiler-checkpoint.md),
published in [f8dff0d0](https://github.com/eunomia-bpf/ebpfos/commit/f8dff0d0b),
shows another reason to retain cause, phase and graph separately. Four original
bodies move from DF lifting to linked scalar C register-ABI failures; originals
compiled remain 13,964 with zero gains/losses. Newly exposed source graph edges
raise `memremap` reach from 15 to 8,974 compiled original roots. Independent
reverse traversals agree, but this is overlapping source reach, not newly
executed functions or verifier gains. The checkpoint retains 14 changed blocker
records and overlapping uncompiled/binding/indirect stops. Inference: a larger
source graph can make a barrier appear worse while improving the completeness
of the dependency report; ranking movement alone cannot price or credit a fix.
Keep exact named source edges and terminal compiler rows alongside normalized
causes before choosing the next idiom. This costs graph/report work without
changing Linux execution or stock verifier semantics, and serves
[design measurement](../design.md#measurement-and-testing).

The [October 11 complete compiler movements/CSV](../history/wk-runs/wk-20261011T052645Z-compiler-migrations.md)
keep another first-failure distinction: the typed CPU/context cluster falls
by 573 originals (2,198→1,625), but only 442 of those bodies compile; 131
still fail at another first cause. Across all originals, 451 gain compilation,
zero lose it, and 408 still fail with a changed normalized first cause. A
changed cause can also reflect diagnostic wording rather than a later stage.
The complete partition and every changed name are retained, without crossing
idiom sets or crediting cluster shrinkage as admission. The descriptor
image/BTF and several compiler artifacts changed; this saved-output observer
makes zero compiler/KVM calls. Raw:
`results/wk-20261011T052645Z/compiler-migrations/`.

The [later ready-gain diagnostic readback/CSV](../history/wk-runs/wk-ready-gains-20261011T073540Z.md)
finds a recursive self-call in `FSE_readNCount_bmi2` before ZSTD's body is
checked. The parser missed `recursive call` and took trailing zero-work
statistics as a verifier-limit cause. Matching the generic actual diagnostic
corrects that one saved row to call structure, with no new load or admission
change; 33 triplets and 35 named checks remain audited. Failed initial
precondition and load-versus-own-field assertions are retained; corrected
174-test host coverage keeps the unchecked body separate from the load stop.
Recursive-call keys discard caller/callee names; raw breakdowns retain them,
so one cause cannot split by encoded function identity.
Recognizing a diagnostic cannot supply a callee's proof or isolated rule gain.
Raw: `results/wk-ready-gains-20261011T073540Z/`.

The [linked-preparation cause control/CSV](../history/wk-runs/wk-linked-preparation-causes-20261011.md)
finds the same split across compiler phases: five segmented opcode spellings
hide one typed CPU/context storage barrier. Raw-log enrichment now applies
the independent compiler normalizer to 151 saved preparation stops: five
storage rows become one 130-function cause; the 21 nonnull ABI failures stay
separate. Actual terminal phases, diagnostics and unchecked own-body flags
remain. Legacy rows retain their old partition until enriched, keeping the
in-flight reporter compatible with a fresh-process audit; reporting refreshes
after worker joins at the replay boundary. All 192 host tests pass; no new
compiler/KVM call, admission, closure gain or full incremental timing follows.
Raw: `results/wk-20261011T081925Z/linked-cause-control/`.

## Root cause

The [October16 completed BusyBox reporting refresh/CSV](../history/wk-runs/wk-busybox-open-scope-20261016T025403Z-result/reporting-refresh.md)
recurs in a waiting scoped publisher: its imported classifier predates the
owner repair and assigns367 missing-frame-input and91 real-storage failures
to V. Refresh the pure reporter at publication, assigning WK/U, and apply the
existing recorded-graph dependency join to the scoped table and both first-stop
arms. That join recovers127 dependency-not-compiled labels from unresolved
symbols, including compiled first externs with missing transitive bodies.
All1,012 measured flags and533 load receipts stay unchanged (538/100/18).
The initial tables and failures remain compressed;31 publisher/four first-stop
controls pass. This extends the earlier warm-reporter/helper adoption records,
without restarting compilation or adding verifier evidence.

The [completed October 11 descriptor/compiler delta and CSV](../history/wk-runs/wk-20261011T081925Z-full-delta.md)
repeat the trailing-statistics trap with an allowed-call registration error.
Four previously admitted bodies still compile but their actual KVM loads stop
before body checking: `kfunc btf_id 28090 is not registered as a KOperation`.
This exact image's BTF resolves the ID to `bpf_ebpfos_kop_locked_or8`; presence
does not establish registration. The old parser skipped the explicit failure
and reported the zero-instruction footer as a verifier limit. A generic
diagnostic match reparses saved triplets and keeps registration separate from
budgets and body rejections. The full independent audit and 195 host tests
retain unchanged admission/closure totals. Raw before/after tables, lost-load
triplets and the observer are in `results/wk-20261011T081925Z/full-delta/`.
No additional compilation, KVM load, source execution or causal kernel fix is
claimed; image/BTF and seven compiler artifacts changed in the full comparison.
The first comparison helper itself failed after that audit by requesting a
failure cause for an admitted row; retained traceback and the corrected
continuation distinguish that reporting error from measured source failures.
Reparsing after cache completion also read the later publication/retention
clock into the before-report field. Keeping the original phase snapshot fixes
that scope error; raw `timing-scope-correction.json.gz` records both clocks.

The [completed frozen replay readback/CSV](../history/wk-runs/wk-20261011T111520Z-readback.md)
recurs because the controller began before that parser repair: reloading the
reporter retained its already imported older run parser. Fresh-process saved
logs correct the same 19 registration diagnostics. The first comparison helper
inspected own-body `verifier_class` (`load_entry`) instead of
`load_verifier_class` and stopped after report writes. Its retained-table
continuation verifies exactly 19 load-diagnostic changes, all 20,965 original
and 431 auxiliary admission/closure flags unchanged, and unchanged blocking
ranks and phase clock. The full independent raw audit passes. Raw
`results/wk-20261011T111520Z/registration-reparse/` retains both reports,
the failed recipe/traceback and completed readback. This correction adds no
compiler/KVM call and is outside the original 31.40-minute replay clock.

The October 11 [SC ranked-source check and CSV](../../experiments/sc-static-calls/CORE-FIELD-PREREQUISITES-20261011.md)
found every absent body attributed to SC even when WK retained its assembly
failure. `__switch_to_asm` blocked 10,588 compiled closures with an unbound
incoming RSP register, not an unresolved target set. The report now joins the
saved ABI/decode/lifting stage and its actual diagnostic. Three saved roots
retain all 2,411 dependency counts, examples and order; six owners change.
Fifty-eight host controls pass. Raw
`results/sc-core-field-prerequisites-20261011.tar.gz` retains this readback;
no new compiler/verifier round or admission gain occurred. Stage evidence
also prevents a lifting message mentioning its caller ABI from being assigned
as an ABI-stage failure. Keep the missing dependency and its own recorded
failure together before assigning a lane.

The October 11 [completed L1 delta and CSV](../history/wk-runs/wk-l1-delta-20261011T003008Z.md)
exposes a display recurrence: the full `222602` failure partition contains no
unimplemented-opcode failures, so selecting only existing mandatory categories
removed the user's required opcode row entirely. The page and small CSV now
show a zero-count opcode row while leaving the complete observed partition
unchanged. Six focused host tests preserve normalized rank, low-frequency
mandatory causes and resolved zero categories; the whole suite passes 128
host tests, including orchestration mocks. This presentation change claims no
new compiler or verifier success. The same readback separates all 29 newly
uncompiled bodies into 16 indirect-call type errors, nine CPU/context bindings
and four TRAP lowerings, rather than attributing their net count to one rule.

The [repaired-image compiler delta and CSV](../history/wk-runs/wk-20261011T145603Z-compiler-delta.md) repeat the distinction between first-barrier shrinkage and successful emission. Across the same 20,965 original names, CPU/context failures fall 497→117 (380 removed), but only 377 gain compilation. Saved before/after rows show the other three still fail: `__do_trace_devres_log` at argument ABI, `do_task_dead` at TRAP and `msr_update_perf` at WRMSR recovery. Those causes each rise by one; all other counts are unchanged. The complete first-failure partition reconciles 3,717→3,340 total failures without labeling later stops as compiler losses or admissions. Raw: `results/wk-20261011T145603Z/compiler-delta/{cause-migrations.json.gz,remaining-migrations.json.gz,cause-migrations-control.py.gz}`. This is a host readback of completed compiler outcomes; KVM admission and closure remain pending, and multiple compiler/image artifacts changed.

The [matching-library compiler checkpoint/CSV](../history/wk-runs/wk-20261011T175901Z-compiler-delta.md) repeats this first-barrier trap: CPU/context failures shrink 117→102 (15), while exactly 13 original bodies gain emission and none loses it. `__const_udelay` moves to MUL32r semantics and `hlt_play_dead` to VERWm memory lowering; their normalized rows each rise by one, every other count stays fixed, and total original compiler failures fall 3,340→3,327. All 3,403 original-plus-auxiliary failed logs match their recorded stage, cause and diagnostic. Twelve gains still reach uncompiled source bodies; the one complete recorded source graph is not an admission or closure verdict. Raw: `results/wk-20261011T175901Z/compiler-delta/{readback.json.gz,changed-originals.json.gz,control.py.gz}`. The same canonical IR/source BTF but changed compiler/image artifacts supports a descriptive delta, without isolated rule credit or new KVM admission.

Inference: a source pattern annotation was used as part of the causal key although the actual first failure already identified a common compiler barrier.

The [explicit L1 store diagnostic repair/CSV](../history/wk-runs/wk-20261011T145603Z-pointer-store-diagnostics.md) finds a second way to hide a cause: WK's terminal-message whitelist omitted `pointer store:`. Two actual retained U logs at instructions 48 and 9 therefore became store-without-diagnostic rows despite explicit missing-field-authority errors. Recognizing the prefix preserves exact errors; `field_authority` becomes a distinct U-owned normalized cause. A completed reporter must also refresh its pure diagnostic API: reloading the report alone leaves an older imported runner parser. Four new host controls exercise explicit messages, prior warnings and stateless refresh without changing cache/frozen snapshot state; 217 total host controls pass. Compressed original logs, before/after sources and the expected failing controls remain under `results/wk-20261011T145603Z/pointer-store-diagnostics/`. This is retained-log reporting, not a new verifier run or admission gain; [live module state](python-main-module-state.md) explains the imported-state boundary.

The [completed C6 cohort readback/CSV](../history/wk-runs/wk-20261011T115921Z-store-diagnostic-readback.md) measures this recurrence across all 110 originals previously labeled silent stores: actual named evidence in 263 retained KVM archives recovers 82 unwritable destinations and 26 missing-field-authority errors, leaving two still classified silent by that parser. All 110 rejection identities and instruction positions agree; compiled/own-body admitted/closure-complete remain 17,248/2,975/2,753. A failure label must be reparsed from the recorded evidence load and subprogram, which can differ from the root's own load, rather than inferred from an instruction alone. The compressed overlay preserves the original report and ranks normalized causes without changing the admission partition; no compiler/KVM call or new verifier success follows. Raw: `results/wk-20261011T115921Z/store-diagnostic-readback/`.

The [alignment follow-up/CSV](../history/wk-runs/wk-20261011T115921Z-store-alignment-diagnostics.md) corrects those last two labels: both actual tails contain explicit `misaligned access` errors omitted by the same whitelist, at 64-bit atomic exchange instruction 19 and 32-bit atomic fetch-add instruction 12. Their logs are only 3,359/3,685 bytes, with actual `-13` returns; neither is saturated. The parser must recognize the diagnostic, rather than interpreting an atomic store opcode as a silent stop. Two new regressions fail before repair; six focused/219 total host tests pass after it. All 110 actual named checks are reparsed, with unchanged rejection/instruction identities and admission/closure totals; the two sizes normalize to one `memory_alignment` cause, leaving zero silent stores in this cohort. Compressed sources, logs and full corrected cause/name tables remain under `results/wk-20261011T115921Z/store-alignment-diagnostics/`. No new compiler/KVM call or verifier-semantic change follows.

The [matching-L1 regression checkpoint/CSV](../history/wk-runs/wk-20261011T175901Z-regression-checkpoint.md)
retains a host selector that called the failure-only `cause` formatter on a
previously admitted row. Its absent failure stage caused a `TypeError` before
any guest; the saved recipe and failure reproducer are under
`results/wk-20261011T175901Z/regression-checkpoint/`. The corrected selector
records no failure cause for admissions and clusters only nonadmitted rows.
The subsequent four actual KVM loads retain one admission/closure and three
named rejections, without admission gains or losses. Zero mandatory display
rows remain distinct from the three observed normalized failure causes.

## Options and trade-offs

The [235356 named-context readback/CSV](../history/wk-runs/wk-20261011T235356Z-named-context-delta.md) catches another schema/display fallback: full per-function rows lack a saved `normalized_cause` field, so a first projection labels previous verifier failures only “compiled.” The corrected compact reader uses the existing failure formatter and labels `trace_total_entries` as already own-body admitted with blocked closure. It preserves all 7/13/6 gains and zero losses; initial source, output and extract remain compressed. The separate missing optional `function-delta.json.gz` read is retained too; cross-image comparisons live in `summary.input_transition`. Neither observer starts a compiler or guest.

The [October 12 hub load-stop readback/CSV](../history/wk-runs/wk-20261011T235356Z-hub-load-stop-readback.md) finds a display recurrence: the nofault hub board kept only the normalized unresolved-symbol category, hiding the actual missing `init_top_pgt` BTF extern. The retained KVM load returns −2 at libbpf open, before any own-body check. The board now displays that actual message while cause rankings remain normalized; fixed-six totals stay 2/0/0. Actual triplet readback and twelve host checks make zero compiler/KVM calls. Keep concrete diagnostics beside broad categories when routing a named blocker.

Crossed sets support exploratory breakdowns but explode category count and obscure expected gain. Cause-first ranking is cheap, stable and directs effort at a generic compiler rule; retaining idiom breakdowns preserves source context without claiming causal proof. Over-normalizing can merge distinct causes, so original messages remain necessary. No runtime performance changes follow from report regrouping; the fit is P9’s failure-cluster loop.

## Decision and rule location

[Implementation Current phase](../history/2026-10-25-implementation-before-organization.md) ranks largest clusters; [WK report protocol](../history/2026-10-10-wk-whole-kernel-rounds.md) defines normalized causes.

## Notice it early

Compare the count of a normalized error with its split rows. If one cause dominates only after summing many idiom combinations, fix the report first.

The [October 13 loss-routing readback/CSV](../history/wk-runs/wk-20261013T140427Z-loss-routing.md)
finds that `dependency not compiled` fell through the owner formatter to V,
misrouting 18 losses whose callers had no own-body verdict. Route this cause
to the callee lanes, retaining a concrete observed extern and its compiler
failure separately when available. Nineteen reporting controls pass; all
36 own-body and 23 closure loss flags stay unchanged. This corrects triage,
not admission or causal commit attribution.

## Related lessons

[zero gain probes](zero-gain-probes.md), [idiom census before patches](idiom-census-before-patches.md), [barrier dependency closure](barrier-dependency-closure.md).

The [mandatory-cluster display control/CSV](../history/wk-runs/wk-20261012T115821Z-mandatory-cluster-display.md) finds a second-stage display loss: the full reporter selects mandatory dependency and inline-assembly zero rows, but the hub-board compactor drops them below its ninth-row cutoff while preserving only opcode. Preserve all three mandatory categories in the original cause-only order through compaction, with unchanged counts and owners. The actual report-selector counterexample reproduces the omission; 42 host controls and positive rendering preserve the rows without changing failure partitions or adding a KVM claim.

The same [mandatory-cluster publication record/CSV](../history/wk-runs/wk-20261012T115821Z-mandatory-cluster-display.md) also reproduces stale helper adoption in a warm reporting process: reloading the parent reporter leaves its earlier imported hub compactor intact. Refresh the stateless hub helper at final publication alongside the existing retention/evidence refresh. The actual publication fixture emits a stale page before repair; 50 host controls pass afterwards and preserve mandatory zero rows. This repairs reporting adoption without restarting the batch or changing any measured verdict.

The [October 14 SC root-group readback/CSV](../../experiments/sc-static-calls/OPEN-SYMBOL-GROUP-20261014.md)
finds 121 summed reason groups for 117 roots because different sites in a
root carry different reasons. Union the site's obligations for each root,
then rank one primary group per root while retaining every site's reasons.
The resulting groups are 102 unknown-writer, 12 missing-prototype and three
parameter-flow roots; overlapping source reach remains a separate count.
Also keep an instruction position out of a group-size column. This repairs
the worklist, not compiler output or admission. Compressed readback evidence:
`results/sc-open-symbols-20261014/cause-grouping-readback.json.gz`.

The [scoped uncompiled-callee ranking/CSV](../history/wk-runs/wk-busybox-open-scope-20261014T093522Z-result/blocker-frontier.md)
separates 6,420 actual uncompiled functions from the broader closure ranking.
The broad leader, `do_no_restart_syscall`, reaches 380 unclosed roots but
compiled and has no named own-body check; it is neither an uncompiled callee
nor an observed rejection. Preserve a failed body's cause/owner separately
from its indirect source-edge obligation: `__ebpfos_callback_43` reaches
185 roots, with a V pointer-exchange/storage refusal and a separate SC source
edge. Nine host controls pass; extraction rereads saved data without changing
any admission flag or launching KVM. Compressed readback and controls are in
`results/wk-busybox-open-scope-20261014T093522Z/blocker-frontier/`.

The [V scalar-result check/CSV](../../experiments/v-verifier/NATIVE-SCALAR-RESULTS-20261014.md) initially inherits an older 27-root selector while its new input extraction contains 81 roots. The first diagnostic compilation is excluded; the corrected complete group is checked in KVM. `results/v-native-scalar-results-20261014/checks.tar.gz` retains `scope-first.py`, its 27 records and the final manifest assertion. Check selected names against the cause manifest before measuring.

The [October 14 native-owner reconciliation/CSVs](../history/wk-runs/wk-native-binding-owner-reconciliation-20261014.md)
finds that stage-based defaults leave 167 native binding and 63 source/image
ABI stops with SC/V after P takes those groups. Assign the explicit causes
to P before broad ABI/type fallbacks. Indirect sets and callable values stay
SC; pointer proofs and general BPF argument lowering stay V. Fifteen host
controls pass; the retained verdict flags and normalized cause rank are
unchanged. An owner reassignment is not admission progress.

The [October15 read-slice handoff/CSV](../history/wk-runs/wk-read-slices-handoff-20261015.md) repeats the schema-assumption trap: filtering a guessed `walk_regression` kind keeps65 rows instead of the actual65 scalar rows plus two `regression` rows. The67-row assertion stops before queue mutation; reading the real labels and checking the two walk names preserves all three focused gains and zero losses. The failed reproduction and corrected readback are compressed under `results/wk-busybox-open-scope-20261015T003254Z/next-read-slices/`; no compiler/KVM rerun or verdict change follows.

The [October15 bulk native metadata handoff/CSV](../history/wk-runs/wk-pointer-publication-handoff-20261015.md) exposes another host readback trap: constructing the opposite metadata set inside every row comparison made a 5,577-entry/5,801-mapping diagnostic quadratic. The parser had already succeeded; its comparison was stopped before changing the queue. Construct each side's keyed set once, then difference them: exactly four entries/mappings redirect and all 69 contracts match. The initial command and corrected delta remain compressed under `results/wk-busybox-open-scope-20261015T003254Z/next-abi-bulk/`. This changes diagnostic cost, not compiler output or verdicts.

The [October15 module-readiness census/CSVs](../history/wk-runs/wk-module-readiness-20261015/analysis.md) initially churned entry/boundary CSV order on a repeated readback because Python sets supplied traversal order. The retained comparison proves the380 entry and371 boundary records have identical multisets; sorting function, boundary and caller-edge keys stabilizes their output without changing counts or admission. Before/after order evidence is compressed in `results/wk-module-readiness-20261015/csv-order-readback.json.gz`.

The [October15 scheduler completion readback/CSV](../history/wk-runs/wk-sched-compiler-refresh-20261015T074803Z/completion.md) repeats the terminal-diagnostic whitelist trap: two unsaturated logs end with `write into map forbidden` at `vsnprintf` (instructions49/64), but the parser omitted “forbidden” and reported no diagnostic. Recognize the actual terminating phrase as memory write authority; the earlier optional BTF note remains nonterminal. Sixty-nine batch controls pass, including continued-analysis controls. Retained-log refresh preserves every admission flag and instruction and adds zero compiler/KVM calls. Exact raw archives, parser snapshot and test output remain under the cited run.

The [complete145 BusyBox follow-up/controls](../history/wk-runs/wk-busybox-open-scope-20261015T085237Z.md) applies the same warm-observer adoption lesson to the running scoped publisher: adding a join to its on-disk helper does not update the function already imported by the waiting process. Reload only the reporting observer, retaining the active compiler and its frozen identities. The completed145-name control reproduces 9 advances,133 unchanged and3 unestablished changes; omission refuses a partial full-cohort report. Source snapshots, observer receipt and36 host controls remain under the cited run; there is no fresh verdict or execution credit.

The [161029Z scheduler readback/CSVs](../history/wk-runs/wk-sched-compiler-refresh-20261015T161029Z/completion.md) finds90 source-call type mismatches and25 ABI mismatches split across50 named provider diagnostics. Normalize provider names in both live and restored preparation causes, keep type and ABI mechanisms distinct, and retain every named diagnostic as breakdown. The previous comparison labels are normalized too, avoiding invented first-stop movement. Seventeen cause and six module reporting controls pass; saved-result replay changes no admission, closure, compiler or KVM result.

The [October15 source-kind census/CSV](../history/wk-runs/wk-reporting-scope-recovery-20261015T2119Z.md) finds43 admitted generated probe stubs classified as scheduler implementation. Linux’s trace headers also generate dispatch, perf and formatting families. A separate tracing-instrumentation category leaves the completed cut at148 logic/43 stubs/2 boot wrappers and preserves all four actual logic gains. It also splits RT’s103 active bindings into61 logic/42 stubs, while all six observed functions are logic. Shared classifications apply to both publishers; the frozen in-flight module observer receives a report-only refresh after exit. Failure classes remain ranked by normalized cause alone, and no verifier flag changes.

The [October15 compact first-stop readback/CSV](../history/wk-runs/wk-first-stop-caption-20261015T2145Z.md) finds that two distinct source-type/ABI advance classes both render as `component_link`, while static VAR renders as `other`; the hand-compacted page had omitted all classes. Specific display labels retain the174 advances as98 entry-trust/60 native-binding/12 unit-type/2 unit-ABI/2 static-VAR, with26 new admissions and40 regressions unchanged. The original normalized causes and per-function instruction positions remain authoritative; four existing first-stop controls pass, with no compiler or KVM call.

The [October15 compiled-dependency readback/CSV](../history/wk-runs/wk-sched-compiler-refresh-20261015T205136Z/diagnostic-recovery.md) recovers11 exit1 ABI failures hidden by trailing `restored_packet_import` progress. Read the actual compiled-dependency stage too, and prefer the anchored component-unit mismatch before progress lines; provider names remain evidence rather than separate causes. Primary cause tables and same-phase first-stop labels update, with662/234/79 and all instruction positions unchanged. Eighteen cause controls and seven module controls pass; the original raw output and failed-command logs remain distinct, with zero compiler/KVM calls.

The [same-image scheduler completion/CSVs](../history/wk-runs/wk-sched-compiler-refresh-20261015T215253Z/completion.md) finds46 apparent instruction changes even though627 object/protocol/verdict keys match. The old compact CSV omitted generated-caller positions while the paired reader used the current load position. Recover those values from the already-published first-stop table, and retain load positions separately in future compact rows. All46 compare equal;826 first stops are unchanged, with one same-phase preparation-label change and zero admission gains/losses. Eight module controls include both the omitted-field case and a genuinely changed position; four first-stop controls pass. Report replay adds no compiler/KVM call.

The [October16 compiler-input handoff readback/CSVs](../history/wk-runs/wk-native-inline-stage-handoff-20261016T0434Z/analysis.md) finds the generic V fallback assigned367 BusyBox missing-frame setup failures and91 live-allocation storage failures to pointer-proof work. Exact observed causes now map retained-input transport to WK, source-template target mismatch to SC, missing real storage to U, and unavailable outside-module native bindings to P. Checked native argument proofs stay V. Both complete compiler checkpoints retain every compilation flag and count; earlier owner extracts are compressed, and31 cause/checkpoint controls pass. Ownership reassignment is reporting repair, not compiler or verifier progress.

## Missing compiled bodies need inventory context (October16)

WK's [PX2 refresh source-table readback](../history/wk-runs/wk-sched-checks-readback-20261016T0701Z/refresh-readback.md) initially classifies58 retained `failed to find BTF for extern` stops as generic unresolved bindings. Every one names `__schedule` or another body marked uncompiled in the same778/827 control inventory, so the actual cause is **dependency not compiled**, matching the original body report. Classify the retained diagnostic together with that real compilation inventory; a raw libbpf string alone cannot distinguish missing bodies from missing native/storage bindings. The initial normalized CSV and current source-table reader are compressed under `results/wk-sched-compiler-refresh-20261016T074400Z/px2-refresh-source-checks/`. Correcting the cause-only ranking changes no own-body flag or source table and creates no compiler/KVM result.

## Original-name filters can truncate owned call bridges (October16)

The [completed VFS cut](../history/wk-runs/wk-vfs-core-once-20261016T063735Z/joined-readback.md) compares a compiler-only within-original-name traversal with the final graph-plus-load ranking. ___d_drop appears to block437 versus446 compiled roots. The [scope extract](../history/wk-runs/wk-vfs-core-once-20261016T063735Z/internal-blocker-scope.csv) and [all nine added paths](../history/wk-runs/wk-vfs-core-once-20261016T063735Z/internal-blocker-additions.csv) show generated in-cut callback bridges omitted by the original-name-only filter; none is an outside/unattributed original body. For example get_tree_keyed reaches alloc_super through __ebpfos_callback_98 and _97. Traverse owned generated bridges while stopping actual checked native edges; original membership is the denominator, not the complete traversal-node set. The final446 ranking is not nine admission gains. All1,684 flags and the strict1,290-object/zero-outside-body audit stay unchanged. This saved-graph/log readback adds0 compiler/KVM calls; its reader is compressed in `results/wk-vfs-core-once-20261016T063735Z/joined-readback/`.

## Compiled versus linked membership, October16

The [572-function scheduler gap ranking and CSVs](../history/wk-runs/wk-sched-linked-gap-20261016T1331Z/analysis.md) joins all827 source names,807 compile flags and235 actual linked members. Among the572 compiled/unlinked originals,115 already have WK own-body admission; their entry ABI, live-site availability, runtime provider closure or actual runtime load refusal needs its own row. Conversely59 linked functions lack admission in the older WK recipe, so these different contracts/providers are not one sequential funnel. Count native scalar-pointee80 and reference-extent66 by normalized cause first; their69 and41 instrumentation members are breakdowns, not scheduler-policy gains. The42 admitted-but-unlinked entry-argument refusals include38 trace forwarders and4 logic functions.

An initial unpublished manifest comparison stops because it accidentally compares SCH277 against the separate RT packet-cleanup276 image/artifact cohort: all276 records differ in paths and entry addresses. Comparing SCH277 to its actual SCH276 predecessor preserves all276 records and adds only `wake_up_if_idle`. Failed reader and corrected source join remain compressed beside the cited analysis. No new compiler, KVM verdict, link or per-call timing is produced by this host readback.

The [113039 BusyBox compile checkpoint and counts](../history/wk-runs/wk-busybox-open-scope-20261016T113039Z-compile/analysis.md) preserves all1,012 compilation flags and926/28/0 compiled/gained/lost counts. Its source change enum is `gained`, not `gain`; an initial unpublished reader assertion stops before writing. Read the retained schema rather than guessing enum spellings, and never treat default unchecked body flags as admission losses. Corrected counts and the stopped-assumption label remain in the cited raw readback; no compiler or KVM reruns.


The [42-entry secondary-obligation readback/CSVs](../history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-201949/entry-obligations-readback.md) preserves every primary cause while exposing38 missing native text sites beneath argument-context refusals. Independent type-free site queries match all42 members;the other4 have sites. Context repair alone cannot publish those38 through the current entry interface. Keep such overlapping prerequisites as breakdowns rather than adding them to the disjoint first-stop class totals or predicting42 new links. All44 host acceptance decisions remain unchanged;no KVM/admission/activation gain is measured.


The [four logic pointee advances/CSVs](../history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-201949/pointee-transport-readback.md) move36→35,34→33,34→33 and55→54 while passing the matched native seq_file contract and reaching format-map write refusal. Direction follows actual controlled call/contract evidence,not a larger PC. All four roots still reject;76 remaining class modules are byte-identical. Keep those scoped advances separate from new admissions,closure/link gains and a not-yet-completed whole-census rerun.


The [558-root typed-offset projection/CSVs](../history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-234507-linked255-cause-only/analysis.md) foundone check_ptr_to_btf_access predicate split23 named rejects across9 BTF/generated-storage type names,andits negative-access predicate split15 functions across6 names. Normalize onlythe type token forthose exactmessages;keep type/idiom asbreakdown andpreserve distinct variable-offset/negative-access mechanisms. All38 labels changebutno verdict,PC,provider orowner changes;21 host report controls pass. The normalized23-member class isthird-largest,not9 small independent work items ornew admissions.

The [October17 full-image cutoff](../history/wk-runs/wk-full022937-compile-20261017T045521Z/analysis.md) applies the same rule to decoded pointer exchanges: XCHG64rm and CMPXCHG64rm share the exact missing source-alignment/typed-pointer-storage requirement. Normalize that known common cause while retaining opcode diagnostics and leaving unimplemented instructions and exception kinds distinct.22 report controls pass;no compiler/verifier behavior changes. This readback also reports dependency/closure as pending during compilation instead of converting an unmeasured phase to zero.


The [native packet ABI readback andCSV](../history/wk-runs/wk-full022937-compile-20261017T051825Z/native-packet-causes/analysis.md) finds another target-name split: two actual native-reconcile errors share the complete unresolved compiler packet ABI at native boundary reason, but their differing target-name lengths cause the90-character display limit to cut the reason atdifferent positions. Recognize that exact cause before clipping. Keep complete target diagnostics anddo notmerge other signature refusals. All23 report controls pass;the same4,747 frozen rows retain every compilation/native/stage/instruction flag.


The [October17 whole-image boundary-stop readback](../../experiments/wk-whole-kernel/open-image/wk-open-image-20261017T055349Z/frontier-reporting-fix.md) recurs with82 post-lowering outside-original refusals split into progress JSON, empty labels and nonterminal inline warnings. The older guard protected only an outside-module message prefix. Prefer the saved structured outside-original body list over an earlier successful pass log; recover one P-owned boundary cause even when the prior reporter already lost its message. All576 compiled/admitted/load flags and9 batch audits agree;58 unchecked-body load positions remain separate from body PCs.24 cause/10 board controls pass, and required zero categories stay visible. This is reporting recovery,0 compiler/KVM calls and0 admission gains.


The [October17 admitted-to-runtime routing readback/CSVs](../../experiments/wk-whole-kernel/open-image/wk-open-image-20261017T055349Z/scheduler/runtime-routing/analysis.md) separates86 WK-admitted scheduler bodies from replacement preparation and load failures. Six `emit: 1` refusals hide four entry-ABI cases and two `undefined_executable_operand/poison_control` cases. The latter metadata says `missing_compiled_dependency`, but its inner dependency is the root itself, not an uncompiled callee. Preserve the nested cause and source recipe before labeling dependencies. Two actual tracing attachment refusals process0 instructions;eleven emitted preparations andeleven absent preparations carry no completed load/link evidence. Forty unavailable entry-argument contracts include38 trace-forwarders/2 logic. The selected157 preparation records and exact kernel logs remain compressed/cited;this host join changes0 body verdicts and adds0 KVM calls or links.


The [canonical scheduler link join](../../experiments/wk-whole-kernel/open-image/wk-open-image-20261017T055349Z/scheduler/analysis.md) finds a stale denominator after the headline moved to a lane union: the old gap still subtracted RT-only links and counted P's three already-linked scheduler originals as unlinked. Joining the same frozen827 verdicts to the actual union changes390→387 compiled/unlinked and86→83 admitted/unlinked;229 rejects and75 unchecked bodies are unchanged. All three removed gap names are scheduler logic,not trace wrappers. Of271 linked scheduler names,259 compile in this stricter frozen context and12 use separately verified older artifacts. The publisher now refreshes gap names,counts,cause-only ranking and STATUS from that same union;this is no compiler/verifier gain or new execution. [Every name](../../experiments/wk-whole-kernel/open-image/wk-open-image-20261017T055349Z/scheduler/link-join.csv), [RT-only/union controls](../../experiments/wk-whole-kernel/linked-coverage/scheduler-controls.csv). Four host test methods pass,including withdrawing those extra lane receipts to restore390/86 without changing verdicts;raw:`results/wk-open-image-20261017T055349Z/scheduler-link-gap-tests.json.gz`.


The [October17 runtime class readback](../../experiments/wk-whole-kernel/ready-scheduler/tied-class-controls.csv) has three distinct8-function causes:caller argument mismatch,scalar-return ABI rejection and unsupported native pointer results. A fixed first8-rows display hides the latter only because its normalized spelling sorts later,although both have the same rank. The canonical summary now includes every cause tied at the cutoff;zero-count assembly/opcode/dependency rows remain explicit. All function counts stay unchanged. Six host union tests retain this actual regression;raw:`results/wk-ready-scheduler-20261017T153719Z/tied-class-tests.json.gz`.


The [October17 callee-closure chronology control](../../experiments/wk-whole-kernel/callee-closure/chronology-controls.csv) finds alphabetical study-directory order masking three newer measured causes:ordinary-imports(16:07)sorts after callee-closure(16:26). The former native credential-trust stop was therefore selected over the latter compiled-global lifetime refusal at the same PCs121/111. Runtime cause selection now follows the actual source run timestamp,with reversed-path-order controls;both source observations and frozen own admissions remain. Cause change at an unchanged instruction is not instruction progress or an isolated compiler improvement. Six host union methods pass;raw:`results/wk-callee-closure-20261017T162604Z/chronology-tests.json.gz`.

The [October17 hint-triage normalization readback](../history/wk-runs/wk-open-image-hint-triage-20261017/semantic-normalization-readback.csv) finds old parser categories influenced by a native symbol or record name containing lock/RCU. On the same4676 batch221 compiled/unverified originals,normalizing the actual native-argument or pointer-offset/member operation before ranking changes316 labels and0 lane assignments,with0 hint-group/verdict changes. Native symbols are replaced before diagnostic truncation,and argument positions remain breakdowns of one NULL cause. Four host regression methods cover cross-category symbol spelling and an RCU-named record's actual pointer-member operation. Earlier tables/reader remain compressed under the active census's hint-triage directory;no compiler/KVM run or verifier change.

The [October17 strict scheduler publication readback](../../experiments/wk-whole-kernel/scheduler-bulk-bindings/publication-recovery.csv) stops on two normalized display labels clipped immediately after a space(`sched_init`,`set_load_weight`). This is a CSV publication failure,not a verifier failure. The generic module-input reader strips trailing display whitespace while retaining raw stops;all827 original IDs,flags and body hashes,and exact result/audit/per-function bytes remain unchanged. Four additional existing dependency enrichments previously reached source retention only on a second report pass;the parent now passes the same inventory-enriched rows on the first pass. Four existing source-retention controls pass. Raw refusal and readback remain beside the real812-load scheduler result;no KVM rerun is needed. A retry replaces its result section rather than appending the same outcome twice.

The [matched refresh checkpoint/CSVs](../history/wk-runs/wk-refresh-checkpoint-20261018T0345Z/analysis.md)
repeats the failure-only helper trap:a read-only query passes an admitted row
with compiler_stage=None to cause(),which stops before extraction. Successful
causes stay blank in the corrected projection. The actual384-name matched
cohort gains5 own admissions and loses1;the lost task_rq_unlock has unchanged
original unit/object bytes but a different prepared load object and untrusted
global arguments. Retain this real load-preparation refusal and its owning
trust class rather than assigning a fabricated compiler failure to success
or treating original-object equality as equality of the verified input.


The [October18 P bulk-binding diagnostic readback/CSV](../../experiments/p-asm-files/binding-latest-20261018/analysis.md) corrects2 of20 compiler stops whose first line reports an optional get_current inline-frame refusal. That warning continues the existing lowering;the subsequent LLVM ERROR names the actual source-prototype mismatch. Group all20 by their fatal diagnostic,not the first stderr line. All787 advances,113 complete admissions and22 linked names are unchanged. The actual archived verdict diagnostics supply the readback;no compiler or KVM reruns for this correction.

The [extended October18 checkpoint](../history/wk-runs/wk-current-closures-20261018T2032Z/analysis.md) finds a mandatory-row alias bug:four real narrow-atomic codegen failures use legacy “unsupported LLVM opcode”,while the display searches only “unimplemented opcode” and reports0. Normalize the equivalent codegen labels before clustering;preserve the real diagnostics and separate assembly mechanisms. The four-record opcode-correction.csv and70 host-method results retain the evidence. This changes no compiler/verifier outcome.

The [October19 NULL-guard cause replay](../../experiments/wk-whole-kernel/open-image/wk-open-image-20261019T033119Z/delta/null-guard-normalization-counts.csv) finds seven current source refusals,including three scheduler admission losses,split by the original function name and then clipped at different positions in `undefined pointer requires a defined source operand`. Normalize that exact diagnostic before clipping and recognize the saved clipped labels as the same cause;keep literal-NULL conflicts distinct. All26 cause/5 prefix controls pass. The adjacent per-function before/after CSV and actual immutable prefix retain unchanged compilation,own/load verdicts andinstruction positions;this is a reporting correction,not seven admissions or compiler progress. Raw under the active epoch's `delta/` retains the old reader and frozen input-prefix comparison.

The [October19 runtime preparation refresh](../../experiments/rt-live/register-refresh-20261019-01-analysis.md)
finds eight real ABI refusals flattened to `emit: 1` despite retained register
reports. Preserve ABI-selection JSON during cleanup and prefer a specific root
register/ABI refusal over its generic closure wrapper;never substitute a helper's
failure for the root. The shared live interface carries the preparation strings
while retaining the same eligibility refusal and errno. Four KVM boots retain
43 refused names,one already-linked control and zero new coverage;better failure
reporting is not an admission gain. Seventeen generated CSVs replay exactly.

The [RT task-route reason check](../../experiments/rt-live/task-route-reason-20261019-01-analysis.md) exposes a phase/scope collision:vm_munmap has an ELF body and a found BTF FUNC,but the current per-task substrate accepts only actual syscall-table entries. Its later ENOENT was labeled missing_native_entry,which could incorrectly suggest an absent/inlined body eligible for caller coverage. Keep absent-BTF lookup separate from cold task-route availability. The shared host service now reports task_entry_unavailable for the latter without changing errno or any admission/publication check. The real absent-function control retains missing_native_entry;two valid entries still execute302 calls and roll back in KVM. Global-function classification and new-link counts are unchanged.

The [2026-10-24 whole-image census/CSV](../../experiments/wk-whole-kernel/link-census/20261024T075946Z/analysis.md) found one provider prototype failure split by graph positions such as `provider-imports-0-0` and `provider-imports-0-2`. Normalize those positions while preserving each function’s terminal stage; the combined class contains 7,237 originals. Expanding every idiom combination made the extract exceed 2 MB. Keep exact combinations compressed and extract non-exclusive candidate counts instead; the compact top-20 table and 33 reporting/batch controls preserve the measured census, including both runtime failures.

## Reused compiler diagnostics, 2026-10-26

The [U separate-option compiler tables/CSVs](../../experiments/u-imports/option-compiler-20261026/analysis.md)
initially put 386 A failures under bare `types` and 178 under bare
`assembly-requirements`: cached pair records omitted their diagnostic text.
The final reader retains the baseline cause only when the pair explicitly
reuses the same nonempty input hash and compiler stage. A different input
uses its own diagnostic, even when it still fails: C exposes 70 later
compiler failures while recovering 299 original outputs. Borrowing the
earlier cause by function name or stage alone would hide those transitions.
All option compiler counts retain, and 18 report controls plus the repeated
whole-image/frozen-name tables pass without new compilation or KVM. Raw:
`results/u-option-compiler-20261026/{report-before-reuse,report,comparison.json}`.

The [October26 U diagnostic readback/CSVs](../../experiments/u-imports/diagnostic-classes-20261026/analysis.md) finds 623 complete-load messages hidden in other: 419 register-pointer requirements, 172 non-writable destinations and 32 variable-offset refusals. The generic parser names those families while preserving every outcome, message and instruction position across 15,331 separate variants. Both frozen observed subsets lose zero names or admissions, and 27 host controls pass. Keep destination writability separate from per-function field authority: option F cannot supply a writable destination. This relabeling is no admission or whole-image gain.

The [U wave11 source-loop diagnostic/CSVs](../../experiments/u-imports/wave11-20261026/analysis.md) first counts call-dependent exits across each function. That can associate an assembly exit in an already qualified loop with a different unknown loop. The final diagnostic counts the unknown-loop subset separately; a mixed-loop control checks the distinction. Among eighty observed own-loop failures, seventeen functions have assembly-dependent exits in every unknown loop and seven have ordinary call-dependent exits in every unknown loop. These describe source selection, not the cause of a specific rejected bytecode instruction or evidence that an assembly operation implements retry. All 20,965 source eligibility/loop-count records and both complete frozen instruction lists remain unchanged; 23 final host controls pass and no extra E declaration follows.

The [October 28 preparation-stop audit and CSVs](../../experiments/archive/wk/wk-preparation-stop-readback-20261028/analysis.md) reads every saved command exit and terminal message in a 244-stop snapshot. The earlier first-error expression missed component unit ABI mismatches, duplicate-state binding refusals and BATCH_TIMEOUT, then fell back to informational preserve_ksym_import output. Keep that excerpt separately from the cause. Actual saved reasons are 132 host timeouts, 96 source interface mismatches, 10 duplicate-state binding refusals, five compiler argument-contract refusals and one BPF backend calling-convention refusal. Retain the exact named messages and command receipts; the reader correction changes no input, preparation outcome, verifier verdict or completed census count and performs no retry. A host timeout does not establish a compiler or verifier limitation. The [complete source preparation readback](../../experiments/archive/wk/wk-source-frontier-20261028/analysis.md) extends this to every original/helper at its later snapshot: 269 recorded command stops retain actual terminal causes, while prepared objects, unfinished work and compiled-dependency refusals remain separate from verifier outcomes. It counts every function once and retains overlapping missing-callee counts separately.
