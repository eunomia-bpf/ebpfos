import Core.X86Load
import Instances.EBPFOS.ExitJIT

namespace Replacement.EBPFOS.NativeFrameJIT
open X86Immediate X86Load

/-- emit_native_frame_regs iterates R6..R9 in ascending order and advances
the saved slot only when that register is used. This differs from POP order. -/
def callees (used : Fin 4 → Bool) : List Register :=
  (if used 0 then [⟨3, by decide⟩] else []) ++
  (if used 1 then [⟨13, by decide⟩] else []) ++
  (if used 2 then [⟨14, by decide⟩] else []) ++
  (if used 3 then [⟨15, by decide⟩] else [])

def aligned (localBytes : Nat) : Nat := 8 * ((localBytes + 7) / 8)

/-- Displacements are supplied only on the finite selected-slot domain. Their
meaning and actual emitted byte format remain explicit source/image evidence. -/
def calleeSlots (used : Fin 4 → Bool) (displacements : Fin (callees used).length → Displacement) : List Slot :=
  List.ofFn (fun index => ((callees used)[index.val], displacements index))

def slots (used : Fin 4 → Bool) (displacements : Fin (callees used).length → Displacement)
    (realigned : Bool) : List Slot :=
  calleeSlots used displacements ++ (if realigned then [(⟨12, by decide⟩, .byte 0xf8)] else [])

theorem callee_domain (used : Fin 4 → Bool) (target : Register) (member : target ∈ callees used) :
    target ≠ X86Control.rbp ∧ target ≠ X86Control.rsp ∧ target ≠ X86Control.rax := by
  refine ⟨?_, ?_, ?_⟩
  all_goals intro same; subst target
  all_goals simp [callees, X86Control.rbp, X86Control.rsp, X86Control.rax] at member

theorem callee_slot_targets (used : Fin 4 → Bool) (displacements : Fin (callees used).length → Displacement) :
    (calleeSlots used displacements).map Prod.fst = callees used := by
  apply List.ext_getElem
  · simp [calleeSlots]
  · intro index one two
    simp [calleeSlots]

theorem slot_domain (used : Fin 4 → Bool) (displacements : Fin (callees used).length → Displacement)
    (realigned : Bool) (target : Register) (member : target ∈ (slots used displacements realigned).map Prod.fst) :
    target ≠ X86Control.rbp ∧ target ≠ X86Control.rsp ∧ target ≠ X86Control.rax := by
  have targets : (slots used displacements realigned).map Prod.fst =
      callees used ++ (if realigned then [⟨12, by decide⟩] else []) := by
    cases realigned <;> simp [slots, callee_slot_targets]
  rw [targets] at member
  rcases List.mem_append.mp member with ordinary | extra
  · exact callee_domain used target ordinary
  · cases realigned with
    | false => simp at extra
    | true => have same : target = ⟨12, by decide⟩ := by simpa using extra
              subst target; decide

/-- Actual initial source-frame words imply the generic LOAD Saved relation.
The negative offsets count COMPACT selected slots, not the BPF register index. -/
theorem slots_saved (used : Fin 4 → Bool) (displacements : Fin (callees used).length → Displacement)
    (realigned : Bool) (localBytes : Nat) (memory : Bytes.Memory) (frame : Word) (expected : Register → Word)
    (meaning : ∀ index, (displacements index).value = -(BitVec.ofNat 64 (aligned localBytes + 8 * (index.val + 1))))
    (saved : ∀ index : Fin (callees used).length,
      X86Control.readWord memory (frame - BitVec.ofNat 64 (aligned localBytes + 8 * (index.val + 1))) =
        expected (callees used)[index.val])
    (savedR12 : realigned = true → X86Control.readWord memory (frame - 8) = expected ⟨12, by decide⟩) :
    X86Load.Saved memory frame expected (slots used displacements realigned) := by
  intro item member
  rcases List.mem_append.mp member with ordinary | extra
  · obtain ⟨index, equal⟩ := List.mem_ofFn.mp ordinary
    subst item
    rw [meaning, BitVec.add_neg_eq_sub]
    exact saved index
  · cases realigned with
    | false => simp at extra
    | true =>
      have equal : item = (⟨12, by decide⟩, Displacement.byte 0xf8) := by simpa using extra
      subst item
      have minusEight : Displacement.value (.byte 0xf8) = -(8 : Word) := by decide
      change X86Control.readWord memory (frame + Displacement.value (.byte 0xf8)) = expected ⟨12, by decide⟩
      rw [minusEight, BitVec.add_neg_eq_sub]
      exact savedR12 rfl

theorem restore_effects (used : Fin 4 → Bool) (displacements : Fin (callees used).length → Displacement)
    (realigned : Bool) (s : Machine) (expected : Register → Word)
    (saved : X86Load.Saved s.memory (s.registers X86Control.rbp) expected (slots used displacements realigned)) :
    let middle := X86Load.restore X86Control.rbp (slots used displacements realigned) s
    middle.registers X86Control.rbp = s.registers X86Control.rbp ∧
      middle.registers X86Control.rsp = s.registers X86Control.rsp ∧
      middle.registers X86Control.rax = s.registers X86Control.rax ∧
      middle.memory = s.memory ∧ middle.flags = s.flags ∧
      (∀ target, target ∈ (slots used displacements realigned).map Prod.fst → middle.registers target = expected target) ∧
      (∀ other, other ∉ (slots used displacements realigned).map Prod.fst → middle.registers other = s.registers other) := by
  have frameFree : X86Control.rbp ∉ (slots used displacements realigned).map Prod.fst :=
    fun member => (slot_domain used displacements realigned X86Control.rbp member).1 rfl
  have result := X86Load.restore_registers X86Control.rbp (slots used displacements realigned) s expected frameFree saved
  have memory := X86Load.run_memory_flags (loads X86Control.rbp (slots used displacements realigned)) s
  refine ⟨result.1, result.2.2 X86Control.rsp ?_, result.2.2 X86Control.rax ?_, memory.1, memory.2, result.2.1, result.2.2⟩
  · intro member; exact (slot_domain used displacements realigned X86Control.rsp member).2.1 rfl
  · intro member; exact (slot_domain used displacements realigned X86Control.rax member).2.2 rfl

/-- Native-frame LOAD restoration, including the realigned R12 slot, composes
with the ALREADY PROVED LEAVE/RET cleanup. Prologue/stack ownership, source
displacement meaning and actual fetched code remain named concrete obligations. -/
theorem native_frame_execution (used : Fin 4 → Bool) (displacements : Fin (callees used).length → Displacement)
    (realigned : Bool) (s : Machine) (expected : Register → Word) (callerFrame callerPC : Word)
    (saved : X86Load.Saved s.memory (s.registers X86Control.rbp) expected (slots used displacements realigned))
    (frame : X86Control.readWord s.memory (s.registers X86Control.rbp) = callerFrame)
    (returnAddress : X86Control.readWord s.memory (s.registers X86Control.rbp + 8) = callerPC)
    (loadFetched : X86Load.ProgramFetched (loads X86Control.rbp (slots used displacements realigned)) s)
    (exitFetched : X86Control.ProgramFetched (ExitJIT.epilogue (fun _ => false) false)
      (X86Load.restore X86Control.rbp (slots used displacements realigned) s)) :
    ∃ final, Execution X86Load.Step s [(s.registers X86Control.rax).toNat] final ∧
      final.pc = callerPC ∧ final.registers X86Control.rsp = s.registers X86Control.rbp + 16 ∧
      final.registers X86Control.rbp = callerFrame ∧ final.registers X86Control.rax = s.registers X86Control.rax ∧
      final.memory = s.memory ∧ final.flags = s.flags ∧
      ∀ target, target ∈ (slots used displacements realigned).map Prod.fst → final.registers target = expected target := by
  let middle := X86Load.restore X86Control.rbp (slots used displacements realigned) s
  have restored := restore_effects used displacements realigned s expected saved
  have emptySaved : X86Control.Saved middle.memory expected (middle.registers X86Control.rsp)
      (ExitJIT.selected (fun _ => false) false) := by simp [ExitJIT.selected, X86Control.Saved]
  have frameMiddle : X86Control.readWord middle.memory (middle.registers X86Control.rbp) = callerFrame := by
    rw [restored.1, restored.2.2.2.1]; exact frame
  have returnMiddle : X86Control.readWord middle.memory (middle.registers X86Control.rbp + 8) = callerPC := by
    rw [restored.1, restored.2.2.2.1]; exact returnAddress
  have returned := ExitJIT.epilogue_effects (fun _ => false) false middle expected callerFrame callerPC
    emptySaved frameMiddle returnMiddle
  have execution := ExitJIT.epilogue_execution (fun _ => false) false middle expected emptySaved exitFetched
  let final := X86Control.run (ExitJIT.epilogue (fun _ => false) false) middle
  refine ⟨final, ?_, returned.1, ?_, returned.2.2.1, ?_, ?_, ?_, ?_⟩
  · have initial := X86Load.fetched_execution (loads X86Control.rbp (slots used displacements realigned)) s loadFetched
    have finish := X86Load.previous_execution execution
    rw [restored.2.2.1] at finish
    exact initial.append finish
  · rw [returned.2.1, restored.1]
  · exact returned.2.2.2.1.trans restored.2.2.1
  · exact returned.2.2.2.2.1.trans restored.2.2.2.1
  · exact returned.2.2.2.2.2.1.trans restored.2.2.2.2.1
  · intro target member
    have domain := slot_domain used displacements realigned target member
    have outside : target ∉ ExitJIT.selected (fun _ => false) false := by simp [ExitJIT.selected]
    exact (returned.2.2.2.2.2.2.2 target domain.2.1 domain.1 outside).trans (restored.2.2.2.2.2.1 target member)

/-- Source-facing form: realignment fixes the incoming-frame save area to8;
otherwise the supplied native stack-depth input determines the rounded area.
Only finite selected-slot displacements are required; no all-Nat machine codec
or unbounded displacement representation is postulated. -/
theorem source_frame_execution (used : Fin 4 → Bool) (displacements : Fin (callees used).length → Displacement)
    (realigned : Bool) (localBytes : Nat) (s : Machine) (expected : Register → Word) (callerFrame callerPC : Word)
    (meaning : ∀ index, (displacements index).value =
      -(BitVec.ofNat 64 (aligned (if realigned then 8 else localBytes) + 8 * (index.val + 1))))
    (saved : ∀ index : Fin (callees used).length,
      X86Control.readWord s.memory (s.registers X86Control.rbp -
        BitVec.ofNat 64 (aligned (if realigned then 8 else localBytes) + 8 * (index.val + 1))) =
        expected (callees used)[index.val])
    (savedR12 : realigned = true →
      X86Control.readWord s.memory (s.registers X86Control.rbp - 8) = expected ⟨12, by decide⟩)
    (frame : X86Control.readWord s.memory (s.registers X86Control.rbp) = callerFrame)
    (returnAddress : X86Control.readWord s.memory (s.registers X86Control.rbp + 8) = callerPC)
    (loadFetched : X86Load.ProgramFetched (loads X86Control.rbp (slots used displacements realigned)) s)
    (exitFetched : X86Control.ProgramFetched (ExitJIT.epilogue (fun _ => false) false)
      (X86Load.restore X86Control.rbp (slots used displacements realigned) s)) :
    ∃ final, Execution X86Load.Step s [(s.registers X86Control.rax).toNat] final ∧
      final.pc = callerPC ∧ final.registers X86Control.rsp = s.registers X86Control.rbp + 16 ∧
      final.registers X86Control.rbp = callerFrame ∧ final.registers X86Control.rax = s.registers X86Control.rax ∧
      final.memory = s.memory ∧ final.flags = s.flags ∧
      ∀ target, target ∈ (slots used displacements realigned).map Prod.fst → final.registers target = expected target :=
  native_frame_execution used displacements realigned s expected callerFrame callerPC
    (slots_saved used displacements realigned (if realigned then 8 else localBytes)
      s.memory (s.registers X86Control.rbp) expected meaning saved savedR12)
    frame returnAddress loadFetched exitFetched

end Replacement.EBPFOS.NativeFrameJIT
