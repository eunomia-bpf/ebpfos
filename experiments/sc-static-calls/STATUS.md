# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Retain private stack storage through read-only, noncapturing observers | 0 credited; next WK full run pending | KVM pending |

Every argument alias must be read-only and noncapturing. Writable/captured
aliases, operand bundles, actual code bits and native callback views keep
the storage unresolved. Source instructions, call attributes and other
callee memory effects are preserved.

Analysis excludes **44 false global writer effects / 26 functions**,
including one in core `print_hex_fmt`. Post-lowering global effects:
**24,775 → 24,731**; scoped unknown writes remain **300**.
No target set closes: **1,600 fields** open, **36 indirect calls lowered /
3,514 unresolved**, **374 static bindings** open. Call-owner/field/target
projections and static reports match the baseline.

[Priority queue](PRIORITY.md), refreshed against WK 035116: clocksource.read
blocks **1,491 CORE / 14,389 image roots**. Latest completed WK:
**2,576 admitted / 2,392 closure-complete**, **2,158 indirect-call failures /
127 unresolved-binding failures**; no gain attributed to this rule.

Both compiler suites, native-type controls, canonical LLVM verification and
merged compiler build pass. The baseline builds but fails the new observer
control. Exact immutable call-source diagnostic: zero candidates; no rule
added for it. No execution claimed.

Raw: `results/sc-readonly-stack-effects-20261009.tar.gz`: `summary.json`,
`checks.json`, comparison/effect deltas, before/guarded reports, `priority/`,
`priority-projection.json`, frozen sources, compiler/control/suite logs and
`source.diff`. Control setup corrections retained. Baseline:
`results/sc-register-state-effects-20261009.tar.gz`.
Canonical inputs stay in place; expanded outputs removed after archive audit.
