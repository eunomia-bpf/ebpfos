# A component's zero active count can precede a future old entry

The [native KVM prototype](../../experiments/proto/drain-cross-component/README.md)
admitted one parent into each of two components, closed both gates and let each
parent make a local descendant call followed by a cross-call to the other.
Permissions limited to the originating component stalled both drains in all
16 cases, despite successful local descent.

Permissions covering the pair allowed progress. With each manager draining
only its own active count, however, all 16 cases published the first parent's
component before the second parent's old cross-call subsequently entered it.
The local count was zero at publication, but an old caller remained active
outside that component and could still reach its entry. A paired-count drain
with the same pair permissions progressed in 16 controls without old entries
after publication. Unrelated callers remained excluded in all 48 cases.

Admitting an old dependency and deciding which calls must finish before
publication are separate obligations. A component's local count alone did not
establish absence of future old entries. The paired control uses a known
dependency and parent-held lifetime; it supplies no general call-closure
discovery, layout compatibility or code-retirement proof. All actual native
text/storage stayed resident, so the early entry was observed without an
unsafe access to retired code. Stalls were measured in bounded windows and
released with a diagnostic override, not left hung indefinitely.

[Analysis and raw path](../../experiments/proto/drain-cross-component/analysis.md)
and the adjacent [98-record CSV](../../experiments/proto/drain-cross-component/measurements.csv)
retain the 96 component records from 48 cases. Raw remains under
`results/px1-drain-cross-component-20261010a/`. This extends the
[nested-admission lesson](px1-drain-nested-admission.md).
