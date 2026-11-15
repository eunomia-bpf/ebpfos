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

## What the 64-per-batch stops are (2026-11-15, measured after the fix)

Slot reuse did not remove the losses: the retained census shows exactly 64
`AOT load stopped ... signal 9` in every one of batches 000-014, all with
`slab_unreclaimable` between 3.64 GiB and 3.82 GiB of a 4,096 MiB guest, and
the guest's own `kernel.log` gives the allocation site:

```
new_slab -> __kmalloc_cache_noprof -> bpf_copy_verifier_state
  <- push_stack <- do_check_insn <- do_check_common <- bpf_check
Out of memory: Killed process 108 (image_export) anon-rss:6228kB
```

The victim's own RSS is 6 MB. The definition being verified allocates its
verifier state — one `bpf_verifier_state` per pushed branch, from
`slab_unreclaimable` — and that state is what exhausts the guest; the process
that dies is whichever one touched the last page. The plateau is therefore
per definition, not cumulative across loads: the census replay of batch-011 in
4,096 MiB loses its first load at begin #45 and then loses a contiguous run of
neighbours (45,47,49,...), which are the same region's sibling units.

Consequences, both measured:

- Two load workers lose loads at the same object index as one
  (730 batch-011, `--load-jobs 0` → 4 workers, first stop at begin #24;
  742 batch-011, `--load-jobs 1` → first stop at begin #45, 192 rejections,
  35 stops of 634 begun). Concurrency is not the trigger.
- A retried object in the same guest is killed again: of 35 retried objects in
  742, 0 reached a completion line, because the state that exhausted the guest
  is rebuilt on the retry. `export_parallel` therefore records the retry as a
  second loss, and the entry takes `pipeline_bug`. A retry only helps when the
  guest still has room after the first attempt freed its state — which is a
  different object's worth of memory, not this object's.

So the retry is necessary (it keeps one loss from emptying a slot for the rest
of the batch) but it does not recover an object that a small guest cannot hold.
The census guest size is the knob that does: 3.82 GiB of verifier state for
one definition, in a guest whose userspace, page cache and slab already use
~0.2 GiB, leaves no room at 4,096 MiB.

## Check before the next census

One plan entry, one row: `tools/aot/test_image_export_workers.c` replays 100
entries with 70 losses over two workers and asserts 100 rows and one attempt
per entry beyond the loss. `tools/aot/batch_control.py` replays a retained
batch and reports planned entries, rows and the missing count.
`batch_control --objects ... --memory-mib N` replays named plan entries in a
guest of stated size, which is how a definition's own verifier-state
requirement is distinguished from the batch's.