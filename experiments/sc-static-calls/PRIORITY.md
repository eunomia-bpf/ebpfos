# SC call barriers, ranked against CORE.md

Each count is a distinct root whose known M2 graph reaches a recorded call
site. Core roots are the 1,821 image members of `CORE.md`; the image has
21,462 roots. Counts overlap and are priorities, not admission gains.

| Binding / value source | Core roots | Image roots | Sites |
| --- | ---: | ---: | ---: |
| `clocksource.read` | 1,180 | 13,723 | 26 |
| `delay_fn` | 1,180 | 13,709 | 5 |
| `fwnode_operations.get_parent` | 1,179 | 13,694 | 10 |
| `pmu.pmu_enable` | 1,179 | 13,683 | 16 |
| Unrecovered value in `fwnode_get_next_parent` | 1,179 | 13,682 | 1 |
| `pmu.pmu_disable` | 1,179 | 13,681 | 14 |
| Static `apic_call_read` | 1,178 | 13,714 | 79 |
| `pmu.del` | 1,178 | 13,677 | 1 |
| `regex.match` | 1,178 | 13,676 | 6 |
| `fwnode_operations.get` | 1,177 | 13,678 | 3 |
| `event_command.count_func` / `trigger` | 1,177 each | 13,675 each | 3 each |
| `__rb_insert_augmented` callback parameter | 1,176 | 13,680 | 4 |
| `__rb_erase_color` callback parameter | 1,176 | 13,678 | 6 |
| Static contention tracepoints | 1,174 each | 13,672 each | 8 each |

`clocksource.read` has five recorded targets but unresolved write effects;
`delay_fn` has three targets and a mutable-global value flow. APIC bindings
retain unresolved updates; contention tracepoints retain dynamic registration
flows. These lead the work queue ahead of subsystem-only tables.

Raw: `results/sc-call-priority-20261007.tar.gz`: `ranked-bindings.tsv`,
`ranked-bindings.json`, `summary.json`, `indirect-sites.json`,
`static-sites.json`, `report.log`. `rank-calls.py` reuses M2's archived SCC
reachability implementation and existing C++ outputs; no new census or
canonical input copy. Independent traversal checks membership for 30 real
roots. The frozen graph matches `CORE.md`; indirect locations predate the
seven read-only-array lowerings, which do not change these leading entries.

| Rule | Functions newly admitted | Differential test |
| --- | ---: | --- |
| Priority measurement only | 0 | No execution claimed |
