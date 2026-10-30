# MEASURE handoff: same-image live replacement

M1 uses actual placement in the booted AOT ELF and paired native outputs.
The remaining live-replacement input must describe publication and restore
through the existing entry-replacement link on that same AOT image, covering
the running C definitions automatically. A W2 transaction on another image
does not establish that result.

Please supply the existing generic driver recipe and its per-function
publication/restore receipts when the complete AOT image boots. MEASURE will
invoke the recipe and count its results; V reports the focused behavior and
tests. MEASURE adds no link mechanism or function-selection policy. Until
that receipt exists, live-replaceable is unknown. The current attempt uses
experiments/measure/config.json and results/measure-2026-10-30/.
