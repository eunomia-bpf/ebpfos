# Ordinary and observed execution preserve finite application checks

Eight KVM boots pass 80 fixed jobs, 9,830,400 measured and
2,457,600 warm-up updates, 12,600 COW checks,
3,600 guard/protection probes and 600 frees.
Data/shadow and parent/child COW checks pass; user pages are unmapped and VmLck
is zero after free. All 40 entry-byte checks pass.
[Completions](catalog-call-completions.csv), [checks](catalog-call-checks.csv),
[probes](catalog-call-access.csv), [worker/resources](../usefulness/catalog-call-workers.csv).

Four cold and 24 active loads of the actual faulty memory replacement reach
scalar-memory rejection. A separate small constant-address syscall probe is
also rejected in each compiled boot. Active replacement loads return EACCES;
no faulty body executes. [Actual diagnostics/scopes](catalog-call-refusal-diagnostics.csv),
[active refusals](catalog-call-refusals.csv), [healthy admissions](catalog-call-admissions.csv).
Current-image faulty input is reused from the corrected EV35 preparation, so
there is no stale-operation-ID attempt in this run.

Complete post-refusal commands execute 3,932,160 measured
updates before any next successful publication.
[Work ordering](../switching/catalog-call-refusal-work-order.csv).
They allocate fresh workers, not retained application state. Admissions are
between measured batches; no separate admission begin/end times are exported.
The fixed-phase observer supplies no new per-refusal entry-call delta; the
[continuous callers after refusal](catalog-memory-analysis.md) retain their
separate evidence. Stale updates refuse; explicit restoration followed by
fresh groups passes 655,360 measured updates.

These finite checks do not prove whole-kernel security, ownership/lifetime,
reclamation or effect undo. Earlier fragmentation/ENOMEM after code rollback
remains. No verifier semantics or budget is weakened.
Raw: `results/ev-eval-20261016-36/`. [Runner](../catalog_call_run.py), [reader](../catalog_call_report.py).
