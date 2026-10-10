# RCU protection does not make repeated binding loads one version

A real native timer callback ran old phase `1` and new phase `2` when it
reloaded a rebound operations bundle midway, even inside one RCU section.
Eight callbacks retaining their entry snapshot instead ran `1/1`; all later
firings ran `2/2`. No callback remained active immediately after grace.
Evidence: `results/px1-timer-rebind-20261010d/console.log.gz`.

Lifetime protection and whole-call version selection are separate obligations.
The entry snapshot carries the chosen bundle through this two-phase native
test; both bundles remain allocated. Publication was 30–150 ns; retirement
wait was 14.14–28.79 ms. This is bounded evidence, not a switching proof.
`docs/design.md` Safety owns whole-call epochs and effect rebinding.
