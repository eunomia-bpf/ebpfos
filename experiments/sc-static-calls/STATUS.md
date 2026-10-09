# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Unknown callback writes use a complete containing source record | 0 credited; next WK full run pending | KVM pending |

Scopes **13 effects / eight functions**, including **five writes in CORE
allocator `prep_compound_page`**. Unknown values and copy dependencies survive.
Global effects: **24,307 → 24,294**; scoped effects: **614 → 627**.
Known targets, prototypes, call sites, dispatches and static bindings survive.
No set closes: **1,604 fields** open, **36 indirect calls lowered / 3,514
unresolved**, **374 static bindings** open.

[Priority](PRIORITY.md): clocksource.read still blocks **1,491 CORE / 14,389
image roots**. Latest completed WK 061904: **2,600 admitted / 2,415
closure-complete**; **2,167 indirect failures / 136 unresolved bindings**.
This completed run predates the rule. Canonical LLVM verification, both compiler suites,
merged build and containing-record controls pass. Ambiguous, smaller,
non-dominating parents and overruns remain unresolved. No execution claimed.

Raw: `results/sc-containing-field-effects-20261009.tar.gz`: `summary.json`,
`checks.json`, `priority/` (refreshed M2 ranking), `priority-projection.json`, scoped
effects, frozen sources, compiler logs, before/guarded reports and `source.diff`.
Baseline: `results/sc-native-view-effects-20261009.tar.gz`. Canonical inputs
stay in place; raw outputs are compressed.
