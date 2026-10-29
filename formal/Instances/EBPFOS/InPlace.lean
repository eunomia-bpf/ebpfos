import Core.InPlaceReturn
import Instances.EBPFOS.FiniteTransfer

namespace Replacement.EBPFOS.InPlaceCopy

/-- The exact same original field store implements the one-current-heap
cursor step. Read ordering is a static whole-plan obligation. -/
theorem plan_store {program offset writable authorized}
    (certificate : FieldWriter.Certificate program offset) (bytes : Bytes.Memory)
    (move : FiniteTransfer.Move) (rest : List FiniteTransfer.Move)
    (argument : FieldWriter.Word) (size : Nat)
    (borrow : FieldWriter.Borrow writable authorized argument size offset)
    (resolved : argument.toNat + offset = WordMemory.address move.target) :
    Execution (FieldWriter.Step program)
      ⟨0, argument, BitVec.ofNat 64 (move.input.value bytes).toNat, bytes, false⟩
      [(WordMemory.address move.target, move.input.value bytes)]
      ⟨2, argument, BitVec.ofNat 64 (move.input.value bytes).toNat,
        Bytes.write bytes (WordMemory.address move.target) (move.input.value bytes), true⟩ ∧
    InPlace.Step ⟨move :: rest, bytes⟩ none
      ⟨rest, Bytes.write bytes (WordMemory.address move.target) (move.input.value bytes)⟩ ∧
    ∀ index, index < 4 → authorized (WordMemory.address move.target + index) := by
  have actual := FiniteCopy.plan_store certificate bytes bytes move rest argument size borrow resolved
  exact ⟨actual.1, .write move rest bytes, actual.2.2⟩

end Replacement.EBPFOS.InPlaceCopy
