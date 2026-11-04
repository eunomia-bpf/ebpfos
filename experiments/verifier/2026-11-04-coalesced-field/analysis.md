# Preserve typed records across joined pointers and coalesced bitfields

The production pointer barrier in `pcie_bus_configure_settings` came from classifying `pci_bus` as byte memory, which scalarized `bus->self` despite the source's NULL check. Two generic proof gaps prevented retaining that incoming record: a loaded pointer joined by PHI and forwarded to a checked call, and scalar bitfield storage loads that span several BTF members. Fixing the join alone left the actual target count unchanged.

The existing object-use walk now accepts actual arguments of direct or indirect calls after PHI/select, using the same call-argument test as ordinary forwarding. Using the object as a call target and inline assembly remain excluded. Joined scalar reads still require complete matching layouts. Integer storage reads without one whole BTF member may use the existing numeric source-span proof only after the complete source/native object layout matches. Whole pointer-cell integer observations keep their existing separate behavior.

That source-span proof also needed repair. Clang can assign consecutive bitfields one DWARF storage base although later fields extend beyond the width of their individual C integer type. The proof now derives the complete declared bit interval of that shared storage group. Each field must still fit its declared integer width and the object. Pointer overlaps and qualified/annotated storage remain excluded; an annotation on an earlier field protects later bytes of the same group. No stored-value type, lifetime, trust, non-NULL field, byte extent or write authority is assumed. No verifier rule, Native tier selection or ordinary-path instruction was changed.

## Matched production replay

Before and after use main `6b3831b644bfdf71345d126375951d0608fcf8cb`, the matching Native49 image at kernel `1891ea03e9496adcbdf9d227d85d8cb2728ef8a9`, and the same original linked IR. All affected compiler consumers and the custom frontend were rebuilt, and each arm freshly extracted and loaded all 68 roots. No ablation experiment or diagnostic switches were run. Exact commands and receipts are in `config.json`; all actual tiers and next barriers are in `results.csv`.

| Group and actual first barrier | Before | After |
| --- | ---: | ---: |
| Typed field: scalar type loss | 4 | 3 |
| Typed field: all pointer provenance | 13 | 12 |
| Typed field: Native call contract | 1 | 2 |
| Typed field: Native sequence | 5 | 5 |
| Typed field: verified | 0 | 0 |
| Parameter: pointer provenance | 6 | 6 |
| Parameter: Native call contract | 29 | 29 |
| Parameter: Native sequence | 13 | 13 |
| Parameter: BTF metadata | 1 | 1 |
| Parameter: verified | 0 | 0 |

`pcie_bus_configure_settings` clears its measured pointer-provenance barrier and next fails with `native function down_read requires a complete memory contract`. The other 67 actual verdicts are unchanged; all 68 remain trusted. This is one fewer field-origin pointer barrier, not a newly verified function or execution claim.

No additional one of the 49 parameter origins clears its barrier in this step. The preceding parameter repair remains 7 to 6, with `regs_bounds_sanity_check_branches` next blocked by `reg_bounds_sanity_check`'s Native memory contract. Forty-three parameter roots are masked by earlier Native/BTF barriers and are not claimed cleared. The last E9 remains 3/250 verified at `20261104T153128Z`; it predates this repair and was not repeated within six hours. VERIFY's stopped records remain unchanged in `abb931c39e`.

## Focused checks

Existing C++ units pass 182 argument and 94 contract controls. Seven new source-span checks cover a coalesced group, pointer storage, object bounds, annotated storage including a later-byte access, overlapping pointers and an invalid declared bitfield width. The existing read-only argument test passes fifteen source/BTF layout controls and fourteen instruction-preservation comparisons, including real PHI/select values, a callable-pointer rejection, bitfield layout changes and out-of-object access. Its four positive KVM executions and eleven invalid-caller rejections pass in 88.71 seconds with one marker warning. These executions validate the focused fixtures; the production functions above were loaded, not executed.

Initial fixture expectations were corrected without changing unrelated product rules: an address-select fixture was replaced by an actual pointer-value select; a coalesced physical integer may be loaded as `i64` rather than `i48`; an integer pointer-cell observation can already retain a typed entry via the independent read-profile proof. The final controls test the intended obligations directly.

Shared memory was checked before extraction and guests, waiting when availability fell below 12 GiB. Guests used the existing 2048 MiB setting sequentially. The input directory exceeded 15 GB, so superseded VPOINTER batch outputs, intermediate bitcode and old extracted units were removed; final historical program objects, command/compilation summaries, original linked IR, inventories, archived records and compressed verifier receipts remain. Current named inputs retain their paths, with byte-identical copies hard-linked. Reclaimed **3,985,440,768 allocated bytes**; see the cleanup extract in `config.json`. No peer scratch was removed.

Next is the remaining typed-field provenance work. The newly exposed `down_read` contract belongs to the Native-call mechanism and is reported here without weakening it.
