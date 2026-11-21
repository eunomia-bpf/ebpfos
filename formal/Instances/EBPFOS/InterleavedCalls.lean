import Core.InterleavedCalls
import Instances.EBPFOS.TypedCalls

namespace Replacement.EBPFOS.InterleavedCalls
open Replacement.InterleavedCalls

/-- The actual signed pseudo-call target and component lookup bind the new
interleaved transition to the existing CALL decoder/ABI step. -/
theorem decoded_call_transition (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (components : Components) (s : Replacement.InterleavedCalls.State) (cpu encoded target framePointer : Nat)
    (function : Function) (rest : List Instruction) (freshStack : Nat → Nat)
    (head : (s.control cpu).code = .call target :: rest) (found : components target = some function)
    (allocated : live framePointer function.stackTag) (width : encoded < 2^32)
    (resolved : Int.ofNat ((s.control cpu).pc + 1) + TypedCalls.signedImmediate encoded = Int.ofNat target) :
    Replacement.InterleavedCalls.Step schema live components s (some (.call cpu target))
      (enter s cpu target function rest framePointer freshStack) ∧
    TypedCalls.callTick (TypedCalls.callInstruction encoded) framePointer freshStack (native s cpu) =
      some (native (enter s cpu target function rest framePointer freshStack) cpu) := by
  refine ⟨.call s cpu target function rest framePointer freshStack head found allocated, ?_⟩
  rw [enter_native]
  exact TypedCalls.call_instruction_executes encoded target framePointer freshStack (native s cpu) width resolved

theorem decoded_exit_transition (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (components : Components) (s : Replacement.InterleavedCalls.State) (cpu : Nat) (frame : Frame) (rest : List Frame)
    (unreachable : List Instruction) (head : (s.control cpu).code = .exit :: unreachable)
    (saved : (s.control cpu).frames = frame :: rest) :
    Replacement.InterleavedCalls.Step schema live components s (some (.exit cpu frame.native.returnPC)) (leave s cpu frame rest) ∧
    TypedCalls.exitTick Scalar.exit (native s cpu) = some (native (leave s cpu frame rest) cpu) := by
  refine ⟨.exit s cpu frame rest unreachable head saved, ?_⟩
  rw [TypedCalls.exit_instruction_executes]
  exact leave_native s cpu frame rest saved

end Replacement.EBPFOS.InterleavedCalls
