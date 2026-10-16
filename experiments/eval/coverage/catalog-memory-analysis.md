# Ordinary-memory execution on the matching catalog image

Nine primary KVM boots use four independent exec-started workers each, one
persistent allocation per worker. All 192 actual trial requests
(96 retargets/96 unchanged selections) lie within all four stream lifetimes;
192 intersect recorded update blocks, 147 on every worker CPU.
This does not establish that one kernel call straddled publication.
[Requests and intersections](../switching/catalog-memory-requests.csv).

Separate counted boots observe 353,026 native entries and matching
exits, and 2,695,582 compiled entries/exits. Both original and revised
bodies execute on CPUs 0/1/2/3. All observed native/original returns are true,
revised returns false, with post-call one-mm-user/low-map-count snapshots.
Decode errors and reported recursion misses are zero. The default locked
control has zero target calls. [Hits](catalog-memory-hits.csv),
[returns/fields](catalog-memory-decisions.csv), [totals](catalog-memory-totals.csv),
[misses](catalog-memory-misses.csv).

Counters cover named stream workers, including validation/parent COW calls;
warm-up, final free and differently named children are excluded. Compiled
observers do not observe subsequent native execution after restoration.
Post-call fields do not establish source inputs or ownership/lifetime. Only
one ordinary memory entry is replaced; this run does not install or recount
the separate [282-entry cohort](catalog-cohort-analysis.md), although it uses
the same image. Other kernel code stays native under the current open boundary.

One additional diagnostic boot is retained, not silently counted as passing:
two stale faulty-object loads stop before body verification. The healthy
workload/switch checks pass, but the expected-rejection checks correctly fail.
[Diagnostic summary](../safety/catalog-memory-diagnostic-completions.csv),
[preparation](catalog-memory-preparation.csv), [details](../safety/catalog-memory-analysis.md).
Raw: `results/ev-eval-20261016-35/`. [Runner](../catalog_memory_run.py), [reader](../catalog_memory_report.py).
