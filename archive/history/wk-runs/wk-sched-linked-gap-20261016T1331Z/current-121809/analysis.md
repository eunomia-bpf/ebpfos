# Compiled scheduler functions still outside the switch

**235/827 scheduler functions linked in place;277 across all modules.807 compile;572 compiled originals remain unlinked.** `wake_up_if_idle` is the latest1 logic arrival,0 forwarders. SCH's two RT-framework KVM arms each admit/link/restore277 with0 cold/controller errors;4,174 entry-byte checks match. All276 entries from its actual SCH276 predecessor remain identical; RT packet-cleanup276 is a separate resident/image cohort. Individual hits and current per-call cost remain unmeasured. [Scope counts](counts.csv), [SCH measured source](../../../../archive/experiments/sch-file-link/cpu-instance-nulls-20261016/analysis.md).

This worklist joins the latest235-linked membership to the **last completed** WK121809 census807/306/81. All827 compilation flags agree. Of572 unlinked compiled names,454 lack WK own-body admission;118 already have it and instead need runtime-entry/offer obligations. Conversely47 linked names lack that older WK body's admission: different contracts, providers and compilation recipes mean these measurements are **not one sequential funnel**. All805 retained KVM triplets and827 independent closure flags match this completed refresh.

| Normalized first stop | Functions | Logic | Owner |
|---|---:|---:|---|
| btf_prototype: native argument pointee must be scalar or a scalar-only struct | 80 | 11 | P / V |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 66 | 25 | P / V |
| link: native entry argument contract | 42 | 4 | SCH / RT / P |
| dependency not compiled | 38 | 37 | P / U / V / SC |
| ownership: # must be referenced or trusted | 26 | 26 | U / V |
| btf_prototype: arg## fixed memory cannot erase typed write authority | 21 | 21 | U / V |
| other: pointer store: destination is not writable | 21 | 21 | U / V |
| pointer_provenance: # invalid mem access 'scalar' | 20 | 20 | U / V |
| link: dependency not compiled in runtime offer | 15 | 14 | SCH / RT |
| link: no native entry trace site | 15 | 15 | RT |
| memory_write_authority: write into map forbidden, value_size=# off=# size=# | 14 | 1 | U / V |
| other: # type=untrusted_ptr_ expected=ptr_, trusted_ptr_, rcu_ptr_ | 14 | 14 | U / V |
| memory_bounds: access beyond BTF type bounds | 12 | 8 | U / V |
| link: native entry ABI selection refused | 11 | 8 | SCH / RT / P |
| link: native boundary refused (diagnostic rc -6) | 10 | 10 | P / V |
| link: outside live core text | 10 | 8 | RT |
| inline assembly | 0 | 0 | P |
| unimplemented opcode | 0 | 0 | U |

Rank uses normalized cause alone; logic/forwarder/instrumentation/init counts are breakdown columns, not grouping keys. [Every class](classes.csv), [all572 named stops, instruction positions, owners and raw refusal sources](functions.csv), [file totals](files.csv), [kind breakdown](kind-breakdown.csv). Inline assembly0 and unimplemented opcode0 among this compiled gap; dependency-not-compiled remains explicit. The20 uncompiled bodies are excluded from this denominator, though they can block compiled callers.

**Owner priorities:** V with P takes the80 scalar-only native-pointee stops first; preserve actual producer/ABI/lifetime rather than relabeling pointers. P/V separately owns66 referenced-type extents. U takes its largest source-proof class,26 referenced/trusted-pointer stops, retaining21 destination-writability and21 typed-write-authority stops as separate causes; confirm the landed linked-authority recovery before another rule. SCH with RT/P takes42 already-WK-admitted native-entry argument-contract refusals, using actual source/register contracts; no blanket weakening. Each repair needs one generic rule and a scoped affected-class rerun. Logic counts keep generated tracing from being presented as scheduler-policy progress.

**RT switch work:** every newly verified eligible function joins the next switch; do not wait for another module or the full image. Own-body admission alone does not satisfy native entry argument/return ABI, actual code-entry availability, real provider closure, image binding or live dispatch targets. The118 admitted-but-unlinked rows retain those explicit refusals. Retained matching closure-selection reports refine29 opaque emit rc1 cases; one missing detail stays visibly unclassified, never invented. Recovered missing-body names describe that runtime offer, not a claim that WK never compiled the source.

Raw readback: `results/wk-sched-compiler-refresh-20261016T121809Z/sched/linked-gap-current-121809/`; source tables, manifest, compressed reader and retained closure-selection snippets. This is a host join of committed measurements,0 new WK compilation/KVM/link calls. Source KVM configuration is4 CPUs/2GiB for the runtime switch versus4GiB for WK census. Historical2048 subprogram cap remains distinct from upstream256. No verifier budget or semantics changed, and no per-call timing claim is added.

**Immediate RT/SCH intake:** [all15 new logic admissions](new-verifier-intake.csv):12 are already linked and add0 new switch credit. `update_deadline` has no retained measured runtime refusal and should receive the normal next-switch eligibility/load check now. `wait_for_completion_io` and `wait_for_completion_io_timeout` both retain a runtime-offer refusal for `wait_for_common_io`; co-link its actual admitted provider closure before the next switch. The WK root receipts alone do not establish that provider's replacement-entry/ABI compatibility. Exact retained source member/hash is listed for each arrival.

[Ranked missing providers](blocking-callees.csv): __schedule/sched_balance_rq/wake_q_add each block37 of38 WK dependency-first-stop roots (overlap); wait_for_common_io blocks both newly admitted I/O wrappers in the runtime offer. WK's retained typed-source archive is `results/wk-sched-compiler-refresh-20261016T121809Z/sched/admitted-sources.zip`; the corresponding all-root module archive is `module-sources.zip`. Source extraction uses the documented `admitted_sources.py` handoff.

[Actual argument producers for all80 leading native-pointee stops](native-pointee-analysis.md):70 read-only untrusted memory/4 scalar/5 bounded memory/1 stack, with exact named-subprogram call/register witnesses and the11 nontracing members identified. This is a cause breakdown, not another failure cluster or admission gain.

**Evidence-scope correction:** 333 independently named bodies reject,121 remain unchecked because loading stops before their body check, and118 own-admitted names have separate runtime/link obligations. [Scope counts](verdict-scopes.csv). The earlier CSV labelled every nonadmitted row as an own-body stop; this correction preserves every verdict and cause count while recording actual own-body verdict, load PC and failed subprogram separately. The reference-extent66 class contains4 named-body rejections and62 unchecked loads; typed-write-authority21 contains11 rejections and10 unchecked loads. No unchecked load is counted as a rejection of its root.
