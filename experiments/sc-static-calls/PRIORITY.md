# SC call barriers, ranked against CORE.md

WK 042115 graph: **2,133 core image members / 21,462 image roots**. Counts
are distinct roots reaching unresolved owners; they overlap and measure
priority, not admission. Indirect locations reuse existing C++ discovery;
mixed owners can overcount sites. Static owners are actual prepared-graph
edges to open bound entries, including generated functions.

| Binding / value source | Core roots | Image roots |
| --- | ---: | ---: |
| `struct clocksource.read` | 1,481 | 14,371 |
| `struct fwnode_operations.get_parent` | 1,480 | 14,349 |
| `fwnode_get_next_parent:30` | 1,480 | 14,337 |
| `struct pmu.pmu_enable` | 1,479 | 14,336 |
| `struct pmu.pmu_disable` | 1,479 | 14,334 |
| `struct regex.match` | 1,479 | 14,331 |
| `struct fwnode_operations.get` | 1,478 | 14,333 |
| `struct event_command.count_func` | 1,478 | 14,330 |
| `struct event_command.trigger` | 1,478 | 14,330 |
| `struct pmu.del` | 1,478 | 14,330 |
| `fwnode_full_name_string` (three recorded sites) | 1,477 | 14,329 |
| `__wake_up_common:28` | 1,476 | 14,331 |
| `struct pmu.stop` | 1,476 | 14,330 |
| `__SCK__apic_call_read` | 1,475 | 14,350 |
| `__SCK__apic_call_send_IPI_mask` | 1,475 | 14,327 |

Clocksource has five observed targets; its writer effects remain open.
APIC read is still WK's largest missing SC callee: **8,333 compiled functions
blocked**, a different measure. Its unknown update destinations remain open.
Known functions alone do not close either set.

The earlier source-view rule attributes wake callbacks to
`wait_queue_entry.func` (11 targets) and scheduling callbacks to
`balance_callback.func` (one target); their writer effects remain open.

Raw: `results/sc-call-priority-wk-042115-20261008.tar.gz`: `summary.json`,
`ranked-bindings.json`, `ranked-bindings.tsv`, discovery projections,
`checks.json`, `report.log`. M2's SCC tool passes **70,590** independent root
membership checks; **337** static owner sets match the actual direct edges.
Graph matches `results/m2-core-wk-042115-20261008.tar.gz`. No new census or
canonical copy; static identities use the existing C++ binding report.
