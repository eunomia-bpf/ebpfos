# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Decode every alternative and auxiliary instruction; retain reads and exclude writes only when none exist | 0 credited; next WK full run pending | KVM pending |

Whole-image lowering: **24,415 → 23,158** unattributed writes (**1,257 fewer**).
Write summaries change in **543 functions / 43 CORE members**, removing
**110 CORE effects**, including memory-fault, page-table, TLB and context-switch paths.
The compiler checks ELF record extents, instruction boundaries, actual callbr exits
and relocation operand roles. Feature-byte reads remain reads. Calls, writes,
indirect branches, literal code bytes and malformed records remain opaque.
Source instructions, control flow and LLVM memory attributes remain intact.

Both compiler suites, native-type/MC controls, canonical LLVM verification and
merged compiler build pass. Expanded controls fail on the baseline. Initial
undersized control sites and auxiliary-section refusals are retained; no execution claimed.
No additional call set closes: **36 indirect calls lowered / 3,514 unresolved**;
all **374 static bindings** remain open. Known targets and the [ranked queue](PRIORITY.md)
are unchanged. Latest completed WK: **2,382 admitted / 2,228 closure-complete**;
SC barriers **2,167 indirect failures / 133 unresolved bindings**. No gain attributed.

Raw: `results/sc-alternative-control-effects-20261009.tar.gz`: `summary.json`, `checks.json`,
`compare.py`, before/guarded reports, removed/added effects, CORE membership,
frozen sources, controls, build/suite/pipeline logs, refusal diagnostics and `source.diff`.
Baseline reports come from the previous fixed-dependency replay in
`results/sc-bit-string-effects-20261009.tar.gz` (its guarded reports).
Canonical inputs remain in place; expanded outputs removed.
