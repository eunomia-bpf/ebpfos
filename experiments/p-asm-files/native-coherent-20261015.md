# Coherent native boundary

| Rule | Advanced / admitted / lost | Differential test |
|---|---|---|
| Rebuild the complete saved-header closure with owning-unit exports; retain the missing C prototype before IPO | **38 /38 /0** | 76 paired KVM loads, each named source body independently safe; one native/native family:4,096 result/store pairs per image,0 differences |

All 5,895 native entries register in both contexts; 165 providers remain defined
once. 320 native objects include 43 owners/122 regenerated exports. The common
image now has one `bpf_raw_tp_link`; original per-CPU layout remains159,040B.
The definition is unchanged. Original `__releases(lock)` now also survives on
the mutex-unlock export; no prior function tag is lost. 3315 complete BTF graphs
differ from the old mixed-header image, so full graph identity is not claimed.

WK handoff: `.build/p-native-binding-bulk-20261014/coherent/image-coherent`,
existing `experiments/p-asm-files/native-common-catalog-20261015.def`.
Recompile for its BTF; frozen KOperation IDs cannot be replayed. These 38 use
the same canonical extraction and frozen WK183356Z compiler on both images,
with compiler-generated empty source-write tables and the component loader.
The 152 diagnostic loads using stale IDs or observer mode are excluded.
Kernel source `e96d53bd85913f540a76d132d39646061aa1befd`; normal limits remain.
No full/module batch, trace-wrapper execution, activation or isolated call timing.
RT owns activation; WK owns full validation.

[Counts](native-coherent-20261015-counts.csv), [functions](native-coherent-20261015-functions.csv),
[owners](native-coherent-20261015-owners.csv), [inputs](native-coherent-20261015-inputs.csv),
[build retirement](native-coherent-20261015-retirement.csv).
Raw: `results/p-native-coherent-20261015/`; 12 host controls/12,288 host pairs,
7 checked-dispatch guards and 64 native arithmetic controls also pass.
