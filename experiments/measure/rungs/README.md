# A3d measurements

Each reached configuration has its own directory here, selected by --rung
or the config's measurement_rung. Every dated CSV, per-definition row, recipe,
PoC report and runs.csv belongs to that configuration alone. The denominator
comes from its own configured ELF and C inventory. The command reads tiers
from the final linked ELF after native/AOT output parity in real KVM.

AOTINIT supplies the minimal rung. AOTALL supplies the successive networking,
filesystem, isolation, BPF-subsystem and full-configuration rungs. Their
input handoffs are experiments/aot/a3c/measure-handoff.md and
experiments/aot/a3/measure-handoff.md. No reached-rung input recipe is yet
published. This index reports no denominator, counts or completion for an
unreached rung. Run the same generic measurement command as each is reached.
