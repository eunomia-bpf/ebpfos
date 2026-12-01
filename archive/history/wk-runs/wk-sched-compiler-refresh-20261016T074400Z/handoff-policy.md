# On-demand source handoff

The source handoff generator and this run's [current handoff](whole-module-inputs.md) now follow the maintainer's latest on-demand policy: every newly verified function links at the next switch point with direct caller binding; entries awaiting verification keep their native versions. Full module membership remains a coverage inventory, not an activation barrier. The retained827 required originals,778 compiled inputs and49 uncompiled bodies are unchanged.

[Four host readbacks](handoff-policy.csv) check the rendered policy and unchanged coverage counts. Compressed reader/check data are in `results/wk-sched-compiler-refresh-20261016T074400Z/handoff-policy/`. No compiler or KVM call, activation, verdict or timing result is added. The active serial publisher adopts the updated text when capturing its next completed handoff.
