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
| P | Verifier-scope options A–D in the compiler: measure each option's whole-image gain over all compiled functions, then land the options in order of gain, with function tiers recorded. |
| U | The whole-image failure table by class after A–D. [Pre-A–D baseline/CSV](../experiments/u-imports/verifier-scope-20261026/analysis.md): 20,965 names, 16,540 compiled, 2,247 own bodies admitted; post-A–D measurement pending P/WK. Preparing E (one generic, upstreamable loop rule), F (type-level write authority), and the differential effects check; no E/F gain accepted yet. |
| V | Dyn link: execute the 14,635 prepared relinkable functions at scale (F1), the layout-change epoch with migration, and per-task transition for changed units. |
| RT | Dyn link: per-object binding for inode, socket and scheduler-class operations tables, and one library and one command as the user interface. |
| WK | Census by tier and regression recovery: [tier CSV](../experiments/wk-census-tiers-20261026/results.csv), with the producer field documented in tools/eval/README.md; 1,465 checked bindings retained until a fresh census. Direct-only 100-fix rerun active. Matched livepatch/trampoline KVM baseline done; sched_ext image building. [Current step CSV](../experiments/wk-status-20261026/results.csv). |
