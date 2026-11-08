# Per-CPU area source effects

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Retain the original source variable/local offset when emitting per-CPU area operations; validate both BTF domains and the actual destination span before classifying callback writes | Pending WK; 43 false writers removed in four CORE bodies | Five actual bodies LLVM-verified; normalized IR identical after removing only the new source-effect metadata; compiler controls pass; no KVM |

This preserves the earlier [CORE-ranked CPU effect rule](CPU-WRITE-EFFECTS-20261011.md)
through U's area lowering. Scoped writes fall by **3, 16, 8, 16, 0** in
`__schedule`, `__mutex_lock`, `trace_buffer_unlock_commit_regs`,
`handle_mm_fault`, `ktime_get_with_offset`. These are write sites, not admitted
functions. APIC/clock target sets remain open; WK `052645` remains **2,948
own-body / 2,729 closure-complete**. Loading authority stays on the actual area
root; callback overlaps, erased function values and invalid mappings stay unknown.

[Key CSV](cpu-area-source-20261011.csv). Raw
`results/sc-cpu-area-source-20261011/`, compressed after publication to
`results/sc-cpu-area-source-20261011.tar.gz`, retains the frozen compiler pair,
derived five-body IR, paired JSON, identities, commands and all failed/passing
controls. Final checks reference WK's frozen `743b4ca42` image in place
(SHA256 `3a8ebcedd0cf`), with unchanged before/after hashes. An earlier shared
image changed during testing; that pair receives no causal credit. Initial
extraction omitted three actual variable definitions, correctly yielding no
data-write gain. Failed control setup/expectations and bitcode metadata-kind
differences are retained. Whole-image admission and separate-native differential
remain pending; no SC full run or closure fixture was built.
