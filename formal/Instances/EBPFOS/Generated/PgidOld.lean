import Instances.EBPFOS.Scalar

namespace Replacement.EBPFOS.Generated.PgidOld

def code : Scalar.Program := [
  ⟨183, 0, 0, 0, 63001⟩,
  ⟨149, 0, 0, 0, 0⟩
]

def sourceResult : Nat := 63001

theorem certificate : Scalar.Certificate code sourceResult := by decide

theorem source_refinement {s u trace} (initial : Scalar.Invariant sourceResult s)
    (run : Replacement.Execution (Scalar.Step code) s trace u) :
    Scalar.Invariant sourceResult u ∧ u.heap = s.heap ∧
    Replacement.Execution (Scalar.SourceStep sourceResult) (Scalar.decode s) trace (Scalar.decode u) :=
  Scalar.scalar_trace certificate initial run

theorem terminates (h : Replacement.Heap) (r : Scalar.Word) :
    Replacement.Execution (Scalar.Step code) ⟨0, r, h, false⟩ [sourceResult]
      ⟨2, BitVec.ofNat 64 sourceResult, h, true⟩ :=
  Scalar.scalar_terminates certificate h r

end Replacement.EBPFOS.Generated.PgidOld
