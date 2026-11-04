# Coherent 19-candidate live batch, 2026-10-02

`run.py` now uses each module's `.ko` and vermagic to classify the shared
build when `modules.order` is absent. A stale module skips only its own live
fixture. Optional `--scratch` keeps large intermediate files off a crowded
workspace volume; the final run's artifacts were copied back under `results/`.

The full generated-package batch finished with 19 candidates, eight package
builds, five stock-verifier loads and five live KVM takeovers: unchanged-source
`mem.c` null/zero/full, dummy and veth. Their guest logs show fault fallback
and return to native. `null_blk` remains blocked first by its pointer frame
ABI; its `.ko` is also stale against the current image, and the table reports
that build state separately. Three packages (`loop_ctl_fops`, `memory_fops`,
`misc_fops`) built but were not loaded or taken over in this batch because
their open paths do not retain the selected file operations.

Ranked first failures among the 14 incomplete rows: C frontend 3; pointer
frame ABI 2; unmapped imports 2; open rebind 2; missing frame adapter 2;
open disables seek 1; arch I/O 1; arch header 1. The table records each
candidate's compile, package, load and live status independently. Incremental
cost: zero new effects, zero arch headers and zero driver-specific code.
Arena compat supplies isolation, not verification; the load claims above use
the stock verifier in the KVM guest.

Raw evidence: `results/m3-batch-live-scratch-20261002/`, including `inputs.txt`,
package logs and `char-kvm`, `dummy-kvm`, `veth-kvm` guest logs. The first run
at `results/m3-batch-live-coherent-20261002/` passed those fixtures but hit
`ENOSPC` during later package probes, so it produced no final table. The
completed table is `coverage-live-coherent.tsv`.
