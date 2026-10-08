# SC call barriers, ranked against CORE.md

WK 152148 graph: **2,133 core image members / 21,462 image roots**.
Each count is distinct roots reaching an unresolved owner. Sets overlap;
these are priorities, not admissions. Indirect sites use the final C++ lowering
report. Printed fields ambiguous between native IDs stay as separate value
sites; source positions with no retained origins are not pooled. Static owners
are actual graph edges to open bound entries.

| Binding / value source | Core roots | Image roots |
| --- | ---: | ---: |
| `struct clocksource.read` | 1,483 | 14,387 |
| `fwnode_get_next_parent:17` | 1,482 | 14,353 |
| `fwnode_get_next_parent:30` | 1,482 | 14,353 |
| `struct pmu.pmu_enable` | 1,481 | 14,352 |
| `struct pmu.pmu_disable` | 1,481 | 14,350 |
| `struct regex.match` | 1,481 | 14,347 |
| `struct event_command.count_func` | 1,480 | 14,346 |
| `struct event_command.trigger` | 1,480 | 14,346 |
| `struct pmu.del` | 1,480 | 14,346 |
| `fwnode_count_parents:19` | 1,480 | 14,346 |
| `struct wait_queue_entry.func` | 1,478 | 14,347 |
| `__SCK__apic_call_read` | 1,477 | 14,366 |

Clocksource has five observed targets; its writer effects remain open.
APIC read also blocks **9,475 compiled functions** in WK, a separate measure;
its unknown update destinations remain open. Core callback sets include five
scheduling targets in `balance_callback.func` and 69 targets in
`callback_head.func`; neither set closes yet.

Raw: `results/sc-priority-wk-152148-20261008.tar.gz`: `summary.json`,
`ranked-bindings.json`, `ranked-bindings.tsv`, current C++ report projections,
`projection-inputs.json`, `project.py`, `rank-calls.py`, `checks.json`, `report.log`.
M2's SCC tool passes **73,740** independent root membership checks;
**337** static owner sets match the graph. The graph matches
`results/m2-core-wk-152148-20261008.tar.gz`. No new census or canonical copy.
