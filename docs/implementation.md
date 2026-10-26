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
| P | Verifier-scope A–D: [whole-source scans and C's complete compiler pair](../experiments/p-verifier-scope-20261026/registration/analysis.md). C emits 267/443 changed bodies versus zero before under the same direct recipe; its 284 native field interfaces register/unload in KVM, with context/owner negatives retained. This is compiler gain, not admission gain; no option is enabled. Match A/B/C variants to WK's new baseline without inserted checks, measure whole-image admissions/frozen-name losses, then land by gain and finish tiers. |
| U | [E state preconditions and four step CSVs](../experiments/u-imports/loop-state-20261026/analysis.md): reordered the optional E candidate so the existing state comparison validates frames/stacks before iterator-depth inspection. Two fresh KVM guests retain all 22 verdict rows, ten executable sections and three separate native/BPF protocol results. No incompatible-frame crash or whole-image gain is claimed. Conditional E/F safety arguments now name verifier/source assumptions and map the existing evidence; F and effects code are unchanged. Post-A–D direct measurements still gate default integration; both frozen-list source results remain earlier evidence, without a new binding replay. |
| V | Dyn link: [F1 KVM report/CSV](../experiments/v-linking/f1-source-20261026/analysis.md) switches 14,398 native entries, covering 14,360/14,635 prepared source selections; 275 remain unsupported and only 28 replaced syscall paths have observed calls. Frozen source plans lose zero names; these are native staged exceptions, not admissions. [Natural-wait task transitions/CSV](../experiments/v-linking/task-image-20261026/analysis.md) pass 61 assertions for one complete same-source syscall unit, with isolated peers, rollback and native restore. Next: remaining generic F1 classes, [layout epoch prerequisites/CSV](../experiments/v-linking/layout-epoch-20261026/analysis.md), and transitions for arbitrary internal changed units. |
| RT | Dyn link: inode publication/RCU retirement, socket creation/accept tables, and an exclusive method of a shared scheduler-class object through `runtime.link.api.Session` and `tools/rt.py session` ([scheduler steps/CSVs](../experiments/rt-linking/scheduler-20261026/analysis.md)). The scheduler library and command preserve all five class addresses/table bytes and restore/retire one unchanged native method; inode/socket regressions retain 1,984/3,584 worker calls. Shared class selection affects all class users; it does not create a private task class. Next: changed scheduler shared-state compatibility, remaining method ABI/import classes, more filesystem/protocol lifecycles and later table changes, then whole-image F2. |
| WK | Matrix closed; results preserved. Sole direct-only census continues; compiler/framework repair remains uncommitted until whole-image gain and both frozen binding lists are measured. Completed cache collection releases 4.52 GB while preserving current object/IR paths. STATUS now reads V’s completed 14,360/20,965 native source coverage; eBPF count remains historical. Study and all three baselines remain completed. [Finished steps/CSVs](../experiments/wk-census-cache-20261026/analysis.md). |
