# sc-core-prototype-20261010

Recorded from `results/sc-core-prototype-20261010`; date 2026-10-10; workstream SC. Storage, age and current raw availability are in the [inventory](INDEX.md).

This host-only BTF comparison tests whether removing completed type pairs from the active recursion set changes selected core callback prototype matches. Inputs are ranked field/target pairs saved from WK `110731` and the canonical BTF read in place; it does not inspect active WK raw or scan linked IR. The archived C++ reader defines record BTF ID, zero-based member index, expected prototype ID and target name. Its output adds the actual prototype ID and baseline/candidate match flags.

The [named comparison CSV](sc-core-prototype-20261010.tar.gz.comparisons.csv) preserves all selected comparisons and their source lines. Both algorithms give identical answers, including the recorded mismatches; the saved checks report no product edit, KVM run or whole-image run. Clang/LLVM is 18.1.3. Thus this candidate supplies no measured recovery, admission gain or callback authority. The supplemental schema resolves the original reader's heading hold; earlier positional data remains intact.

CSV extracts: [sc-core-prototype-20261010.001.csv](sc-core-prototype-20261010.001.csv). The extracts retain saved diagnostics and key data; repeated log lines are not independent experiments. This review ran no compiler or guest and copied no images, IR or BTF.

Reader inspection version: 9.

Table format revision: 2.

Key-data format revision: 2.
