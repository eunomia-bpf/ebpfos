import Core.RuleSelection
import Instances.EBPFOS.Leaf

namespace Replacement.EBPFOS.Rules
open RuleSelection

/-- The scalar identities exposed by bpf_kernel_rule_ctx; arbitrary pure
functions over this context are allowed by the mathematical selection model. -/
structure Context where
  task : Nat
  cgroup : Nat
  processSubtree : Nat
  netns : Nat
  object : Nat
  sampleHash : Nat
  binding : Nat

/-- The live cached leaf still executes its original complete MOV/EXIT body.
Selection gives no extra source, compiler, verifier or JIT correctness. -/
theorem selected_leaf (value : Provider → Entry → Nat) (provider : Provider) (entry : Entry)
    (code : Scalar.Program) (certificate : Scalar.Certificate code (value provider entry))
    (heap : Heap) (register : Scalar.Word) (localState : Nat) :
    Execution (Scalar.Step code) ⟨0, register, heap, false⟩ [value provider entry]
      ⟨2, BitVec.ofNat 64 (value provider entry), heap, true⟩ ∧
    memoryBody (leafBody value) provider entry localState heap (.emit (value provider entry), value provider entry)
      heap (localState + 1) := by
  obtain ⟨run, body⟩ := compiled_leaf provider entry code certificate heap register localState
  exact ⟨run, body, rfl, rfl⟩

theorem histories (value : Provider → Entry → Nat) {s u : RuleSelection.State Context Heap} {trace}
    (wf : RuleSelection.WellFormed s)
    (run : Execution (RuleSelection.Step (memoryBody (leafBody value)) .live) s trace u) :
    RuleSelection.WellFormed u ∧ Execution (RuleSelection.Step (memoryBody (leafBody value)) .fixed) s trace u :=
  RuleSelection.consistency wf run

end Replacement.EBPFOS.Rules
