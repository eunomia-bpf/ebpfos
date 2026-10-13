# Retention symbol references

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| MC symbol references replace the blanket assembly prohibition on discarded retention | Pending WK; 0 established | Old WK compiler fails; 26 import/refusal controls, 109 native-suite groups and 31 caller-reference controls pass; no KVM |
| Five leading delay/clock bodies | 0 established | Canonical module/selected inline assembly never reference their markers; instructions/operands unchanged; partial source still refuses cleanup |

| Barrier | BusyBox | CORE | Image | WK compiled blockers |
|---|---:|---:|---:|---:|
| `__const_udelay` | 844 | 1586 | 14977 | 13396 |
| `ktime_get_real_ts64` | 843 | 1581 | 14951 | 13377 |
| `__vfs_getxattr` | 843 | 1579 | 14947 | 13374 |
| `ktime_get_with_offset` | 842 | 1581 | 14955 | 13382 |
| `ktime_get` | 842 | 1581 | 14949 | 13376 |
| `__wake_up_common` | 842 | 1580 | 14948 | 13375 |
| `dr_node_release` | 841 | 1579 | 14946 | 13383 |
| `__ebpfos_bound_amd_pmu_branch_add` | 841 | 1579 | 14944 | 13372 |

[Key CSV](retention-symbols-20261013.csv) ranks all 2,304 SC dependencies using
WK/M2's saved-graph reachability; counts overlap. WK `184705`: **3,235 own-body
admitted / 2,994 closure-complete**; its ten losses route to V, none to SC.
The active `221458` preparation still retains these markers and defers the
same native imports. Actual callback initializers, symbol references, unread
bodies and failed parses remain open. Unknown writers still block core fields.

Compressed raw: `results/sc-retention-symbols-20261013/evidence.tar.gz`.
Initial weak-alias/version omissions and raw-source BPF emission failures
remain retained. This step adds no native entry, whole-image run or per-closure fixture.
