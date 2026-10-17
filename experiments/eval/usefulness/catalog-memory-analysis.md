# The ordinary memory change has a fresh benefit on the catalog image

The existing agent change to Linux mm/vma.c defers a populated shared anonymous
VMA merge only for mm_users==1, map_count<128 and more than16 remaining mapping
slots. It has no pre-existing extension hook and uses no scheduler policy.
The complete C translation units supplied the prepared original/revised bodies;
this step relocates them with existing C++ tools, freshly verifies them and
switches them at the real Linux entry. It is the same proposal, not a newly
invented optimization. [C-source proposal](single-user-merge.patch),
[earlier source compilation](source-analysis.md), [relocation](catalog-memory-relocation.csv).

Four independently exec-started callers keep their allocations across every
trial, admission and native restoration. Resident windows run from one
selection's end to the next one's beginning and include COW, validation and
reporting. Trials4/6 are excluded from both native and compiled comparisons
because they contain faulty admissions in compiled boots. Fully contained
64-update blocks supply completion lower bounds; intersecting blocks supply
upper bounds. Summed rates yield:

| Ordinary triple | Revised/original rate | Unchanged second/first |
|---|---:|---:|
| Repeat-00 | 13.62–14.80x | 0.91–1.09x |
| Repeat-01, reversed body order | 14.07–15.35x | 0.92–1.16x |

[Exact ratios](catalog-memory-benefit.csv), [all windows](catalog-memory-resident-windows.csv),
[summed rates](catalog-memory-resident-summary.csv). Displayed intervals round
outward and cover block-edge uncertainty only, not statistical confidence or
future speedup. Two boot triples and correlated windows support a scoped
workload result. The ratio of lower-bound rates alone is not a lower bound
on speedup. Default locked mode has zero target calls and no demonstrated
benefit; post-call field snapshots are not ownership/lifetime proofs.

That run did not measure the revised predicate per call. The later
[current-image call experiment](../overhead/catalog-call-analysis.md) supplies
observed predicate spans in separate fixed-worker cases. This result
is a workload benefit, not a faster predicate or general application claim.
Earlier locked/fork-worker negatives, shared-mm guard exclusion, larger-pool
regressions, extra VMAs and ENOMEM after code rollback remain. Restoring code
here does not undo those effects. Only this ordinary memory entry is replaced,
other code stays native, and no per-process kernel selection is added.
Raw: `results/ev-eval-20261016-35/`. [Runner](../catalog_memory_run.py), [reader](../catalog_memory_report.py).
