# Bitmap entry layout

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Put private measurement scalars in their own data section | Seven scoped own bodies; OR, XOR and complement complete loads; containing WK pending | No source-body change; no additional differential |

All seven immutable compiled units come from WK `184705Z`. Its measurement
entry places scalar inputs after a536MB required output and stops at instruction2,
above the existing offset limit. The shared driver separates scalar/address
inputs; it preserves source storage, argument requirements, volatile input
loads and every verifier check. One repeated baseline reproduces that stop.
All seven original `.text` sections and BTF contracts are byte-identical
between entries. Original bodies remain unexecuted.

**Four closures still stop:** AND, ANDNOT, weighted OR and weighted XOR expose
an unbounded signed offset in their generated loop callback. The complete
loads return `-EINVAL`; each named original independently admits first.
**VMA still stops:** callbacks151/152 reject scalar parent/child reloads at12
before rotate. No new compiler semantic rule, kernel/budget change or full run.

[CSV](BITMAP-ENTRY-LAYOUT-20261013.csv) cites compressed raw
`results/v-bitmap-entry-layout-20261013/`: eight KVM loads, selected saved WK
receipts, exact original units, before/after body comparisons and the driver.
LLVM18.1.3, L1 `533673dfcfd0`; WK measures the containing whole-run delta.
