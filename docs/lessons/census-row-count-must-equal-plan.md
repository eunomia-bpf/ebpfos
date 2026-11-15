# A census that reports fewer rows than its plan

## What happened

The 2026-11-15 isolation census (kernel `ec59ec433`) planned 31,683 entries and
returned 23,995 rows. The 7,688 missing entries were counted as `incomplete`,
because `collect_verification` in `tools/aot/export.py` turns a missing
`loads.csv` row into that status. They were not verdicts: no load had been
attempted, and the batch's receipt said `returncode: 0`.

Two causes, both in the loader:

1. `runtime/aot/image_export.c::export_parallel` capped **total forks** at
   `EXPORT_MAX_WORKERS` (64), including replacements, while the guest's OOM
   killer killed a load worker 26 times in a single batch (433 kills over 17
   batches, `slab_unreclaimable` 3.73 GiB in a 4,096 MiB guest with two load
   workers). After roughly two losses per slot, every slot held a killed pid,
   `started == 64`, and no replacement was forked; the plan's tail was never
   attempted.
2. `join_part` skips an index with no part file and `export.py` wrote the
   guest's rc as 0 for a verify-only batch, so the census accepted the batch as
   complete. `census_export` reuses a batch on that receipt.

## Lesson

- A concurrency limit is not a budget for how many replacements a batch may
  make. Reuse the slot; bound only what runs at once.
- A row count is evidence. Whenever a producer writes one row per planned
  entry, compare the count with the plan and state the difference instead of
  letting a reader infer a status from an absence.
- A missing row is not a verdict. Only the producer knows whether an entry was
  refused or never attempted, and the guest's own return code is the cheapest
  place to say so.
- A guest that loses a load is unfinished, not successful-with-gaps: propagate
  the rc, so a rerun retries that batch rather than reusing a short one.

## Check before the next census

One plan entry, one row: `tools/aot/test_image_export_workers.c` replays 100
entries with 70 losses over two workers and asserts 100 rows and one attempt
per entry beyond the loss. `tools/aot/batch_control.py` replays a retained
batch and reports planned entries, rows and the missing count.