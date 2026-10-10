# Preparation cache hits still repeated large recursive source walks

Restoring prepared code did not eliminate repeated traversal of the source call graph. Many roots repeatedly reached the same large mutually recursive group. This added host preparation cost even when no compiler or verifier ran; caching successful load objects alone could not remove it.

## What happened

On 2026-10-10 [7f9546e6](https://github.com/eunomia-bpf/ebpfos/commit/7f9546e6) introduced shared recursive-group reachability for incremental preparation. [Analysis and CSV](../history/wk-runs/wk-20261010T035509Z-graph-reuse.md) cite compressed sources, commands, per-root results and independent audit under `results/wk-20261010T035509Z/graph-reuse/`. The 21,322-node frozen inventory has 24 recursive groups containing 1,602 members; the largest has 1,501 functions. For all 21,322 roots, new and old member sets, unavailable dependencies and indirect-edge flags match exactly. No compiler or KVM guest was launched.

Summed graph calls for all roots take 205.063204 seconds before reuse and 3.914490 seconds including new construction. For the 14,101 compiled roots they take 126.157300 and 2.649430 seconds. Construction itself takes 0.344069 seconds. Old/new calls were interleaved on a busy shared host; equality, CSV output and later auditing are outside these sums. The 29,208,248 reachable-member occurrences, 1,519,224 unavailable-dependency occurrences and 15,592 roots with indirect edges overlap: none is an admission count. All 92 host tests pass, including recursive dependency/indirect propagation and a 2,501-node deep graph. The [analysis](../history/wk-runs/wk-20261010T035509Z-graph-reuse.md) leaves changed-rule complete preparation and stock timing pending.

The [October 10 deferred-member control and CSV](../history/wk-runs/wk-20261010T181917Z-deferred-members.md) finds another cost after graph sharing: preparation writes complete member lists even for direct units and terminal cache hits. Four alternating six-worker arms retain exact rows, loaded objects and logs for 288 real cached loads. Deferring the write to a missed image link removes 288 files / 11,912,663 bytes per arm; selected clocks move from 3.637–3.703s to 3.409–3.590s, without a full-rerun speed claim. An injected terminal miss with three genuine stage-cache routes retains the image link's required six members and skips both direct-unit lists. All 124 host tests pass; no compiler/KVM call or admission claim follows. Raw: `results/wk-20261010T181917Z/deferred-members/`. The active watcher keeps its loaded code until the next snapshot.

## Root cause

The old per-root walk revisited common recursive members on preparation-cache hits. Sharing one immutable transitive closure for each mutually reachable group removes that repeated work. Inference: the large shared group explains much of the measured reduction; the diagnostic does not isolate every contributing group. All source members, unavailable dependencies and indirect edges remain relevant even when a compiled object is already available. The [implementation](https://github.com/eunomia-bpf/ebpfos/blob/7f9546e6/experiments/wk-whole-kernel/reachability.py) computes graph results, not a proof or verdict cache.

## Options and trade-offs

Repeated independent walks are simple and retain source facts, but expensive for this graph. Caching every root's complete set could reduce walks while retaining many overlapping large allocations. Sharing recursive-group closures confines reuse to immutable common results, with additional graph code and tests. Iterative walks also avoid host Python recursion limits. Using emitted ELF symbols alone could omit source dependencies or unresolved indirect edges; it would change closure reporting rather than merely accelerate preparation. The chosen graph optimization preserves Linux/compiler semantics and stock admission inputs, with no runtime performance or admission benefit established. Host orchestration in Python fits [Design P2/P9](../design.md); product lowering remains C++.

## Decision and rule location

[WK reachability](../../experiments/wk-whole-kernel/reachability.py) and its [tests](../../experiments/wk-whole-kernel/test_reachability.py) own this host optimization. [WK preparation](../../experiments/wk-whole-kernel/README.md) uses the same resulting source sets; compilation, ELF inspection, verdict keys and stock attribution remain separate. The already-running baseline retains its loaded orchestration; the queued replay adopts the change after workers join, as the [dated analysis](../history/wk-runs/wk-20261010T035509Z-graph-reuse.md) records.

## Notice it early

Measure time inside graph traversal on a real preparation-cache hit before assigning all latency to code generation or verification. Compare complete old/new outputs for every frozen root, including unavailable and indirect edges; retain deep and mutually recursive controls. Distinguish summed graph time, auditing and complete preparation time. Report each scope without turning overlapping reachability occurrences into newly admitted functions.

## Related lessons

[Offline cache scope](offline-cache-validity.md), [source closure dependencies](barrier-dependency-closure.md), [failure clustering](failure-cause-clustering.md), [performance attribution](performance-attribution.md).
