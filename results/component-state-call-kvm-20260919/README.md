# Stateful typed component call

The real 4-vCPU KVM run loads and seals a separately verified/JITed caller and
provider. The provider owns one frozen, exclusive typed array state map. Two
calls return values derived from the evolving map (`35 + 7 = 42`, then
`100 + 8 = 108`); a third valid call leaves state `10`. An authenticated call
to an absent role returns `ENOENT` without changing that state.

This demonstrates the bounded state-resource and call edge, not BusyBox or a
depth-100 source call chain. Execution remains sequential through the existing
executor-root edge; no verifier call-depth limit was increased.
