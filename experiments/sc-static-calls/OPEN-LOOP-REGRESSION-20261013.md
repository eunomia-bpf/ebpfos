# Late loop inlining retained an open callback

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Retain helpers with open indirect calls or unavailable bodies during constant-count loop inlining | 0 measured; `msr_init` repair awaits WK | Canonical caller unchanged; seven unchanged bodies, four stock-helper controls; 4,096 host result/effect pairs, two NULL pairs and 7,086 wrap comparisons pass; no KVM |

WK `140427` compiles 18,435 originals; `msr_init` is its sole new SC compilation loss and had no previous admission. Inlining runs after target discovery. On the two canonical bodies read in place, the old pass replaces `perf_msr_probe` with one indirect call; the repaired pass retains the helper and the exact caller body. The helper's open target set remains a closure obligation. The source reader also reproduces the empty-lazy-definition crash; the repaired pass retains unavailable callees. No whole-image run or canonical asset copy.

Raw: `results/sc-open-loop-regression-20261013/` (compressed). [Key CSV](open-loop-regression-20261013.csv). [WK compilation checkpoint](../../archive/history/wk-runs/wk-20261013T140427Z-compile-delta.md). Largest callback priorities remain [xattr and wait](TARGET-BARRIERS-20261013.md); no closure gain is inferred from this repair.
