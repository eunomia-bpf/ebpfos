# What the 26,947 live-replaceable number was measured on

The fifth number of this attempt (live-replaceable **26,947** on the AOT path,
**26,961** on the runtime path) was measured on the image built before the
publisher fix for conditional tail jumps, kernel `74dc902d15`
("USECASE: preserve conditional caller branches during live publication",
found on will). Keep the number as published; it is the number that run
measured.

The dependency is stated here rather than in `analysis.md` because the
measurement command rewrites that file at each stage: a live transaction on
the rebuilt image produces a new attempt directory, and this note stays with
the attempt it describes.

- Raw: `/workspaces/store/trees/edit-loop-native/raw/measure-live-20261111T2210Z`
- Kernel the image was built from: `1de70b49ff` (the pin the tree built with);
  the fix lands at `74dc902d15`.
- Exclusions, from that run's own record: retired init text 1,858, text outside
  the core section for the per-view rule 21, six functions that hang the
  kernel when replaced globally, four export failures.
- To do before the 2026-11-22 freeze: rerun the live transaction on the image
  rebuilt with `74dc902d15` and publish that attempt beside this one.
