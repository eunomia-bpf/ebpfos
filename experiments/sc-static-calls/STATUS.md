# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Exclude decoded terminal traps and proven temporary stack spans from callback memory effects | 0 credited; next WK full run pending | KVM pending |
| Bound decoded bit-string accesses by this call's signed source index range and native word width | 0 credited; next WK full run pending | KVM pending |

Whole-image lowering: **25,724 → 24,792 → 24,415** unattributed writes.
The stack/trap rule removes **932 effects / 68 CORE owners**; bit-string
spans remove **377 effects / 181 owners / 31 CORE owners**, including allocation,
scheduling, task-work and page-cache paths (**46 CORE effects**).
Register bit indices cover every possible native word; immediate indices wrap
inside the decoded word. Unknown, changed, crossing and unbounded accesses remain open.
Source instructions and LLVM memory attributes remain intact.

Both compiler suites, native-type/MC controls, canonical LLVM verification and
merged compiler builds pass. Expanded controls fail on their baselines. Initial
test-name/build-path failures are retained; no execution is claimed.
No additional call set closes: **36 indirect calls lowered / 3,514 unresolved**;
all **374 static bindings** remain open. Known targets and the [ranked queue](PRIORITY.md)
are unchanged. Latest completed WK: **2,382 admitted / 2,228 closure-complete**;
SC barriers **2,167 indirect failures / 133 unresolved bindings**. No gain attributed.

Raw: `results/sc-bit-string-effects-20261009.tar.gz`: `summary.json`, `checks.json`,
`compare.py`, before/guarded reports, removed/added effects, CORE membership,
frozen sources, controls, build/suite/pipeline logs, `instruction-reference.json`
and `source.diff`. Baseline reports come from the previous fixed-dependency replay
in `results/sc-private-assembly-effects-20261009.tar.gz` (its guarded reports).
Canonical inputs remain in place; expanded outputs removed.
