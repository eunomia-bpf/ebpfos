import Core.X86Control
import Instances.EBPFOS.ImmediateJIT

namespace Replacement.EBPFOS.ExitJIT
open X86Immediate X86Control

/-- c642 pop_callee_regs order, with the ordinary arena R12 restoration.
Native-frame loads and exception protocols need their own source refinement. -/
def selected (used : Fin 4 → Bool) (arena : Bool) : List Register :=
  (if used 3 then [⟨15, by decide⟩] else []) ++
  (if used 2 then [⟨14, by decide⟩] else []) ++
  (if used 1 then [⟨13, by decide⟩] else []) ++
  (if used 0 then [⟨3, by decide⟩] else []) ++
  (if arena then [⟨12, by decide⟩] else [])

def epilogue (used : Fin 4 → Bool) (arena : Bool) : List X86Control.Instruction :=
  (selected used arena).map .pop ++ [.leave, .ret]

theorem selected_domain (used : Fin 4 → Bool) (arena : Bool) (target : Register)
    (member : target ∈ selected used arena) : target ≠ rsp ∧ target ≠ rbp ∧ target ≠ rax := by
  refine ⟨?_, ?_, ?_⟩
  all_goals intro same; subst target
  all_goals simp [selected, rsp, rbp, rax] at member

theorem selected_preserves_frame (used : Fin 4 → Bool) (arena : Bool) (s : Machine)
    (expected : Register → Word) (saved : Saved s.memory expected (s.registers rsp) (selected used arena)) :
    let middle := restore (selected used arena) s
    middle.registers rbp = s.registers rbp ∧ middle.registers rax = s.registers rax := by
  have outside : rsp ∉ selected used arena := fun member => (selected_domain used arena rsp member).1 rfl
  have result := restore_registers (selected used arena) s expected outside saved
  refine ⟨result.2.2 rbp (by decide) ?_, result.2.2 rax (by decide) ?_⟩
  · intro member; exact (selected_domain used arena rbp member).2.1 rfl
  · intro member; exact (selected_domain used arena rax member).2.2 rfl

theorem epilogue_effects (used : Fin 4 → Bool) (arena : Bool) (s : Machine)
    (expected : Register → Word) (callerFrame callerPC : Word)
    (saved : Saved s.memory expected (s.registers rsp) (selected used arena))
    (frame : readWord s.memory (s.registers rbp) = callerFrame)
    (returnAddress : readWord s.memory (s.registers rbp + 8) = callerPC) :
    let final := X86Control.run (epilogue used arena) s
    final.pc = callerPC ∧ final.registers rsp = s.registers rbp + 16 ∧
      final.registers rbp = callerFrame ∧ final.registers rax = s.registers rax ∧
      final.memory = s.memory ∧ final.flags = s.flags ∧
      (∀ target, target ∈ selected used arena → final.registers target = expected target) ∧
      (∀ other, other ≠ rsp → other ≠ rbp → other ∉ selected used arena →
        final.registers other = s.registers other) := by
  let middle := restore (selected used arena) s
  have stackFree : rsp ∉ selected used arena := fun member => (selected_domain used arena rsp member).1 rfl
  have restored := restore_registers (selected used arena) s expected stackFree saved
  have fixed := selected_preserves_frame used arena s expected saved
  have memory := (run_memory_flags ((selected used arena).map .pop) s).1
  have flags := (run_memory_flags ((selected used arena).map .pop) s).2
  have ending := leave_ret middle
  change middle.registers rbp = s.registers rbp ∧ middle.registers rax = s.registers rax at fixed
  change middle.memory = s.memory at memory
  change middle.flags = s.flags at flags
  have codeResult : X86Control.run (epilogue used arena) s =
      X86Control.execute .ret 1 (X86Control.execute .leave 1 middle) := by
    rw [epilogue, run_append]
    rfl
  dsimp only
  rw [codeResult]
  refine ⟨?_, ?_, ?_, ?_, ending.2.2.2.1.trans memory, ending.2.2.2.2.1.trans flags, ?_, ?_⟩
  · rw [ending.1, memory, fixed.1]; exact returnAddress
  · rw [ending.2.1, fixed.1]
  · rw [ending.2.2.1, memory, fixed.1]; exact frame
  · exact (ending.2.2.2.2.2 rax (by decide) (by decide)).trans fixed.2
  · intro target member
    have domain := selected_domain used arena target member
    exact (ending.2.2.2.2.2 target domain.1 domain.2.1).trans (restored.2.1 target member)
  · intro other notStack notFrame outside
    exact (ending.2.2.2.2.2 other notStack notFrame).trans (restored.2.2 other notStack outside)

theorem epilogue_trace (used : Fin 4 → Bool) (arena : Bool) (s : Machine)
    (expected : Register → Word) (saved : Saved s.memory expected (s.registers rsp) (selected used arena)) :
    X86Control.trace (epilogue used arena) s = [(s.registers rax).toNat] := by
  have fixed := (selected_preserves_frame used arena s expected saved).2
  simp only [epilogue, trace_append, restore_trace, List.nil_append,
    X86Control.trace, observation, X86Control.run, Option.toList_none, Option.toList_some,
    List.nil_append, List.append_nil]
  have next := (leave_effects (restore (selected used arena) s) 1).2.2 rax (by decide) (by decide)
  simpa only [restore] using congrArg (fun word : Word => [word.toNat]) (next.trans fixed)

theorem epilogue_execution (used : Fin 4 → Bool) (arena : Bool) (s : Machine)
    (expected : Register → Word) (saved : Saved s.memory expected (s.registers rsp) (selected used arena))
    (fetched : ProgramFetched (epilogue used arena) s) :
    Execution NativeStep s [(s.registers rax).toNat] (X86Control.run (epilogue used arena) s) := by
  have actual := native_execution (fetched_execution (epilogue used arena) s fetched)
  rw [epilogue_trace used arena s expected saved] at actual
  exact actual

/-- Actual stack-word restoration and fetched native return realize the
existing Scalar EXIT step. No emitter/retirement correctness record is assumed. -/
theorem scalar_exit_refines (wide : Bool) (literal : Nat) (used : Fin 4 → Bool) (arena : Bool)
    (s : Machine) (heapView : Bytes.Memory → Heap) (expected : Register → Word) (callerFrame callerPC : Word)
    (saved : Saved s.memory expected (s.registers rsp) (selected used arena))
    (frame : readWord s.memory (s.registers rbp) = callerFrame)
    (returnAddress : readWord s.memory (s.registers rbp + 8) = callerPC)
    (fetched : ProgramFetched (epilogue used arena) s) :
    let final := X86Control.run (epilogue used arena) s
    Execution NativeStep s [(s.registers rax).toNat] final ∧ final.pc = callerPC ∧
      final.registers rsp = s.registers rbp + 16 ∧ final.registers rbp = callerFrame ∧
      Scalar.Step (Scalar.returnCode wide literal)
        ⟨1, s.registers rax, heapView s.memory, false⟩ (some (s.registers rax).toNat)
        ⟨2, final.registers rax, heapView final.memory, true⟩ := by
  have effects := epilogue_effects used arena s expected callerFrame callerPC saved frame returnAddress
  refine ⟨epilogue_execution used arena s expected saved fetched, effects.1, effects.2.1, effects.2.2.1, ?_⟩
  rw [effects.2.2.2.1, effects.2.2.2.2.1]
  simp [Scalar.Step, Scalar.tick, Scalar.returnCode, Scalar.exit]

/-- The thunk path reaches the LINKED displacement target with its stack and
registers intact. It has NOT returned yet; no thunk body or mitigation behavior
is assumed to be an ordinary RET. -/
theorem return_thunk_handoff (s : Machine) (offset : BitVec 32) (target : Word)
    (resolved : s.pc + 5 + offset.signExtend 64 = target) (fetched : X86Control.Fetched s (.jump32 offset)) :
    ∃ final, Execution NativeStep s [] final ∧ final.pc = target ∧ final.registers = s.registers ∧
      final.memory = s.memory ∧ final.flags = s.flags := by
  let final := X86Control.execute (.jump32 offset) 5 s
  refine ⟨final, Execution.cons (NativeStep.control (X86Control.Step.decoded s (.jump32 offset) fetched))
    (Execution.nil _), resolved, rfl, rfl, rfl⟩

/-- A whole ordinary MOV+EXIT fragment, starting AFTER its prologue, reaches
the return address loaded from actual saved stack bytes. The native instruction
trace and compiled Scalar trace have the same logical return observation.
Executable bytes, stable/private stack memory and fault-free ISA execution are
still concrete correspondence obligations; this is not the rethunk variant. -/
theorem scalar_program_returns (wide : Bool) (value : Nat) (used : Fin 4 → Bool) (arena : Bool)
    (s : Machine) (auxiliary : Bool) (heapView : Bytes.Memory → Heap)
    (expected : Register → Word) (callerFrame callerPC : Word)
    (bounded : value < if wide then 2^31 else 2^32)
    (moveFetched : X86Immediate.Fetched s
      (ImmediateJIT.emittedInstruction wide (ImmediateJIT.registerMap ⟨0, by decide⟩) (BitVec.ofNat 32 value)))
    (saved : Saved s.memory expected (s.registers rsp) (selected used arena))
    (frame : readWord s.memory (s.registers rbp) = callerFrame)
    (returnAddress : readWord s.memory (s.registers rbp + 8) = callerPC)
    (exitFetched :
      let moved := X86Immediate.execute
        (ImmediateJIT.emittedInstruction wide (ImmediateJIT.registerMap ⟨0, by decide⟩) (BitVec.ofNat 32 value))
        (ImmediateJIT.emittedBytes wide ⟨0, by decide⟩ (BitVec.ofNat 32 value)).length auxiliary s
      ProgramFetched (epilogue used arena) moved) :
    ∃ final, Execution NativeStep s [value] final ∧ final.pc = callerPC ∧
      final.registers rsp = s.registers rbp + 16 ∧ final.registers rbp = callerFrame ∧
      (∀ target, target ∈ selected used arena → final.registers target = expected target) ∧
      Execution (Scalar.Step (Scalar.returnCode wide value))
        ⟨0, s.registers rax, heapView s.memory, false⟩ [value]
        ⟨2, final.registers rax, heapView final.memory, true⟩ := by
  let instruction := ImmediateJIT.emittedInstruction wide (ImmediateJIT.registerMap ⟨0, by decide⟩) (BitVec.ofNat 32 value)
  let moved := X86Immediate.execute instruction (X86Immediate.encode instruction).length auxiliary s
  have actual : X86Immediate.tick auxiliary s = some moved :=
    ImmediateJIT.emitted_tick wide ⟨0, by decide⟩ _ s auxiliary moveFetched
  have physical := X86Immediate.execute_effects s instruction (X86Immediate.encode instruction).length auxiliary
  have stackSame : moved.registers rsp = s.registers rsp := by
    apply physical.2.2.2
    simp [instruction, ImmediateJIT.emitted_destination, ImmediateJIT.registerMap, rsp]
  have frameSame : moved.registers rbp = s.registers rbp := by
    apply physical.2.2.2
    simp [instruction, ImmediateJIT.emitted_destination, ImmediateJIT.registerMap, rbp]
  have savedMoved : Saved moved.memory expected (moved.registers rsp) (selected used arena) := by
    rw [stackSame]
    exact saved
  have frameMoved : readWord moved.memory (moved.registers rbp) = callerFrame := by
    rw [frameSame]
    exact frame
  have returnMoved : readWord moved.memory (moved.registers rbp + 8) = callerPC := by
    rw [frameSame]
    exact returnAddress
  have exited := scalar_exit_refines wide value used arena moved heapView expected callerFrame callerPC
    savedMoved frameMoved returnMoved exitFetched
  have effects := epilogue_effects used arena moved expected callerFrame callerPC savedMoved frameMoved returnMoved
  have valueBits : moved.registers rax = BitVec.ofNat 64 value :=
    (ImmediateJIT.emitted_effects moveFetched actual).1.trans (ImmediateJIT.bounded_immediate wide value bounded)
  have large : value < 2^64 := by cases wide <;> simp only [ite_true, Bool.false_eq_true, ite_false] at bounded <;> omega
  have observed : (moved.registers rax).toNat = value := by
    rw [valueBits]
    simp [BitVec.toNat_ofNat, Nat.mod_eq_of_lt large]
  let final := X86Control.run (epilogue used arena) moved
  refine ⟨final, ?_, effects.1, ?_, effects.2.2.1, effects.2.2.2.2.2.2.1, ?_⟩
  · exact Execution.cons (NativeStep.immediate auxiliary actual) (by simpa only [observed] using exited.1)
  · rw [effects.2.1, frameSame]
  · have first := ImmediateJIT.scalar_move_actual wide value heapView bounded moveFetched actual
    have last := exited.2.2.2.2
    rw [observed] at last
    exact .cons first (.cons last (.nil _))

end Replacement.EBPFOS.ExitJIT
