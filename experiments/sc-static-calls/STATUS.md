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

Latest rule enables **five additional callback specializations/call sites**:
four in the core CPU-call path, using the two retained `ignore_task_cpu`
definitions; one sort callback. Their definitions lack native BTF FUNC records,
but their complete source signatures match existing BTF prototypes. Targets
still come from source values. The four new unresolved sites are the two
`smp_ops` IPI methods in each new CPU callback variant.

Canonical LLVM verification passes: **36 indirect calls lowered / 3,514
unresolved sites** (four added), **1,570 field entries**, 363 specialized calls /
261 variants. Field target sets and all 374 open static entries are unchanged.
APIC remains the largest ranked call barrier. [Ranked queue](PRIORITY.md).

Acceptance awaits WK's next full barrier table and closure count. Completed
reference: **1,475 admitted / 1,417 closure-complete** (WK 042115), with
**2,167 unresolved-indirect failures**. Its gains include other compiler and
measurement changes; it predates this rule.
No admission gain, new closure fixture or KVM execution is claimed.

Raw: `results/sc-core-parameter-contracts-20261008.tar.gz`: `summary.json`,
`compare.py`, binding reports/baselines, source/BTF diagnostics, compiler controls
(including the repaired control's initial metadata failure), plugins and build/
verification logs. Previous evidence remains in
`results/sc-core-call-flows-20261008.tar.gz` and
`results/sc-key-destinations-20261008.tar.gz`. Canonical inputs are referenced.
