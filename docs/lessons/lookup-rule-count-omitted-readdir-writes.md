# Lookup-rule counts omitted the directory-view writes

Counting only one part of a policy’s required state can make a rule-shape change appear to reduce update cost. Lookup and directory-view updates must both be included when both are necessary for the same workload.

## What happened

The [same-day review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-w4-parent-scoped-cache-policy-review-revision.md) rejected describing the June 15 parent-policy witness as four updates versus eight exact-table updates. It required four parent lookup rules plus four exact readdir rules, still eight total. The [June 15 parent-policy implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-w4-parent-scoped-cache-policy-implementation.md) records parent_rule_updates=4, exact_readdir_updates=4 and table_equivalent_rule_updates=8 in `results/phase1/20260615T-w4-parent-final-poc/`; later shape controls kept those counts. The report credited a changed lookup rule shape, not a measured update-budget advantage. The equivalent table count was an estimate for the sampled set, not a same-run release-budget failure.

## Root cause

The proposed advantage omitted auxiliary state needed to present the same directory view. The review directly identifies the incomplete accounting.

## Options and trade-offs

Reporting each required update and its total is inexpensive and preserves the actual workload. A suffix-aware directory policy might reduce exact readdir state but needs coherent enumeration and stronger negative controls at more implementation effort. Comparing lookup alone is valid only for a lookup-only claim. Neither estimated rule count nor old custom-policy load establishes stock admission of compiled Linux; meaningful performance must include all state/updates needed for equivalent behavior.

## Decision and rule location

Historical accounting included both lookup and readdir writes and withheld C8 credit. [Design Measurement/P4](../design.md) owns complete matched behavior and costs; [AGENTS.md Execution evidence](../../AGENTS.md) owns bounded claims.

## Notice it early

List all maps, auxiliary aliases and writes required by each compared mechanism. Compare actual totals for the same workload, and distinguish estimated materialization from executed updates.
