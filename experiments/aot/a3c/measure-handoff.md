# MEASURE intake for A3d rung 1

For the minimal configuration, publish its configured C inventory, compiler
receipts, native ELF/image, complete AOT export manifest, kernel config and
workload recipe. MEASURE runs python3 -m tools.eval measure --rung minimal
with that recipe, and reports the rung's own ELF denominator independently
of all larger configurations. Add measurement_rung to the recipe for the
same automatic separation. The command is generic for every rung; no symbol
or source selection is added by MEASURE. The earlier AOTINIT control hits a
timing-clock fixture before launching workloads; NOREFUSE has that evidence
in experiments/refusals/measure-test-handoff.md. A reached rung needs actual
BusyBox and evaluation comparisons before running-image counts are known.

Operator update: do not wait for rung boot to prepare its measurement.
MEASURE has started all six configurations through the preparation queue in
experiments/measure/ladder/config.json. Each retains its own configured
native ELF/IR, C inventory, denominator and compile receipts. The queue
uses one MEASURE build directory, sequentially. Its fragments and resolved
configuration paths are available now for AOTINIT/AOTALL to share. Real
booted AOT output parity remains required for execution measures.
