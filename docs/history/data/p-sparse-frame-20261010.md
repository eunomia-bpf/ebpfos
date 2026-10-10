# Sparse caller range leaves the assembly frame bound unresolved

Recorded from `results/p-sparse-frame-20261010/`. A C++ LLVM 18 probe uses retained source-scope bitcode, the SHA256 assembly object and canonical feature descriptions in place. The selected assembly target is `sha256_ni_finup2x`, called by `sha256_finup_2x`. This is host compiler diagnostics, with no KVM, BPF object load or Linux execution.

The [lift outcomes](p-sparse-frame-20261010.lift-outcomes.csv) compare baseline and argument-range context. Both refuse the indexed local memory access at `pc.2042` because its frame bound is unproved. The caller's argument range does not close the access; the [probe diagnostics and invocation](p-sparse-frame-20261010.probe-scope.csv) retain the inferred broad range and actual LLVM build/probe commands. Refusal is preserved rather than turned into a guessed memory extent.

Current assessment: supplying this sparse caller range does not make the selected assembly access safe to lift. The failed lift emits no admitted body and gives no compiler coverage or WK gain. It does not identify every required caller fact or authorize narrowing the source's values. The retained invocation is a diagnostic snapshot of P's ongoing assembly work.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
