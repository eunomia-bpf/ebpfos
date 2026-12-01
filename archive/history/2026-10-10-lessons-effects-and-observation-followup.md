# Effects and observation lessons, 2026-10-10

This continues [the ownership/reporting review](2026-10-10-lessons-ownership-and-reporting-followup.md) from `aed5879e` through source [0da8e37c1e01327b7e202c61bc8537ecc60236e6](https://github.com/eunomia-bpf/ebpfos/commit/0da8e37c1e01327b7e202c61bc8537ecc60236e6). H1 owns [history through September](before-2026-10-problems.md), H2 owns [October 1–6](2026-10-01-to-06-problems.md), and LS owns this continuation of [October 6–10](2026-10-06-to-now-problems.md) and the shared index. Later source findings remain outside this fixed review.

## Review performed

Rechecked Git status first and reread CONTRIBUTING.md, design.md, implementation.md and lessons.md. Reviewed **41 intervening commits**, including the preceding review's delivery, current compiler controls, completed whole-image status and new prototype reports. The full parent chronology through the boundary contains **5,003 commits**, including **1,945 dated October 6 or later**. Compiler and current runtime findings came first; H1/H2 continue the earlier individual records.

The in-place Git scan covered **834 history files**, including **442 Markdown records**, **30 idiom files** and all **44 design-file revisions**. It read **71,426,383 bytes**, including design snapshots, expanding compressed text in memory. No design revision occurs in the delta; the changed [scalar-table idiom](../idioms/constant-tables.md) describes mutable fixed record fields and their stride proof. New history records preserve the counter-width, robust-pending and mixed-layout reports; updated workstream histories preserve the current compiler controls and the pre-completion WK checkpoint.

The [first full review](2026-10-10-lessons-review.md), [its continuation](2026-10-10-lessons-review-continuation.md), [ordered review](2026-10-10-lessons-end-state-review.md), [current continuation](2026-10-10-lessons-current-continuation.md), [era collection](2026-10-06-to-now-problems.md), [current-era follow-up](2026-10-10-lessons-current-era-followup.md), [entry/proof review](2026-10-10-lessons-entry-and-proof-followup.md), [registration/storage review](2026-10-10-lessons-registration-and-storage-followup.md) and ownership review retain coverage of the initial lessons, stopped workstreams and design pivots. Inventory counts describe source scope, not correctness or executed kernel coverage.

This workstream read retained evidence and performed documentation checks only; it reran no compiler, verifier, KVM or workload control. Canonical IR, BTF and images were never copied. Canonical stock #10 loop fixtures, dirty #63 native/context controls and the RNG control's matching L1 build remain distinct identities. Native carriers remain diagnostics rather than end-state runtime code. Inferred mechanisms and untested alternatives remain labelled.

## Four further traps, one file each

| Kind | Lesson | Evidence and limit |
| --- | --- | --- |
| Compilation and lifting | [Array-container recovery](../lessons/array-container-origin.md) | [6cf944a1](https://github.com/eunomia-bpf/ebpfos/commit/6cf944a1): two callback producers recovered; eight other stores unchanged. Flexible-tail relationships grant no allocation capacity; no immediate admission or KVM gain. |
| Compilation and lifting | [Record-stride wrap](../lessons/record-stride-wrap.md) | [dbee6e03](https://github.com/eunomia-bpf/ebpfos/commit/dbee6e03): a 24-byte row stride wraps onto another field. The unsupported case remains a source load; host controls retain the counterexample. |
| Measurement | [Independent random observations](../lessons/random-instruction-differential.md) | [802859b7](https://github.com/eunomia-bpf/ebpfos/commit/802859b7): 1,024 separate native/eBPF input pairs check defined relationships rather than random-word equality. Four bodies compile with the matching build; one admits, three stop before the verifier. |
| Measurement | [Unobserved random failure](../lessons/random-failure-unobserved.md) | [802859b7](https://github.com/eunomia-bpf/ebpfos/commit/802859b7): both guests report zero failures, so the conditional failure-result assertion never tests that branch. No distribution or speed claim. |

Each file contains the problem, dated evidence, cause, design trade-offs covering Linux fidelity, stock acceptance, performance, effort and design fit, decision/rule location, early recognition and related lessons. Findings appended to broader notes now have their own records.

## Eight existing records completed

| Kind | Lesson | Evidence and result |
| --- | --- | --- |
| Verification model | [Counter direction](../lessons/px2-loop-counter-direction.md) | [eed4da38](https://github.com/eunomia-bpf/ebpfos/commit/eed4da38): eight loads/32,768 matching comparisons. Countdown lowers static proof work but increases global work, with equal BPF/JIT size; no universal lowering rule. |
| Verification model | [Raw entry RCU depth](../lessons/raw-tracepoint-rcu-entry-depth.md) | [61cfccd1](https://github.com/eunomia-bpf/ebpfos/commit/61cfccd1): mistaken caller-equals-entry oracle rejects 12,288 delivered calls. Corrected oracle observes the wrapper's extra nesting level and all calls pass. |
| Verification model | [Saved RCU qualifier](../lessons/rcu-pointer-qualifier-after-unlock.md) | [61cfccd1](https://github.com/eunomia-bpf/ebpfos/commit/61cfccd1): local unlock revokes the saved parent's helper qualifier while a scalar read admits. Reload admits but can change source observations; no reload product rule. |
| Components and switching | [Mixed robust offsets](../lessons/robust-futex-exit-state.md#px1-robust-futex-mixed-offsets) | [67965a1f](https://github.com/eunomia-bpf/ebpfos/commit/67965a1f): 30 native cases; one list-wide offset cannot describe both node layouts and can select an unrelated owner-matching field. No compiled migration. |
| Components and switching | [Earlier traversal fault](../lessons/robust-futex-exit-state.md#px1-robust-futex-traversal-fault) | [94b18572](https://github.com/eunomia-bpf/ebpfos/commit/94b18572): 36 native cases; an inaccessible or unwritable earlier held node suppresses later cleanup, including a valid pending root. Bypassing loses the earlier lock's obligation. |
| Measurement | [Normalized bytecode export](../lessons/translated-bytecode-load-modes.md) | [61cfccd1](https://github.com/eunomia-bpf/ebpfos/commit/61cfccd1): the instruction-dump path rewrites internal probe modes. Live mapped reads establish no fault-handling conclusion from absent exported modes. |
| Infrastructure | [Audit import shadowing](../../docs/dev/lessons/px2-prototype-helper-import-shadowing.md) | [eed4da38](https://github.com/eunomia-bpf/ebpfos/commit/eed4da38): runtime lookup selects WK's audit after guest completion. Explicit helper loading repairs postprocessing; saved archives are audited without a guest rerun. |
| Infrastructure | [UART clock control](../lessons/uart-clock-transport-control.md) | [4b43788b](https://github.com/eunomia-bpf/ebpfos/commit/4b43788b): both explicit-route controls deliver 262,144 bytes, but the higher-clock sample is slower. Initial automatic routing supplies monitor output only; no admission measurement. |

## Recurrences and current state

Five existing records retain related findings without duplicate trap files. [Union embedding](../lessons/union-embedding-type-walk.md), [nested addresses](../lessons/nested-table-modular-addresses.md) and [machine effects](../lessons/machine-flags-and-atomicity.md) link the newly separated records. [Live mutable loads](../lessons/mutable-table-loads-stay-live.md) adds the fixed-record extension and the varied-update control beyond the original zero-initialized comparison. [Regressions](../lessons/regressions-before-new-rules.md) records the completed WK losses without per-rule attribution.

At the boundary [WK status](https://github.com/eunomia-bpf/ebpfos/blob/0da8e37c/experiments/wk-whole-kernel/STATUS.md) reports **13,851 compiled / 2,813 own-body admitted / 2,605 closure-complete**, each out of 20,965 original functions. On the same IR/BTF/stock guest cohort, deltas are **-42 compiled** (17 gained/59 lost), **-16 admitted** (37 gained/53 lost) and **+3 closure-complete** (23 gained/20 lost). A closure increase does not erase the admission losses. The run reuses 10,208 raw loads and performs 3,796 new KVM loads; its test entries are never executed. All-eBPF boot, BusyBox and compiled switching remain open.

## Data records and checks

This review creates `results/lessons-effects-review-20261010/` with compressed source inventory/chronology and documentation-check output. The [committed CSV extract](2026-10-10-lessons-effects-and-observation-followup.csv), below 1 MB, records its key counts and check verdict. The run shows source-review coverage and document consistency; it contains no compiler or guest execution result. This workstream deletes no raw output.

Six earlier review result directories now have CSV extracts beside their committed analyses: [current continuation](2026-10-10-lessons-current-continuation.csv), [era collection](2026-10-06-to-now-problems.csv), [era follow-up](2026-10-10-lessons-current-era-followup.csv), [entry/proof](2026-10-10-lessons-entry-and-proof-followup.csv), [registration/storage](2026-10-10-lessons-registration-and-storage-followup.csv) and [ownership/reporting](2026-10-10-lessons-ownership-and-reporting-followup.csv). These extract saved check logs rather than regenerating older result counts or claiming new execution.

Checks pass for all six requested sections, dates and evidence in **322 reviewed records**, unique index entries and one-sentence summaries, every source-boundary lesson, local links/anchors and parent commits/exact historical paths. Live H1/H2 and later prototype entries participate in index/link checks without a claim of complete section review here. A later prototype's bare index line was given its missing summary while preserving its entry. The index remains edited by individual literal patches; its former writer stays removed. Small steps stage explicit paths, commit on main and push normally; foreign product edits remain untouched.
