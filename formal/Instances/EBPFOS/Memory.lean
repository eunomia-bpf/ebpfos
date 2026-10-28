import Instances.EBPFOS.CertifiedLeaves

namespace Replacement.EBPFOS.Memory

open CertifiedLeaves

/-- The exported scalar code has no memory access and needs no instruction
change for a representation transfer. This says nothing about arbitrary
kernel pointers, field offsets or a native migration implementation. -/
theorem certified_after_transfer (s : EvolutionMemory.World) (format : EvolutionMemory.Format)
    (provider : Provider) (entry : Entry) (register : Scalar.Word) :
    Execution (Scalar.Step (code provider entry))
      ⟨0, register, (EvolutionMemory.migrate s format).heap, false⟩ [result provider entry]
      ⟨2, BitVec.ofNat 64 (result provider entry), (EvolutionMemory.migrate s format).heap, true⟩ ∧
    format.decode (EvolutionMemory.migrate s format).heap = s.format.decode s.heap := by
  exact ⟨Scalar.scalar_terminates (deployed_certificate provider entry) _ register,
    EvolutionMemory.decode_encode format _⟩

end Replacement.EBPFOS.Memory
