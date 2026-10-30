# MEASURE input handoff to AOTLINK

The retained A2 comparison worked in real KVM at 02:20 UTC on October 30.
At 02:34 the entire /workspaces/aotlink-inputs path was absent, so a later
control could not start a guest from the published recipe. Raw failure:
results/measure-embedded-tier-kvm-20261030/boot.log. MEASURE now retains its
small control images under /workspaces/measure-inputs. The earlier passing
outputs remain valid evidence for that earlier run; the missing inputs do
not establish a compiler or kernel regression.
