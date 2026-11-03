# Rung-1 verified share reachable by November 22

## Decision and one planning number

**Planning number: about 17% verified**, conditional on completing the bounded storage/view and original-write-scope work below. Nearby scopes give **14.7-21.2%**. The central scenario's sampling-only 95% interval is **14.11-20.51%**. This is a conditional engineering planning estimate, not a calibrated calendar forecast or a newly measured image share. Unknown successor barriers and delivery uncertainty are not included in that interval.

**Thirty percent by the freeze is not established.** Adding caller machine-semantics work gives a conditional 26.25% (22.11-31.07% sampling interval). Its interval crossing 30% proves neither reachability nor impossibility. If the assumed repairs fail to land or compose, the only whole-image anchor remains **2042/21236 = 9.62%**. The evidence does not support an unconditional numerical deadline confidence interval.

The passing cohort is **Native49/AOT51**, not the older November 1 01:50 pre-pass cohort. NUMS records 19194 trusted definitions. The denominator in `docs/measurement.md` excludes assembly-source functions and compiler aliases; M2 in `docs/paper-milestones.md` is 30% of running definitions. At the same 21236-definition population this requires **6371 verified**, **4329 additional** (22.55% of trusted definitions). A sample point estimate needs **57/250** additional admissions to cross 30%. Changed configurations or running populations need NUMS's recalculation. No six-number measurement or image promotion is performed here.

## Uniform sample and inspected evidence

[sample.csv](sample.csv) commits the list and per-function audit. Draw exactly 250 without replacement with `random.Random(20261103).sample(sorted(all_19194_trusted_names),250)`. Every function has the same inclusion probability. The draw contains **150 without own inline assembly and 100 with it**. Assembly is descriptive, not a filter or sampling stratum. The earlier 200/50 stratified draft is superseded and contributes no final calculation. Three missing PI assembly-inventory entries were read from retained PI IR before selection; missing inventory is never treated as no assembly.

All 250 frozen source bodies were inspected, with their direct callees and the complete available direct provider graph. The instruction inventory scans all **21233** main-module definitions; the retained extract contains **1177 bodies**. Actual IR aliases are resolved. Traversal continues through memory, allocation, context and callback providers, stopping at an existing production-proved reader route or the already-supported no-input scalar/void Native boundary. ELF section identity identifies `.static_call.text` trampolines; an initial target is not treated as a contract for all later mutable targets.

All **250 original exported compiled objects** are present and their actual x86-64 JIT disassembly was inspected: **17939 instruction rows**. Original pre-JIT BPF input paths in the retained `files.json` were retired. This is explicitly JIT-form inspection, not recovered BPF register-state evidence. Exact object paths, instruction/call counts and retained disassembly appear per row. Original source, JIT output and replay diagnostics serve different purposes. Existing LLVM, ELF and verifier tools were used; no product tool or alternative verifier was added.

Existing replays supply **202** sampled roots with later outcomes. **2** have an identified successful replay: `lpit_read_residency_count_address`, `test_ti_thread_flag`. The other **248** chains remain open. Distinct named error histories are {'1': 192, '2': 55, '0': 3}; these are across-version observations, **not simultaneous blocker totals**. A currently trusted row always has at least one residual rejection, even without a named diagnostic.

Each row records original/latest errors, the available whole observed sequence, named-class count, identified source obligations and their count, provider-chain witnesses, source location, compiled form and receipts. **All identified barriers are listed; absence of another barrier is not established for an open chain.** `current_total_blockers` retains that unknown. `source_obligation_count` counts distinct inferred work families, not independently observed verifier failures. Four rows have an explicit unresolved U obligation; the other open rows also retain successor risk. Static inspection cannot certify a hypothetical future verifier pass.

Examples:

- `component_match_add_release`: btf_prototype -> native_call_contract -> native_call_contract. component_match_add_release > __component_match_add > component_match_realloc > kfree > slab_free > free_to_partial_list > free_slab > __free_slab > __free_frozen_pages > free_tail_page_prepare > bad_page > add_taint > panic > vpanic [C]; component_match_add_release > __component_match_add > devres_node_add > add_dr > __do_trace_devres_log > __SCT__tp_func_devres_log [D]; component_match_add_release > __component_match_add > __devres_alloc_node [O]

- `free_pgt_page`: btf_prototype -> native_call_contract -> native_call_contract. free_pgt_page > memblock_free > memblock_phys_free > memblock_remove_range > memblock_isolate_range > memblock_double_array > panic > vpanic [C]; free_pgt_page > memblock_free > memblock_phys_free > memblock_remove_range > memblock_isolate_range > memblock_double_array > panic > vpanic > vsnprintf > pointer > restricted_pointer > has_ns_capability_noaudit > cap_capable > __do_trace_cap_capable > __SCT__tp_func_cap_capable [D]; free_pgt_page > memblock_free > memblock_phys_free > memblock_remove_range > memblock_isolate_range > memblock_double_array > panic > vpanic > vsnprintf > string [O]

- `lpit_read_residency_count_address`: pointer_provenance -> pointer_provenance -> verified. Identified replay is verified.

- `test_ti_thread_flag`: pointer_provenance -> verified. Identified replay is verified.

## Generic mechanisms

| Code | Capability | Sample incidence |
| --- | --- | ---: |
| P | pointer capability and source-contract propagation | 177 |
| A | caller machine semantics via checked lowering | 97 |
| W | original field and write-scope authority | 115 |
| E | enclosing-object extents and offset bounds | 66 |
| G | exact original/native storage binding | 80 |
| C | typed callback targets and protocols | 181 |
| T | returned-value ABI/provenance | 25 |
| M | complete Native memory-footprint/effect contracts | 196 |
| S | Native machine/atomic/context effects | 192 |
| O | Native returned-object ownership/lifetime | 168 |
| R | read-only provider body/import binding | 12 |
| B | BTF and promoted source/native ABI | 11 |
| L | loop/recursion/verifier resources | 2 |
| V | variadic ABI transport | 27 |
| D | mutable Linux static-call binding contracts | 177 |
| U | unresolved evidence | 4 |

Incidence is not admission gain. D occurs in **177** functions through provider closures: a Native memory proof cannot ignore mutable static-call targets. M/S/O/C/D are independent work families, not one catch-all Native-contract repair. Operations may already be handled in a combined compiler, so the inventory can overstate work; missed successors can understate it. It is neither a second verifier nor a proved ceiling.

For each provider the selected route is body import where the existing reader predicate proves it, otherwise Native interface/effect derivation. These are alternative strategies, not two requirements for the same boundary. The screen does not optimize over all alternative inlining, callee-verification or specialization routes. Another route may change the ranking.

## Cumulative curve, largest incremental gain first

Start with the identified successful replay rows. Add the remaining single capability that clears the most **entire sampled requirement sets**, breaking ties by uncovered incidence and then stable code order. A function contributes only when all its identified families are present. This is a nested curve; increments cannot be summed as independent wins. `config.json` records each step's credited function names. U is not a deliverable mechanism.

'Would verify' here means **would clear the inspected requirement set if it is sufficient**. It does not assert an executed load for hypothetical code. Unknown successors are assumed absent for included rows. This strong assumption prevents treating the curve as a deadline forecast.

| Step | Added capability, cumulative | Sample conditionally clear | Increment | Projected cohort share | Sampling-only 95% interval |
| --- | --- | ---: | ---: | ---: | ---: |
| 0 | existing successful replay observations | 2 | - | 10.34% | 9.71-12.19% |
| 1 | P: pointer capability and source-contract propagation | 6 | 4 | 11.78% | 10.43-14.25% |
| 2 | A: caller machine semantics via checked lowering | 10 | 4 | 13.23% | 11.38-16.13% |
| 3 | W: original field and write-scope authority | 16 | 6 | 15.40% | 12.98-18.80% |
| 4 | E: enclosing-object extents and offset bounds | 22 | 6 | 17.57% | 14.69-21.36% |
| 5 | G: exact original/native storage binding | 28 | 6 | 19.74% | 16.48-23.85% |
| 6 | C: typed callback targets and protocols | 39 | 11 | 23.72% | 19.89-28.30% |
| 7 | T: returned-value ABI/provenance | 44 | 5 | 25.52% | 21.47-30.28% |
| 8 | M: complete Native memory-footprint/effect contracts | 47 | 3 | 26.61% | 22.43-31.46% |
| 9 | S: Native machine/atomic/context effects | 58 | 11 | 30.58% | 26.02-35.73% |
| 10 | D: mutable Linux static-call binding contracts | 71 | 13 | 35.28% | 30.34-40.69% |
| 11 | O: Native returned-object ownership/lifetime | 198 | 127 | 81.20% | 76.21-85.56% |
| 12 | V: variadic ABI transport | 222 | 24 | 89.88% | 85.77-93.13% |
| 13 | R: read-only provider body/import binding | 233 | 11 | 93.85% | 90.38-96.36% |
| 14 | B: BTF and promoted source/native ABI | 244 | 11 | 97.83% | 95.36-99.19% |
| 15 | L: loop/recursion/verifier resources | 246 | 2 | 98.55% | 96.36-99.60% |

Projection is `(2042 + 19194*k/250)/21236`. The intervals are pointwise: they invert finite-population hypergeometric tails at 0.025 and transform those endpoints. They are not simultaneous curve bands and do not account for choosing the greedy order or planning scopes using the same sample. They cover sampling variation in this fixed classification scenario, not unknown successors, model sufficiency, implementation, alternative routes, integration or time. A curve step above 30% is a research dependency statement, not a delivery commitment.

## Freeze scope and excluded mechanisms

The planning point assumes G/P/E/B/T/R plus W; nearby scopes withhold W or also complete C. It assumes these capabilities cover the inspected cases by November 22, add no baseline loss, compose in one image, and expose no additional blockers. The sample establishes none of those delivery assumptions. This is a conditional scope budget; it is substantially broader than today's demonstrated repairs.

| Conditional delivered scope | Sample functions | Projected share | Sampling-only 95% interval |
| --- | ---: | ---: | ---: |
| views | 14/250 | 14.68% | 12.43-17.92% |
| views_and_write_scopes | 20/250 | 16.85% | 14.11-20.51% |
| plus_callbacks | 32/250 | 21.18% | 17.70-25.48% |
| plus_caller_machine_semantics | 46/250 | 26.25% | 22.11-31.07% |

For scheduling, **full M/S/O/D closure and unrestricted A are excluded from the freeze estimate**: no completed generic implementation plus whole-class result demonstrates these broad capabilities. Some bounded members may finish; this exclusion is not a proof that nineteen-day completion is impossible. V has a verified focused transport fixture, but argument transport cannot discharge formatting/provider effects. There is insufficient evidence to mark any allowed mechanism as mathematically impossible before the freeze; the honest status is unbudgeted and unproven, not a fabricated delivery date.

The first-ranked immediate capability in the cumulative curve is **P: pointer capability/source-contract propagation**, clearing four additional sampled sets beyond the two identified successful rows. For the next native-call turn, apply that priority to actual provider argument/result memory contracts and retain S/D/O/C as visible residuals; do not claim incidence as verified gain. Full Native memory-effect work alone does not clear callers whose binding/context/lifetime protocols remain unresolved.

No inspected proof capability is inherently design-forbidden. The following shortcuts are **forbidden** and receive zero credit: accepting arbitrary Native instruction blobs as verified; blanket complete-memory tags without provider proof; unchecked scalar-to-pointer capabilities; weakening typed-store, field or lifetime checks; function-specific annotations; moving verifier rejects to native; pre-compiler filters; arbitrary loop caps/truncation; and added ordinary-path checks or wrappers. Native sequence blobs cannot verify *in their current representation*; their source functions may still verify after permitted generic lowering.

**Functions proved never verifiable: none.** Every sampled function already compiled and JIT-emitted in the trusted tier. Rejection or a missing semantic model is not a proof of permanent impossibility. Invalid-input behavior may need a justified interface contract, not an invented annotation. There is no sound permanent blacklist from this evidence and no proof that 30% is theoretically impossible.

## Actual class gains and finished in-flight experiment

The coordinator's latest whole-class outcomes are native_sequence **0 -> 14 / 4956**, native_call_contract **0 -> 14 / 4887**, pointer_provenance **14 -> 132 / 3471**, and btf_prototype **17 -> 20 / 1753**. Controlled increments are 14, 14, 118 and 3. Repeated/common baselines and independently tested compiler/kernel combinations must not be added as a new whole-image total.

Before the uniform-sample instruction, an original-write-authority experiment was in flight. It was rechecked and finished, with no subsequent repair launched. The existing frozen field tool reads **original Native49 IR and native BTF**, never proposed replacement bodies. It reports 65828 sites: 9672 field, 3745 global, 38984 unresolved, and 2980 functions with fields; peak RSS is 1353692 KiB. Both real KVM arms offer the same 161 canonical field-authority roots with identical BPF objects, frames, pools and Native49 kernel. The candidate only supplies the original-source table through the existing export path.

**Verified 0 -> 0 / 161; trusted 161 -> 161; native 0 -> 0.** Ten clear field authority but next fail on native contracts (9) or pointer provenance (1); 151 retain field authority. [authority-results.csv](authority-results.csv) records every root. This result reinforces the need to measure full admissions. Setup import-path and compiler-helper/canonical-root join errors offered no loads and receive no outcome credit. No production repair is landed in this turn.

## Cleanup, extractor attribution and review

Owned superseded outputs were removed first, after checking current config/script references and live process paths. Reclaimed **5439398628 logical file bytes**, with **at least 5386928128 allocated bytes** independently confirmed. Analysis, CSVs, receipts and named/current inputs remain. The protected passing rung-1 and rung-2 inputs were untouched. Prior-turn deletions are not counted again. Receipts and the per-file list are under `results/verify-reachable-2026-11-03/`.

The reported profile's `units` resolves to `/workspaces/UNITS-inputs/compiler/units`, 5572360 bytes, built October 31 06:37:22 UTC, before e40cb68700 (November 3 08:41 UTC). It contains the old `SharedTypeMetadata::retain(Function&,...)`. The November 1 generic fix **7fea46a53d** shares global/native-declaration types too. Its report, `experiments/p-compiler/global-type-sharing/analysis.md`, already records a near-19-GiB frozen-reader observation and controlled exact-output RSS 122964 -> 58896 KiB, with unit and KVM passes. Thus the old binary has **no direct e40 implementation change**, and a documented preexisting growth path exists. The exact argv/input of the ended coordinator-observed invocation was not recovered, so an indirect input effect is **not excluded**. A separate Native-call receipt reads frozen November 1 IR but is not that invocation. No new whole-rung peak comparison is claimed and no protected compiler profile was changed.

Independent final re-review reproduced the exact seed/list, all cumulative counts and greedy choices, and the hypergeometric endpoints using exact integer-combination tails. Fresh plan/result reviews corrected denominator and sampling, full-set gain ranking, native-contract classification, transitive provider/ELF identities, alternative repair routes, across-version error interpretation, uncertainty and memory attribution. The final sample uses uniform finite-population intervals and ASCII reporting. This is a source-supported work inventory with explicit open chains, not a guarantee that all latent verifier barriers were identified. It adds no product tool or test, changes no tier decision or typed-store rule, and runs no `tools.eval measure`. This turn ends when the owned records are pushed; the next turn returns to native-call contracts.
