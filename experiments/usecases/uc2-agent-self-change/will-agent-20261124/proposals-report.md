# Every proposed kernel-function version in the agent loop (RQ7, RQ5)

One row per version the agent wrote. `normal` is the ordinary verifier verdict of
the original/candidate pair; `site` is the item 19 verdict, which ran before any
execution. A version executes only after both are recorded.

| Version | Target | Producer | Site job | Normal | Site | Ran | Task delta (s) | nginx p99 (ms) | PG p99 (ms) | Integrity | Decision |
|---|---|---|---|---|---|---|---|---|---|---|---|
| kernel-init-unroll4 | kernel_init_pages | 1452 | 1457 | rejected | rejected | no | - | - | - | unmeasured | refused |
| filemap-retry-reset | filemap_get_entry | 1462 | 1465 | verified | rejected | no | - | - | - | unmeasured | refused |
| atime-filter-order | atime_needs_update | 1481 | 1489 | rejected | rejected | no | - | - | - | unmeasured | refused |
| stat-output-merge | vfs_getattr_nosec | 1482 | 1489 | rejected | rejected | no | - | - | - | unmeasured | refused |
| clockevents-compact-fallback | clockevents_program_event | 1484 | 1489 | rejected | rejected | no | - | - | - | unmeasured | refused |
| atime-filter-order-r2 | atime_needs_update | 1499 | 1503 | rejected | rejected | no | - | - | - | unmeasured | refused |
| stat-output-merge-r2 | vfs_getattr_nosec | 1500 | 1503 | rejected | rejected | no | - | - | - | unmeasured | refused |
| clockevents-compact-fallback-r2 | clockevents_program_event | 1501 | 1503 | rejected | rejected | no | - | - | - | unmeasured | refused |
| filemap-retry-reset-r2 | filemap_get_entry | 1502 | 1503 | verified | rejected | no | - | - | - | unmeasured | refused |
| atime-filter-order-r3 | atime_needs_update | 1506 | 1510 | verified | open | 1612,1614 | 0.074936191 (median of 5 pairs) | 95-1200 (both arms) | 108.462-198.04 | all 10 arms: build/ELF/pg_amcheck0, four byte phases0 | withdrawn_no_observed_task_gain |
| stat-output-merge-r3 | vfs_getattr_nosec | 1507 | 1510 | verified | open | no | 1.1179215410000012 | 8.64 | 84.921 | sampled_phase_bytes_and_pg_amcheck_0 | withdrawn_no_observed_task_gain |
| clockevents-compact-fallback-r3 | clockevents_program_event | 1508 | 1510 | verified | open | no | 2.156825134 | 855.35 | - | unmeasured_final | not_kept_incomplete_comparison |
| filemap-retry-reset-r3 | filemap_get_entry | 1509 | 1510 | verified | rejected | no | - | - | - | unmeasured | refused |

## Counts

- versions proposed: 13
- ordinary verifier: rejected 7, verified 6
- item 19 site: open 3, rejected 10
- decisions: not_kept_incomplete_comparison 1, refused 10, withdrawn_no_observed_task_gain 2
- published to the agent scope and run: 1 (atime-filter-order-r3, jobs 1612 and 1614)
- kept: 0

## Time to the first kept gain

Unobserved. No version has been kept, so the interval has no end; its start is
the first producer (1452, 2026-11-24 20:16 UTC). The one version that reached
execution was withdrawn after a complete pair (1612) and a five-pair repeat (1614).

## Limits

The site verdict is report-only: OPEN47 means the decoded native body, the
ordinary acceptance of the original, and some unresolved memory paths are still
open, so a passing report admits a version to run without proving equivalence.
Task deltas come from sequential pairs on a shared host while the candidate
serves the same build and services workload; they are not isolated-host claims.
