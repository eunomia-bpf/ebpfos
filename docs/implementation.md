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
| U | [Type-level authority candidate and four step CSVs](../experiments/u-imports/type-authority-20261026/analysis.md): generic F pre-load policy passes 8 KVM load verdicts, 18 policy/7 interface controls and 3 source/effects cases; wider authority still refuses forged/partial pointers and new source effects. All 3,111,102 saved permissions and both frozen declaration lists retain; neither exposed whole-image request gains authority, so default integration and whole-image gain remain pending. E retains its 22-verdict generic loop-rule candidate; source-contract selection and the post-A–D table remain open. All 87 differential controls and both frozen unchanged-source lists pass; no binding replay or program execution is claimed. |
| V | Dyn link: execute the 14,635 prepared relinkable functions at scale (F1), the layout-change epoch with migration, and per-task transition for changed units. |
| RT | Dyn link: automatic socket protocol-table binding at creation and accept, with retained code references, through `runtime.link.api.Session` and `tools/rt.py session` ([KVM steps/CSVs](../experiments/rt-linking/sockets-20261026/analysis.md)). Four socket tables execute in the test image; the generic literal-comparison refinement admits 28/44 canonical inode tables by address-use analysis. Next: inode cold preparation/publication and RCU lifetime integration, scheduler identity/order and shared-runqueue compatibility, later protocol-table changes, and whole-image F2. |
| WK | Matrix closed; results preserved. Stopped the census after its saved recipe exposed retired inserted checks; replacement compilation uses the existing direct-only policy and the same captured compiler/image. Seventy host controls pass; compiler/framework changes remain uncommitted until the whole-image gain and both frozen name lists are measured. Study and all three baselines remain completed. [Incident disposition/CSVs](../experiments/wk-census-recipe-recovery-20261026/analysis.md). |
