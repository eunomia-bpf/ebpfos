# The loader's `linked`/`restored` lines count programs, the receipt counts entries

Job 1463 (UC1 same-filesystem control, AOT arm) published one selected
method body and left this in `publication.stdout`:

    loaded   shmem_file_splice_read  trusted  8  4823
    linked   0
    restored 0

and this in the receipt it wrote next to it:

    linked_entries 1  restored_entries 1  linked_operations 1  restored_operations 1

Both are correct, and reading either as "the publication did nothing"
(or as a contradiction in the other) is the mistake.

The two numbers come from different accounting:

- `printf("linked\t%zu\n", linked_count)` (`runtime/link/image_link.c:1061`)
  prints `linked_count`, which the fill loop at `:1027-1029` increments only
  for entries that are `fd >= 0 && !table_only && !target_binding_error`.
  A selected method body published **through an image table** is
  `table_only`, so it contributes nothing to that loop.
- `linked_entries` in the receipt is `bound`, counted by `entry_bound()`
  (`runtime/link/image_tiers.h:120`), which returns true for a `table_only`
  entry once a populated table holds it — i.e. exactly the case the
  `linked` line omits.

The contrast is visible in two runs of the same tree: job 1434's phases
publish one component each with `--cgroup` (a direct function link) and every
one prints `linked 1` / `restored 1`; job 1463 publishes the same shape of
body with `--objects /switch/image.tsv` (an image table) and prints
`linked 0` / `restored 0`. Same successful publication, different line
because the path differs.

So `--objects` runs of a table-published body print `linked 0` while the
receipt says 1. The receipt is the publication record; the stdout line is
the directly-attached program count. `linked_operations` 1 is the
operation-table count and is what carries the selected body here.

Check both before concluding anything about a publication. `publication_error`
/ `restoration_error` 0 plus `linked_operations`/`restored_operations` 1 is
the successful table publication; `linked 0` on its own is not evidence of
a failed or empty one.