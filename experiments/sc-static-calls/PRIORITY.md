# SC call barriers, ranked against CORE.md

Distinct roots reaching recorded unresolved owners in WK's 20261008T030431Z
preparation graph: **2,132 core image members / 21,462 image roots**. Counts
overlap and express priority, not admission gains. Recorded locations precede
recent lowering; mixed owners can overcount individual sites.

| Binding / value source | Core roots | Image roots | Sites |
| --- | ---: | ---: | ---: |
| `__SCK__apic_call_read` | 1,474 | 14,331 | 79 |
| `struct clocksource.read` | 1,473 | 14,333 | 26 |
| `struct fwnode_operations.get_parent` | 1,472 | 14,311 | 10 |
| `fwnode_get_next_parent:30` | 1,472 | 14,299 | 1 |
| `struct pmu.pmu_enable` | 1,471 | 14,298 | 16 |
| `struct pmu.pmu_disable` | 1,471 | 14,296 | 14 |
| `struct regex.match` | 1,471 | 14,293 | 6 |
| `struct fwnode_operations.get` | 1,470 | 14,295 | 3 |
| `struct event_command.count_func` | 1,470 | 14,292 | 3 |
| `struct event_command.trigger` | 1,470 | 14,292 | 3 |
| `struct pmu.del` | 1,470 | 14,292 | 1 |
| `fwnode_full_name_string:35` | 1,469 | 14,291 | 1 |
| `fwnode_full_name_string:50` | 1,469 | 14,291 | 1 |
| `fwnode_full_name_string:76` | 1,469 | 14,291 | 1 |
| `__SCK__apic_call_send_IPI_mask` | 1,468 | 14,293 | 4 |
| `__wake_up_common:28` | 1,468 | 14,293 | 1 |
| `struct pmu.stop` | 1,468 | 14,292 | 6 |
| `struct smp_ops.send_call_func_single_ipi` | 1,467 | 14,289 | 2 |
| `struct smp_ops.send_call_func_ipi` | 1,467 | 14,289 | 1 |

The largest sets remain open: APIC updates with unresolved destinations, and
unattributed write effects for clocksource and core ops tables. Known functions
are not a closed target set. The two remaining calls in each specialized CPU
callback variant are these `smp_ops` IPI methods; the previous SC report
incorrectly called them tracepoint calls.

WK's newly completed 042115 run still ranks the APIC read binding first among
SC's missing callees: **8,333 compiled functions blocked**. The root counts
above continue to use CORE.md's 030431 graph; these are different measures.

The source-view rule now attributes `__wake_up_common:28` to
`wait_queue_entry.func` (11 observed stored targets), and scheduling's list
callbacks to `balance_callback.func` (one target). These sets still have open
writer effects; the reach ranking remains the completed WK graph above.

Raw: `results/sc-call-priority-wk-030431-20261008.tar.gz`: `summary.json`,
`ranked-bindings.json`, `ranked-bindings.tsv`, `indirect-sites.json`,
`static-sites.json`, `report.log`. Existing C++ discoveries are reused with
M2's SCC tool; **70,590** independent membership checks pass. The graph matches
`results/m2-core-wk-030431-20261008.tar.gz`. No new census or canonical copy.
