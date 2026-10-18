# Retire published U raw results

Raw inventories and removal receipts: `results/u-published-retirement-20261018/`.

After the argument-inference/compiler step and its scratch retirement were pushed, removed **33 inactive published U result directories**, largest first: **69,689 files or links, 15,279,990,372 logical path bytes and 15,528,964,096 allocated path bytes**. These path counts include any hardlinks; they are not a measured net filesystem free-space delta. The largest directory was `results/u-storage-choices-20261018/` (2,771,304,448 allocated path bytes). [Every retired root and its original pushed analysis/CSV](retirement.csv), [initial inventory](inventory.csv).

Each root already had a citing analysis and adjacent key CSV on pushed `origin/main`. The removal rechecked those files and active process file descriptors, executable/cwd links and mapped objects at each root. No selected root had an active reader. Exact per-path inventories were compressed before removal. Symlinks were unlinked without following their targets; canonical inputs and foreign roots were excluded. Current proof archives/tools and all 34 direct compressed handoffs remain available in `results/u-write-once-proof-20261018/`; U build directories remain zero.

All six independent [readback checks](readback.csv) pass: selected roots are absent, descending size order is preserved, all member counts agree with receipts, every original analysis/CSV remains published, current proof inputs are retained, and no U build remains. The first read-only inventory was cancelled because it repeatedly scanned all tracked paths for each report; one batched committed-text read and a directory-indexed CSV lookup replace it. That cancelled inventory deleted nothing.

No compiler, verifier, image, admission, execution, timing, annotation or hint result changes in this housekeeping step. The last U rule still reports advanced 1/admitted 1/lost 0 over 928 functions and one new named link; scheduler linked-in-place gain 0. Narrowed write-once PoC1 still has no closed field fact and remains unaccepted in its 10:52:36–16:52:36 UTC Oct18 window.

The later [union-writer checkpoint](../union-pointer-writers-20261018/analysis.md) retired this completed raw directory after its analysis/CSV reached origin/main and no active readers remained. References above identify the earlier measured evidence, not present raw availability. Committed source/query, analysis and small extracts remain; this cleanup adds no admission or execution claim.
