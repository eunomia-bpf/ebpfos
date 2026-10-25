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

1. **This organization pass (ORG).** Evaluation tools in `tools/eval`; one guest module; runtime grouped by purpose; this plan trimmed with history preserved; componentizer tests moved last, only after `P/STOP` exists. No behavior change.
2. **Dyn link completion**, following [the staged design](design.md#current-staged-plan-supplement-2026-10-25):
   - Whole-image relinkability (F1) and bindability (F2) measurements.
   - Per-object binding for more operations tables: inode, socket and scheduler class.
   - The layout-change epoch with migration from [Components, data and versions](design.md#components-data-and-versions).
   - Per-task transition for changed units.
   - One library and one command as the user interface.
   - Evaluate switch time and per-call cost against livepatch and a trampoline baseline, and per-process benefit on real workloads.
3. **The verified tier's whole-image failure table**, ranked by class, with one generic compiler rule or one generic, upstreamable verifier rule per class, accepted by whole-image gain ([AGENTS.md](../AGENTS.md#work-rules)).
4. **Restore the census to at least 3,707**, using the frozen lists and reporting losses. The current measured count remains in [WK STATUS](../experiments/wk-whole-kernel/STATUS.md) until a complete rerun replaces it.

## Lanes

| Lane | Current work | Evidence / handoff |
|---|---|---|
| ORG | Organization pass complete: evaluation, guest, runtime, plan, kernel views, design paths and compiler-root tests are organized. `P/STOP` preceded the test move; `ORG/STOP` records completion and retained test limitations. Dyn link completion follows the ordered phase above. | [Organization record](repo-layout.md#current-organization-2026-10-25), [test move/checks](../experiments/org-20261025/componentizer-tests/analysis.md) |
| WK | Run the current-compiler census after P's binding repair; attribute remaining losses, then carry the linking evaluation. | [Regression](../experiments/wk-link-regression-20261025/analysis.md), [change study](../experiments/wk-change-study/analysis.md), [STATUS](../experiments/wk-whole-kernel/STATUS.md) |
| P | **Stopped; external lane marker.** Three rebuilt kernel pins reject all88 stopped names with identical verifier messages and positions; no good-to-bad kernel bracket or justified revert. Both later pins bind11/12 controls; the recovered pin loads those11 then refuses the older manager API. Target174/200 remains unmet; no frozen binding census rerun or whole-image gain claim. Compiler/kernel source unchanged. ORG owns componentizer organization. | [Kernel isolation/CSV](../experiments/p-asm-files/kernel-bisect-20261025/analysis.md) |
| RT | Organize the shared task/object binding interface; dyn link completion follows this pass. | [Acceptance table](acceptance-pocs.md), [binding domains](../experiments/rt-linking/binding-domains-20261025/analysis.md) |
| V | Organize link-unit and native-journal code; F1 and changed-unit transitions remain in dyn link completion. | [Whole-image link classes](../experiments/v-linking/prandom-source-20261025/analysis.md) |
| U | Organize shared source-effects analysis; retain differential compatibility results and unresolved effects. | [Source-memory analysis](../experiments/u-imports/source-memory-20261025/analysis.md) |
| PX2 | Retain the current prototype handoff in history; no new organization-phase features. | [Preserved lane reports](history/2026-10-25-implementation-before-organization.md#lanes) |
