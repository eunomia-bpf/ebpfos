# IRBuilder retained an erased insertion point

The saved constant-shuffle trial crashes in `llvm::Instruction::insertBefore`, reached from `VectorState::specializeConstantShuffles`. The retained producer table attributes the crash to a builder anchored at the first result load after that load was erased; constructing a fresh builder for each live result fixes that trial. The crash and its attributed cause remain separate from the corrected candidate's later BPF stack overflow.

An insertion iterator is an IR lifetime dependency. Erasing its instruction can invalidate later insertion even when the intended replacement value remains available. Place each replacement at a live anchor before erasing it, or reset the builder before inserting again. This is distinct from the [saved-user rewrite](llvm-rewrite-erased-saved-users.md), where later code iterated deleted users. The withheld trial supplies no stock admission or performance gain.

Evidence: [shuffle trial analysis](../history/data/p-shuffle-pressure-20261010.tar.gz.md), [retained trial outcomes](../history/data/p-shuffle-pressure-20261010.tar.gz.outcomes.csv) and [scoped compilation](../history/data/p-shuffle-pressure-20261010.tar.gz.scoped-compilation.csv), from `results/p-shuffle-pressure-20261010.tar.gz`. No compiler or guest was run for this review. LS owns the lesson index.
