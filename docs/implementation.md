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
| P | Verifier-scope A–D: [steps/CSVs](../experiments/p-verifier-scope-20261026/current-source/analysis.md). C adds 329 compiler outputs; B/D lose none and A retains its one non-frozen stack loss. D records 1,867 functions with zero admission delta by identical inputs. [C batch one/CSVs](../experiments/p-verifier-scope-20261026/current-source/ready-verification/C-snapshot-01/analysis.md) has one admitted/full-load root among 144, already admitted in the identical-ELF baseline. [C batch two/CSVs](../experiments/p-verifier-scope-20261026/current-source/ready-verification/C-snapshot-02/analysis.md) completes 93 additional disjoint loads, all stopped at unresolved symbols before verification. [Shared field tables/CSVs](../experiments/p-verifier-scope-20261026/current-source/field-transport/analysis.md) preserve frozen bytes and nine KVM verdicts. A/B finite batches and complete 15,247/13,977/6,140-function comparisons continue. A/B/C whole-image gains, ordered default integration and final tiers remain pending. |
| U | [Finite C/WK classes and four step CSVs](../experiments/u-imports/finite-C-WK-20261026/analysis.md): C’s completed 144-root snapshot has one own admission/one complete load, already admitted in the identical-ELF baseline; load stops rank 135 symbols, six prototypes and two pointer provenance. WK’s new 128-program batch has 37 own admissions/33 complete loads, led by 80 symbol stops. Two C E candidates stop before verification; the new loop refusal remains in strcmp under an admitted caller. Known-type writers number 74 C/eighteen WK; no field-authority refusal or F request is present. Two prepared WK wrappers remain source-unmeasured. Combined post-A–D and E/F whole-image gains remain pending; effects retain 23 checkable/three allowed of 103. No new U compiler/KVM run. |
| V | Dyn link: [Boolean source-ABI F1 KVM report/CSV](../experiments/v-linking/f1-closed-abi-20261026/analysis.md) switches 14,647 native entries, covering 14,616/14,635 prepared source selections. The Boolean debug-representation rule restores one source C ABI and its two callers, adding one entry/five selections with no inserted instruction or check. Nineteen selections remain unsupported; 29 replaced syscall paths are observed. Both frozen source plans lose zero names; durable reference CSVs reproduce four preceding reports. These are native staged exceptions, not admissions. [Natural-wait task transitions/CSV](../experiments/v-linking/task-image-20261026/analysis.md) pass 61 assertions for one complete same-source syscall unit. Next: remaining F1 source/BTF/ABI classes, [layout epoch prerequisites/CSV](../experiments/v-linking/layout-epoch-20261026/analysis.md), and transitions for internal changed units. |
| RT | Dyn link: [alias planning and combined class sessions/CSVs](../experiments/rt-linking/scheduler-alias-plan-20261026/analysis.md) restores five prepared methods across all 70 scheduler candidates, 16→21 with no losses. One 21-method native generation binds eight original callees and four original data allocations without new exports or kernel changes. `runtime.link.api.Session` and `tools/rt.py session` each pass 40 operations/3,648 calls across deadline, RT and fair class journals, twelve native comparisons and three unload/reload retirements. Three observed native bodies remain staged exceptions and add no new executed function names. All 150 host controls pass; both frozen lists retain identical planner facts and source contracts with zero losses; no eBPF admission gain. Exact planning inputs are now archived before later builds. Next: 49 planner-refused methods, eighteen built bodies awaiting execution, shared-state proofs and broader inode/socket lifecycles/later table changes, then whole-image F2. |
| WK | Matrix closed; results preserved. Sole direct-only census compiles 16,539/20,965 originals and retains final field metadata for all 17,026 compiled units. Frozen compile coverage is 3,359/3,707 and 1,465/1,465; full source/closure and entry-binding results remain pending, so compiler/framework changes stay uncommitted. [Latest finite continuation/CSVs](../experiments/wk-ready-verification-20261026-wave06/analysis.md) completes 128 unchanged objects: 36 own-body admissions, 33 complete loads, 31 reused verdicts and 97 fresh KVM programs, with every source-cache receipt reusable. Initial guests group up to four programs, retaining the existing individual missing-record retry and CPU/RAM/verifier settings. Finished disjoint batches total 1,280 programs, 474 own-body admissions and 447 complete loads, all tiers unrecorded; this is no whole-image gain. [Compiler/width readback and CSVs](../experiments/wk-scope-compiler-intake-20261026/analysis.md) retains every separate A-D outcome and both frozen compiler lists; C adds 299 originals and 30 helpers, and A retains one non-frozen stack loss. The native-result repair preserves all 17,026 baseline normalization outputs. [Completed separate-option verifier readback/CSVs](../experiments/wk-scope-verifier-intake-20261026/analysis.md) joins 168 overlapping option/function pairs against the saved 1,152-program baseline and completed compiler outcomes: 137 known before outcomes retain their admissions, with 31 pending; no whole-image option gain or final tier follows. Final tiers and admission order remain pending. Native coverage stays 14,616/20,965 canonical selections and 14,647 native entry bodies, all staged exceptions. The study retains 23 checkable pairs, three effects allowances and none also directly admitted. Livepatch, the trampoline and sched_ext retain two successful KVM copies each. STATUS commits remain at least thirty minutes apart and contain only finished steps. |
