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

namespace Replacement.OfflineCheckBridge

/-- A relative write-footprint check supplies only the write part of a scope
certificate. Faithful extraction, original visibility and reads stay premises. -/
theorem relative_writes_give_access (regions : Regions) (scope : Scope)
    (oldWrites newWrites : Address → Prop) (command : Command)
    (within : ∀ address, newWrites address → oldWrites address)
    (originalVisible : ∀ address, oldWrites address → Visible regions scope address)
    (reads : ∀ address, command = .read address → Visible regions scope address)
    (writes : ∀ address value, command = .write address value → newWrites address) :
    Access regions scope command := by
  cases command with
  | pure => trivial
  | emit _ => trivial
  | read address => exact reads address rfl
  | write address value => exact originalVisible address (within address (writes address value rfl))

/-- A permitted address is compatible with a value that breaks a reader's
invariant. Field authority must not be promoted to peer preservation. -/
theorem permitted_write_can_break_reader :
    let before : Heap := fun _ => 0
    let changed : Command := .write 0 8
    Access (fun _ => none) .global changed ∧
      before 0 ≤ 7 ∧ ¬ (execute changed before).1 0 ≤ 7 := by
  simp [Access, Visible, execute, put]

end Replacement.OfflineCheckBridge
