# Large SmallVector elements require an explicit inline capacity

LLVM 18.1.3 rejects `SmallVector<Shuffle>` in the retained candidate because its default-capacity calculation requires an element no larger than 256 bytes, while this shuffle record is 648 bytes. The archived source uses `SmallVector<Shuffle,0>` and later candidate builds complete. Zero inline capacity avoids embedding large records in the vector object; elements require dynamic storage instead.

This is a compiler-library build constraint, not the BPF stack limit. Changing container capacity repairs the host build; the resulting candidate still overflows the BPF frame limit. Neither repair establishes a runtime speedup, admission or correctness of the withheld rewrite.

Evidence: [shuffle trial analysis](../history/data/p-shuffle-pressure-20261010.tar.gz.md), [retained trial outcomes](../history/data/p-shuffle-pressure-20261010.tar.gz.outcomes.csv) and [scoped compilation](../history/data/p-shuffle-pressure-20261010.tar.gz.scoped-compilation.csv), from `results/p-shuffle-pressure-20261010.tar.gz`. No compiler or guest was run for this review. LS owns the lesson index.
