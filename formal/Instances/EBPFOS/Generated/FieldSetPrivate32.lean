import Instances.EBPFOS.FieldWriter

namespace Replacement.EBPFOS.Generated.FieldSetPrivate32

def code : Scalar.Program := [
  ⟨99, 1, 2, 4, 0⟩,
  ⟨149, 0, 0, 0, 0⟩
]

def sourceOffset : Nat := 4

theorem certificate : FieldWriter.Certificate code sourceOffset := by decide

theorem source_refinement {s u trace} (initial : FieldWriter.Invariant s) (size : Nat)
    (extent : s.argument.toNat + size ≤ 2^64) (inside : sourceOffset + 4 ≤ size)
    (run : Replacement.Execution (FieldWriter.Step code) s trace u) :
    FieldWriter.Invariant u ∧ u.argument = s.argument ∧ u.value = s.value ∧
    Replacement.Execution (FieldWriter.SourceStep sourceOffset) (FieldWriter.decode s) trace (FieldWriter.decode u) :=
  FieldWriter.source_refinement certificate initial size extent inside run

theorem execution (bytes : Replacement.Bytes.Memory) (argument value : FieldWriter.Word) (size : Nat)
    (extent : argument.toNat + size ≤ 2^64) (inside : sourceOffset + 4 ≤ size) :
    Replacement.Execution (FieldWriter.Step code) ⟨0, argument, value, bytes, false⟩
      [(argument.toNat + sourceOffset, FieldWriter.data value)]
      ⟨2, argument, value, Replacement.Bytes.write bytes (argument.toNat + sourceOffset) (FieldWriter.data value), true⟩ :=
  FieldWriter.field_execution certificate bytes argument value size extent inside

end Replacement.EBPFOS.Generated.FieldSetPrivate32
