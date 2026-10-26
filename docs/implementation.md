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
| U | [C/E composition and four step CSVs](../experiments/u-imports/scope-composition-20261026/analysis.md): over all 20,965 canonical originals, C selects the same 775 calls/464 functions with or without E; all 1,250 E tags retain, including 60 C callers. Both frozen source lists have zero metadata/hash/use-order losses. E now reports retained tag presence explicitly; 18 controls pass, and the original-source guard preserves preparation order. F retains all 12,553 original function/type pairs and a byte-identical 3,124,011-row authority table. No new verifier/load/execution or whole-image gain is claimed; post-A–D measurements remain pending. |
| V | Dyn link: [F1 KVM report/CSV](../experiments/v-linking/f1-source-20261026/analysis.md) switches 14,398 native entries, covering 14,360/14,635 prepared source selections; 275 remain unsupported and only 28 replaced syscall paths have observed calls. Frozen source plans lose zero names; these are native staged exceptions, not admissions. [Natural-wait task transitions/CSV](../experiments/v-linking/task-image-20261026/analysis.md) pass 61 assertions for one complete same-source syscall unit, with isolated peers, rollback and native restore. Next: remaining generic F1 classes, [layout epoch prerequisites/CSV](../experiments/v-linking/layout-epoch-20261026/analysis.md), and transitions for arbitrary internal changed units. |
| RT | Dyn link: inode publication/RCU retirement, socket creation/accept tables, and an exclusive method of a shared scheduler-class object through `runtime.link.api.Session` and `tools/rt.py session` ([scheduler steps/CSVs](../experiments/rt-linking/scheduler-20261026/analysis.md)). The scheduler library and command preserve all five class addresses/table bytes and restore/retire one unchanged native method; inode/socket regressions retain 1,984/3,584 worker calls. Shared class selection affects all class users; it does not create a private task class. Next: changed scheduler shared-state compatibility, remaining method ABI/import classes, more filesystem/protocol lifecycles and later table changes, then whole-image F2. |
| WK | Matrix closed; results preserved. Sole direct-only census continues; compiler/framework repair remains uncommitted until whole-image gain and both frozen binding lists are measured. Completed archives preserve 21,210 invalid-census gzip outputs. Two later collections release 570.88 MB but miss the 20 GB target because protected blobs and records remain; the next collection waits for compilation to release temporary pins. Current inputs remain present. Native source coverage stays 14,360/20,965; the eBPF count is historical. Study and all three baselines remain completed. [Finished steps/CSVs](../experiments/wk-census-cache-20261026/analysis.md). |
