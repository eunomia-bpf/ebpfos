# SC call barriers, ranked against CORE.md

Counts are distinct roots reaching recorded unresolved call owners in WK's
20261007T223250Z graph: **2,118 core image members / 21,462 image roots**.
Counts overlap; they are priorities, not admission gains. Owners with no
remaining indirect calls are excluded. Recorded sites predate recent lowering;
mixed open/closed owners can still overcount individual sites.

| Binding / value source | Core roots | Image roots | Sites |
| --- | ---: | ---: | ---: |
| `struct bpf_prog.bpf_func` | 1,410 | 13,912 | 42 |
| `struct clocksource.read` | 1,180 | 13,725 | 26 |
| `@delay_fn+0` | 1,180 | 13,711 | 5 |
| `struct fwnode_operations.get_parent` | 1,179 | 13,696 | 10 |
| `struct pmu.pmu_enable` | 1,179 | 13,685 | 16 |
| `fwnode_get_next_parent:30` | 1,179 | 13,684 | 1 |
| `struct pmu.pmu_disable` | 1,179 | 13,683 | 14 |
| `__SCK__apic_call_read` | 1,178 | 13,716 | 79 |
| `struct pmu.del` | 1,178 | 13,679 | 1 |
| `struct regex.match` | 1,178 | 13,678 | 6 |
| `struct fwnode_operations.get` | 1,177 | 13,680 | 3 |
| `struct event_command.count_func` | 1,177 | 13,677 | 3 |
| `struct event_command.trigger` | 1,177 | 13,677 | 3 |
| `__rb_insert_augmented:argument:2` | 1,176 | 13,682 | 4 |
| `__rb_erase_color:argument:2` | 1,176 | 13,680 | 6 |
| `struct pmu.event_idx` | 1,176 | 13,677 | 1 |
| `struct sched_class.put_prev_task` | 1,176 | 13,676 | 4 |

`bpf_prog.bpf_func` retains dynamic program values; its two recorded functions
are not a closed set. `clocksource.read` has five recorded functions but
unattributed write effects. APIC updates and tracepoint registrations also
retain unresolved value flows. Constant callback specialization addresses
known actual operands in the core helper queue without discarding these
obligations. Admission and differential execution await corrected WK results.

Raw: `results/sc-call-priority-wk-20261008.tar.gz`: `ranked-bindings.tsv`,
`ranked-bindings.json`, `summary.json`, `indirect-sites.json`,
`static-sites.json`, `report.log`. `rank-calls.py` reuses M2's archived SCC
reachability code and existing C++ discovery outputs. Graph and membership
match `results/m2-core-wk-20261008.tar.gz`; independent traversal checks
70,650 memberships across 30 real roots. Canonical inputs are referenced,
not copied.
