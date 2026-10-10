# Verifier lane status

Current phase: whole-image compiler rules; [WHOLE-IMAGE.md](WHOLE-IMAGE.md) summarizes queued rules and differential controls. Admission counts come from [WK](../wk-whole-kernel/STATUS.md), not the historical per-closure pilots.

| Result | Functions newly admitted | Differential test |
|---|---|---|
| Regression recovery through completed WK batches | Seven repaired bodies confirmed; all four original V losses recovered | Rule-specific controls retained in history |
| WK `181325` mixed compiler changes | +75 own-body admissions (82 gained, seven lost); no per-rule attribution | No whole-image differential execution claimed |
| Latest packed-reader checkpoint | 0 claimed; candidate deferred for U's memory-model control | Not run; focused LLVM check only |

Open: queued-rule admission awaits WK, four later V driver failures, pointer/write authority and unsupported source interfaces. The old native-storage and pointer-field consumers gained zero admissions; their composed/native-route results are historical and do not count toward the end state.

Raw: [results/v-packed-read-checkpoint-20261010.tar.gz](../../results/v-packed-read-checkpoint-20261010.tar.gz), [results/v-frozen-pointer-reads-20261010.tar.gz](../../results/v-frozen-pointer-reads-20261010.tar.gz); historical zero-gain controls: [results/v-btf-storage-reads-20261006.tar.gz](../../results/v-btf-storage-reads-20261006.tar.gz), [results/v-btf-pointer-reads-20261006.tar.gz](../../results/v-btf-pointer-reads-20261006.tar.gz). Complete technical details and earlier results are preserved below.

[Full technical record and rounds](../../docs/history/2026-10-10-v-verifier-rounds.md#status).
