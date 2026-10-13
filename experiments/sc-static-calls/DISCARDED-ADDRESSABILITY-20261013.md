# Discarded addressability

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Remove retention-only, linker-discarded addressability for already-declared native entries | Pending next WK; five leading source bodies have this marker | Old importer defers; new importer emits typed direct calls. 15 import/refusal controls, lazy-body control and 98 host suite groups pass; no KVM |
| Read completed WK feedback and rank saved call barriers | No per-rule attribution; headline 3,231 admitted / 2,987 closure-complete | Ten independent reverse-traversal checks; earlier `irq_affinity_setup` loss now admits; two other earlier losses stop at missing callees |

| Leading barrier | BusyBox roots | CORE roots | Image roots |
|---|---:|---:|---:|
| `__const_udelay` | 844 | 1586 | 14977 |
| `ktime_get_real_ts64` | 843 | 1581 | 14951 |
| `__vfs_getxattr` | 843 | 1579 | 14947 |
| Largest static: `__ebpfos_bound_amd_pmu_branch_add` | 841 | 1579 | 14944 |

Counts overlap. The [ranked CSV](target-barriers-completed-20261013.csv) covers 1,958 indirect, 328 static and 18 native code-value barriers from WK `140427`. Its mixed changes add 46 own-body admissions and 63 complete closures; BusyBox remains 60/1,012. The lost BusyBox closure `i8042_wait_write` names `__const_udelay`; this repair addresses that same leading dependency. The later `msr_init` repair stays queued. No new native entry or target-set closure is claimed.

Cleanup requires linked ELF discard and complete source uses. Runtime loads, stores, escapes and real callbacks retain their obligations. The canonical query materializes only five bodies and deliberately removes nothing from its partial module. Two positive objects retain FUNC BTF and direct call relocations. Raw: `results/sc-discard-addressability-20261013/` (compressed); [key CSV](discarded-addressability-20261013.csv). No full compiler round, guest or canonical copy.
