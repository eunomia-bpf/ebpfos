# A3d measurements

Each reached configuration has its own directory here, selected by --rung
or the config's measurement_rung. Every dated CSV, per-definition row, recipe,
PoC report and runs.csv belongs to that configuration alone. The denominator
comes from its own configured ELF and C inventory. The command reads tiers
from the final linked ELF after native/AOT output parity in real KVM.

The four configurations are 01-minimal, 02-network, 03-filesystems and
04-isolation (tools/aot/rung.py). AOTINIT supplies the minimal one; AOTALL
supplies networking, filesystem and isolation. Their input handoffs are
experiments/aot/a3c/measure-handoff.md and
experiments/aot/a3/measure-handoff.md. No reached-rung input recipe is yet
published. This index reports no denominator, counts or completion for an
unreached rung. Run the same generic measurement command as each is reached.

Folders whose configurations are retired stay in
archive/experiments/measure/rungs/: 05-bpf and 06-full (never built, operator
2026-11-15), 04-isolation-per-object (one image now carries both binding
routes), and the 2026-10-30 variants 01-minimal-live, 01-minimal-matched and
01-minimal-matched-source. Their raw evidence stays where it is.

The 2026-11 re-measure uses the repository commit, kernel commit, toolchain
key and flags selected in campaign.json for all four configurations. REPRO owns this
selection and advances it only for a campaign fix. Jobs export that exact
repository commit without working-tree patches and use the matching default
toolchain. Native, Source and export come from one coherent producer.
Earlier exports made with the older Native kernel plus a repaired engine are
diagnostics, not results of this campaign. A resume retains its producer's
kernel and tools; it does not turn that producer into the new campaign.
