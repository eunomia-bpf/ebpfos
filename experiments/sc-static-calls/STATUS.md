# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Combine enclosing and embedded native field views at exact BTF offsets; check the complete constant or bounded span | 0 credited; next WK full run pending | KVM pending |

Whole-image lowering: **27,375 → 25,724** unattributed writes (**1,651 fewer**).
Post-lowering discovery removes **1,652 effects**, adds none, and changes
**453 write owners / 39 CORE members**; **85 CORE effects** become classified.
Known callback targets are unchanged. Enclosing callbacks, overruns and unrelated
native views remain protected; this analysis grants no pointer or allocation authority.

Both compiler suites, expanded native-type controls, canonical LLVM verification
and the merged product build pass. The expanded controls fail on the baseline.
No additional call set closes: **36 indirect calls lowered / 3,514 unresolved**;
all **374 static bindings** remain open. The [ranked queue](PRIORITY.md) is unchanged:
clocksource, firmware, PMU and core callback writers remain first.
Latest completed WK: **2,382 admitted / 2,228 closure-complete**;
SC barriers **2,167 indirect failures / 133 unresolved bindings**. No gain attributed.

Raw: `results/sc-writer-domains-20261009.tar.gz`: `summary.json`, `checks.json`,
`compare.py`, before/guarded reports, removed/added effects, native address inspection,
CORE membership/ranking, compiler controls, frozen sources, build/suite/pipeline logs
and `source.diff`. Canonical inputs remain in place; expanded outputs removed.
Previous union-store/range evidence: `results/sc-erased-callback-origins-20261009.tar.gz`
and `results/sc-bounded-union-spans-20261009.tar.gz`.
