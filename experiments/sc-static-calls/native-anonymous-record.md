# Native anonymous record projections

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Follow a unique complete native record at offset zero before resolving a GEP member | 0 expected immediately; WK acceptance pending | Existing C++ controls and product pass verification pass; no KVM execution |

`folio_mark_dirty` is a leading unresolved call: the saved [priority table](priority-035509.csv)
counts 1,486 CORE roots and 14,348 image roots reaching it. Its LLVM GEP
addresses an anonymous record inside `folio` directly. Requiring that GEP's
physical record to describe the entire containing object lost the mapping
pointer and every subsequent native field.

The C++ rule follows only the actual object's BTF graph, accepts one complete
matching record at offset zero, and requires the first GEP index to be zero.
It refuses ambiguous alternatives, shifted projections and changed strides.
This recovers three load types and `address_space_operations.dirty_folio`,
with observed stored target `noop_dirty_folio`. The value flow still has
`memory_flow` and NULL; this is not a closed target set or an admission.
All five scoped clock rows remain identical. APIC/clock effects remain open.

[Key CSV](native-anonymous-record-20261010.csv) summarizes nine paired source
rows and host controls. Raw: `results/sc-native-anonymous-record-20261010/`,
retained as `results/sc-native-anonymous-record-20261010.tar.gz`:
`flow-{before,after}.jsonl`, `check.py`, `checks.json`, `key.csv`, control/build
logs, paired C++ sources and `product.patch`. LLVM 18.1.3 reads canonical IR/BTF
in place; neither `discover()` nor a whole-image compilation/verifier batch
was run. Latest completed WK remains 2,856 own-body / 2,650 closure-complete.
