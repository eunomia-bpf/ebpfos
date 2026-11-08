# APIC remaining writers

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Read saved image-wide field authority | 0; no compiler change | Seven exact native-field joins pass; no compiler/KVM/execution differential |

WK `115821` contains 133,587 grants across 5,823 functions. Reading its matching
ELF BTF identifies these remaining authorized writers:

| Field | Writer |
|---|---|
| `apic.read`, `apic.write` | `restore_override_callbacks` |
| `static_call_key.func` | `__static_call_update` |
| `apic_override.read`, `.write` | None in the full table |
| `tracepoint.static_call_key`, `bpf_dispatcher.sc_key` | None in the full table |

This confirms the earlier scoped writer list. Empty grants do not discharge
raw/map writes or establish a finite key-object domain. The setter still owns
every key's function field. APIC read/write remain unavailable; last completed
WK ranks them at 12,896/12,877 overlapping compiled closures. The fixed-memory
repair remains queued; no new admission or closure is claimed.

[CSV](apic-authority-ledger-20261012.csv) includes matching input hashes and
field IDs. IDs differ from the earlier image: APIC 27238→27245 and key
44651→44713; joining stale IDs returned no rows. The corrected query resolves
members in WK's actual ELF before joining. Raw readback, member data and query
sources: `results/sc-apic-authority-ledger-20261012/` (gzip files). No canonical
asset was copied and no full image analysis was launched; only seven fields
were queried against WK's saved table.
