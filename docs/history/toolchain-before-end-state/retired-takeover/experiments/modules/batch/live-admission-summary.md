# Live batch plus generic package admission, 2026-10-02

The live batch recorded its KVM fixture directories but omitted their
generated package directories from the row evidence. `admit.py` therefore
could not consume the full live table. The batch runner now records the
selected package directory for every live fixture; the completed table's five
fixture rows were repaired from their existing unchanged package artifacts.

The generic admission runner then loaded all six distinct generated packages
on the stock verifier in real KVM (Linux
`7.1.8-00216-g4f7c21d9b5fb`, Clang 18.1.3 packages). The combined
`coverage-live-admitted.tsv` has 19 candidate rows, eight package builds,
eight verifier loads and five live takeovers. The three additional loaded
packages are loop control, memory and misc file operations; their existing
open-path ownership blockers remain, so their takeover cells are `not_run`.
The five live rows retain their fault fallback and return-to-native evidence
from `results/m3-batch-live-scratch-20261002/`.

Raw admission output: `results/m3-batch-live-admitted-20261002/guest.log`
and `batch-runner.log`. Incremental cost: zero new effects, zero arch headers
and zero driver-specific code. Arena compat, where used, supplies isolation,
not verification; these loads used the stock verifier.
