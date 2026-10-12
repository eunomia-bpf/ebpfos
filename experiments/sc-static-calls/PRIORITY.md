# SC call barriers, current priorities

Completed WK `115821`: **18,287 compiled / 3,179 admitted / 2,873 closed**
of 20,965 originals. Its compiler and verifier contexts both changed; no
isolated SC gain. [Full result and CSV](../../docs/history/wk-runs/wk-20261012T115821Z.md),
[named changes](../../docs/history/wk-runs/wk-20261012T115821Z-completed-name-delta.csv).
WK alone measures full runs; the next wave uses SC's fixed-memory image.

Regressions first: `use_tsc_delay`, `use_tpause_delay`, `use_mwaitx_delay`,
`read_current_timer` still need their callback storage closed before encoding.
The saved failures stop at missing callable BTF, before checking the bodies.
Required facts remain the INT3 saved-frame argument relation and generated
native-address reader/writer flows; neither symbol absence nor deleting module
assembly supplies them. [Named losses/CSV](WK-032234-READBACK-20261012.md),
[address exposure/CSV](NATIVE-ADDRESS-EXPOSURE-20261012.md).

After those regressions, APIC read/write retain the coordinator's priority,
then clock read. Counts overlap; they cannot be summed or treated as gains.

| Barrier | CORE roots | Historical image roots | Current compiled closures blocked |
|---|---:|---:|---:|
| `__const_udelay` / `delay_fn` | 1586 | 14894 | 13230 |
| `__ebpfos_bound_apic_call_read` | 1584 | 14893 | 13234 |
| `ktime_get_with_offset` / `clocksource.read` | 1583 | 14884 | 13206 |
| `fwnode_operations.get_parent` | 1582 | 14871 | — |
| `fwnode_operations.put` | 1582 | 14864 | — |
| `pmu.pmu_enable` | 1581 | 14859 | — |
| `pmu.pmu_disable` | 1581 | 14858 | — |
| `__ebpfos_bound_apic_call_write` | 1577 | 14874 | 13215 |

CORE/image columns retain the frozen `032234` graph's **1,928 CORE members /
21,462 historical roots**; compiled blockers are WK `115821`'s current ranking.
[Source ranking CSV](priority-032234-20261012.csv),
[current WK barrier table](../wk-whole-kernel/STATUS.md).
WK also ranks `fwnode_property_read_int_array` at 13,205 compiled closures;
that function's count is not attributed to one particular operations field.

APIC boot registrations already retain both non-NULL targets for each binding.
The matching full-image authority table leaves these writers:

| Field | Authorized writer in saved WK table |
|---|---|
| `apic.read`, `apic.write` | `restore_override_callbacks` |
| `static_call_key.func` | `__static_call_update` |
| `apic_override.read/write`, `tracepoint.static_call_key`, `bpf_dispatcher.sc_key` | None |

[Authority evidence/CSV](APIC-AUTHORITY-LEDGER-20261012.md) covers 133,587 grants
and 5,823 functions. Its absent grants do not discharge map-backed, raw or
uncovered instruction writes. Mandatory authority must cover those channels
before SC can exclude their effects. The setter also needs closed key-object
domains; its field permission alone does not identify a particular APIC key.
Read's initial non-void NULL state needs its boot-phase proof. Both bindings
remain open at `unassociated_update_sites, unattributed_memory_writes`.

| Verified rule | Functions newly admitted | Differential test |
|---|---:|---|
| [Fixed-global authority repair/CSV](FIXED-MEMORY-AUTHORITY-20261012.md) | 0 originals measured; next WK pending | 3 unsafe load admissions become rejections; 7 verdicts preserved; unsafe programs never executed |
| [Key mutation accounting/CSV](KEY-MUTATIONS-20261012.md) | 0 measured | 20 host controls; 7 target omissions and 13 false complete sets corrected; 4 saved source bodies unchanged; no KVM differential |

No new compiler rule, fixture, result directory or full run accompanies this
priority refresh. Detailed earlier checks remain in their linked analyses and
Git history; they do not establish APIC closure or recover the four losses.

Current-stage [original CR4 integration/CSV](NATIVE-INLINE-CR4-20261012.md)
registers thirteen entries; two original TLB callers load. The matching
`115821` saved literal graph joins 1,924/1,928 frozen CORE names and ranks
`native_write_cr4` at 1,582 CORE / 14,942 image roots, ahead of the remaining
fwnode property hub at 1,579 / 14,944. Delay/APIC/clock native registrations
are already published; their eBPF forms remain open. Final WK blockers
(13,203 for the CR4 writer) differ from literal reach counts; no gain is
predicted. Next full measurement belongs to WK.
