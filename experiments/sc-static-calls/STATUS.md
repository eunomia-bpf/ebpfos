# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Typed bindings/dispatch and source storage effects | 0 credited; WK acceptance pending | Compiler controls pass; KVM pending |
| Resolve local callback/key SSA merge cycles from every incoming producer | 0 credited; next WK full run pending | Canonical LLVM pipeline and both compiler suites pass; KVM pending |

Local PHI/select/freeze backedges no longer manufacture an unknown producer.
Undefined inputs, mutable storage, recursive returns and external parameters
stay open. The expanded compiler control fails on baseline `ea17ac0d` and
passes on the candidate. Five image call sites lose a false cycle reason;
**324 → 319** sites retain a cycle/depth refusal. No known field or static
binding targets are lost or added. No additional set closes:
**36 indirect calls lowered / 3,514 unresolved**. Unclassified writes remain
open (**40,673 → 40,674**); eight static-update contexts remain open.

The [ranked queue](PRIORITY.md) still puts clocksource reads first:
**1,483 CORE roots / 14,387 image roots**. Actual unresolved owners and static
binding rows are unchanged. APIC read blocks **8,801 compiled functions**.
WK reference: **2,009 admitted / 1,845 closure-complete**; no gain is attributed
to this change.

Raw: `results/sc-native-pointer-bits-20261008.tar.gz`: `summary.json`,
`site-deltas.json`, before/final binding reports, compiler controls, baseline
control failure, `source.diff`, frozen sources and compiler identities.
Pointer-transport diagnostics produced no rule. The intermediate discovery
limit/order regression and missing optional-plugin invocation are retained;
the final comparison corrects both. Shared headers match the cached baseline.
Canonical IR/BTF/images are referenced without copies.
