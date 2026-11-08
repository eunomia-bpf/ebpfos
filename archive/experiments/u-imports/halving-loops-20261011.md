# Source-derived halving bounds

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Unsigned interval halves on every backedge; expose its proved bit-width bound | 3 focused own bodies: `search_extable`, `cp_in_range16`, `cp_in_range32`. WK containing run pending. | 1,632 canonical `search_extable` lookups match original IR in a separate stock Linux guest; complete input records and guards remain unchanged. |

Canonical LLVM 18 IR, paired compiler recipes on fixture-free L1 `3fde97bea`, image `2cb639d4f871`. Baseline rejects the core/32-bit searches at 8,193 jumps and the 16-bit search as an infinite loop. Integrated bodies verify in 9,435 / 12,862 / 13,305 instructions respectively. Verifier limits, memory contracts and authority are unchanged. Annotations added **0**, total **1**.

The first logical shift bounds the count even when initial zero decrements and wraps. Every backedge requires the shifted count to be positive; later decrements cannot wrap. A w-bit count therefore reaches the source exit within w iterations. The additional scalar predicate is redundant; all original exits and effects remain. Eight matcher controls and 80 native boundary comparisons are host diagnostics, including zero and `UINT64_MAX`.

The 16-bit success first saturated the 8 MiB verbose log and returned ENOSPC. Replaying the same objects with a 32 MiB diagnostic buffer completed its load. Execution-adapter BTF and numeric-address argument failures are retained. The adapter serializes its own buffer address for the source numeric ABI; the oracle executes original canonical IR in userspace on stock Linux. Live exception tables and fault behavior are unmeasured.

Raw: `results/u-halving-search-20261011/` (compressed logs, final source/recipes and objects). [Key data](halving-loops-20261011.csv): 1,732 rows, including every paired lookup, verdict, setup failure and host boundary result. The two scalar-delta regressions remain open; WK alone measures the whole image.
