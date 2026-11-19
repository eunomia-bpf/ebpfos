# A resumed rung live can run on the wrong image

A configuration's live transaction is one image's observation, and a rung is one
image at a time (operator, 2026-11-11). Two separate things then have to hold
before continuing a stopped transaction, and only one of them is checked for you.

- **The image check is the Native one.** `replacement_rows` compares the
  runtime arm's `run-command.json.gz` image with the boot's, and the arm loads
  into the booted **Native** kernel (`inputs/native.bzImage`). When a later rung
  replaces the tree, `native.bzImage` can be the same file — 02-network's
  Native image at 07:08 served the 01-minimal AOT image's transaction on
  2026-11-19 — so the check passes while the AOT image under it is a different
  configuration's.
- **The AOT image is the one that must be asked about.** The aot arm publishes
  into `inputs/aot.bzImage`, which `config`+`boot` rewrites per rung. A resumed
  aot arm therefore can, and did, run against another configuration's image.

So a retained live raw may be finished only while the tree still holds the image
it ran on; a raw left behind after a rung switch is evidence of what it
measured, not a resumable run. 02-network's raw
`measure-20261115T092755Z` keeps 38 of 47 pieces with 4,849 restored
definitions — real per-definition evidence, and a lower bound, never the
configuration's number.

`--resume-live` and `--resume` are safe on the raw a boot is still publishing
into; they are not a way to recover a transaction across a rung switch.

Seen 2026-11-19 (CONFIGS). The same reading applies to `--live-raw`: it joins
what that raw's arms recorded, with no claim about the current tree.
