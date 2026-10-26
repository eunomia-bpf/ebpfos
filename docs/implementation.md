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
| P | Verifier-scope A–D: [all 20,965 original sources scanned before preparation](../experiments/p-verifier-scope-20261026/analysis.md): A 4,067, B 1,857, C 464 candidate functions; D identifies source-context reliance in 1,797/16,540 compiled originals. C's generated interface passes a 2,048-call KVM fixture. Candidate counts are not admission gains; no option is landed. Register the whole-image C interfaces, measure each matched no-check whole-image delta through WK’s sole census, then land by gain and finish function tiers/frozen-name verdicts. The existing census recipe still uses checked stages and cannot supply this baseline. |
| U | [Differential class counts and four step CSVs](../experiments/u-imports/effects-barriers-20261026/analysis.md): the shared report ranks 19 unresolved classes with other failures. Of 69 unresolved-read pairs, 62 have other unresolved classes and six more have definite refusals; one remaining source pair does not justify a generic equality rule. All 145 existing counts and 103 decisions retain (23 checkable, six allowed); the effects engine is unchanged. E’s complete-module progress guard and F’s type-level authority remain as previously measured. Post-A–D direct whole-image measurements still determine default E/F integration and the next admission rule. |
| V | Dyn link: [F1 KVM report/CSV](../experiments/v-linking/f1-source-20261026/analysis.md) switches 14,398 native entries, covering 14,360/14,635 prepared source selections; 275 remain unsupported and only 28 replaced syscall paths have observed calls. Frozen source plans lose zero names; these are native staged exceptions, not admissions. Complete the remaining generic F1 classes, implement the [layout epoch prerequisites/CSV](../experiments/v-linking/layout-epoch-20261026/analysis.md), and extend [task transitions/CSV](../experiments/v-linking/task-units-20261026/analysis.md) beyond the two-entry diagnostic to complete changed units. |
| RT | Dyn link: link-time table preparation, inode allocation/publication and RCU retirement, and socket creation/accept bindings, through `runtime.link.api.Session` and `tools/rt.py session` ([inode KVM steps/CSVs](../experiments/rt-linking/inodes-20261026/analysis.md)). Real anonymous-inode methods and four socket tables execute with retained code references; source analysis still has 28/44 canonical inode candidates. Next: scheduler identity/order and shared-runqueue compatibility, more inode/filesystem lifecycles and later operations-table changes, then whole-image F2. |
| WK | Matrix closed; results preserved. Sole direct-only census continues; compiler/framework repair remains uncommitted until whole-image gain and both frozen binding lists are measured. Completed cache collection releases 4.52 GB while preserving current object/IR paths. STATUS now reads V’s completed 14,360/20,965 native source coverage; eBPF count remains historical. Study and all three baselines remain completed. [Finished steps/CSVs](../experiments/wk-census-cache-20261026/analysis.md). |
