import Instances.EBPFOS.FieldReader

namespace Replacement.EBPFOS.Generated.FieldPrivate32

def code : Scalar.Program := [
  ⟨97, 0, 1, 4, 0⟩,
  ⟨149, 0, 0, 0, 0⟩
]

def sourceOffset : Nat := 4

theorem certificate : FieldReader.Certificate code sourceOffset := by decide

theorem source_refinement {s u trace} (initial : FieldReader.Invariant s) (size : Nat)
    (extent : s.argument.toNat + size ≤ 2^64) (inside : sourceOffset + 4 ≤ size)
    (run : Replacement.Execution (FieldReader.Step code) s trace u) :
    FieldReader.Invariant u ∧ u.argument = s.argument ∧
    Replacement.Execution (FieldReader.SourceStep sourceOffset) (FieldReader.decode s) trace (FieldReader.decode u) :=
  FieldReader.source_refinement certificate initial size extent inside run

theorem execution (bytes : Replacement.Bytes.Memory) (argument result : FieldReader.Word) (size : Nat)
    (extent : argument.toNat + size ≤ 2^64) (inside : sourceOffset + 4 ≤ size) :
    Replacement.Execution (FieldReader.Step code) ⟨0, result, argument, bytes, false⟩
      [Replacement.Bytes.readNat bytes (argument.toNat + sourceOffset)]
      ⟨2, BitVec.ofNat 64 (Replacement.Bytes.readNat bytes (argument.toNat + sourceOffset)), argument, bytes, true⟩ :=
  FieldReader.field_execution certificate bytes argument result size extent inside

end Replacement.EBPFOS.Generated.FieldPrivate32
