import Instances.EBPFOS.Generated.FieldKey32
import Instances.EBPFOS.Generated.FieldKey64
import Instances.EBPFOS.Generated.FieldPrivate32

namespace Replacement.EBPFOS.FieldRecords

/-- Code choice is fixed at publication; it is not a runtime version branch. -/
def readerCode (p : Provider) : Scalar.Program :=
  if p.version = 1 then Generated.FieldKey32.code else Generated.FieldKey64.code

theorem reader_certificate (p : Provider) : FieldReader.Certificate (readerCode p) 0 := by
  by_cases old : p.version = 1
  · simpa [readerCode, old, Generated.FieldKey32.sourceOffset] using Generated.FieldKey32.certificate
  · simpa [readerCode, old, Generated.FieldKey64.sourceOffset] using Generated.FieldKey64.certificate

def recordAt (before : Bytes.Memory) (base : Nat) (key privateWord : Bytes.Word) : Bytes.Memory :=
  Bytes.write (Bytes.write before base key) (base + 4) privateWord

theorem public_value (before : Bytes.Memory) (base : Nat) (key privateWord : Bytes.Word) :
    Bytes.read (recordAt before base key privateWord) base = key := by
  have frame : Bytes.read (recordAt before base key privateWord) base = Bytes.read (Bytes.write before base key) base := by
    apply Bytes.read_frame
    intro index small
    exact Bytes.write_frame _ (base + 4) (base + index) privateWord (Or.inl (by omega))
  exact frame.trans (Bytes.write_read before base key)

theorem private_value (before : Bytes.Memory) (base : Nat) (key privateWord : Bytes.Word) :
    Bytes.read (recordAt before base key privateWord) (base + 4) = privateWord := Bytes.write_read _ _ _

/-- Actual exported whole-function code reads the retained value for every
32-bit key/private word, at an arbitrary valid original object address. -/
theorem compiled_decoder (p : Provider) (before : Bytes.Memory) (argument result : FieldReader.Word)
    (key privateWord : Bytes.Word) (size : Nat) (extent : argument.toNat + size ≤ 2^64) (inside : 8 ≤ size) :
    Execution (FieldReader.Step (readerCode p))
      ⟨0, result, argument, recordAt before argument.toNat key privateWord, false⟩ [key.toNat]
      ⟨2, BitVec.ofNat 64 key.toNat, argument, recordAt before argument.toNat key privateWord, true⟩ := by
  have loaded : Bytes.readNat (recordAt before argument.toNat key privateWord) argument.toNat = key.toNat := by
    simpa [Bytes.read_toNat] using congrArg BitVec.toNat (public_value before argument.toNat key privateWord)
  simpa [loaded] using FieldReader.field_execution (reader_certificate p)
    (recordAt before argument.toNat key privateWord) argument result size extent (by omega)

theorem byte_contract_and_code (privateWord : Provider → Bytes.Word → Bytes.Word) (writer reader : Provider)
    (before : Bytes.Memory) (argument result : FieldReader.Word) (key : Bytes.Word) (size : Nat)
    (extent : argument.toNat + size ≤ 2^64) (inside : 8 ≤ size) :
    Channels.Compatible (Bytes.recordFormat privateWord) writer reader ∧
    Execution (FieldReader.Step (readerCode reader))
      ⟨0, result, argument, recordAt before argument.toNat key (privateWord writer key), false⟩ [key.toNat]
      ⟨2, BitVec.ofNat 64 key.toNat, argument, recordAt before argument.toNat key (privateWord writer key), true⟩ :=
  ⟨Bytes.record_compatible privateWord writer reader, compiled_decoder reader before argument result key _ size extent inside⟩

theorem compiled_private (before : Bytes.Memory) (argument result : FieldReader.Word)
    (key privateWord : Bytes.Word) (size : Nat) (extent : argument.toNat + size ≤ 2^64) (inside : 8 ≤ size) :
    Execution (FieldReader.Step Generated.FieldPrivate32.code)
      ⟨0, result, argument, recordAt before argument.toNat key privateWord, false⟩ [privateWord.toNat]
      ⟨2, BitVec.ofNat 64 privateWord.toNat, argument, recordAt before argument.toNat key privateWord, true⟩ := by
  have loaded : Bytes.readNat (recordAt before argument.toNat key privateWord) (argument.toNat + 4) = privateWord.toNat := by
    simpa [Bytes.read_toNat] using congrArg BitVec.toNat (private_value before argument.toNat key privateWord)
  simpa [Generated.FieldPrivate32.sourceOffset, loaded] using
    FieldReader.field_execution Generated.FieldPrivate32.certificate (recordAt before argument.toNat key privateWord)
      argument result size extent (by simpa [Generated.FieldPrivate32.sourceOffset] using inside)

/-- A memory-safe pure field reader is not automatically the right decoder. -/
def privateFormat : Channels.Format Bytes.Word Bytes.Memory where
  encode := fun _ key => Bytes.record key 12
  decode := fun _ bytes => Bytes.read bytes 4

theorem private_is_not_public (writer reader : Provider) : ¬ Channels.Compatible privateFormat writer reader := by
  intro compatible
  have wrong := compatible 11
  change Bytes.read (Bytes.record 11 12) 4 = 11 at wrong
  have actual : Bytes.read (Bytes.record 11 12) 4 = 12 := Bytes.write_read _ _ _
  rw [actual] at wrong
  exact (by decide : (12 : Bytes.Word) ≠ 11) wrong

end Replacement.EBPFOS.FieldRecords
