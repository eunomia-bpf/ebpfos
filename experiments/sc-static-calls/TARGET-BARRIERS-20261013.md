# Current call-target barriers

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Rank every SC dependency barrier from completed WK `025513` | 0; saved headline 3,202 admitted / 2,876 closed of 20,965 | Ten leading counts agree with independent reverse traversal; no compilation or KVM |

| Priority caller | BusyBox roots | Frozen CORE roots | Image roots | WK compiled blockers |
|---|---:|---:|---:|---:|
| `__vfs_getxattr` | 845 | 1579 | 14953 | 13378 |
| `__wake_up_common` | 844 | 1580 | 14954 | 13379 |
| `__ns_ref_active_get` | 844 | 1579 | 14954 | 13379 |
| `__ns_ref_active_put` | 844 | 1579 | 14954 | 13379 |
| `__d_lookup_rcu_op_compare` | 844 | 1579 | 14952 | 13377 |

| Static binding `__SCK__amd_pmu_branch_add` | 843 | 1579 | 14950 | 13376 |

[All 2,320 ranked barriers](target-barriers-20261013.csv), including 1,991 indirect and 329 static
binding barriers, known targets and open producer reasons. Counts overlap; image/CORE reach includes
uncompiled originals, while WK counts compiled callers including auxiliaries.
Native-import edges use WK’s existing graph rules. Largest ops/callback
clusters precede the earlier firmware/devres/sort hubs. Unattributed writes
remain the common blocker; no initial-only target set is published.

Raw readback: `results/sc-target-barriers-20261013/` (compressed), reading
`results/wk-20261013T025513Z/` without copying canonical inputs.
[Reader](../../tools/componentizer/indirect_calls/barrier_report.py).
WK `081005` stops in discovery; [cache repair](EFFECT-CACHE-20261013.md)
awaits the next containing full run. BusyBox execution remains untested.

WK `084455` has completed binding preparation: 23,180 unattributed writes,
3,539 unresolved calls; both leading fields remain open. This is a combined
preparation delta, with no new admission result. [Prepared counts](target-barriers-preparation-20261013.csv).
