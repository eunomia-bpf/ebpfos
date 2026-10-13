# Private integer state

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Preserve bounded numeric spills and loaded read-address bits across callback cuts | Four scoped complete loads: AND, ANDNOT, weighted OR, weighted XOR; containing WK pending | Existing reader family:2,048 separate-native matches,0 differences; bounded family:560 complete-record matches |

The shared U transport retains numeric intervals and loaded read-address bits;
existing checked readers, typed writer contracts and all source bounds remain.
All four actual WK bodies and their generated step/reader callees admit at
301/299/342/342 processed instructions. NULL and one-byte destinations reject.
No kernel, budget, per-CPU or new KOperation change. Original bitmap bodies
were loaded, not executed. LLVM18.1.3; L1 `533673dfcfd0`, native `b068d04e3e74`.

**VMA still stops:** callbacks151/152 reject scalar parent/child reloads at12
before rotate. UUID caller contracts and the ACPI negative span remain.

[CSV](PRIVATE-INTEGER-STATE-20261013.csv) cites compressed raw
`results/v-private-integer-state-20261013/`:20 scoped loads, exact selected
WK184705 sources/tools and both execution families. It retains the earlier
packet-offset and1,000,001-instruction failures and the first differential's
pointer-select refusal at24. WK alone measures the containing whole-run gain.
