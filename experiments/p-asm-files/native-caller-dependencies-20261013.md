# Native caller dependency priority

Raw: `results/p-native-dependencies-20261013/` (compressed). [Full ranking CSV](native-caller-dependencies-20261013.csv).

| Dependency / rule | Native callers blocked | BusyBox paths | Newly admitted / test |
|---|---:|---:|---|
| `ktime_get`, `ktime_get_real_ts64`, `ktime_get_ts64` | 177 each | unavailable in frozen readback | Later native boundaries; no new entry tests |
| `__vfs_getxattr` | 176 | 845 | Repair open: unattributed writes |
| `save_fpregs_to_fpstate` | 176 | 845 | Declared assembly boundary; bulk registration only |
| `__d_lookup_rcu_op_compare`, namespace reference helpers, `__wake_up_common` | 176 each | 844 each | Indirect target/effect closure remains open |
| Automatic WK native-caller dependency ranking and durable top-20 CSV | — | Same-run join in future reports | 0 admissions; 27 host reporting controls pass; no differential/KVM |

Caller counts use the 179 waiting originals in completed WK `212637`: 1,663 distinct missing dependencies, with 1,376 matching-run terminal compiler receipts and 287 unavailable names. The largest cause is unresolved indirect targets: 1,144 dependencies reach 178 callers. Counts overlap. BusyBox columns are separately labelled **completed WK `025513` context**, not a reconstructed `212637` graph or a new measurement; the retired frozen archive and inventory blob are absent.

Current `084455` source evidence gives `__vfs_getxattr` two known compatible targets, but `unattributed_memory_writes` remains. Its image ledger has 23,180 unattributed sites, including 15,607 unmapped stores and 1,755 unresolved indirect memory effects. SC's writer/effect work is the remaining repair; ignoring those writes would falsely close targets. No compiler target assumption, lifting, KOperation, image or admission change was made. WK now ranks waiting native callers by distinct caller count and same-run BusyBox reach automatically, retaining the leading twenty in its committed extract before raw retirement. Per-entry native differentials have stopped.
