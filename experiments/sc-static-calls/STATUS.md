# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Typed bindings/dispatch and source storage effects | 0 credited; WK acceptance pending | Compiler controls pass; KVM pending |
| Retain integer/scalar code-storage effects | 0 credited; WK acceptance pending | Canonical LLVM verification and compiler controls pass; KVM pending |
| Exclude bounded, nonescaping local data from callback alias effects | 0 credited; next WK full run pending | Canonical LLVM verification and both compiler suites pass; KVM pending |

The local-storage control fails on baseline `7825e722` and passes on the
candidate. Escapes, overruns, function-address stores and native callback
field views retain their effects. Unclassified writes: **40,948 → 40,535**.
Every field/static target set and unresolved call site is unchanged:
**36 indirect calls lowered / 3,514 unresolved**. No additional set closes.

The [ranked queue](PRIORITY.md) is unchanged: clocksource reads block
**1,483 CORE roots / 14,387 image roots**, followed by fwnode and PMU calls.
WK 152148 reference: **2,016 admitted / 1,857 closure-complete**;
no gain is attributed to this rule.

Raw: `results/sc-constant-ops-20261008.tar.gz`: `summary.json`, `checks.json`,
before/after binding reports, compiler controls, baseline control failure,
`source.diff`, frozen sources and compiler identities. The merged product
build is recorded separately. Immutable ops-object and wide-zero-store
diagnostics found no qualifying uses; neither became a rule. Canonical inputs
are referenced without copies. Prior code-storage evidence:
`results/sc-integer-code-effects-20261008.tar.gz`.
