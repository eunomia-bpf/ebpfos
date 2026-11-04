# Eliminate indexed steps over plain state variables

Lean can refuse dependent elimination of an indexed transition when its target
index is a projection such as `u.machine`. In the object-lifetime proof,
`cases actual` on `AdmissibleStep body s.machine event u.machine` tried to solve
an equality between that projection and an updated state record. A similar
shape occurred earlier for resident-code preservation.

The repair extracts a helper quantified over plain `before after : State`,
proves it by cases on `AdmissibleStep body before event after`, then applies
it to the containing world's projections. `machine_calls_preserved` in
`formal/Core/Objects.lean` uses this pattern. It changes the proof structure,
not the calculus, executable code or theorem assumptions. `lake build --wfail`
checks the completed proof; no placeholder or new axiom is needed.

The combined evolution retention proof repeated this with nested world/system
projections. `primitive_ownership`, `world_ownership` and `system_ownership` in
`formal/Core/EvolutionRetention.lean` now lift one plain-state helper at a time.
An attempted definition that inspected a non-singleton transition proof to
construct a proposition also ran into Prop elimination restrictions. The
replacement describes keep/load/retire as an explicit residency relation;
it proves checkpoint residency from that cold ownership discipline rather than
putting post-state retention into the step premise.

F7's differing-invariant proof repeated this when inducting over field pairs
indexed by `a.fields` and `b.fields`. Lean could not eliminate those record
projections. The generic `field_pairs_symm` helper quantifies over plain field
lists first; `compatible_symm` then applies it to the contract projections.
This preserves the same mutual-preservation statement and adds no axiom.
