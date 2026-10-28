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
