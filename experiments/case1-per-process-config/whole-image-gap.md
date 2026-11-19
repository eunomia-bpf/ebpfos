# Why the whole image publishes 1,943 of 31,746 while one batch publishes 95 of 96

Measured 2026-11-17 on rung `04-isolation`, tree `edit-loop-native`, four
random batches of the eighteen (`batch-000`, `003`, `004`, `007`, seed
20261117) run with both arms through the existing live transaction:

    python3 experiments/measure/live_transaction.py \
      --tree /workspaces/store/trees/edit-loop-native \
      --raw .../raw/case1/20261117/sample-live --workers 2 \
      --only native:batch-000 --only aot:batch-000 ... (four batches, both arms)

That path is where the command lived on 2026-11-17; it is `python3 -m tools.eval live`
now, with the same arguments. The block above is that run's record and keeps the path it
was run with.

## The two causes

**1. The guest's own OOM killer ends the transaction part-way.** Every `aot`
batch that ran left `link.rc 137` and one `Out of memory` in its guest dmesg:

    image-link invoked oom-killer: gfp_mask=0x40cc0(GFP_KERNEL|__GFP_COMP), order=0
    Out of memory: Killed process 72 (image-link) total-vm:37504kB, anon-rss:26388kB

`image-link` is killed after loading a few hundred entries, and the receipt
then marks every entry it never reached as `pipeline_bug` with
`load_error 0`, `verified_error 0`, `rejection null` and no reason - 1,629 of
1,848 entries in `batch-000`. Those are not rejections; they were never
attempted. Nine of the ten `03-` and `04-` batches that stopped early in the
2026-11-16 whole-image run show the same shape, which is the 5,192 leaves the
coordinator's audit called "never attempted publication".

The `native` arm of the same batch completes on the same image with
`link.rc 0`, so the transaction itself is sound; the `aot` arm's own memory
use is what crosses the bound.

**2. The guest is sized for one entry, not for a batch's sequence.** The
guest is 6,144 MiB because one definition's verifier state fills 4,096 MiB
(`live_transaction.py`'s own comment). The loader verifies each entry in the
same guest, and after several hundred entries the live set no longer fits,
so the OOM killer takes the loader rather than a single load. That is a
pipeline memory bound, not a verifier verdict - no entry is refused.

## What the numbers become

Per batch measured here, 137 verified and 82 trusted of 1,848 attempted
before the kill (219 of 18,388 across the four `aot` batches that reached the
loader). The share those figures project to is meaningless while the kill
stands: the denominator is the whole plan, and the kill cuts the numerator
at an arbitrary point set by memory, not by verifiability.

## Where the memory goes (measured on the cut piece)

Cutting `batch-000` into eight pieces did not help: `batch-000-c01` (230
entries) still ended at `link.rc 137` after 69 entries. The guest's own
`Mem-Info` at the kill names the consumer:

    slab_reclaimable:0 slab_unreclaimable:1500371
    Node 0 active_anon:8kB inactive_anon:13328kB ... unevictable:22308kB

1,500,371 unreclaimable slab pages is about 5.7 GiB of the 6 GiB guest, while
the killed `image-link` held 13 MiB of anonymous memory. So the loader is not
what grows: the kernel's unreclaimable slab is, and each loaded program adds
to it without the previous one's memory coming back. That is why a shorter
piece does not help - the bound is per entry, not per batch.

## The fix this points at

Release a loaded program's kernel memory before the next entry is loaded in
the same guest, or load one entry per guest. `--split` is not a fix: it was
measured, and a one-eighth piece still died at 69 entries.

Raw: `raw/case1/20261117/sample-live/{native,aot}/batch-00{0,3,4,7}/`
(`run-output.tar.gz` holds `link.rc`, `dmesg`, `link.out`, `transaction.json`).
