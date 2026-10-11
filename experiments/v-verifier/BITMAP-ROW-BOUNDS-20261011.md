# Fixed bitmap-row bounds

| Compiler rule | Functions newly admitted | Differential test |
|---|---|---|
| Recover the full dense allocation behind a prefix view; bound a record row when a source-bounded scalar load precedes every call using it | Scoped stock KVM: `topology_get_logical_id` reject→independent global success. Containing WK full-run delta pending | Generic bitmap/prefix exports: 8,192 separate native/eBPF KVM pairs, zero differences |

WK `002309`, row 1677, rejects the shift-table address as unbounded. The
compiler now recovers its fourteen integer cells and the seven bitmap rows.
The original scalar load and real `__bitmap_weight` call remain. A load wholly
within a row must dominate each call using that row; source branch bounds
justify the bitmap word offset. No pointer or write contract is added.

The affected body grows from 35 to 36 instruction slots. Its real callee still
reaches 1,000,001 processed instructions; the object does **not** load as a
whole. Rolling diagnostics return ENOSPC and lose the earlier verdict;
stock fixed-head logging retains the named independent success. Verifier
semantics and limits are unchanged. Only the offset plugin changes against
frozen WK compiler artifacts; no whole-image run ran in V.

LLVM 18.1.3/BPF v3. Focused admission uses canonical stock Linux in KVM.
The generic control uses compiled configure/read/observe exports, all
independently verified, and a separate canonical native Linux oracle; eBPF
execution uses image #108. All seven rows, first/last cells and the rejection
branch execute. Host controls pass 1,514 pairs, 40 supported forms and 62
exclusions, including cross-prefix LLVM reads and negative narrow child
indices; repeated lowering and native preservation pass.

Raw `results/v-bitmap-row-bounds-20261011/` is retained as
`results/v-bitmap-row-bounds-20261011.tar.gz`, including the initial nullable
helper rejection and module-assembly preparation failure. The generic helper
now checks NULL in its own source. Canonical IR/BTF/images are referenced in
place. [Key CSV](BITMAP-ROW-BOUNDS-20261011.csv),
[paired outputs](BITMAP-ROW-BOUNDS-20261011-cases.csv).
