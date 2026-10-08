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

Latest rule distinguishes **1,408 private data stores / 2,663 private data
loads** from callback storage. Wide accesses that cross into a callback field
stay unresolved and prevent pointer encoding. Compiler controls and canonical
LLVM verification pass. **36 lowered / 3,514 unresolved**, all 1,581 field
entries and all static entries remain unchanged: 72,137 unclassified memory
effects still leave core target sets open.

The [ranked core queue](PRIORITY.md) remains clocksource reads (1,481 core /
14,371 image roots), then the other core callback fields; APIC read blocks
8,333 compiled functions. Unknown write effects still prevent closure.
WK reference: 1,475 admitted / 1,417 closure-complete (042115); next full
acceptance and separate-native KVM differential remain pending.

Raw: `results/sc-write-spans-20261008.tar.gz`: `summary.json`, `compare.py`,
binding reports, before/after store/read/private-data controls and verification
logs. Source input correction: `results/sc-source-inputs-20261008.tar.gz`
(88 sites regain known targets, none in the current core; no lowering gain).
Canonical inputs are referenced.
