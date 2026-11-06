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

The 2026-11 re-measure uses the repository commit, kernel commit, toolchain
key and flags selected in campaign.json for all six rungs. REPRO owns this
selection and advances it only for a campaign fix. Jobs export that exact
repository commit without working-tree patches and use the matching default
toolchain. Native, Source and export come from one coherent producer.
Earlier exports made with the older Native kernel plus a repaired engine are
diagnostics, not results of this campaign. A resume retains its producer's
kernel and tools; it does not turn that producer into the new campaign.
