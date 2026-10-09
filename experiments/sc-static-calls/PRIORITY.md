# SC call barriers, ranked against CORE.md

WK 035116 graph and current CORE.md membership:
**2,081 core image members / 21,462 image roots**.
Each count is distinct roots reaching an unresolved owner. Sets overlap;
these are priorities, not admissions. Indirect sites use the current C++
lowering report. Ambiguous printed fields retain separate value sites.
Static owners are actual graph edges to open bound entries.

| Binding / value source | Core roots | Image roots |
| --- | ---: | ---: |
| `struct clocksource.read` | 1,491 | 14,389 |
| `fwnode_get_next_parent:17` | 1,490 | 14,355 |
| `fwnode_get_next_parent:30` | 1,490 | 14,355 |
| `struct pmu.pmu_enable` | 1,489 | 14,353 |
| `struct pmu.pmu_disable` | 1,489 | 14,352 |
| `struct regex.match` | 1,489 | 14,349 |
| `struct event_command.count_func` | 1,488 | 14,348 |
| `struct event_command.trigger` | 1,488 | 14,348 |
| `struct pmu.del` | 1,488 | 14,348 |
| `fwnode_count_parents:19` | 1,488 | 14,348 |
| `struct wait_queue_entry.func` | 1,486 | 14,349 |
| `__SCK__apic_call_read` | 1,485 | 14,368 |

Clocksource has five observed targets; its writer effects remain open.
APIC read also blocks **8,548 compiled functions** in WK, a separate measure;
its unknown update destinations remain open. Core callback sets include five
scheduling targets in `balance_callback.func` and 72 targets in
`callback_head.func`; neither set closes yet.

Raw: `results/sc-readonly-stack-effects-20261009.tar.gz:priority/`: `summary.json`,
`ranked-bindings.json`, `ranked-bindings.tsv`, C++ report projections,
`projection-inputs.json`, `project.py`, `rank-calls.py`, `report.log`.
M2's SCC tool passes **76,710** independent root membership checks;
337 static binding owner sets come from actual WK graph edges.
Graph: `results/wk-20261009T035116Z/functions.tsv.gz`;
CORE membership: `results/m2-core-wk-035116-20261009.tar.gz`.
No new census or canonical copy.

Complete native views on erased addresses preserve known call targets,
prototypes and dispatches; this ranking is unchanged. The rule scopes 242
writer effects (206 CORE sites) and records 23 additional opaque call effects.
Four newly observed native callback fields have unknown producers and no
call/dispatch sites. Remaining writers keep the leading bindings open.
Comparison: `results/sc-native-view-effects-20261009.tar.gz:priority-projection.json`.
