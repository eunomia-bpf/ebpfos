# SC call barriers, ranked against CORE.md

Completed WK `132432`: **1,928 CORE.md image members / 21,462 image roots**.
M2's `reachability` and `brute` count distinct roots reaching saved unresolved
calls or incomplete bindings. Sets overlap; these are priorities, not admissions.
All **2,051 current core rows** match M2's saved counts; four independent
traversals agree. [All 2,194 groups](../archive/experiments/sc-static-calls/priority-132432.csv): 3,514 unresolved
sites and 374 incomplete static bindings. [Analysis and checks](../archive/experiments/sc-static-calls/CODE-DEPENDENCIES-20261010.md).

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
| `__SCK__apic_call_read` | 1,485 | 14,368 |
| `struct bpf_prog.bpf_func` | 1,485 | 14,345 |

**Priority:** clock read, then the leading firmware/callback fields. APIC read
is the highest static binding; WK's compiled-closure counts are **8,937** for
APIC read and **8,932** for `ktime_get_with_offset`. The BPF program field
has unresolved executable-address producers; its two literal functions do
not close the set. APIC and clock retain unknown updates/writes. No SC-owned
admission losses. The completed headline is **2,904 own-body / 2,696
closure-complete** (+38/+37 overall); gains are not attributed to SC rules.

Latest completed WK `081925`: **17,217 compiled / 2,957 own-body / 2,735
closure-complete**. APIC read/write block **12,131 / 12,130** overlapping
compiled roots. Clock (`ktime_get_with_offset`) and firmware properties
(`fwnode_property_read_int_array`) each block **12,126**; their own failure is
an unresolved target set. The barrier table contains **2,186** such bodies.
The CORE/image table above remains the saved `132432` graph; these newer
compiled-root counts do not replace its population. The completed mixed-input
delta reports +9 own-body / +6 closure and four losses, all U's unregistered
`locked_or8`; none is SC-owned, and no isolated SC credit is established.
[WK counts/ranks CSV](wk-runs/wk-20261011T081925Z.md);
[named mixed-input delta](wk-runs/wk-20261011T081925Z-full-delta.md).

The [completed `111520` SC readback/CSV](../archive/experiments/sc-static-calls/WK-READBACK-111520-20261011.md)
retains those same compiled-root ranks and 2,186 unresolved-call bodies.
Its binding artifact is unchanged; the changed loop plugin gives +5 own-body
and -1 closure, with `tk_xtime_add` lost to a loop rejection (U). No SC credit
or SC-owned loss. The later SC output-effect rule awaits WK's next full run;
`114649` stopped before compilation at a missing source-object archive.

Completed WK `162136` now has **2,910 own-body / 2,699 closure-complete**
(+6/+3, no losses). Its compiled-closure ranking puts APIC read at **9,146**,
`do_swap` at **9,146**, `__sort_r` at **9,144** and clock read at **9,142**.
The CORE/image table above retains its explicitly saved `132432` graph scope;
these compiled-closure counts are a different population. APIC/clock still
retain unknown writes/updates. The [local-record rule](../archive/experiments/sc-static-calls/LOCAL-CALLBACK-RECORDS-20261010.md)
addresses those core sorting callbacks through actual stored values, without
closing public inputs or discarding the leading bindings' unknown effects.

The [private-helper continuation](../archive/experiments/sc-static-calls/PRIVATE-CALLBACK-HELPERS-20261010.md) removes
`do_swap` from two already specialized sorting contexts in WK's prepared IR.
Its 9,146 blocked compiled closures motivated the check; no admission gain is
predicted from that overlapping rank. The frozen CORE list does not contain
the two original callers or sorting helpers. APIC/clock remain first among
the saved CORE fields, and retain their unresolved source effects.

The [core registration span check](../archive/experiments/sc-static-calls/CORE-REGISTRATION-SPANS-20261010.md)
retains unregistration's copy and terminator as unknown writes in canonical
and prepared IR. Its allocation/index relation and the unavailable scheduler
effects remain prerequisites; no compiler change or admission gain is claimed.

Completed WK `222602`: **2,958 own-body / 2,737 closure-complete**, no
admission losses; compilation loses 29 in a combined compiler delta. The
[private-inlining scope repair](../archive/experiments/sc-static-calls/PRIVATE-INLINE-SCOPE-20261011.md) changes
eleven selected caller graphs; seven avoid added indirect calls. Recovery
is pending WK, and eighteen record-route callers remain unchanged. APIC read
blocks **9,314** compiled closures and clock read **9,310**. These overlap;
the CORE table above retains its saved graph scope. Both sets remain open.

Regression first: `kthread_flush_work` is the sole frozen CORE compilation
loss and blocks **9,301** compiled closures in `222602`. The
[record/assembly boundary repair](../archive/experiments/sc-static-calls/RECORD-ASSEMBLY-20261011.md) retains helper
calls in all nine CPU/context compile-loss callers, removing their 47 added
assembly sites. No new indirect call appears; WK recovery and admission are
pending. APIC/clock keep the priorities and unresolved effects above.

The [record-input repair](../archive/experiments/sc-static-calls/RECORD-INPUTS-20261011.md) keeps `__sort_r`
separate in the two open sorting wrappers, avoiding twelve imported indirect
calls in each scoped full-specialization graph. Known source comparators are
preserved; seven other selected failure graphs are unchanged. This is a
compilation-loss follow-up, outside frozen CORE, with no admission credit.
APIC/clock remain open and retain the leading priorities above.

The [frame/return-address effect repair](../archive/experiments/sc-static-calls/FRAME-EFFECTS-20261011.md) removes
sixteen false writers in twelve selected CORE functions. The saved WK writer
group spans 704 sites / 419 functions / 225 CORE members; it is a prerequisite
correction before image binding discovery, with no admission credit yet.
Other source effects and key updates retain APIC/clock's open sets.

The [instruction-effect lookup repair](../archive/experiments/sc-static-calls/EFFECT-LOOKUP-20261011.md) fixes an
observed discovery mutation in the shared readers. Its three-body core pair
preserves all 629 call effects and adds no unused metadata kind; 61 callback
controls pass. No target set closes or admission gain is predicted. APIC
read/write and clock retain their leading WK ranks and unresolved producers.

The [per-CPU selector repair](../archive/experiments/sc-static-calls/CPU-SELECTION-20261011.md) preserves original
storage identity and excludes three immediate helper selections from callback
calls/writes in two CORE scheduler functions. Other callback calls and writers
remain unresolved; APIC/clock stay open. WK's next matching-image run owns the
admission and closure delta; no gain is claimed from host checks.

Raw: `results/sc-code-dependencies-20261010.tar.gz` (`priority.json`,
`rank_saved.py`), reading WK `132432` in place and
[CORE-132432.csv](../m2-busybox-set/CORE-132432.csv). Earlier
[110731 ranking](../archive/experiments/sc-static-calls/priority-110731.csv), raw
`results/sc-producer-sites-20261010.tar.gz`, and
[035509 ranking](../archive/experiments/sc-static-calls/priority-035509.csv) retain their historical graph scopes.

| Observed target | WK 035509 next barrier |
| --- | --- |
| `native_apic_mem_read`, `noop_apic_read` | Closure-complete |
| `read_tsc` | Closure-complete |
| `acpi_pm_read` | Port I/O `IN32rr` lowering (P) |
| `read_hpet` | Segmented `MOV32rm` needs typed CPU/context storage (U) |
| `dummy_clock_read` | `local_clock`: segmented `INC32m` needs typed CPU/context storage (U) |
| `jiffies_read` | External `.data..cacheline_aligned` section (V) |

In the `035509` target check, unknown updates/writes and NULL initialization kept
APIC open despite two admitted targets, while clock closure retained four
unfinished dependencies. APIC NULL requires initialization, not a return-zero target.

The clock dependency above is the callee's actual compilation failure, from
WK's saved `per-function.jsonl.gz`; `dummy_clock_read` itself compiled but its
body was not checked. The [target CSV](../archive/experiments/sc-static-calls/wk-035509-targets.csv) includes that
callee row. This routes the prerequisite without closing the clock target set
or attributing an admission gain.

Focused source-effect checks preserve **217 store / 587 pointer-value rows**,
including **126 nonzero native identities**. Unresolved stores: scheduler 19,
reclaim 16, page free 12, allocator 11/9/10 (**77 total**). Requiring source
array-index bounds reopens nine unsafe data exclusions. Complete native
alternatives, source bounds and empty intervals constrain effects; unknown
inputs, changed layouts/strides, overruns and unguarded NULL arms supply no
pointer authority. Both leading target sets remain open.

Earlier WK comparisons: [073245](../archive/experiments/sc-static-calls/wk-073245-summary.csv),
[035509 targets](../archive/experiments/sc-static-calls/wk-035509-targets.csv); historical replay:
`results/sc-wk-hubs-20261010.tar.gz`.

Two RCU callback stores in the tracepoint registration writer now resolve to
`struct callback_head.func`, with compatible target prototypes; eight other
stores are unchanged. The type walk follows the first flexible-tail record
without inferring capacity. Raw: `results/sc-hub-source-20261010.tar.gz`
(`delta.json`, `summary.json`, controls). Both leading bindings remain open;
no predicted immediate gain, WK acceptance and KVM differential pending.
Earlier local-address repair: `results/sc-key-escape-20261010.tar.gz` (two of
67 hub rows changed; 804 core rows unchanged). APIC's external key's visible
users do not prove exclusivity.

[Allocated-tail effects](../archive/experiments/sc-static-calls/ALLOCATED-TAILS-20261010.md) additionally scope the
initial probe copy and NULL terminator to erased `tracepoint_func.func`
storage. Twenty-eight other focused summaries and all selected IR are
unchanged; both leading target sets remain open. Admission and differential
results await WK/KVM.

[Largest unclassified writer](../archive/experiments/sc-static-calls/PRIVATE-INDEX-PRECONDITIONS-20261010.md): 247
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
Earlier immutable-array specialization and compiler controls: [STATUS.md](../archive/experiments/sc-static-calls/STATUS.md),
`results/sc-private-callback-dependencies-20261009.tar.gz`.

[Full report](2026-10-10-sc-static-calls-rounds.md#callback-producer-priority-before-condensation). [Audit](../../results/docs-cleanup-sc-callback-producer-priority-20261010.tar.gz).
[Cleanup CSV](../archive/experiments/sc-static-calls/cleanup-sc-callback-producer-priority.csv).

The [lowered-footprint correction](../archive/experiments/sc-static-calls/LOWERED-FOOTPRINTS-20261011.md) retains
four decoded atomic writes in three scheduling/locking functions as data effects after
lowering. Other writers keep APIC/clock open. Image binding preparation
precedes inline lowering; the scoped correction predicts no immediate
admission gain. WK acceptance and differential execution remain pending.

[Original per-CPU initializers](../archive/experiments/sc-static-calls/PERCPU-INITIALIZERS-20261011.md) retain the
core timer's literal callback and five scheduler NULL entries after template
exposure. Ten unknown writes remain identical; APIC/clock stay open. Compiler
controls pass; acceptance and differential execution remain with WK/KVM.

The [core printk record-domain rule](../archive/experiments/sc-static-calls/RECORD-DOMAIN-EFFECTS-20261011.md)
removes 14 false unresolved writers across six saved CORE bodies (eight
assembly accesses, six stores). Those bodies reach 14,345–14,350 overlapping
image roots in the saved `132432` graph. Every enclosing native domain must
contain data, including members outside the initial child span; field identity
for wrapping indices remains unresolved. This reduces a shared prerequisite
of the leading APIC/clock target sets; other unknown writers keep them open.
No own-body or closure gain is claimed before WK's next full run.
