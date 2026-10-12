# APIC writer authority

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Recover optimized pointer-cell declarations from complete debug/BTF graphs | Not measured; WK pending | Old compiler fails the added positive control; final 36 host controls pass. Four actual prepared bodies: 15 missing field-authority rows recovered in two writers; canonical-source destination labels unchanged |

The verifier image lacks BTF VAR `apic`. The old aggregate-only fallback lost
14 `restore_override_callbacks` stores and `apic_setup_apic_calls.native_eoi`.
The generic pointer-cell rule checks complete pointees, qualifiers, tags and
pointer width; missing/forward/conflicting declarations still refuse. It adds
destination declarations, not pointer values, lifetime or target closure.

| Field | Remaining authorized writer in the scoped join |
|---|---|
| `apic.read`, `apic.write` | `restore_override_callbacks` (recovered) |
| `static_call_key.func` | `__static_call_update` (already present) |
| `apic_override.read`, `.write` | None in the saved table/scoped bodies |

Exclusion remains conditional on enforcement: the typed hook covers
`PTR_TO_BTF_ID`, while global map writes use stock checks. Fixed-memory call
checking also currently requests `BPF_READ` on typed destinations. Table
absence cannot discharge those paths. `__static_call_update` owns the shared
key field; its authority does not restrict unresolved updates to APIC-excluding
key instances. APIC bindings therefore remain open.

[Key CSV](apic-writer-authority-20261012.csv). Raw scoped queries, controls,
headers, failed attempts and receipts:
`results/sc-apic-authority-20261012T113508Z/`, compressed as
`results/sc-apic-authority-20261012T113508Z.tar.gz`. Prepared CAS
`e0dedb45823c688d70b0da95e01700b232f7f77dee2716e1743246d3156ac3ff`
was leased and decoded in memory; no canonical asset copy/full batch/KVM.
WK retired the original table during the query; its exact cached recipe and
content hash recover it. The first control run also exposed a stale erased-
pointer diagnostic expectation; correcting that label leaves its refusal
unchanged. The interrupted broad global-root query supplies no result.
