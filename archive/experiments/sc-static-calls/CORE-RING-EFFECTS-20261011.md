# Core callback writer prerequisites

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Project a bounded leading array through its complete native parent | 0 claimed; candidate withdrawn | Compiler boundary fails before/passes after; all 36 actual allocator stores keep the same data classification; no KVM |
| Retain unknown core allocation/trace write domains | 0; no relaxation | Four lazy source-body diagnostics, 121 stores; original bodies LLVM-verified and unchanged |

WK `145603` completes at **17,625 compiled / 2,978 own-body / 2,753
closure-complete** of 20,965, with no admission losses. Its APIC read/write
and clock hubs still block **12,617 / 12,616 / 12,612** overlapping compiled
roots. Saved M2 `132432` ranks clock read at 1,491 CORE / 14,389 image roots
and APIC read at 1,485 / 14,368. WK's matching-library run is pending; no
SC admission delta follows from these host checks.

The leading-array candidate changes two secondary span results in
`decay_va_pool_node`, at source lines 2238 and 2262. Both writes already pass
the earlier data-span classification in the paired query. Counting a failed
secondary span as an unknown writer would incorrectly predict recovery.
The candidate and its new controls are withdrawn, retained only as raw
diagnostics. Its complete-image applicability is unmeasured; the lazy query
does not reproduce WK's complete producer/erased-storage ledger.

| Queried body | Stores | Data spans | Unscoped non-data stores | Scoped code/unknown stores |
|---|---:|---:|---:|---:|
| `trace_event_buffer_lock_reserve` | 15 | 0 | 15 | 0 |
| `shrink_folio_list` | 51 | 48 | 1 | 2 |
| `decay_va_pool_node` | 36 | 27 | 9 | 0 |
| `xas_store` | 19 | 12 | 7 | 0 |

The remaining writes lack complete incoming storage/allocation domains or
bounded array indices. A `[0,256)` index cannot project a 31- or 64-element
array. Tree joins retain unknown inputs and enclosing views. These scoped
counts neither close the hub bindings nor replace WK's saved writer counts.
No new product rule, whole-image batch or closure fixture is retained.

[Key CSV](core-ring-effects-20261011.csv). Raw
`results/sc-core-ring-effects-20261011/`, compressed after publication to
`results/sc-core-ring-effects-20261011.tar.gz`: paired frozen sources/query,
withdrawn patch/plugin/control, saved WK writer rows, checks and logs. Paired
compiler baseline `5d33eb703`, libbpf headers `3fde97bea`, LLVM/Clang 18.1.3;
the initial four-body diagnostic reuses frozen `906fb58ef` query sources from
`results/sc-core-field-effects-20261011.tar.gz`. Canonical IR/BTF are read in
place. No source instructions, verifier limits or target sets change.
