# Matching-image PUSHF input refresh

Recorded from `results/q-pushf-pinned-cut-20261004.tar.gz`. Saved inputs use compiler/driver `1e4cc0c1`, canonical October 4 `f696333e3` Linux IR/image, Clang/LLVM 18.1.3 and the same historical provider targets. The [input/source extract](q-pushf-pinned-cut-20261004.tar.gz.inputs-and-source.csv) records the path changes and equal IR/image content, with a regenerated operation-ID input. This is a focused retry of roots whose preceding cut first reported PUSHF, not a whole-image rerun.

The [operation-ID extract](q-pushf-pinned-cut-20261004.tar.gz.operation-ids.csv) names the formerly headerless IRQ operation/decimal image-BTF-function-ID pairs. This is the historical image-lookup format documented by the [port-I/O recovery](p-port-busybox-20261002.tar.gz.md), whose saved lookup utility prints `BTF_KIND_FUNC` IDs. IDs belong to this image and do not authorize a source operation by themselves.

The [root outcomes](q-pushf-pinned-cut-20261004.tar.gz.root-outcomes.csv) retain before/after first-unready forms, CLI follow-up, IRQ guard inventory and final compilation/load fields. Refreshing IDs advances some first-unready PUSHF forms to CLI or LEA; every selected root still fails unmapped-operation compilation. No BPF object is emitted, so no selected guest admission or execution follows. The earlier PUSHF fixture's separate execution is not rerun by this retry.

The IRQ source audit records `flush_tlb_mm_range` with unconditional CLI/STI but no retained saved-IF relation. Its source `lockdep_assert_irqs_enabled` is not retained as a runtime assertion because this configured kernel disables that debug option. That source expectation does not establish the compiler's initial-IF/restore proof, and regenerating BTF IDs does not resolve the per-CPU, atomic or IRQ forms that remain. The [scalar/IRQ contract lesson](../../lessons/koperation-scalar-and-irq-token.md) keeps these source obligations distinct from scalar encodings.

Current assessment: a completed host/preflight retry with no compilation or admission gain. Historical native-call cuts/provider assumptions are retired by [design](../../design.md); the result establishes neither current source authority nor full-kernel progress. Original failures remain meaningful for the frozen image/compiler, while no whole cohort or composed workload ran here.

Original extracts: [q-pushf-pinned-cut-20261004.tar.gz.001.csv](q-pushf-pinned-cut-20261004.tar.gz.001.csv).

Storage, date and retirement status are in the [index](INDEX.md). Named supplements resolve the original reader hold; prior positional observations remain intact. No compiler or guest was run in this data review. Aged raw retires only after this analysis and all extracts are pushed.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
