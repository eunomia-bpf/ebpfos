# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Typed bindings/dispatch and source storage effects | 0 credited; WK acceptance pending | Compiler controls pass; KVM pending |
| Retain integer/scalar code-storage effects | 0 credited; WK acceptance pending | Canonical LLVM verification and compiler controls pass; KVM pending |
| Attribute data effects through exact enclosing records and bounded memory prefixes | 0 credited; next WK full run pending | Canonical LLVM verification, both compiler suites and merged product build pass; KVM pending |

Unclassified writes: **40,535 → 40,099**. Dominating native enclosing views
recover data spans after `container_of`; callback overlap, conflicting views,
wrong embeddings and overruns remain unresolved. Every applicable parent must
contain the span; a larger view cannot hide an overrun in a smaller parent. Variable memory lengths use
their unsigned maximum. `clocksource_watchdog`: seven stores and eleven reads
newly attributed to data. The enclosing-record and differing-extent controls fail without their fixes.
Every target set and unresolved site is unchanged:
**36 indirect calls lowered / 3,514 unresolved**. No additional set closes.

The [ranked queue](PRIORITY.md) still starts with clocksource reads:
**1,491 CORE roots / 14,389 image roots**, followed by fwnode and PMU calls.
WK 151701 reference: **2,255 admitted / 2,095 closure-complete**;
no gain is attributed to this rule.

Raw: `results/sc-writer-effects-20261008.tar.gz`: `summary.json`, `checks.json`,
`data-owner-deltas.json`, before/final binding reports, writer diagnostics,
compiler controls and baseline failure, `source.diff`, frozen variant sources
and identities. The prefix-only intermediate is retained. Canonical inputs
are referenced without copies.

Bounds correction: `results/sc-enclosing-view-bounds-20261008.tar.gz` contains
`summary.json`, `checks.json`, `effect-owner-deltas.json`, compiler controls and
baseline failure, before/after reports, `source.diff` and frozen compiler
inputs. It retains one additional unknown write; all targets stay unchanged.
