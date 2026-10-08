# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Typed static bindings and source-field initializer/store effects | 0 credited; WK pending | Compiler controls pass; KVM pending |
| Constant/private callbacks, immutable ops objects, NULL guard folding and preserved pointer observations | 0 credited; WK pending | Compiler controls and canonical LLVM verification pass; KVM pending |
| Reject unresolved indirect calls before BPF code generation | 0 credited | Saved WK IR checks pass; no new execution |
| Match source storage and retain record types across pointer merges | 0 credited; WK pending | Type/storage controls and canonical LLVM verification pass; KVM pending |
| Recover embedded-list callback fields from seeded pointer-load loops and matching source/BTF record views | 0 credited; next WK full run pending | Changed-type, unknown-input and conflicting-view controls pass; KVM pending |
| Follow static-call destination stores; retain unknown branches and replaceable initializers; close nonescaping private key slots | 0 credited; next WK full run pending | Four before/after compiler controls pass; KVM pending |
| Recover retained definitions' missing native FUNC contracts from complete source/BTF graphs and check their IR ABI | 0 credited; next WK full run pending | Contract recovery and changed-ABI refusal controls pass; KVM pending |
| Recover unambiguous source record casts of erased callback pointers | 0 credited; next WK full run pending | Dispatch, conflicting-view and duplicate-record compiler controls pass; KVM pending |
| Retain original actual arguments after callback specialization | 0 credited; next WK full run pending | Private/public input and reduced-argument controls pass; KVM pending |
| Check complete memory spans; separate private data and LLVM inaccessible memory from callback storage | 0 credited; next WK full run pending | Crossing-store/read and escaping-address controls pass; KVM pending |
| Derive operand-free assembly memory effects from LLVM MC, retaining ordering clobbers in IR | 0 credited; next WK full run pending | Barrier, reader, writer, hidden-byte and patch-section compiler controls pass; KVM pending |
| Analyze call bindings after whole-image source assembly lifting | 0 credited; next WK full run pending | Both pass orders verify; binding sets unchanged; KVM pending |
| Check complete data spans through native arrays, nested records and unions, including memory intrinsics | 0 credited; next WK full run pending | Before/after data-copy controls pass; crossing callbacks and unknown reads retained; KVM pending |
| Bind register constraints and constant operands before complete MC memory-effect analysis; cache the expanded instruction stream | 0 credited; next WK full run pending | Register, tied/flag-output, reader/writer and differing-constant compiler controls pass; KVM pending |

Latest rule classifies **1,275 additional assembly streams without memory
accesses and 433 with writes**, including **119 and 60 in core functions**.
The net reduction in unclassified writes is **72**; classification counts
include streams whose LLVM memory attributes were already precise. Assembly
and ordering clobbers remain in IR. Memory constraints, hidden bytes, unresolved
relocations and control flow remain unresolved. Compiler controls and
whole-image LLVM verification pass.
**36 lowered / 3,514 unresolved**; binding entries and target sets are unchanged.
**45,383** unclassified memory effects still leave core sets open (19,421
unmapped stores, 21,242 opaque direct calls, 2,867 memory intrinsics and 1,853
opaque indirect calls). No admission or differential execution is claimed.

The [ranked core queue](PRIORITY.md) remains clocksource reads (1,481 core /
14,371 image roots), then the other core callback fields; APIC read blocks
8,789 compiled functions. Unknown write effects still prevent closure.
WK reference: 1,759 admitted / 1,648 closure-complete (055751); next full
acceptance and separate-native KVM differential remain pending.

Raw: `results/sc-mc-memory-20261008.tar.gz`: `summary.json`, `compare.py`,
`core-effects.json`, binding reports, before/after barrier controls, reader/store
refusals, shared MC encoder controls and compiler/LLVM verification logs.
Earlier rules: `results/sc-write-spans-20261008.tar.gz` and
`results/sc-source-inputs-20261008.tar.gz`. Canonical inputs are referenced.
Pass order: `results/sc-pass-order-20261008.tar.gz`: `summary.json`, `compare.py`,
binding reports and LLVM verification logs; assembly compilers are the frozen
WK 055751 snapshots. The next new WK batch uses the corrected order.
Data spans: `results/sc-data-spans-20261008.tar.gz`: `summary.json`, `compare.py`,
`core-effects.json`, binding reports, before/after controls and verification logs.
Register operands: `results/sc-register-effects-20261008.tar.gz`: `summary.json`,
`compare.py`, `core-effects.json`, binding reports, compiler controls and
whole-image verification logs; assembly compilers are the frozen WK 055751
snapshots. Native Linux / eBPF KVM differential and WK acceptance are pending.
