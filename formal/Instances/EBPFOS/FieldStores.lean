import Instances.EBPFOS.FieldRecords
import Instances.EBPFOS.Generated.FieldSetKey32
import Instances.EBPFOS.Generated.FieldSetPrivate32

namespace Replacement.EBPFOS.FieldStores

theorem data_of_word (value : Bytes.Word) : FieldWriter.data (BitVec.ofNat 64 value.toNat) = value := by
  apply BitVec.eq_of_toNat_eq
  have small : value.toNat < 2^64 := by have := value.isLt; omega
  simp [FieldWriter.data, BitVec.toNat_ofNat, Nat.mod_eq_of_lt small, Nat.mod_eq_of_lt value.isLt]

theorem private_store (before : Bytes.Memory) (argument value : FieldWriter.Word) (size : Nat)
    (extent : argument.toNat + size ≤ 2^64) (inside : 8 ≤ size) :
    Execution (FieldWriter.Step Generated.FieldSetPrivate32.code)
      ⟨0, argument, value, before, false⟩ [(argument.toNat + 4, FieldWriter.data value)]
      ⟨2, argument, value, Bytes.write before (argument.toNat + 4) (FieldWriter.data value), true⟩ ∧
    Bytes.read (Bytes.write before (argument.toNat + 4) (FieldWriter.data value)) argument.toNat = Bytes.read before argument.toNat := by
  have separate : ByteEffects.Disjoint (argument.toNat + 4) argument.toNat := Or.inr (by omega)
  exact FieldWriter.retained_value Generated.FieldSetPrivate32.certificate before argument value size argument.toNat extent inside separate

/-- Both original whole store functions execute, constructing all eight bytes
in arbitrary surrounding memory. Publication/caller ownership stays separate. -/
theorem construct_record (before : Bytes.Memory) (argument : FieldWriter.Word) (key privateWord : Bytes.Word)
    (size : Nat) (extent : argument.toNat + size ≤ 2^64) (inside : 8 ≤ size) :
    Execution (FieldWriter.Step Generated.FieldSetKey32.code)
      ⟨0, argument, BitVec.ofNat 64 key.toNat, before, false⟩ [(argument.toNat, key)]
      ⟨2, argument, BitVec.ofNat 64 key.toNat, Bytes.write before argument.toNat key, true⟩ ∧
    Execution (FieldWriter.Step Generated.FieldSetPrivate32.code)
      ⟨0, argument, BitVec.ofNat 64 privateWord.toNat, Bytes.write before argument.toNat key, false⟩
      [(argument.toNat + 4, privateWord)]
      ⟨2, argument, BitVec.ofNat 64 privateWord.toNat, FieldRecords.recordAt before argument.toNat key privateWord, true⟩ ∧
    Bytes.read (FieldRecords.recordAt before argument.toNat key privateWord) argument.toNat = key ∧
    Bytes.read (FieldRecords.recordAt before argument.toNat key privateWord) (argument.toNat + 4) = privateWord := by
  refine ⟨?_, ?_, FieldRecords.public_value _ _ _ _, FieldRecords.private_value _ _ _ _⟩
  · simpa only [Generated.FieldSetKey32.sourceOffset, data_of_word, Nat.add_zero] using
      Generated.FieldSetKey32.execution before argument (BitVec.ofNat 64 key.toNat) size extent (by change 4 ≤ size; omega)
  · simpa only [Generated.FieldSetPrivate32.sourceOffset, data_of_word, FieldRecords.recordAt] using
      Generated.FieldSetPrivate32.execution (Bytes.write before argument.toNat key) argument
        (BitVec.ofNat 64 privateWord.toNat) size extent inside

theorem public_read_private_write (base : Nat) (value : Bytes.Word) :
    ByteEffects.Independent (.read base) (.write (base + 4) value) :=
  ByteEffects.read_write_independent _ _ _ (Or.inr (by omega))

theorem public_private_writes (base : Nat) (key privateWord : Bytes.Word) :
    ByteEffects.Independent (.write base key) (.write (base + 4) privateWord) :=
  ByteEffects.writes_independent _ _ _ _ (Or.inl (by omega))

end Replacement.EBPFOS.FieldStores
