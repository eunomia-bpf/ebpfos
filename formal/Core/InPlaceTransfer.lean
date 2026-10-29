import Core.FiniteRecords

namespace Replacement.InPlace
open FiniteTransfer

/-- Static dependency condition: no earlier destination is read by a later
move. A move may read its own destination before storing there. -/
def Avoid (input : Input) (written : Nat) : Prop :=
  match input with | .saved cell => cell ≠ written | .constant _ => True

def Safe (plan : List Move) : Prop := plan.Pairwise (fun earlier later => Avoid later.input earlier.target)

/-- One byte heap, with each input read from its current contents. There is
no saved source buffer and no executable dependency check. -/
def execute : List Move → Bytes.Memory → Bytes.Memory
  | [], bytes => bytes
  | move :: rest, bytes => execute rest
      (Bytes.write bytes (WordMemory.address move.target) (move.input.value bytes))

theorem input_frame (bytes : Bytes.Memory) (written : Nat) (value : Bytes.Word) (input : Input)
    (separate : Avoid input written) :
    input.value (Bytes.write bytes (WordMemory.address written) value) = input.value bytes := by
  cases input with
  | constant => rfl
  | saved cell =>
    apply BitVec.eq_of_toNat_eq
    simp only [Input.value, Bytes.read_toNat]
    change WordMemory.view (Bytes.write bytes (WordMemory.address written) value) cell = WordMemory.view bytes cell
    rw [WordMemory.view_write]
    change cell ≠ written at separate
    simp [put, separate]

/-- Any current heap agreeing on remaining inputs implements the immutable
snapshot specification. The post-state relation is proved from byte stores. -/
theorem refines (source current : Bytes.Memory) (plan : List Move) (safe : Safe plan)
    (agree : ∀ move ∈ plan, move.input.value source = move.input.value current) :
    execute plan current = copy source plan current := by
  induction plan generalizing current with
  | nil => rfl
  | cons move rest ih =>
    obtain ⟨head, tail⟩ := List.pairwise_cons.mp safe
    have value := agree move (by simp)
    simp only [execute, copy]
    rw [← value]
    apply ih _ tail
    intro later included
    exact (agree later (List.mem_cons_of_mem move included)).trans
      (input_frame current move.target (move.input.value source) later.input (head later included)).symm

theorem snapshot (bytes : Bytes.Memory) (plan : List Move) (safe : Safe plan) :
    execute plan bytes = copy bytes plan bytes := refines bytes bytes plan safe (fun _ _ => rfl)

inductive Step : Cursor → Option Unit → Cursor → Prop where
  | write (move : Move) (rest : List Move) (bytes : Bytes.Memory) :
      Step ⟨move :: rest, bytes⟩ none
        ⟨rest, Bytes.write bytes (WordMemory.address move.target) (move.input.value bytes)⟩

theorem terminates (bytes : Bytes.Memory) (plan : List Move) :
    Evolution.Steps Step plan.length ⟨plan, bytes⟩ [] ⟨[], execute plan bytes⟩ := by
  induction plan generalizing bytes with
  | nil => exact .nil _
  | cons move rest ih => exact .cons (.write move rest bytes) (ih _)

theorem remaining {before after event} (step : Step before event after) :
    after.pending.length + 1 = before.pending.length := by cases step; rfl

/-- Initializing an added field too early can destroy a retained input. -/
theorem wrong_order_loses_input :
    let bytes := WordMemory.encode (fun cell => if cell = 0 then 11 else 0)
    let plan : List Move := [⟨0, .constant 7⟩, ⟨1, .saved 0⟩]
    WordMemory.view (execute plan bytes) 1 = 7 ∧
    WordMemory.view (copy bytes plan bytes) 1 = 11 := by decide

end Replacement.InPlace
