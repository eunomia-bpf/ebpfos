# Native RCU boundary contracts

| Rule | Newly admitted / linked in place | Differential test |
| --- | --- | --- |
| Source RCU entry obligations → stock `KF_RCU_PROTECTED`; carry all existing context requirements through relinking | 2 native contracts; 0 new admissions; **10 scheduler entries retained together** | 8,192 PID/input comparisons per image, zero differences; outside-RCU lookup and expired-pointer acquisition reject; borrowed and retained-reference paths pass |

The generic source rule selects `find_task_by_pid_ns` and `find_task_by_vpid`. Local RCU scopes prevent entry inference; compound warnings stay unresolved. The most-called linked boundaries' configured fair/seq sources are included. Census counts are static, not execution frequencies. The3,337 additional may-sleep candidates remain unapplied. [Contracts](native-contracts.csv), [context verdicts](context-admission.csv), [family](differential.csv), [21 host controls](host-controls.csv).

All8,518 IDs/prototypes/argument contracts remain; only two final registration flags change. All185 required context rows are reapplied, retaining the170 earlier inferred sleepability checks. Native instructions match; family JIT sizes remain76/105 bytes. No new timing. The unchanged ten-entry object loads twice, switches under BusyBox and restores native through one journal, errors0. Individual execution remains unobserved. [Metadata](applied-contexts.csv), [journal](journal.csv), [counts](summary.csv).

An initial image lost170 inherited flags; the audit caught it, and its runs receive no final-image credit. Initial expired-scalar reads also admitted through fault-safe loads: the final negative checks **reference acquisition**, not arbitrary read expiry. These RCU controls use sleepable syscall programs. Non-sleepable verification supplies implicit RCU; bare native entries still need a matching binding-context obligation. Native reference inference, lock order, callbacks/migration and compatibility of genuinely different shared-state algorithms remain open; this is no per-process combination demonstration. [Static context review](entry-context-scope.csv).

Raw: `results/p-native-rcu-20261017/` ([inventory](raw.csv), [identities](identities.csv), [toolchains](toolchains.csv)). Initial over-inference, lifetime-control and metadata-loss attempts remain compressed. Borrowed canonical inputs were not copied. The older pushed image view was retired:94,298,112 allocated bytes ([removals](prior-retirement.csv)). Final raw/scratch retire after analysis and CSV push.

Afterdbe512716 pushed the analysis and CSVs, retired352608256 allocated bytes of owned derived scratch and raw. Kept the current checkpoint and two usable native views in one P root;canonical inputs retained. [Retirement](retirement.csv).
