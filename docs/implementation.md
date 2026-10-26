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
| U | [Current C/E/F source composition and four step CSVs](../experiments/u-imports/current-composition-20261026/analysis.md): the changed retained C producer prepares 838 calls/500 functions and 316 native IR interfaces on all 20,965 canonical originals. Both C reports match; all 1,250 E tags survive, including 65 C-changed functions, and E ordering refusals hold. All 12,553 original type pairs and 3,124,011 field rows retain. Whole-source and both frozen instruction/use-order comparisons lose zero names or tags. E/F rules, permissions and budgets stay unchanged; effects retain 23 checkable/three allowed of 103 pairs. Separate C compiler failures remain 4,127; combined post-A–D admissions and E/F gains are pending. No new BPF compilation/KVM run. |
| V | Dyn link: [Boolean source-ABI F1 KVM report/CSV](../experiments/v-linking/f1-closed-abi-20261026/analysis.md) switches 14,647 native entries, covering 14,616/14,635 prepared source selections. The Boolean debug-representation rule restores one source C ABI and its two callers, adding one entry/five selections with no inserted instruction or check. Nineteen selections remain unsupported; 29 replaced syscall paths are observed. Both frozen source plans lose zero names; durable reference CSVs reproduce four preceding reports. These are native staged exceptions, not admissions. [Natural-wait task transitions/CSV](../experiments/v-linking/task-image-20261026/analysis.md) pass 61 assertions for one complete same-source syscall unit. Next: remaining F1 source/BTF/ABI classes, [layout epoch prerequisites/CSV](../experiments/v-linking/layout-epoch-20261026/analysis.md), and transitions for internal changed units. |
| RT | Dyn link: [private native-import steps/CSVs](../experiments/rt-linking/scheduler-private-imports-20261026/analysis.md) builds all nine prepared scheduler methods with eight original private callees. `runtime.link.api.Session` and `tools/rt.py session` each pass 14 operations/576 calls for a real deadline method, native matches and unload retirement; one executed native body remains a staged exception. Inode/socket regressions pass 1,984/3,584 calls. All 1,484 retained native preparations and frozen 3,707/1,465 source comparisons pass without losses; no eBPF admission gain. The isolated immutable-field lookup recovers 46 ABI rows, all still ownership-refused. Guest RAM/export-watchdog failures and one unretained initial planner object are reported separately. Next: 46 planner refusals, eighteen built methods awaiting execution, three further import plans, shared-state proofs and broader object lifecycles/later table changes, then whole-image F2. |
| WK | Matrix closed; results preserved. Sole direct-only census has 16,539/20,965 compiled originals and final field metadata for all 17,026 compiled units. Frozen compile coverage is 3,359/3,707 and 1,465/1,465; full source/closure and entry-binding results remain pending, so compiler/framework changes stay uncommitted. [Completed individual-guest recovery/CSVs](../experiments/wk-guest-transport-20261026/analysis.md) measures 32 interrupted objects with unchanged inputs and limits: seven own bodies admit and six complete loads succeed. Finished finite snapshots cover 896 programs, 353 own-body admissions and 343 complete loads; all tiers remain unrecorded, with no whole-image gain. [Mid-source collection CSV](../experiments/wk-mid-source-cache-20261026/results.csv) reports 2.236 GB released and all 17,026 IR/object paths retained. [Native Boolean-ABI intake/CSV](../experiments/wk-native-boolean-intake-20261026/analysis.md) records 14,616/20,965 canonical source selections and 14,647 native entry bodies; these remain staged exceptions, while verified eBPF coverage stays historical. The study retains 23 checkable pairs, three effects allowances and none also directly admitted; all source-assembly decisions remain confirmed. Livepatch, the trampoline and sched_ext retain two successful KVM copies each. STATUS commits remain at least thirty minutes apart and contain only finished steps. |
