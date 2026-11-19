# A resumed rung live can run on the wrong image

A configuration's live transaction is one image's observation, and a rung is one
image at a time (operator, 2026-11-11). Two separate things then have to hold
before continuing a stopped transaction, and only one of them is checked for you.

- **The image check is the Native one.** `replacement_rows` compares the
  runtime arm's `run-command.json.gz` image with the boot's, and the arm loads
  into the booted **Native** kernel (`inputs/native.bzImage`). When a later rung
  replaces the tree, `native.bzImage` can be a different configuration's file —
  01-minimal's transaction at 07:19–07:42 on 2026-11-19 ran against the
  **network** Native left by job 1576 at 07:08, and the check passed.
- **The AOT image is the one that must be asked about.** The aot arm publishes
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

`--resume-live` and `--resume` are safe on the raw a boot is still publishing
into; they are not a way to recover a transaction across a rung switch, and a
rerun into a shared raw is a new attempt that claims the folder.

Seen 2026-11-19 (CONFIGS). The same reading applies to `--live-raw`: it joins
what that raw's arms recorded, with no claim about the current tree.
