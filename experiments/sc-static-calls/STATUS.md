# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Resolve lock-prefix metadata and attribute decoded atomic memory footprints to native storage | 0 credited; next WK full run pending | Both compiler suites, canonical LLVM verification and merged product build pass; KVM pending |

Unclassified writes: **40,099 → 35,420**. The rule attributes **4,679** writes
to data, including **392 in 213 core functions**. Core owners include
`__schedule`, `_raw_spin_lock` and `clocksource_watchdog`. MC/ELF resolution
checks each Linux lock record against an instruction prefix; complete native
data spans exclude callback effects. Callback overlap, overruns, changed
addresses, malformed records and unresolved code remain unknown. Assembly
and its synchronization are unchanged.

Every static/field target row and unresolved site is unchanged:
**36 indirect calls lowered / 3,514 unresolved**. No additional set closes.
The [ranked queue](PRIORITY.md) still starts with clocksource reads:
**1,491 CORE roots / 14,389 image roots**, followed by fwnode and PMU calls.
WK 151701 reference: **2,255 admitted / 2,095 closure-complete**;
no gain is attributed to this rule.

Raw: `results/sc-lock-metadata-20261008.tar.gz`: `summary.json`, `checks.json`,
`data-owner-deltas.json`, before/after binding reports, compiler controls,
baseline and initial-candidate failures, `source.diff`, frozen sources,
plugins and identities. Canonical inputs are referenced without copies.
Baseline: `results/sc-enclosing-view-bounds-20261008.tar.gz`.
