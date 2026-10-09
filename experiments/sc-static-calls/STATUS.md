# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Resolve code stores through native union views; check all enclosing spans | 0 credited; next WK full run pending | KVM pending |
| Check enclosing callback storage over bounded GEP ranges | 0 credited; next WK full run pending | KVM pending |

Union-store measurement: **29,832 → 27,376** possible callback writes (**2,456 fewer**).
Write summaries change in **1,001 functions / 99 CORE members**, with
**336** additional classified CORE writes. RCU callback targets: **69 → 72**;
work callback targets: **99 → 105**. Code stores use the unique overlapping
native callback field, rather than marking unrelated data fields as code.
Ambiguous alternatives and incomplete spans remain unresolved.

Both call suites, canonical LLVM verification and merged compiler builds pass.
Expanded controls fail on the baseline and pass with the rule. The initial
Clang frontend failure is retained; the final suite repeat passes.
Bounded-index controls reproduce an ignored union callback on `ee7ceb95`;
the complete range now checks every applicable native parent. Baseline replay and
guarded run both have **27,375** unattributed writes; call sets are unchanged.
No additional call set closes: **36 indirect calls lowered / 3,514 unresolved**;
all **374 static bindings** remain open. M2 re-ranking passes **77,310** checks;
the top 20 of the [ranked queue](PRIORITY.md) are unchanged.
Latest WK (started before this rule): **2,382 admitted / 2,228 closure-complete**;
SC barriers remain **2,167 indirect failures / 133 unresolved bindings**. No gain attributed.

Raw: `results/sc-erased-callback-origins-20261009.tar.gz`: `summary.json`,
`checks.json`, `origins.log`, before/guarded reports, owner/field/call deltas,
`priority/`, compiler controls, frozen sources, suite/build logs and `source.diff`.
Canonical inputs remain in place. Baseline: `results/sc-bitfield-storage-20261009.tar.gz`.
Range checks: `results/sc-bounded-union-spans-20261009.tar.gz`: `summary.json`,
`checks.json`, `initial-compare.json`, before/after reports, controls, frozen sources,
build/suite/pipeline logs and `source.diff`.
