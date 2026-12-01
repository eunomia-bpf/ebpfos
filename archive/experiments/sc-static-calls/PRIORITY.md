# SC call barriers, current priorities

Completed WK `163930`: **18,309 compiled / 3,184 admitted / 2,872 closed**
of 20,965 originals. Its sole admission/closure loss is U's `tk_xtime_add`;
there is no new SC-owned loss. [Completed named delta/CSV](../../history/wk-runs/wk-20261012T163930Z-completed-name-delta.md).
WK's sole native wave uses eleven imports; its admission/closure results remain
pending. This workstream runs only scoped checks.

Regressions first: `use_tsc_delay`, `use_tpause_delay`, `use_mwaitx_delay`,
`read_current_timer` still need their callback storage closed before encoding.
The saved failures stop at missing callable BTF, before checking the bodies.
Required facts remain the INT3 saved-frame argument relation and generated
native-address reader/writer flows; neither symbol absence nor deleting module
assembly supplies them. [Named losses/CSV](WK-032234-READBACK-20261012.md),
[address exposure/CSV](NATIVE-ADDRESS-EXPOSURE-20261012.md). The
[initializer check/CSV](NATIVE-DELAY-IDENTITIES-20261012.md) additionally finds
skipped native function data relocations. The provisional prototype repair
reaches map ownership for one caller; no body admits. Materialize the stored
identities before adding delay registrations or restoring encoding.

After those regressions, APIC read/write retain the maintainer's priority,
then clock read. Counts overlap; they cannot be summed or treated as gains.

| Barrier or nominal ops family | CORE roots | Original roots | WK compiled closures blocked |
|---|---:|---:|---:|
| `fwnode_operations.get_parent` | 1596 | 15014 | — |
| `fwnode_operations.put` | 1596 | 15007 | — |
| `pmu.pmu_enable` | 1595 | 15002 | — |
| `pmu.pmu_disable` | 1595 | 15001 | — |
| `__const_udelay` / `delay_fn` | 1593 | 15010 | 13269 |
| `ktime_get_with_offset` / `clocksource.read` | 1593 | 15005 | 13268 |
| `wait_queue_entry.func` | 1592 | 14998 | — |
| `fwnode_property_read_int_array` | 1591 | 15005 | 13267 |
| `__ebpfos_bound_apic_call_read` | 1591 | 14994 | 13258 |
| `__ebpfos_bound_apic_call_write` | 1591 | 14994 | 13258 |
| `devres.release` / `dr_node_release` | 1591 | 14996 | 13269 |

CORE/original columns use saved `163930` literal reach through its auxiliaries:
**1,928 frozen CORE image members, 1,924 exact original-name joins / 20,965
original roots**. Ops rows union actual unresolved-call sites by field label;
this is a ranking family, not an ABI identity or closed target set. Compiled
blockers are WK's final overlapping sets and cannot be attributed to one field.
[Current ranking/check CSV](native-delay-identities-20261012.csv),
[current WK barrier table](../../../experiments/wk-whole-kernel/STATUS.md).
[Earlier frozen ranking](priority-032234-20261012.csv) remains historical.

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
