# Retain mandatory memory requirements across ABI lowering

| Group / generic rule | Size | Functions newly admitted | Differential test |
| --- | ---: | --- | --- |
| WK nullable-memory regressions: retain mandatory bounded source-object requirements before scalar packets/read lowering add early returns; emit the checked nonnull contract for matching native records too (shared U nullability rule) | 7 | Scoped KVM: **5 named bodies**, **4 complete loads**; containing WK delta pending | **2,048** separate native/BPF KVM pairs, **0** differences; 2,048 distinct results |

Both frozen compiler arms check all seven actual Linux closures. Recovered bodies: `maybe_widen_reg`, `find_vma_prev`, `iov_iter_folio_queue`, `iov_iter_restore`, `ps2_init`. NULL and one-byte callers of the 40-byte iterator contract reject before the body; 144 existing host controls pass. The requirement adds no LLVM nonnull, pointer trust, stored-value capability, kernel change or budget change.

**Still stopping:** `of_phandle_args_to_fwspec` has an unbounded memory offset in its step; `find_vma_prev` reaches a scalar access in `mas_walk`; `show_vma_header_prefix` reaches a scalar access. The [CSV](RETAINED-MEMORY-REQUIREMENTS-20261014.csv) separates independent body success from failed loads. ACPI's indexed-store requirement and VMA callbacks151/152 remain open.

LLVM18.1.3/BPFv3; L1 `533673dfcfd0`, separate native `b068d04e3e74`. Compressed raw: `results/v-nullable-regressions-20261014/`, including selected source closures, compiler snapshots, commands, failed intermediate attempts and actual load receipts. The old ordinal-based ACPI receipt names `acpi_ut_valid_name_char`; it supplies no evidence of the requested body's earlier admission. No whole-image run or whole-image gain is claimed.
