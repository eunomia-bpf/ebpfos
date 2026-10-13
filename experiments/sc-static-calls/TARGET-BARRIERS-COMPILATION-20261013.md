# Current WK call-target priorities

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Rank saved WK `140427` compilation and original source names | Pending WK; 18,435/20,965 compiled | Ten reverse-traversal checks; completed `084455` ranking remains byte-identical; no KVM |

| Call | Kind | BusyBox roots | CORE roots | Image roots | WK compiled blockers |
|---|---|---:|---:|---:|---:|
| `__const_udelay` | indirect | 844 | 1586 | 14977 | 12978 |
| `ktime_get_real_ts64` | indirect | 843 | 1581 | 14951 | 12959 |
| `__vfs_getxattr` | indirect | 843 | 1579 | 14947 | 12956 |
| `ktime_get_with_offset` | indirect | 842 | 1581 | 14955 | 12964 |
| `ktime_get` | indirect | 842 | 1581 | 14949 | 12958 |
| `__wake_up_common` | indirect | 842 | 1580 | 14948 | 12957 |

[All ranked rows](target-barriers-compilation-20261013.csv): 1,813 indirect, 328 static and 18 native code-value obligations. Counts overlap. Original names exclude 661 prepared auxiliaries/native entries. Delay, clock, xattr and wait paths lead; the shared unresolved-write ledger still keeps sets open. Admission and closure remain pending; the last completed headline is 3,185 admitted / 2,924 closed.

Raw: `results/sc-target-checkpoint-20261013/` (compressed), reading WK `140427` records in place. The [report tool](../../tools/componentizer/indirect_calls/barrier_report.py) takes WK's original inventory explicitly for the compilation checkpoint. No full compilation, guest or canonical asset copy.
