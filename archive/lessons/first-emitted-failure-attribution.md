# A later assembly failure displaced the first reported blocker

A function may contain several unresolved assembly sites. Ranking a familiar
later diagnostic instead of the first emitted failure can assign the wrong
compiler work and owner, even when every raw message is retained.

## Generic caller summaries and frame-pointer spelling, 2026-10-18

The [whole-image caller readback](../history/wk-runs/wk-entry-contract-triage-20261018/analysis.md)
finds263 generic invalid-caller summaries with an adjacent actual explanation:
222 address/object/ABI refusals,20 conditional range/permission facts and21
unresolved BTF matches. All263 original bodies remain unchecked;the load PC
is not an own-body PC. Linux spells `PTR_TO_STACK` as `fp`,so122
`expected=fp` stops belong to frame/native-argument transport(P/V),not
callback linkage(SC). Fourteen actual function-pointer refusals staySC.
Require the executed call and immediately adjacent detail;topological
listings and earlier prototype warnings cannot establish the failed check.
Seven host methods and a5,668-original same-prefix readback preserve all
verdicts and PCs. This is reporting/ownership repair,with0 compiler/KVM calls,
0 admissions and0 links;raw evidence stays compressed in the cited census.

## What happened

The [October22 hidden-link refusal report/CSV](../experiments/p-asm-files/hidden-link-refusals-20261022/analysis.md) finds 141 duplicate-data failures hidden by buffered progress emitted after stderr. Unbuffering linker progress restores order; recognizing every component-unit error also repairs retained logs. A real independent-strong-state rejection and all 141 retained diagnostics pass. The generic data-linkage repair then gains two complete closures; diagnostic relabeling alone establishes no admission.

On 2026-10-10 [895fe045](https://github.com/eunomia-bpf/ebpfos/commit/895fe045)
found WK's report searched all assembly diagnostics for exception recovery
before considering an earlier GS site. Read-only replay of retained compiler
logs changed 349 labels and 238 owners. `copy_from_kernel_nofault` correctly
starts at U's typed CPU binding rather than its later exception obligation.
Raw: `results/p-core-rmw-20261010.tar.gz`; the
[assembly rounds](../history/2026-10-10-p-asm-files-rounds.md) retain the
report and limits. Forty-eight report tests passed, including reversed
diagnostic-order controls. No code-generation batch was rerun for these counts.

The 2026-10-04–05 [V whole status](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/v-verifier/STATUS.md) reclassified eight, then nine scalar failures from source type-loss to compiler-generated arena-allocation origins using the rejected register's actual trace. Merely finding an arena call was insufficient: `proc_self_get_link` remained a data-map origin. The [field-recovery record](https://github.com/eunomia-bpf/ebpfos/blob/8bcda900/experiments/v-verifier/TYPE-FIELD-RECOVERY.md) also retained six missing attachment-BTF causes before a generic load-cleanup message, with three parser regressions. [Call-type records](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/v-verifier/BTF-CALL-TYPES.md) preserve the cause preceding generic invalid-caller-argument summaries. Raw: `results/v-type-lowering-20261004.tar.gz`, `results/v-type-flow-20261005.tar.gz`, and the call-type report's raw paths. These are diagnostic corrections, not new admissions. Inference: category/summary matching displaced the causal instruction or preceding specific diagnostic; origin and first-site parsing are needed before assigning compiler work.

The separate [MC refusal attribution lesson](mc-refusal-versus-template-entry-opcode.md)
records a different granularity: the first source site can begin with a
supported opcode and fail later, while a whole-function proof failure has no
single refused instruction. Its diagnostic-only repair retains actual opcode,
prefix and reason without claiming new admission. The
[streaming-store lesson](non-temporal-store-lowering-preserves-ordering.md)
owns the distinct MOVNTI semantics and image-binding experiment.

The October 5 [retained-scope repair](cloned-retained-debug-scopes.md) exposes another attribution error: the incremental `tlb_flush_mmu` row says `verifier_pointer_type`, while the actual guest reports `calling kernel function flush_tlb_mm_range is not allowed`, followed by LOAD_RESULT −13. The separate VMA root fails libbpf map relocation before verifier admission. Preserve those actual causes rather than treating both failed loads as pointer-rule work; the record does not identify why the generic parser selected its label. These are recovered historical failures, with no rerun or admission gain. [Whole Q recovery](https://github.com/eunomia-bpf/ebpfos/blob/ab192b244a23d8665d483afd9e0b6d01bfef969b/docs/history/data/q-feature-effect-canonical-20261004.tar.gz.md), [repaired rows](../history/data/q-feature-effect-canonical-20261004.tar.gz.repaired.csv), [guest diagnostics and completed cases](../history/data/q-feature-effect-canonical-20261004.tar.gz.guest-and-attempts.csv).

The recovered October 4 [typed-cut analysis](../history/data/v-cut-typed-20261004.tar.gz.md) reports another diagnostic/summary distinction: U-latest UART cases retain an unregistered-operation-ID diagnostic while the saved aggregate calls the failure `verifier_reject`. This continuation inspected that whole recovered analysis and the [saved settings](../history/data/v-cut-typed-20261004.tar.gz.inputs.csv), not the original UART serial bytes. The broad label does not identify the specific operation-registration requirement, and no cause for the classifier's choice or parser repair is established. Keep the reported diagnostic alongside its historical category before assigning pointer or ABI work; this changes reporting interpretation at modest effort, with no Linux, stock-acceptance or runtime-performance change. Raw: `results/v-cut-typed-20261004/u-latest/`; the [215 failed load returns](../history/data/v-cut-typed-20261004.tar.gz.load-outcomes.csv) supply no admission gain. This extends the existing attribution problem without inventing a different load phase.

## Root cause

The parser's category preference overrode emitted diagnostic order.
`RequireLowered` reports source sites in order; selecting an exception
anywhere in the text did not preserve the stated first-failure convention.
The correction identifies the first emitted refusal, not a universal proof
that later sites become harmless after it is repaired.

## Options and trade-offs

Category-first parsing is simple but makes owner/rank tables misleading.
Parsing the first emitted site preserves that reporting meaning at low
orchestration effort, while retaining all later obligations in raw logs.
A complete crossed idiom/failure table is useful for expected-gain analysis
but needs more data and must not replace a clear first-failure column.
[Design P9](../../docs/design.md) requires fixing shared causes at scale; reporting
alone changes neither Linux semantics nor what the stock verifier accepts.
The relabelled rows establish no speedup or new admission.

## Decision and rule location

[WK compiler_cause](../../tools/eval/whole_image/report.py)
now preserves the first emitted assembly site. [Implementation lane rules](../history/2026-10-25-implementation-before-organization.md)
owns cause-ranked work and WK's full batch; no new compiler rule or safety
gate is added by the diagnostic correction.

## Notice it early

Use controls containing multiple distinct diagnostics and reverse their
order. Compare first-site text with the published cause and owner. Keep
raw-only reclassification distinct from a fresh compiler or verifier run,
and account for later blockers before predicting admission gains.

For a repaired compiler crash, inspect the subsequent exact loader/verifier message before accepting the summary category. Reaching a denied native call is different compiler/OS work from a scalar-pointer refusal; a libbpf relocation failure may precede verification entirely. The same reporting trade-off applies: specific-cause inspection costs modest analysis effort and preserves the real stock failure without changing Linux code, verifier semantics or runtime performance. [Recovered two-root guest extract](../history/data/q-feature-effect-canonical-20261004.tar.gz.guest-and-attempts.csv).

## Related lessons

[Failure-cause clustering](failure-cause-clustering.md),
[mandatory low-frequency causes](cause-table-mandatory-blockers.md),
[MC rule versus image binding](mc-rule-without-image-binding.md),
[zero-gain probes](zero-gain-probes.md),
[unmeasured load-group bodies](missing-load-group-bodies.md).

## A corrupted first call fails function-table validation first, 2026-10-13

The [four-record entry-set extractor](../archive/experiments/rt-component-runtime/entry-set-percpu-analysis.md)
initially assumes the invalid `0xff` first instruction receives the same
unknown-opcode diagnostic as the prior smaller roots. The new root begins with
a call to its private worker. Replacing that call removes a discovered
subprogram entry, so all eight second-entry negative loads per guest report
`number of funcs in func_info doesn't match number of subprogs`, with zero
instructions processed, before opcode decoding. Raw:
`results/rt-entry-set-percpu-20261013-04/`.

The repaired report retains that actual earliest failure; the previous runtime
regression still reports unknown opcode. Both runtime tests already pass their
real `EINVAL` load/rollback controls. No bytecode, compiler, verifier or execution
changes follow the extraction repair. A deliberately changed instruction is
not evidence that validation reached that instruction's opcode check.

## Modified per-CPU pointers were reported without a diagnostic, 2026-10-15

WK's [145-regression attribution](../history/wk-runs/wk-module-cut-20261015T044116Z/regressions.md) rereads all145 old/current KVM triplets. Eighteen current loads actually end with `dereference of modified percpu_ptr_ ptr R1 off=… disallowed`; the reader omitted `disallowed` and called them `no_diagnostic`. The stateless parser now retains the terminating text and instruction, with a regression control. No compiler, bytecode, kernel check or admission flag changes. Raw paired tails and entry disassemblies remain under `results/wk-module-cut-20261015T044116Z/regressions/`. Their new per-CPU producer is attributed separately from Linux-body safety; changed entry fixtures and image/BTF prevent an isolated whole-compiler claim.

## Module-cut guard versus successful pass output, 2026-10-15

The scheduler module cut retained 204 original compiler refusals from its strict outside-body guard, after the native-boundary pass returned zero. The diagnostic reader replaced these refusals with that successful pass's JSON progress or nonterminal inline warnings, splitting one cause by function name. [The scheduler analysis](../history/wk-runs/wk-scheduler-cut-20261015T052501Z/analysis.md) now recovers the exact guard messages from `results/wk-scheduler-cut-20261015T052501Z/sched/root-compile-checkpoint.json.gz`; successful-pass logs and original final rows remain compressed alongside it. The reader preserves explicit post-pass guard stops, with controls for both a JSON-only log and a preceding nonterminal warning. This is a reporting correction: 518 compiled, 139 admitted and 92 closure-complete are unchanged. Future module controllers save the joined compiler checkpoint before enrichment.

The following BusyBox publisher also exposed a reporting-only launch issue: `python3 -P` excludes the script directory, so the new sibling `first_stop` import failed after CSV extraction and before the analysis/STATUS write. Explicitly adding that sibling directory makes the same retained completed result publishable; it launches no compilation or KVM. The exception is retained in `results/wk-busybox-open-scope-20261015T035022Z/publisher-import-failure.log.gz`.

## A load failure is not an observed own-body requirement, 2026-10-26

The [U scope-stop reporting repair/CSVs](../archive/experiments/u-imports/scope-stops-20261026/analysis.md)
finds two historical field-authority load-entry failures duplicated as own-body
option observations, although `own_body_verdict` is `not_checked`. The class
table already kept them under body-not-checked; only the observed-option
extract attributed them incorrectly. Require an actual own-body rejection
before reporting its observed E/F stop. All four load observations remain,
while own observations reduce from four to two; all 51 class rows and saved
admission verdicts are unchanged. Twelve host controls also keep selected
load controls separate from a whole-image or post-A–D table. No compiler,
verifier or execution change follows this attribution repair. Raw:
`results/u-scope-stops-20261026/`.
