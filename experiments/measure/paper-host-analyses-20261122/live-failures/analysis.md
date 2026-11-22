# Retained live outcomes: isolation beside network

Question: what failure classes does isolation live job1832 and its republication record, using the same table form as network?

Setup: job1957/trial1795343645079807803 reads the published network2026-11-19 and isolation2026-11-20 rows. It reuses measure.failure_classes and publication_outcome plus live_summary.folders for retained leaf transactions, with no guest, image build or re-publication. Isolation's row is the retained1832 transaction as rejoined/published by1880; old aggregate data remains archived. Raw locations are carried in the CSV.

| Denominator outcome | Network | Isolation |
|---|---:|---:|
| Published and restored |24,327|29,094|
| Observed live load error |0|1|
| Missing live evidence |2,540|2,597|
| Denominator |26,867|31,692|

Isolation's2,597 unavailable results split into1,988 missing same-image transaction receipts and609 entries missing publication records. Its one observed load_error:-524 is bpf_ebpfos_x86_wbnoinvd, which is also the declared native exception. The609 have no publication record; they are not609 independent observed load errors. Both runtime and AOT leaf arms record the same one-error/609-missing split; [leaf classes](leaf-classes.csv) count entries per arm and must not be added as unique source definitions. Network's missing evidence is1,951 missing same-image receipts plus589 missing publication records, with the latter found in its runtime arm.

The complete [failure-classes table](failure-classes.csv) uses the same phase/failure_class/evidence/definitions/examples/raw fields as the published network table, adding only rung for the side-by-side grouping. Loading diagnostics are retained alongside replacement diagnostics, rather than treated as live refusals. The29,094 positive isolation rows also carry missing_unique_source_copy_coverage; that missing coverage note is separate from their recorded publication/restoration success and is not turned into a failing gate. The aggregate -524 leaves the run partial while preserving positive siblings; it does not erase29,094 or mark the whole denominator failed.

[Small outcome table](results.csv) and [per-leaf non-success records](leaf-outcomes.csv) retain the counts. Reader1957 returns0 with worker CC/LD/AR=0/0/0. This report establishes no new execution, verification, scope-isolation or source-copy-completeness claim, and changes no paper or official metric.
