# Compiled void static-call NULL states

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Represent a void static-call NULL state by a typed return-only target, published only from its verified candidate set | Pending WK; APIC bindings still open | Both compiler suites pass; KVM differential pending |

The eleven-body canonical check verifies APIC write's NULL target and its
prototype after fresh analysis. APIC read receives no invented return value.
Unknown source effects keep both bindings incomplete. Source keys retain
NULL; arguments still evaluate and binding addresses survive rebinding.

The old compiler fails the new void-NULL control. The first candidate's NULL
metadata shortcut accepted an outside target; the repaired publisher applies
the existing membership check to NULL too. Non-void, open and non-nullable
NULL selections refuse. An unused trampoline declaration initially vanished
from the control IR; an actual caller repairs that control.

[Key CSV](static-null-states-20261012.csv). Frozen inputs, failures, corrected
controls and scoped source query: `results/sc-static-null-20261011.tar.gz`.
No full-image batch, canonical copy or guest is launched.
