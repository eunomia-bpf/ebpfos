# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Decode PKRU register effects from complete instruction bodies | 0 credited; next full WK pending | KVM pending |

Unassigned effects: **23,744 → 23,718**: 26 resolved in 17 writers,
including six CORE sites in page-fault/GUP paths and register reporting.
Known targets, prototypes, producers and dispatches survive; no new unknown
write. All **1,604 field sets / 374 static bindings** stay open; **3,514 IR
call sites** remain unlowered. Both compiler suites, canonical LLVM verification
and the merged build pass. No execution claimed.

WK 091650: **2,676 admitted / 2,492 closure-complete**, **2,167 indirect
failures**. It and active WK 121314 preparation predate this rule.
[Priority](PRIORITY.md) uses WK 091650 and current CORE membership.

Raw: `results/sc-register-state-effects-20261009.tar.gz`: `summary.json`,
`checks.json`, effect deltas, before/guarded reports, frozen compiler/control
and probe evidence, `priority/`, `source.diff`. Integer-carried declarations
were discarded after a zero-effect comparison with the previous merge rule:
`results/sc-integer-source-effects-20261009.tar.gz:decision.json`.
Canonical IR/BTF/images stay in place; raw outputs are compressed.
