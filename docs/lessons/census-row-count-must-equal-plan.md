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

## A verified total needs the census and the image from one compilation

2026-11-15, publishing the 730 census into the rung: `tools/eval measure`
printed `verified` as unknown although `status: passed, stage: verification`.
The census held 10,819 verified verdicts; the report could place 6,164 of
31,690 image definitions and read `verified` from only 6,120 of them.

Two compilations, not two bugs:

- The census's `entries.csv` (prepared package, 11:22) and `native.vmlinux`
  (17:37, kernel `c8d24aad1`) number duplicated statics differently. A static
  emitted ten times is `__do_trace_contention_begin.5600` in the image's
  DWARF and `.5590` in the census; the numbers are per-compilation DWARF
  disambiguators, not identity. 252 image definitions missed their census row
  this way (241 duplicated-static names, 11 single ones).
- Seven `native_kop_*` definitions (verifier.c, kernel `c8d24aad1`) exist in
  the image and have no census entry at all: the package predates their
  compilation.

`definition_rows` joins by exact name on purpose ("explicit producer mapping,
never a guessed alias"), so a suffix-tolerant join would be a guess among up
to ten same-base definitions, and the 7 absent ones would stay absent.

## Lesson

- A verified count states one compilation. Either the census and the image
  come from the same Source, or the count is a join of two versions and its
  gap is not a measurement. Publish the count from a census whose package
  postdates the image it is joined to.
- 1 MB per CSV truncates the per-definition stage table (6,164 of 31,690
  rows here) while the summary above it is computed from all rows. Read the
  summary as the number and the table as examples.
- `summary_rows` writes `''` (printed "unknown") when any row lacks a value,
  so a blank `verified` means an incomplete join, never a zero.

## The size that holds the state also holds four loads (2026-11-15, measured)

`batch_control --objects object-0_2453{1,2,3,4}.o --memory-mib 6144
--load-jobs 4` (evidence `raw/probe-6g-w4-20261115T2135`):

```
{"batch":"batch-011","planned":4,"load_rows":4,"missing":0,
 "tiers":{"verified":2,"rejected":2}}
```

The two heavy definitions (`__traceiter_consume_skb`,
`__traceiter_napi_gro_receive_entry`; objects 24531, 24532) reached real
rejections under three-way contention, and the light peers verified. Console
timing: the first heavy one used 537 s under contention, then 24531 ran alone
to its verdict. So 6,144 MiB is a guest size, not a one-load size; the census
keeps `--load-jobs 1` because a heavy definition's own state is what fills the
guest, and the extra loads only make a heavy one wait.

## Lesson

- A guest that holds N concurrent loads of the ordinary kind still holds one
  of the heaviest kind alone. State the size for the heaviest measured
  definition, then set concurrency from throughput, not from headroom.

## The same batch, 742, at 4,096 MiB one load: rows whole, verdicts not

742 replayed batch-011's 1,956 entries through the fixed loader at the
census's size (`raw/verified-batch-control-011-20261115T182149Z/guest`, read
back with `batch_control --reuse-run`):

```
{"batch": "batch-011", "planned": 1956, "load_rows": 1956, "missing": 0,
 "tiers": {"rejected": 1116, "verified": 767, "pipeline_bug": 73}}
```

Zero missing rows: the loader fix holds, and every planned entry now has a
row. The 73 `pipeline_bug` rows are all `load_error -62` (ETIME), and the two
definitions the 6,144 MiB probe gave real rejections are among them
(`__traceiter_consume_skb`, `__traceiter_napi_gro_receive_entry`). So the
remaining loss is exactly the guest size: the same entries take `pipeline_bug`
at 4,096 MiB and a verdict at 6,144 MiB.

Job 742 itself exited 2 on `_csv.Error: field larger than field limit
(131072)`: it started 18:21:47, before `c7a9768ba6` (18:48) replaced
`batch_control`'s own row reader with the export module's. The guest's work is
unaffected and complete — the readback above is the evidence a rerun would
produce, so the job failed only on reading its own result. A reader for
per-entry diagnostics must raise `csv.field_size_limit` before opening the
file; a rejection's diagnostic is far larger than 128 KiB.

## Throughput at the census size (2026-11-15, measured)

Four concurrent loads in a 6,144 MiB guest, 64 consecutive entries of
batch-011 (`raw/probe-rate-6g-w4-20261115T2240`):

```
{"batch": "batch-011", "planned": 64, "load_rows": 64, "missing": 0,
 "tiers": {"rejected": 32, "verified": 32}}
```

110 s wall for 64 entries = 1.72 s/entry, against 9.4 s/entry for job 742's
one-worker replay of the same batch (1,956 entries in 5.1 h). The census is
31,690 entries, so the size that gives every entry a verdict costs about 15 h
in one guest instead of about 83 h. `CENSUS_LOAD_JOBS` defaults to 4 for that
reason, and a probe of the four heaviest neighbours showed no lost row under
that concurrency.

## One writer per prepared tree

The November 16 fa4 short control changes the offline scheduling budget,
not the historical guest-memory observation above. A 60-CPU-second limit in
4 GiB still OOM-kills four workers before that budget expires: 64 rows,
45 verified, 17 rejected and two worker-loss rows. On the same Native and
prepared 64-entry plan, a one-CPU-second budget retains all 45 admissions,
records 16 rejections and three explicit budget_exceeded non-verdicts, and
returns all rows without OOM in 12.59 seconds including transport/collection.
CPU time excludes time queued on the verifier lock. These are controls 825
and 827, not full-configuration counts; the published receipts and limits
are in experiments/verifier/2026-11-08-raise-verified/kops/analysis.md.

The census parent now checkpoints actual rows after every finished batch.
An interrupt after the first checkpoint retains entries.csv and progress.json
without a final measurement receipt; superseded rows remain as raw evidence
instead of becoming a new guest's cached verdicts. The batch receipt records
the kernel image's file identity, and a census keeps that one Native input
throughout: the coordinator's November 16 instruction queues subsequent
Native rebuilds after the census job.

`verified-census` depends on `verified-package`, and a package run writes
`inputs/prepared/<n>/load.tmp.bc`, `program.new.o.new` and friends under fixed
names. Two package runs at once therefore collide: at 22:47 I started a
`verified-census` to test the recipe's exit code while KOPS's 741 was
packaging the same tree, and 741 died on
`FileNotFoundError: inputs/prepared/0_22642/load.tmp.bc` and
`llvm-objcopy-18: error: .../0_22640/program.new.o.new: not a valid object
file` — one run's temp file replaced under the other.

## Lesson

- Testing a recipe by running it tests the tree too. Use `make -n` (which is
  what caught the `--jobs`/`--memory-mib` defaults) unless the tree is free,
  and check `pueue status` for the job that owns `inputs/prepared` first.
- A temp name in a shared output tree belongs to one writer at a time; the
  package's fixed `*.tmp.*` names are safe only because the tree has a single
  package job.
