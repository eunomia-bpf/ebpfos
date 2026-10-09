# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Complete dominating native declarations identify unknown writes through erased addresses | 0 credited; next WK full run pending | KVM pending |
| Bounded code-bit writes retain native fields without inventing callable prototypes | 0 credited; next WK full run pending | KVM pending |

Latest rule scopes **242 effects / 237 functions**, including **206 CORE
tracepoint-probe functions**. Their unknown values survive on native fields.
It also records **23 opaque indirect-call effects** from those unknown
writers. Global effects: **24,526 → 24,307**; scoped effects: **372 → 614**.
Four additional native callback fields have unknown producers and no targets.
Known targets, prototypes, call sites, dispatches and static bindings survive.
No set closes: **1,604 fields** open, **36 indirect calls lowered / 3,514
unresolved**, **374 static bindings** open.

[Priority](PRIORITY.md): clocksource.read blocks **1,491 CORE / 14,389 image
roots**. Latest completed WK 035116: **2,576 admitted / 2,392 closure-complete**.
Compiler suites, canonical LLVM verification, merged build and source-view
controls pass. Conflicting, missing, non-dominating views and overruns remain
unresolved; the baseline fails the positive control. No execution claimed.

Raw: `results/sc-native-view-effects-20261009.tar.gz`: `summary.json`,
`checks.json`, new scoped/opaque effects, `priority-projection.json`, frozen
sources, reports, compiler logs and `source.diff`. Prior step and writer-domain
probe: `results/sc-address-transport-20261009.tar.gz` (72 effects / three CORE
sites). Canonical inputs stay in place; raw outputs are compressed.
