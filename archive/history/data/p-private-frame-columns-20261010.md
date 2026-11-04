# Private-frame columns: smaller source storage, failed backend emission

Raw: `results/p-private-frame-columns-20261010/`.

This is a C++ LLVM 18.1.3 host trial on lifted `sha256_transform_rorx`, using the retained [frozen pass sequence](p-private-frame-columns-20261010.frozen-stages.csv). The driver runs scoped backend compilation only; no KVM guest or verifier is invoked. Native source/machine functions and IR are retained as experiment inputs, not rewritten Linux source. The source snapshot explores forwarding local loads, separating a constant tail and partitioning strided private word storage.

The C++ trial follows constant and ScalarEvolution address offsets, requires bounded private accesses and refuses escaping, volatile, atomic or unsupported uses. For its accepted private byte array it places strided four-byte words into columns and splits/reassembles wider scalar words. This is an experiment candidate, not a landed generic rule or a verified semantic equivalence claim. [Access patterns](p-private-frame-columns-20261010.access-patterns.csv) retain resolved and unknown offset observations.

The [pre-layout stack summary](p-private-frame-columns-20261010.prelayout-stack.csv) and [frame objects](p-private-frame-columns-20261010.frame-objects.csv) show reduced private source storage alongside shuffle arrays and spill pressure. These machine-IR observations precede final frame layout; they are not an admitted stack size. The [backend verdicts](p-private-frame-columns-20261010.backend.csv) show both baseline and partitioned arms failing code generation at the BPF stack limit. No object admission, newly admitted function or differential execution follows. The compiler diagnostic's larger-budget/per-CPU-map suggestion is retained as failure text, not adopted as a fix.

The conclusion remains that shrinking a source allocation alone does not remove spill and backend frame limits. The trial is withheld and no product transformation is retained. The [existing assembly-stack lesson](../../lessons/assembly-stack-and-vectors.md) records this recurrence. The producer archived the original directory as `results/p-private-frame-columns-20261010.tar.gz`; the named tables above were read from that archive. This disappearance receives no DA freed-space credit. The archive's final assessment and publication status are checked in its separate record. No performance or whole-image gain is inferred from the storage comparison.

Storage, date and raw status are in the [index](INDEX.md). Raw retirement follows publication of the analysis and all extracts, subject to age and active-use limits. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.
