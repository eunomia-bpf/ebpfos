# SC call barriers, ranked against CORE.md

WK `035509` preparation graph: **1,928 CORE.md image members / 21,462 image roots**.
M2's existing reachability tool counts distinct roots reaching actual unresolved
call sites or incomplete static binding entries. Mixed field flows stay grouped;
fieldless flows are grouped by their caller. Sets overlap; these are priorities,
not predicted admissions. The twelve counts below are unchanged from the earlier
graph, although its 2,081-member core is no longer the current CORE.md set.

| Rule | Functions newly admitted | Differential test |
| --- | ---: | --- |
| Refresh priorities from saved WK call sites using M2's graph tool | 0; compiler unchanged | Four independent graph traversals; no execution |

[All 2,182 groups, sites and source reasons](priority-035509.csv) cover 3,514
unresolved indirect sites and 374 incomplete static bindings. Raw analysis:
`results/sc-call-priority-035509-20261010/summary.json`, retained as
`results/sc-call-priority-035509-20261010.tar.gz` after publication.
[Report script](rank-call-barriers.py) imports M2's `reachability` and `brute`;
all 22,128 saved M2 node counts match. Inputs are
`results/wk-20261010T035509Z/{functions.tsv,field-bindings.json,static-bindings.json}.gz`,
`results/m2-core-wk-035509-20261010.tar.gz`, and [CORE-035509.csv](../m2-busybox-set/CORE-035509.csv).
No IR/BTF/image copy, compiler or verifier batch.

| Binding / value source | Core roots | Image roots |
| --- | ---: | ---: |
| `struct clocksource.read` | 1,491 | 14,389 |
| `struct fwnode_operations.get_parent` | 1,490 | 14,367 |
| `struct fwnode_operations.put` | 1,490 | 14,364 |
| `struct pmu.pmu_enable` | 1,489 | 14,353 |
| `struct pmu.pmu_disable` | 1,489 | 14,352 |
| `struct regex.match` | 1,489 | 14,349 |
| `struct fwnode_operations.get` | 1,488 | 14,352 |
| `struct event_command.count_func` | 1,488 | 14,348 |
| `struct event_command.trigger` | 1,488 | 14,348 |
| `struct pmu.del` | 1,488 | 14,348 |
| `struct wait_queue_entry.func` | 1,486 | 14,349 |
| `__SCK__apic_call_read` | 1,485 | 14,368 |

**First priority:** completed WK `073245` ranks APIC read at **8,922 compiled
closures**; `ktime_get_with_offset` at **8,917** through open clock read.
No SC-owned admission regressions. [Current counts and named barriers](wk-073245-summary.csv).

| Observed target | WK 035509 next barrier |
| --- | --- |
| `native_apic_mem_read`, `noop_apic_read` | Closure-complete |
| `read_tsc` | Closure-complete |
| `acpi_pm_read` | Port I/O `IN32rr` lowering (P) |
| `read_hpet` | Segmented `MOV32rm` needs typed CPU/context storage (U) |
| `dummy_clock_read` | `local_clock`: segmented `INC32m` needs typed CPU/context storage (U) |
| `jiffies_read` | External `.data..cacheline_aligned` section (V) |

Unknown updates/writes and NULL initialization keep APIC open despite two admitted targets. Clock closure retains four unfinished dependencies. APIC NULL requires initialization, not a return-zero target.

The clock dependency above is the callee's actual compilation failure, from
WK's saved `per-function.jsonl.gz`; `dummy_clock_read` itself compiled but its
body was not checked. The [target CSV](wk-035509-targets.csv) includes that
callee row. This routes the prerequisite without closing the clock target set
or attributing an admission gain.

Focused source-effect checks preserve **217 store / 587 pointer-value rows**,
including **126 nonzero native identities**. Unresolved stores: scheduler 19,
reclaim 16, page free 12, allocator 11/9/10 (**77 total**). Requiring source
array-index bounds reopens nine unsafe data exclusions. Complete native
alternatives, source bounds and empty intervals constrain effects; unknown
inputs, changed layouts/strides, overruns and unguarded NULL arms supply no
pointer authority. Both leading target sets remain open.

Completed WK `073245`: **2,856 own-body / 2,650 closure-complete**. The
2,168 indirect and 134 binding barrier members are identical to `035509`;
the one admission loss belongs to V. [Counts and loss](wk-073245-summary.csv),
earlier [target verdicts](wk-035509-targets.csv), and [analysis](STATUS.md).
Earlier replay: `results/sc-wk-hubs-20261010.tar.gz` (`001808` summary, losses, targets).

Two RCU callback stores in the tracepoint registration writer now resolve to
`struct callback_head.func`, with compatible target prototypes; eight other
stores are unchanged. The type walk follows the first flexible-tail record
without inferring capacity. Raw: `results/sc-hub-source-20261010.tar.gz`
(`delta.json`, `summary.json`, controls). Both leading bindings remain open;
no predicted immediate gain, WK acceptance and KVM differential pending.
Earlier local-address repair: `results/sc-key-escape-20261010.tar.gz` (two of
67 hub rows changed; 804 core rows unchanged). APIC's external key's visible
users do not prove exclusivity.

[Allocated-tail effects](ALLOCATED-TAILS-20261010.md) additionally scope the
initial probe copy and NULL terminator to erased `tracepoint_func.func`
storage. Twenty-eight other focused summaries and all selected IR are
unchanged; both leading target sets remain open. Admission and differential
results await WK/KVM.

[Largest unclassified writer](PRIVATE-INDEX-PRECONDITIONS-20261010.md): 247
writes remain unresolved because private actual inputs first load a pointer
through an unbounded eight-entry array index. A non-NULL-select candidate
changes none of 30 registration/clock summaries and is withheld.

Raw ranking: `results/sc-core-container-effects-20261010.tar.gz` (`priority/`).
Target replay: `results/sc-hub-verdicts-20261010.tar.gz`
(`bindings.json`, `verdicts.json`, `hubs.json`, `checks.json`, `check.py`).
Source checks: `results/sc-integer-address-erasure-20261010.tar.gz`
(numeric address-origin repair; all 804 focused rows unchanged);
`results/sc-array-index-effects-20261010.tar.gz`;
`results/sc-indexed-code-erasure-20261010.tar.gz`;
`results/sc-array-member-effects-20261010.tar.gz`.
Earlier immutable-array specialization and compiler controls: [STATUS.md](STATUS.md),
`results/sc-private-callback-dependencies-20261009.tar.gz`.

[Full report](../../docs/history/2026-10-10-sc-static-calls-rounds.md#callback-producer-priority-before-condensation). [Audit](../../results/docs-cleanup-sc-callback-producer-priority-20261010.tar.gz).
[Cleanup CSV](cleanup-sc-callback-producer-priority.csv).
