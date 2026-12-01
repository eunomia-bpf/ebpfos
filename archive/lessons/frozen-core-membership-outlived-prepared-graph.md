# Frozen core membership outlived the prepared graph

A frozen image cohort and a current prepared call graph answer different
questions. Joining new verdicts with a historical graph's common-core subset
can keep stale members in the reported denominator even when its admission
counts happen to agree.

## What happened

On 2026-10-10, `join_wk.py` read current WK verdicts but supplied common-core
membership from the `073245` archive. Applying that reader to saved completed
`results/wk-20261010T110731Z/` retained five preemption scheduling/thunk names
that were no longer reachable from `_raw_spin_lock` in the selected graph.
[Commit cfee251c](https://github.com/eunomia-bpf/ebpfos/commit/cfee251c83835fd45dbddd2cdbb6d3642f2d69ed)
records the repair. The adjacent comparison changes core total 1,928→1,923
and measured 1,924→1,921; compiled 775, admitted 72 and closure-complete 58
stay fixed. The earlier completed join was published by
[a10e67d7](https://github.com/eunomia-bpf/ebpfos/commit/a10e67d76e609edc13961acc934ed4ebcebfd7e9).

[Reader comparison CSV](frozen-core-membership-outlived-prepared-graph.csv)
records the stale and repaired measurements on the same saved input.
[Named changes](../../experiments/m2-busybox-set/STATUS-110731-changes.csv)
identify the removed core members; [CORE](../../experiments/m2-busybox-set/CORE.md)
and its CSV record current membership. The
[WK analysis](../history/wk-runs/wk-20261010T110731Z.md) records stock execution
scope. M2 launched no compiler or guest.

## Root cause

The frozen image-name set establishes the denominator's source cohort. Its
older common-core subset also encoded an earlier preparation graph, so using
that subset with newer verdicts mixed graph snapshots. The repaired reader
follows current recorded callees from the existing lock seed, then intersects
with frozen image names. Missing bodies stay missing; historical binding
alternatives are not injected.

The corrected CLI agrees with the independently ranked current graph and WK's
closure count. Core admission and closure-complete counts did not change.
Graph membership changes do not establish source removal or per-rule credit.

## Options and trade-offs

Keeping the frozen configured-image names gives a stable source denominator,
including absent bodies, and costs no new image census. Reusing its old core
subset saves graph traversal but mixes preparation snapshots. Deriving core
membership from the selected recorded graph requires traversal and a saved
comparison; intersecting with frozen names preserves the image cohort while
allowing real graph changes. Recounting a changed persistent image would change
the denominator instead of repairing the join. These are measurement choices:
none changes Linux semantics, verifier rules or runtime performance. The
selected-graph repair fits [design measurement](../../docs/design.md), which separates
own-body admission and closure completion from dependency priority.

## Decision and rule location

Report the actual selected measurement under [CONTRIBUTING.md](../../CONTRIBUTING.md)'s safety invariant and
execution-evidence rule. Dependency ranking grants no admission or execution
claim.

## Notice it early

Compare named membership, not only unchanged admission totals, when replacing
a graph snapshot. Keep graph-derived subsets separate from the frozen image
names and verify the reported closure count against the selected WK table.
The linked CSV is a saved-reader comparison, not new guest evidence.

## Related lessons

[Measurement identity drift](measurement-identity-drift.md),
[partial stock cohorts](partial-stock-cohort-scope.md) and
[current baseline before candidate](current-baseline-before-candidate.md).

The [October20 compiled-unit replay/CSV](../experiments/p-asm-files/ksym-unit-link-20261020/analysis.md) finds the same stale-graph error after incremental idiom lowering: 64 updated units add 192 numeric-iterator call edges, but the previous frozen graph reports 24 false complete closures. Reading all 15,732 actual ELF objects with the existing C++ compiled-call census corrects 2,740 to 2,716, without changing the earlier 24 accepted programs or 257 native differential results. Refresh emitted edges after changing units; retain the compiled pointer-result obligation for `bpf_iter_num_next` rather than deleting it as a native edge. The prior report/CSV is corrected in the same commit; original measurements remain under `results/p-linked-loops-20261020/`, and the graph comparison is under `results/p-ksym-link-20261020/`.
