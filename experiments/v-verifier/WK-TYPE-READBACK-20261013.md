# Completed type readback

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Selected record, required memory and read-only object arguments | Pending containing WK; `025513Z` predates these rules | Previously committed separate-native controls; no new execution |
| Enclosing-object arguments | 0 in containing WK; VMA identity ambiguous, anon/vmap callers rejected before body checks | Existing 2,048 pairs, zero differences |
| Identity-only table ABI | 0 in containing WK; xattr reaches a scalar-pointer rejection | Existing 2,048 pairs, zero differences |

WK `025513Z` retains the four historical V repairs and admits `is_x86_event`,
`context_equiv`, and `shmem_match`. This named readback does not reconstruct
the full 88-loss comparison: the preceding per-function table has retired.

One host check of three rotate definitions with WK's saved compiler explains
the VMA stop. The matching L1 BTF has three 192-byte `vm_area_struct` records
(52431/52432/52433); all pass source layout matching, so nominal selection
refuses both arguments at offset 136. Anon/vmap receive four contracts;
their saved WK caller failures establish no body verdict. No pointer cast,
authority change, new compiler rule, KVM load or whole-image batch follows.

[CSV](WK-TYPE-READBACK-20261013.csv) cites compressed host/readback evidence in
`results/v-container-boundary-readback-20261013/raw.tar.gz` and
[WK's completed analysis](../../docs/history/wk-runs/wk-20261013T025513Z.md).
