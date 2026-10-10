# Frozen core membership outlived the prepared graph

## Evidence

On 2026-10-10, `join_wk.py` read current WK verdicts but supplied common-core
membership from the `073245` archive. Applying that reader to saved completed
`results/wk-20261010T110731Z/` retained five preemption scheduling/thunk names
that were no longer reachable from `_raw_spin_lock` in the selected graph.

[Reader comparison CSV](frozen-core-membership-outlived-prepared-graph.csv)
records the stale and repaired measurements on the same saved input.
[Named changes](../../experiments/m2-busybox-set/STATUS-110731-changes.csv)
identify the removed core members; [CORE](../../experiments/m2-busybox-set/CORE.md)
and its CSV record current membership. The
[WK analysis](../history/wk-runs/wk-20261010T110731Z.md) records stock execution
scope. M2 launched no compiler or guest.

## Cause and repair

The frozen image-name set establishes the denominator's source cohort. Its
older common-core subset also encoded an earlier preparation graph, so using
that subset with newer verdicts mixed graph snapshots. The repaired reader
follows current recorded callees from the existing lock seed, then intersects
with frozen image names. Missing bodies stay missing; historical binding
alternatives are not injected.

The corrected CLI agrees with the independently ranked current graph and WK's
closure count. Core admission and closure-complete counts did not change.
Graph membership changes do not establish source removal or per-rule credit.

## Current rule

Report the actual selected measurement under AGENTS.md's safety invariant and
execution-evidence rule. Dependency ranking grants no admission or execution
claim.
