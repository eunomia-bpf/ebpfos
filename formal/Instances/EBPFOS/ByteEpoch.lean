import Core.EvolvingByteReturn
import Instances.EBPFOS.WordBridge
import Instances.EBPFOS.Generated.EpochOldKey
import Instances.EBPFOS.Generated.EpochNewKey
import Instances.EBPFOS.Generated.EpochNewWrite

namespace Replacement.EBPFOS.ByteEpoch

/-- Actual original field code reads the retained current value after transfer.
The caller supplies its original valid pointer and compiled field resolution. -/
theorem read_after_transfer {program offset} (certificate : FieldReader.Certificate program offset)
    (s : EvolvingBytes.World) (format : EvolutionMemory.Format) (defaults : EvolvingBytes.DefaultsFit format)
    (argument result : FieldReader.Word) (size cell : Nat)
    (extent : argument.toNat + size ≤ 2^64) (inside : offset + 4 ≤ size)
    (resolved : argument.toNat + offset = WordMemory.address (format.address cell)) :
    Execution (FieldReader.Step program) ⟨0, result, argument, (EvolvingBytes.migrate s format).bytes, false⟩
      [s.format.decode (WordMemory.view s.bytes) cell]
      ⟨2, BitVec.ofNat 64 (s.format.decode (WordMemory.view s.bytes) cell), argument, (EvolvingBytes.migrate s format).bytes, true⟩ := by
  have retained : WordMemory.view (EvolvingBytes.migrate s format).bytes (format.address cell) =
      s.format.decode (WordMemory.view s.bytes) cell :=
    congrArg (fun world => world.running.system.world.machine.heap cell) (EvolvingBytes.migration_preserves_state s format defaults)
  simpa only [WordMemory.execute, retained] using
    WordBridge.read_primitive certificate (EvolvingBytes.migrate s format).bytes argument result size (format.address cell) extent inside resolved

theorem write_after_transfer {program offset} (certificate : FieldWriter.Certificate program offset)
    (s : EvolvingBytes.World) (format : EvolutionMemory.Format) (defaults : EvolvingBytes.DefaultsFit format)
    (argument value : FieldWriter.Word) (size cell : Nat)
    (extent : argument.toNat + size ≤ 2^64) (inside : offset + 4 ≤ size)
    (resolved : argument.toNat + offset = WordMemory.address (format.address cell)) :
    Execution (FieldWriter.Step program) ⟨0, argument, value, (EvolvingBytes.migrate s format).bytes, false⟩
      [(WordMemory.address (format.address cell), FieldWriter.data value)]
      ⟨2, argument, value, Bytes.write (EvolvingBytes.migrate s format).bytes (WordMemory.address (format.address cell)) (FieldWriter.data value), true⟩ ∧
    format.decode (WordMemory.view (Bytes.write (EvolvingBytes.migrate s format).bytes
      (WordMemory.address (format.address cell)) (FieldWriter.data value))) =
      put (s.format.decode (WordMemory.view s.bytes)) cell (FieldWriter.data value).toNat := by
  refine ⟨?_, ?_⟩
  · simpa only [resolved] using FieldWriter.field_execution certificate (EvolvingBytes.migrate s format).bytes argument value size extent inside
  · rw [WordMemory.view_write]
    have actual := (EvolutionMemory.direct_memory format (.write cell (FieldWriter.data value).toNat)
      (WordMemory.view (EvolvingBytes.migrate s format).bytes)).1
    have retained : format.decode (WordMemory.view (EvolvingBytes.migrate s format).bytes) = s.format.decode (WordMemory.view s.bytes) :=
      congrArg (fun world => world.running.system.world.machine.heap) (EvolvingBytes.migration_preserves_state s format defaults)
    simpa only [EvolutionMemory.relocate, execute, retained] using actual

/-- Concrete old and new offsets from actual source/object definitions. -/
theorem deployed_layouts : FieldReader.Certificate Generated.EpochOldKey.code 0 ∧
    FieldReader.Certificate Generated.EpochNewKey.code 4 ∧ FieldWriter.Certificate Generated.EpochNewWrite.code 4 :=
  ⟨Generated.EpochOldKey.certificate, Generated.EpochNewKey.certificate, Generated.EpochNewWrite.certificate⟩

end Replacement.EBPFOS.ByteEpoch
