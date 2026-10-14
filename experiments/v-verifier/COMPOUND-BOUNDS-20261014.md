# Source guards and dense pointer tables

| Rule / WK group | Size / affected | Newly admitted in scoped KVM | Differential |
|---|---:|---|---|
| Preserve compound range checks and the wide scalar used by GEP; exact dense immutable pointer tables share the nested-array lowering | Map-offset 41 + map-access 14; 2 affected | `inat_get_avx_attribute`: 1 body / 1 complete load | Original Linux: 4,096 separate native/BPF pairs, zero differences, 24 results |

[Key CSV](COMPOUND-BOUNDS-20261014.csv) records all 55 WK rows and the source census. WK `20261013T221458Z` baseline loses the AVX decoder at `value_size=1024 off=8160 size=8`. Separate branches alone, then wide IR alone, still fail: LLVM narrows the guard independently of the indexed register. One compiler-owned wide scalar spill/reload preserves their correspondence; original checks, effects and pointer authority remain. Dense packed storage selects original global addresses/NULL, checks every field offset, and retains mutable/padded/volatile/129-cell exclusions.

`hw_breakpoint_arch_parse` still stops **before verification**: this L1 lacks BTF for `init_top_pgt`. Neither arm admits it. Both affected functions were checked together with complete original leaf bodies; their real call graph has no compiled callees. WK containing-run and open-boundary admission deltas remain pending.

Raw: `results/v-compound-bounds-20261014/` (compressed logs, objects and `checks.tar.gz`). LLVM 18.1.3, BPF v3; final L1 image `e70313e3d79c`, separate native oracle `b068d04e3e74`. Earlier L1 `533673dfcfd0` reproduced the guard gain before its shared image was retired. Failed setup/guard attempts remain, including native-triple skipped reads, missing image and a differential that omitted the production table pass (170 mismatches). Corrected production lowering and the emitted BTF name give the passing final differential. Host controls: 128 pointer + 932 range checks, 384 packed-pointer comparisons/four exclusions; diagnostics only. No new operation, verifier/kernel/per-CPU change or whole-image batch.
