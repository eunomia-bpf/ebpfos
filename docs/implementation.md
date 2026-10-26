# Implementation TODO

The current work follows [the design's staged plan](design.md#current-staged-plan-supplement-2026-10-25). Rules live in [AGENTS.md](../AGENTS.md); acceptance evidence lives in [acceptance-pocs.md](acceptance-pocs.md). Earlier phases and lane reports are preserved in [history](history/2026-10-25-implementation-before-organization.md).

## Goal

The minimal kernel that runs BusyBox, compiled automatically from unmodified
Linux source into verified eBPF components, boots and runs BusyBox with no
native kernel code except KOperations; then larger configurations.

## Headline

Two levels, both from the whole-image batch (lane WK,
`experiments/wk-whole-kernel/STATUS.md`): functions admitted on their own
out of the image's IR functions (the gradient), and closure-complete
functions (every member of the call closure admitted, no external native
dependency); then whether the kernel boots and runs BusyBox as eBPF.

## Current phase

1. **Organization pass: done 2026-10-25** (ORG).
2. **Dyn link completion**, following [the staged design](design.md#current-staged-plan-supplement-2026-10-25):
   - Whole-image relinkability (F1) and bindability (F2) measurements.
   - Per-object binding for more operations tables: inode, socket and scheduler class.
   - The layout-change epoch with migration from [Components, data and versions](design.md#components-data-and-versions).
   - Per-task transition for changed units.
   - One library and one command as the user interface.
   - Evaluate switch time and per-call cost against livepatch and a trampoline baseline, and per-process benefit on real workloads.
3. **The verified tier's whole-image failure table**, ranked by class, with the verifier-scope options A–F applied first ([design](design.md#verifier-guarantee-scope)), with one generic compiler rule or one generic, upstreamable verifier rule per class, accepted by whole-image gain ([AGENTS.md](../AGENTS.md#work-rules)).
4. **Restore the census to at least 3,707**, using the frozen lists and reporting losses. The current measured count remains in [WK STATUS](../experiments/wk-whole-kernel/STATUS.md) until a complete rerun replaces it.

## Lanes

| Lane | Current work |
|---|---|
| P | Verifier-scope A–D: [matched source/compile steps and CSVs](../experiments/p-verifier-scope-20261026/current-source/analysis.md). C recovers compiler output for 279 originals and 30 helpers, without compiler losses; all 60 compiled C leaves fail independent admission, including 23 module-import prototype mismatches now under generic repair. D records 1,798 archived compiled originals after synchronous-callback propagation. A/B caller inputs are being extracted with WK’s exact reader. Whole-image admissions, frozen binding losses, gain order and final tiers remain pending; no default option is enabled. |
| U | [Direct-load snapshot classes and four step CSVs](../experiments/u-imports/ready-stops-20261026/analysis.md): the 32 saved receipts retain 14 own-body admissions and 13 complete loads; complete-load failures rank as 17 unresolved symbols, one bounds failure and one pointer-provenance failure. The reused/new receipt split is explicit. No selected E candidate or E/F first failure is observed; authority and budgets stay unchanged. WK confirms all 103 effects decisions retain (23 checkable, three allowed). Whole-image post-A–D admissions and E/F gains remain pending; no new U compiler/KVM call. |
| V | Dyn link: [frozen-source F1 KVM report/CSV](../experiments/v-linking/f1-frozen-intake-20261026/analysis.md) switches 14,646 native entries, covering 14,611/14,635 prepared source selections. Stock weak-symbol resolution gains 238 entries/242 selections; actual table prototypes add three entries/five selections; selecting source from the frozen revision adds seven entries/four selections. Twenty-four selections remain unsupported; 29 replaced syscall paths are observed. Frozen source plans lose zero names; these are native staged exceptions, not admissions. [Natural-wait task transitions/CSV](../experiments/v-linking/task-image-20261026/analysis.md) pass 61 assertions for one complete same-source syscall unit. Next: remaining F1 source/BTF/ABI classes, [layout epoch prerequisites/CSV](../experiments/v-linking/layout-epoch-20261026/analysis.md), and transitions for internal changed units. |
| RT | Dyn link: four nonconstant scheduler methods through `runtime.link.api.Session` and `tools/rt.py session` ([steps/CSVs](../experiments/rt-linking/scheduler-table-abi-20261026/analysis.md)). Generic immutable-table C ABI preparation passes 1,484 whole-image entries. Both interfaces pass 19 operations/768 explicit calls with matching native observations, class identity/order, refusal controls, restoration and retirement; four native bodies remain staged exceptions. Inode/socket regressions pass 1,984/3,584 calls. Exact frozen source comparisons lose zero names; no eBPF admission gain. Next: three scheduler ABI refusals, module/import execution for 67 remaining nonconstant candidates, shared-state compatibility, broader filesystem/protocol lifecycles and later table changes, then whole-image F2. |
| WK | Matrix closed; results preserved. Sole direct-only census finishes host compilation: 16,539/20,965 originals; final field metadata covers all 17,026 compiled units. The one compiler-output loss is at the stack limit; frozen compile coverage is 3,359/3,707 and 1,465/1,465, with entry binding comparisons pending. Scope tiers stay unrecorded. Post-compilation collection releases 3.26 GB and meets the 20 GB target using current phase journals; current inputs remain present. Compiler/framework repair remains uncommitted until full whole-image gain and both frozen binding lists are measured. Native source coverage rises to 14,607/20,965 in V’s completed table-type KVM run; the census pointer records the canonical source-selection count, while eBPF coverage remains historical. [Native intake/CSV](../experiments/wk-native-intake-20261026/analysis.md). The completed study effects join retains 23 checkable pairs but withdraws three allowances, leaving three and zero also admitted directly; compiler/verifier columns are unchanged. [Study update/CSV](../experiments/wk-change-effects-20261026/analysis.md). All three baselines remain completed. [Completed steps/CSVs](../experiments/wk-compiler-checkpoint-20261026/analysis.md). |
