# Repeated component analysis rebuilt shared facts

Component analysis repeatedly scanned whole collections, rebuilt the same lookup sets and sliced the same function bodies while answering smaller queries. These operations preserved the intended analysis but made its implementation do redundant work as the selected closure grew. This is a compiler build-cost problem, distinct from verifier state growth or runtime execution cost. The growth mechanism is inferred from the complete source patches; those patches supply no timing comparison. [Initial indexing](https://github.com/eunomia-bpf/ebpfos/commit/3b8f0ac8), [body caching](https://github.com/eunomia-bpf/ebpfos/commit/7c119117).

## What happened

On 2026-10-10 the [complete WK compilation checkpoint and CSV](../history/wk-runs/wk-20261010T132432Z-compiler-checkpoint.md)
record a related host-audit recurrence. Its first script rebuilds the entire
baseline CSV name set inside a per-row membership generator. The audit is
interrupted with exit 130 while parsing that CSV; `audit-first.py.gz` and
`audit-first-console.log.gz` preserve the source and KeyboardInterrupt.
There is no completed first-arm timing or comparative speedup. Loading the
baseline inventory once permits the corrected 1.971111-second saved-output
audit to check all 7,160 terminal failure exits, the original failure partition
and fifteen independent reverse-graph blocker counts. No compiler/KVM call,
parent row change or watcher interruption occurs. This is diagnostic metadata
work rather than September compiler cost or whole-image incremental timing.

On 2026-09-24 the old request generator accumulated a sequence of cost repairs. At 15:55 [3b8f0ac8](https://github.com/eunomia-bpf/ebpfos/commit/3b8f0ac8) indexed incoming calls by provider and immutable addresses by caller, replacing repeated scans of all selected calls and all addresses. At 16:05 [96331126](https://github.com/eunomia-bpf/ebpfos/commit/96331126) moved construction of a typed-pointer-load set outside the per-instruction window. At 16:15 [6ede4305](https://github.com/eunomia-bpf/ebpfos/commit/6ede4305) cached a function's code bytes within a pointer query; at 16:41 [7c119117](https://github.com/eunomia-bpf/ebpfos/commit/7c119117) shared those immutable body slices across queries and recursive visits within one packing operation. These are source changes, not retained measurements of elapsed build time.

Two intermediate changes reduced expensive queries: [913954ed](https://github.com/eunomia-bpf/ebpfos/commit/913954ed) first checked whether a pointer copy had been integerized before checking whether the result was dereferenced; [afd20eee](https://github.com/eunomia-bpf/ebpfos/commit/afd20eee) restricted analysis to copies whose sources had relevant pointer lineage. In the evening [696669ac](https://github.com/eunomia-bpf/ebpfos/commit/696669ac) replaced a linear search for the next subprogram entry with a binary search, and [14f1a0b0](https://github.com/eunomia-bpf/ebpfos/commit/14f1a0b0) indexed caller sites and exit instructions instead of scanning them for each query. The complete patches add no test fixture or named results directory; their one-line commit bodies give no numerical cost claim.

Some repeated work depended on changing analysis state. [42343a60](https://github.com/eunomia-bpf/ebpfos/commit/42343a60) maintained whether pseudo-stub output places were active as the preserved-place set shrank, instead of rediscovering that state for every frame-budget check. [8f9ee0d0](https://github.com/eunomia-bpf/ebpfos/commit/8f9ee0d0) cached a return summary together with reached call sites and a revision, recomputing when a reached callee's return summary changed. Finally [f542d0dd](https://github.com/eunomia-bpf/ebpfos/commit/f542d0dd) avoided a second arena-cast analysis when no pointer-copy scalarization had occurred. This records what those source optimizations did; it does not validate the retired projections or their verification subject.

The [design of that day](https://github.com/eunomia-bpf/ebpfos/blob/ab7a50ea/docs/design.md) still described native/eBPF migration scaffolding. Today's [Compilation and P9](../../docs/design.md) require C++ LLVM passes, whole-program inputs and compilation at kernel scale. The useful lesson is the cost and dependency discipline; the old Python generator is historical evidence, not a product implementation to restore.

## Root cause

The code organized work by the query being answered rather than by the immutable data shared by those queries. A scan over every selected call repeated for every provider, and an allocation or byte slice repeated at each worklist visit, multiply build work without discovering new facts. Inference: the indexed cases remove the corresponding product of query count and collection size; the actual dominating cost and net memory/runtime change require measurement. [Original scans and replacements](https://github.com/eunomia-bpf/ebpfos/commit/3b8f0ac8), [per-visit slicing](https://github.com/eunomia-bpf/ebpfos/commit/6ede4305).

Immutable bodies and mutable conclusions have different cache conditions. A body keyed by its owner can be shared within one operation over fixed input bytes. A return conclusion depends on the callee facts reached by that query; the revision repair explicitly tracks those dependencies. Inference: reuse becomes unsound if a later implementation omits a dependency or extends such a cache across different input code without invalidation. No stale-cache failure is demonstrated by these patches. The shrinking preserved-place set likewise permits a monotone update only while that monotonicity remains true. [Body-cache scope](https://github.com/eunomia-bpf/ebpfos/commit/7c119117), [return revisions](https://github.com/eunomia-bpf/ebpfos/commit/8f9ee0d0), [frame-state updates](https://github.com/eunomia-bpf/ebpfos/commit/42343a60).

## Options and trade-offs

Repeated scans are simple and minimize retained auxiliary structures, but can make kernel-scale compilation expensive. One-time indices and immutable shared views use memory and require careful key/duplicate handling, while preserving the same Linux program and verifier request if they return the same facts. Dependency-aware summary caches avoid recomputation at the cost of invalidation logic. Cheap necessary-shape filters reduce queries with little retained memory, but need evidence that they exclude no relevant source case. None of these changes grants an additional verifier capability or proves source equivalence. [Index/filter choices](https://github.com/eunomia-bpf/ebpfos/commit/3b8f0ac8), [lineage filter](https://github.com/eunomia-bpf/ebpfos/commit/afd20eee), [summary cache](https://github.com/eunomia-bpf/ebpfos/commit/8f9ee0d0).

Adding workers alone can repeat the same scans and increase memory pressure; this is an available option, not a measured September result. Today's implementation should share immutable IR/BTF views and keep compiler analysis caches separate from any runtime code cache. It should preserve all source operations and stock-verifier semantics, using C++ analysis infrastructure rather than copying canonical inputs or reviving post-codegen projections. [Design P2–P4/P9](../../docs/design.md), [workspace and safety rules](../../CONTRIBUTING.md).

## Decision and rule location

The September generator adopted indexing, scoped body reuse, necessary-shape filtering and dependency-aware reuse in the cited patches. The current rule lives in [design Compilation/P9](../../docs/design.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md): generic C++ compilation, faithful Linux semantics, the current verifier rules and shared canonical inputs. These source repairs are historical; their numerical build benefit is **unmeasured in the retained patch evidence**. Efficient full-kernel compilation remains a current implementation objective, not a speedup established by this audit. [Current work](../../docs/implementation.md).

## Notice it early

When compile time grows with component or query count, inspect per-pass call counts and the number of collection elements visited, body copies and recomputations. Compare analysis answers with a simple uncached implementation on repeated entries, duplicate calls and changing callee summaries; check the actual scope of immutable inputs and the dependencies of cached conclusions. These are proposed diagnostics, not experiments run here. Use elapsed time and memory to decide whether an index or cache matters, and distinguish compiler cost from verifier state count and guest performance. [Observed implementation patterns](https://github.com/eunomia-bpf/ebpfos/commit/14f1a0b0), [dependency revision repair](https://github.com/eunomia-bpf/ebpfos/commit/8f9ee0d0).

## Related lessons

[Repeated recursive source-closure walks](repeated-recursive-source-closure-walks.md) records October orchestration graph reuse and measured host timings; the September repairs here concern compiler-query scans and have no timing comparison. [Offline cache validity](offline-cache-validity.md) covers reuse across completed inputs, rather than the scoped immutable-body cache here.

## Per-instruction diagnostic formatting, 2026-10-15

The [SC source-domain check/CSV](../archive/experiments/sc-static-calls/WRITER-DOMAINS-20261015.md)
interrupts an instruction-printing diagnostic after175.892780 seconds with no
result. The corrected structured-operand query completes in65.930137 seconds;
its output schema differs, so this is no comparative speedup. LLVM18's
`ModuleSlotTracker.h` documents sharing module/function metadata incorporation
across prints; the query instead reuses source instruction IDs and explicit
operand roles. A following matching-descriptor query completes in67.783745
seconds after scratch-analysis cleanup. These are scoped host observations,
not whole-image compilation or workload timing. All commands, source and
initial failed diagnostics remain in
`results/sc-writer-origins-20261015/evidence.tar.gz`.


## Native catalog reporting recurrence,October17

The [WK8471 handoff/CSV](../history/wk-runs/wk-string-catalog-20261017T000152Z/handoff.md) stops a host publication reader before publication because its candidate-entry comprehension rebuilds and JSON-serializes the old8194-entry set once per new row. The corrected reader constructs that immutable set once. The interrupted and corrected source/receipt stay compressed under `results/wk-string-catalog-20261017T000152Z/`;the existing one4CPU/4GiB bootstrap is not repeated,and the fix changes no compiler/verifier/runtime result. No completed first-arm timing or comparative speedup is inferred. This is the same baseline-membership trap recorded above,now in declaration reporting.
