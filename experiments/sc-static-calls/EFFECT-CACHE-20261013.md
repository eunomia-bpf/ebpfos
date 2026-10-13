# Callback discovery cache regression

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Count only existing decoded assembly summaries; source-effect contracts need no MC cache entry | 0 measured; WK confirmation pending | Before: `map::at` abort. After: 96 callback controls pass; actual callee stores, opaque declarations and decoded writes remain recorded. Host checks only |

WK `081005` aborts with `std::out_of_range` in discovery before compilation.
The scoped source-token control reproduces the same exception; this does not
isolate which lookup triggered WK's abort. The repair changes reporting only,
leaving instructions, memory effects and candidate-set checks intact.

Raw: `results/sc-effect-cache-20261013/` (compressed); [key data](effect-cache-20261013.csv).
Frozen matched sources, commands and the initial test-setup failure remain.
The next containing WK run must establish full-image preparation and admission.
