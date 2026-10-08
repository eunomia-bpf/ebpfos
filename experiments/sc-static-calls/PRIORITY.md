# SC call barriers, ranked against CORE.md

Counts are distinct roots reaching recorded unresolved call owners in WK's
20261008T014152Z preparation graph: **2,127 core image members / 21,462 image roots**.
Counts overlap; they are priorities, not admission gains. Recorded locations
precede recent lowering. Owners without open calls are excluded; mixed owners
can still overcount individual sites.

| Binding / value source | Core roots | Image roots | Sites |
| --- | ---: | ---: | ---: | ---: |
| `struct bpf_prog.bpf_func` | 1,408 | 13,914 | 42 |
| `__SCK__apic_call_read` | 1,179 | 13,718 | 79 |
| `struct clocksource.read` | 1,178 | 13,727 | 26 |
| `struct fwnode_operations.get_parent` | 1,177 | 13,698 | 10 |
| `struct pmu.pmu_enable` | 1,177 | 13,687 | 16 |
| `fwnode_get_next_parent:30` | 1,177 | 13,686 | 1 |
| `struct pmu.pmu_disable` | 1,177 | 13,685 | 14 |
| `struct pmu.del` | 1,176 | 13,681 | 1 |
| `struct regex.match` | 1,176 | 13,680 | 6 |
| `struct fwnode_operations.get` | 1,175 | 13,682 | 3 |
| `struct event_command.count_func` | 1,175 | 13,679 | 3 |
| `struct event_command.trigger` | 1,175 | 13,679 | 3 |
| `struct pmu.event_idx` | 1,174 | 13,679 | 1 |
| `struct sched_class.put_prev_task` | 1,174 | 13,678 | 4 |
| `fwnode_full_name_string:35` | 1,174 | 13,678 | 1 |
| `fwnode_full_name_string:50` | 1,174 | 13,678 | 1 |
| `fwnode_full_name_string:76` | 1,174 | 13,678 | 1 |
| `struct smp_ops.send_call_func_single_ipi` | 1,172 | 13,676 | 2 |
| `struct smp_ops.send_call_func_ipi` | 1,172 | 13,676 | 1 |

The largest sets remain open: dynamic program values in `bpf_prog.bpf_func`,
APIC updates with unresolved destinations, and unattributed write effects for
clocksource and core ops tables. Known functions are not a closed target set.
The remaining two indirect sites in each specialized CPU callback variant are
these `smp_ops` IPI methods, not tracepoint calls as the previous SC status
stated. Known singleton targets do not close unattributed write effects.

Raw: `results/sc-call-priority-wk-014152-20261008.tar.gz`: `summary.json`,
`ranked-bindings.json`, `ranked-bindings.tsv`, `indirect-sites.json`,
`static-sites.json`, `report.log`. `rank-calls.py` reuses M2's SCC code and
existing C++ discovery outputs; 70,590 independent membership checks pass.
The graph matches `results/m2-core-wk-014152-20261008.tar.gz`. No new census
or canonical IR/BTF/image copy. Admission awaits WK's next full run.
