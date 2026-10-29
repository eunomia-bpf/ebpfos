import Core.FiniteReturn
import Instances.EBPFOS.ByteEpoch

namespace Replacement.EBPFOS.FiniteCopy

theorem argument_data (value : Bytes.Word) :
    FieldWriter.data (BitVec.ofNat 64 value.toNat) = value := by
  apply BitVec.eq_of_toNat_eq
  have small : value.toNat < 2^64 := Nat.lt_trans value.isLt (by decide)
  simp only [FieldWriter.data, BitVec.toNat_ofNat, Nat.mod_eq_of_lt small, Nat.mod_eq_of_lt value.isLt]

/-- A certified original STXW/EXIT body realizes a plan's exact byte store.
Pointer lifetime and original source authority cover the whole stored field. -/
theorem plan_store {program offset writable authorized}
    (certificate : FieldWriter.Certificate program offset) (source target : Bytes.Memory)
    (move : FiniteTransfer.Move) (rest : List FiniteTransfer.Move)
    (argument : FieldWriter.Word) (size : Nat)
    (borrow : FieldWriter.Borrow writable authorized argument size offset)
    (resolved : argument.toNat + offset = WordMemory.address move.target) :
    Execution (FieldWriter.Step program)
      ⟨0, argument, BitVec.ofNat 64 (move.input.value source).toNat, target, false⟩
      [(WordMemory.address move.target, move.input.value source)]
      ⟨2, argument, BitVec.ofNat 64 (move.input.value source).toNat,
        Bytes.write target (WordMemory.address move.target) (move.input.value source), true⟩ ∧
    FiniteTransfer.Step source ⟨move :: rest, target⟩ none
      ⟨rest, Bytes.write target (WordMemory.address move.target) (move.input.value source)⟩ ∧
    ∀ index, index < 4 → authorized (WordMemory.address move.target + index) := by
  refine ⟨?_, .write move rest target, ?_⟩
  · simpa only [resolved, argument_data] using FieldWriter.field_execution certificate target argument
      (BitVec.ofNat 64 (move.input.value source).toNat) size borrow.extent borrow.field
  · intro index small
    rw [← resolved]
    exact borrow.authority index small

/-- Existing exported old/new field bodies supply the concrete store/load
shapes; applying them to every plan input/output still needs original callers. -/
theorem deployed_code :
    FieldReader.Certificate Generated.EpochOldKey.code 0 ∧
    FieldReader.Certificate Generated.EpochNewKey.code 4 ∧
    FieldWriter.Certificate Generated.EpochNewWrite.code 4 := ByteEpoch.deployed_layouts

end Replacement.EBPFOS.FiniteCopy
