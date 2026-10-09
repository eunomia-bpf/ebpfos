# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Exclude decoded terminal traps and proven temporary stack spans from callback memory effects | 0 credited; next WK full run pending | KVM pending |

Whole-image lowering: **25,724 → 24,792** unattributed writes (**932 fewer**).
Write summaries change in **617 functions / 68 CORE members**, removing
**108 CORE effects**. The affected core includes RCU, console and memory paths.
Stack exclusion requires an unchanged RSP, a complete span in its next lower
machine word, NoRedZone, a non-naked entry and no explicit RSP operand.
Source instructions and LLVM memory attributes remain intact.

Both compiler suites, native-type/MC controls, canonical LLVM verification and
merged compiler build pass. Expanded controls fail on the baseline. Initial
control build failures and the LLVM `TRAP` opcode identification are retained.
No additional call set closes: **36 indirect calls lowered / 3,514 unresolved**;
all **374 static bindings** remain open. Known targets and the [ranked queue](PRIORITY.md)
are unchanged. Latest completed WK: **2,382 admitted / 2,228 closure-complete**;
SC barriers **2,167 indirect failures / 133 unresolved bindings**. No gain attributed.

Raw: `results/sc-private-assembly-effects-20261009.tar.gz`: `summary.json`,
`checks.json`, `compare.py`, before/guarded reports, removed/added effects,
CORE membership, frozen sources, controls, build/suite/pipeline logs,
`native-opcodes.log` and `source.diff`. Canonical inputs remain in place;
expanded outputs removed. Rejected probes: `results/sc-union-null-producers-20261009.tar.gz`
and `results/sc-symbolic-effects-20261009.tar.gz` (`summary.json`, source and run evidence).
Neither closes a core target set; their product changes were removed.
