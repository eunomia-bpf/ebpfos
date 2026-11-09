import Core.LocalTrust

/-! A verified body and a valid invocation are independent obligations.
Trusted/native callers and writers remain explicit rely conditions. -/
namespace Replacement.CallerContracts

structure Contract (Argument Result : Type) where
  pre : Argument → Heap → Prop
  post : Argument → Heap → Result → Heap → Prop

def Implements (body : Argument → Heap → Result → Heap → Prop)
    (contract : Contract Argument Result) : Prop :=
  ∀ argument before result after, contract.pre argument before →
    body argument before result after → contract.post argument before result after

def CallerMeets (invokes : Argument → Heap → Prop)
    (contract : Contract Argument Result) : Prop :=
  ∀ argument before, invokes argument before → contract.pre argument before

/-- Caller evidence includes live arguments, held locks, references, execution
context and shared invariants whenever the entry precondition mentions them. -/
theorem call_rule (body : Argument → Heap → Result → Heap → Prop)
    (contract : Contract Argument Result) (invokes : Argument → Heap → Prop)
    (checkedBody : Implements body contract) (caller : CallerMeets invokes contract)
    (argument : Argument) (before : Heap) (result : Result) (after : Heap)
    (invoked : invokes argument before) (actual : body argument before result after) :
    contract.post argument before result after :=
  checkedBody argument before result after (caller argument before invoked) actual

theorem reader_promotion_keeps_writer_rely (tier : Provider → TrustTier)
    (writer reader : Provider) (different : writer ≠ reader)
    (unverified : tier writer ≠ .verified) :
    ¬ LocalTrust.Checked (LocalTrust.promote tier reader) (.preserves writer reader) := by
  simp [LocalTrust.Checked, LocalTrust.promote, different, unverified]

/-- Even a checked body has an invalid-caller counterexample. -/
theorem caller_condition_cannot_be_dropped :
    let contract : Contract Nat Nat := {
      pre := fun value _ => value ≤ 7
      post := fun _ _ result _ => result ≤ 7 }
    let body := fun (value : Nat) (before : Heap) (result : Nat) (after : Heap) =>
      result = value ∧ after = before
    Implements body contract ∧
      ∃ argument before result after, body argument before result after ∧
        ¬ contract.post argument before result after := by
  dsimp [Implements]
  constructor
  · intro argument before result after valid actual
    exact actual.1 ▸ valid
  · exact ⟨8, fun _ => 0, 8, fun _ => 0, ⟨rfl, rfl⟩, by decide⟩

end Replacement.CallerContracts
