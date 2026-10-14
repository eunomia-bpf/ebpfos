# Native operations-table binding diagnostic

| Group | Size | Newly admitted | Differential |
|---|---:|---:|---|
| Native addresses in constant operations tables | 6 selected callers; 41 table instances /40 globals | 0; no rule shipped | None: host type diagnostic only |

Raw: `results/p-native-ops-20261014/`; [key data](native-ops-census-20261014.csv).
Borrowed six units from WK `112157Z` preparation, and the current 1,595-ID image
`.build/p-native-unused-bulk-20261014/image/vmlinux`. No image copy or guest.

All 41 physical layouts match native BTF, but neither complete graph matching
nor the existing parameter forward-declaration allowance accepts any table.
Forty have flat address-cell storage descriptions. Those checks alone cannot
justify importing escaping operations-table addresses. The exploratory mismatch
walker is retained raw; its hints are not authoritative failure causes.
`mntns_operations` has no IR users in this extract, but still has emitted linkage
and no initializer-witness metadata. An in-progress extraction change handles
non-emitted witnesses separately; this diagnostic does not change it.

WK `112157Z` ranks `perf_event_namespaces`, `pick_next_task_fair` and
`proc_tgid_base_lookup` at 183 overlapping BusyBox paths each (the preceding
`093522Z` rank was 175). `memory_open` and `_install_special_mapping` rank at
one each; `sched_fork` joins the group after the unused-formal export.
No marginal closure gain follows from those overlapping counts.
P retains extern/native storage bindings; SC keeps indirect target sets, V
caller types. All compiler/verifier failures remain; admission stays with WK.
