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

Latest rule recovers record casts of erased pointers from complete source/BTF
views at the same SSA address. Conflicting views and duplicate nominal records
without an object anchor remain unresolved; fields do not gain pointer bounds
or write authority. Scheduling's `update_util_data.func` now has its five
observed stored callbacks; `notifier_block.notifier_call` has 21.

Canonical LLVM verification passes: **62 previously unattributed calls gain
fields**, **84 sites change source/target information**, including **12 sites
in 10 core functions**. There are **1,581 field entries** (11 added), still
**36 indirect calls lowered / 3,514 unresolved**; 363 specialized calls / 261
variants and all 374 open static entries are unchanged. No additional target
set is closed: unknown write effects and registration inputs remain barriers.
[Ranked queue](PRIORITY.md) uses the current CORE graph.

Acceptance awaits WK's next full barrier table and closure count. Completed
reference: **1,475 admitted / 1,417 closure-complete** (WK 042115), with
**2,167 unresolved-indirect failures**. Its gains include other compiler and
measurement changes; it predates this rule.
No admission gain, new closure fixture or KVM execution is claimed.

Raw: `results/sc-core-record-casts-20261008.tar.gz`: `summary.json`, `compare.py`,
binding reports/baselines, compiler controls and build/verification logs. The
unanchored trial, duplicate-record correction and initial control failures are
retained. Prior evidence: `results/sc-core-parameter-contracts-20261008.tar.gz`,
`results/sc-core-call-flows-20261008.tar.gz`,
`results/sc-key-destinations-20261008.tar.gz`. Canonical inputs are referenced.
