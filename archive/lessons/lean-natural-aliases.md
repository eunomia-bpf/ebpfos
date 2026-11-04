# Use plain Nat parameters for address arithmetic helpers

With Lean 4.19.0, the finite-layout proof encountered `omega` reporting
"No usable constraints found" for
`(3 * (cell / 2) + cell % 2 + 1) / 3 = cell / 2` when `cell : Address`,
where `Replacement.Address` is an abbreviation for `Nat`. The otherwise
identical helper with `cell : Nat` succeeds. Bounds over an address introduced
by `funext` also produced failed arithmetic goals during the finite return
proof. These are proof elaboration/tactic failures, not false layout laws.

Define the arithmetic address/decode functions and their inverse theorem
with explicit `Nat` parameters, then use that theorem in the record whose
interface names `Address`. `recordAddress`, `recordLogical` and
`record_inverse` in `formal/Instances/PluginHost/FiniteTransfer.lean` use this
form. Changing only the local variable's displayed type after elaborating the
interface goal did not repair every occurrence. The general return proof
also uses direct Nat bounds lemmas and `List.mem_range'_1` where appropriate.

The final `make formal` and KVM proof build check the repaired statements.
No arithmetic assumption, address range or executable check was added.

The rule-cache preservation proof hit the same opaque arithmetic shape with
an updated state record's `.epoch` projection. Before using `omega`,
`RuleSelection.preservation` changes the goal to explicit bounds over
`cache.epoch` and `s.epoch + 1`. This unfolds the record projection without
adding any epoch bound or freshness assumption. The existing cache bound
then proves that an old cache cannot have the new generation number.
