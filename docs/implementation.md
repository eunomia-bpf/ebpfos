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
| P | Verifier-scope A–D: [step paragraphs/CSVs](../experiments/p-verifier-scope-20261026/current-source/analysis.md). D records 1,867/17,026 compiled functions with zero admission delta by identical inputs. C recovers 329 compiler outputs and registers 315 interfaces; 60 leaves gain zero admissions. The generic register-layout rule removes every A/B argument loss: B has zero compiler losses; A retains one stack-limit loss, outside both frozen lists. Load preparation now matches the baseline source/compiled-unit policy; 15,247 A, 13,977 B and 6,140 C inputs are under comparison with WK. Whole-image gains, ordered default integration and final tiers remain pending. |
| U | [Separate-option whole-image compiler classes and four step CSVs](../experiments/u-imports/option-compiler-20261026/analysis.md): A/B/C/D retain every original/helper outcome; C has 4,127 failures, led by typed storage 1,963 then indirect targets 1,836. C recovers 299 original/30 helper outputs and exposes 70 later failures. Its recoveries include 30 source E candidates and 156 known-type writers; E/F rules, permissions and budgets stay unchanged. Both frozen compiler lists lose zero outputs; C restores 29 older names, while A retains its explicit non-frozen stack loss. All 18 report controls and exact repeat pass. Effects retain 23 checkable/three allowed of 103 pairs. Combined post-A–D admissions and E/F gains remain pending; no new BPF compilation/KVM run. |
| V | Dyn link: [Boolean source-ABI F1 KVM report/CSV](../experiments/v-linking/f1-closed-abi-20261026/analysis.md) switches 14,647 native entries, covering 14,616/14,635 prepared source selections. The Boolean debug-representation rule restores one source C ABI and its two callers, adding one entry/five selections with no inserted instruction or check. Nineteen selections remain unsupported; 29 replaced syscall paths are observed. Both frozen source plans lose zero names; durable reference CSVs reproduce four preceding reports. These are native staged exceptions, not admissions. [Natural-wait task transitions/CSV](../experiments/v-linking/task-image-20261026/analysis.md) pass 61 assertions for one complete same-source syscall unit. Next: remaining F1 source/BTF/ABI classes, [layout epoch prerequisites/CSV](../experiments/v-linking/layout-epoch-20261026/analysis.md), and transitions for internal changed units. |
| RT | Dyn link: RT/fair interval methods share original kernel data through `runtime.link.api.Session` and `tools/rt.py session` ([steps/CSVs](../experiments/rt-linking/scheduler-imports-20261026/analysis.md)). All 67 remaining scheduler candidates are planned; a derived twelve-method class builds with four original scalar bindings and six public exports. Both interfaces pass 27 operations/2,880 calls with native matches and unload/reload retirement; two executed native bodies remain staged exceptions. Inode/socket/prior scheduler regressions pass 1,984/3,584/768 calls. Frozen 3,707/1,465 source comparisons and 1,484 native preparations lose zero names; no eBPF admission gain. Next: 46 planner-refused methods, nine private-import cases, ten built methods awaiting execution, three ABI refusals, shared-state proofs and broader object lifecycles/later table changes, then whole-image F2. |
| WK | Matrix closed; results preserved. Sole direct-only census finishes host compilation: 16,539/20,965 originals; all 17,026 compiled units have final field metadata. Frozen compile coverage is 3,359/3,707 and 1,465/1,465; full source/closure and entry-binding results remain pending, so compiler/framework changes stay uncommitted. [Completed finite snapshots/CSVs](../experiments/wk-ready-verification-20261026-wave03/analysis.md) cover 864 programs with 346 own-body admissions and 337 complete loads, all tiers unrecorded. Complete-load stops rank as 438 unresolved symbols, 39 pointer-provenance failures and 50 others; these snapshots supply no whole-image gain. The pilot freshness correction retains its 14 own-body/13 complete-load totals. Native source coverage is 14,611/20,965 in V’s completed frozen-source F1 KVM run; the verified eBPF headline remains historical. The completed change-study effects join retains 23 checkable pairs, three allowances and none also admitted directly; source-assembly confirmation preserves all decisions. [Study CSV](../experiments/wk-change-effects-20261026/results.csv). Livepatch, the trampoline and sched_ext each retain two successful KVM copies. STATUS commits remain at least thirty minutes apart and contain only finished measurements. |
