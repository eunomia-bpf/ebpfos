# Current call-target barriers

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Rank completed WK `084455`; distinguish native code values using its inventory | 0; saved headline 3,185 admitted / 2,924 closed of 20,965 | All 2,301 reach rows unchanged by classification; 22 native rows correctly distinguished; ten reverse-traversal checks; no KVM |

| Priority call | Kind | BusyBox roots | CORE roots | Image roots | WK compiled blockers |
|---|---|---:|---:|---:|---:|
| `__vfs_getxattr` | indirect | 840 | 1579 | 14938 | 13361 |
| `__wake_up_common` | indirect | 839 | 1580 | 14939 | 13362 |
| `__follow_mount_rcu` | indirect | 839 | 1579 | 14936 | 13359 |
| `d_same_name` | indirect | 839 | 1579 | 14936 | 13359 |
| `__sort_r` | indirect | 838 | 1579 | 14948 | 13370 |
| `fwnode_property_read_int_array` | indirect | 838 | 1579 | 14946 | 13368 |
| `dr_node_release` | indirect | 838 | 1579 | 14937 | 13370 |
| `__ebpfos_bound_amd_pmu_branch_add` | static | 838 | 1579 | 14935 | 13359 |

[All ranked barriers](target-barriers-20261013.csv): 1,951 indirect, 328 static and 22 native code-value obligations. Counts overlap. Native direct-call credit does not materialize a stored function value. Xattr and wait callbacks lead; unattributed writes remain their common blocker. CORE uses the fixed 1,928 image members; BusyBox uses 1,012 recorded paths. Compilation and current source checkpoints supply no original admission gain.

Raw readback: `results/sc-helper-graph-regressions-20261013/`, reading completed `084455` reports in place. [Reader](../../tools/componentizer/indirect_calls/barrier_report.py); [regression checks](HELPER-GRAPH-REGRESSIONS-20261013.md). Prior `025513` ranking/evidence remains at `results/sc-target-barriers-20261013/`; earlier preparation counts at [CSV](target-barriers-preparation-20261013.csv). No full compiler round or guest is launched.
