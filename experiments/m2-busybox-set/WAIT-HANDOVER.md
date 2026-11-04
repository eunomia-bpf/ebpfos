# Wait wakeup handover: source obligations — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**Headline unchanged: 70/21,462 confirmed closure-complete.** No wait/restart/handover closure or concurrent KVM switch is admitted by this report. Complete subsystem admissions / switches remain **0 / 0**.

The [handover argument](../../docs/idioms/wait-handover.md) distinguishes coalescible task-readiness notifications from conserved source inputs and completed operation progress. It preserves the source predicate check, task state and registration protocol; it does not generate a replacement wait queue.

Z3 5.1.0.0 returns **10 UNSAT conditional queries and 4 SAT missing-premise controls**. These sequential linearization/Boolean formulas assume source ordering, compatible non-exclusive wakeups, stable synchronized notification handover and serialized resume ownership. They do not prove Linux memory ordering, fairness, exclusive wake selection, arbitrary callback keys, code lowering or a KVM switch.

The original saved canonical LLVM census supplies these counts; source files at the exact pinned kernel commit are archived for human review. Every known direct callee is included. Callback targets/assembly/unknown indirect edges remain obligations, so open rows have no exact complete-closure size. Scoped admitted members are private-leaf evidence, not admission of these callers.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/m2-wait-handover-20261007.tar.gz (record)](../../archive/history/data/m2-wait-handover-20261007.tar.gz.md).

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#wait-handover).
