# A resumed rung live can run on the wrong image

A configuration's live transaction is one image's observation, and a rung is one
image at a time (maintainer, 2026-11-11). At discovery on November 19, the
measurement join compared the Native command's image path but did not retain
observations of both input images before resuming.

- **The join's image comparison was the Native path.** `replacement_rows` compares the
  runtime arm's `run-command.json.gz` image with the boot's, and the arm loads
  into the booted **Native** kernel (`inputs/native.bzImage`). When a later rung
  replaces the tree, `native.bzImage` can be a different configuration's file —
  01-minimal's transaction at 07:19–07:42 on 2026-11-19 ran against the
  **network** Native left by job 1576 at 07:08, and the check passed.
- **The AOT image also changes in place.** The aot arm publishes
  into `inputs/aot.bzImage`, which `config`+`boot` rewrites per rung. A resumed
  aot arm therefore can, and did, run against another configuration's image.

So a retained live raw may be finished only while the tree still holds the image
it ran on; a raw left behind after a rung switch is evidence of what it
measured, not a resumable run.

Worse, a rerun into an old raw **silently replaces its evidence**: writing
`measure-20261115T092755Z/live` on 2026-11-19 overwrote that 02-network
attempt's live folder, so none of its files predate 11-19 any more and its
`exclusions.json` reads `planned: 22217` — 01-minimal's export, not 02-network's
26,864 definitions. The folder looks like 02-network's evidence and is not. Its
boot stage survives untouched; its live stage has to be re-established from
whatever the boot itself recorded, never from the raw's `live/`.

The later repair (`eee9120b7b`, November 19) records kernel/ELF sizes and
nanosecond mtimes in the attempt's `image-inputs.json`. Measurement and direct
live resume compare those saved observations before stages or report writes;
changed or missing observations return nonzero. Legacy raw remains available
for retained-only reporting. Size/mtime equality does not prove byte identity
or guest execution and does not cover changes during a running stage.

`e7e8b5858c` also separates the display from today's files: it reads the saved
observations only, leaving legacy missing records empty. A current file mtime
preceding the earliest surviving raw file cannot establish that the attempt
read it. That raw timestamp can survive a copied or reused folder, and a
separate component run's image observation does not bind another measurement.
Pure republication copies the historical receipt without filling those gaps.

Seen 2026-11-19 (CONFIGS). The same reading applies to `--live-raw`: it joins
what that raw's arms recorded, with no claim about the current tree.

The network retry commands for jobs 1619 and 1620 exposed a separate invocation
trap: `measure --resume` and `tools.eval live --resume` resume different layers.
The former reuses measurement stages; it does not add the latter flag to the
live subprocess. The submitted commands lacked the inner flag, so their claim
that completed pieces would be reused was unsupported. Without it,
`live_transaction.py` does not call `resumable_pieces` or `archive_interrupted`
before executing a piece into its existing raw path. The existing make argument
`RESUME_LIVE=1` adds that inner flag through `tree.live_in_window`; use it when
continuing a transaction on its still-installed image. This is an invocation
repair using the existing preservation mechanism, not a new resume guard.
