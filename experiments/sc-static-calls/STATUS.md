# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Use instruction-local integer bounds for native data spans and memory-effect lengths | 0 credited; next WK full run pending | Both compiler suites, canonical LLVM verification and merged product build pass; KVM pending |

Unclassified writes: **35,420 → 35,312**. The rule attributes **108** more
writes to data, including **7 in core functions**. Data effects change in
119 functions, 11 in CORE; owners include `__rb_reserve_next`,
`console_prepend_message` and `rcu_segcblist_advance`. LLVM path facts bound
the complete native access interval. Callback overlap, the unbounded branch,
unrelated indices and overruns remain unknown. The expanded compiler control
fails on the baseline and passes with the rule.

Every static/field target row and unresolved site is unchanged:
**36 indirect calls lowered / 3,514 unresolved**. No additional set closes.
The [ranked queue](PRIORITY.md) still starts with clocksource reads:
**1,491 CORE roots / 14,389 image roots**, followed by fwnode and PMU calls.
WK 151701 reference: **2,255 admitted / 2,095 closure-complete**;
no gain is attributed to this rule.

Raw: `results/sc-guarded-effects-20261008.tar.gz`: `summary.json`, `checks.json`,
`data-owner-deltas.json`, before/after binding reports, compiler controls,
baseline control failure, `source.diff`, frozen sources,
plugins and identities. Canonical inputs are referenced without copies.
Baseline: `results/sc-lock-metadata-20261008.tar.gz`.
