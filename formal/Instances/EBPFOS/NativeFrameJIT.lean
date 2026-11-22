import Core.X86Saved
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

theorem aligned_bounds (localBytes : Nat) :
    localBytes ≤ aligned localBytes ∧ aligned localBytes < localBytes + 8 ∧ aligned localBytes % 8 = 0 := by
  unfold aligned
  omega

/-- The pinned unsigned-u32 round_up(local,8) macro, including local=0. -/
def roundUp8 (localBytes : BitVec 32) : BitVec 32 := ((localBytes - 1) ||| 7) + 1

private theorem or_seven (value : Nat) : value ||| 7 = 8 * (value / 8) + 7 := by
  have quotient := Nat.or_div_two_pow (a := value) (b := 7) (n := 3)
  have residue := Nat.or_mod_two_pow (a := value) (b := 7) (n := 3)
  simp only [Nat.reducePow, Nat.reduceDiv, Nat.or_zero] at quotient
  have cases : value % 8 = 0 ∨ value % 8 = 1 ∨ value % 8 = 2 ∨ value % 8 = 3 ∨
      value % 8 = 4 ∨ value % 8 = 5 ∨ value % 8 = 6 ∨ value % 8 = 7 := by omega
  have remainder : (value ||| 7) % 8 = 7 := by
    rcases cases with h | h | h | h | h | h | h | h <;> simpa [h] using residue
  omega

theorem round_up_eight (localBytes : BitVec 32) (bounded : aligned localBytes.toNat < 2^32) :
    (roundUp8 localBytes).toNat = aligned localBytes.toNat := by
  by_cases zero : localBytes.toNat = 0
  · have same : localBytes = 0 := BitVec.eq_of_toNat_eq zero
    subst localBytes
    decide
  · have nonzero : 1 ≤ localBytes.toNat := by omega
    have sub : (localBytes - 1).toNat = localBytes.toNat - 1 := by
      rw [BitVec.toNat_sub']
      have bound := localBytes.isLt
      change (localBytes.toNat + 4294967295) % 4294967296 = localBytes.toNat - 1
      omega
    unfold roundUp8
    rw [BitVec.toNat_add, BitVec.toNat_or, sub]
    change ((localBytes.toNat - 1 ||| 7) + 1) % 4294967296 = aligned localBytes.toNat
    rw [or_seven]
    unfold aligned at bounded ⊢
    have arithmetic : 8 * ((localBytes.toNat - 1) / 8) + 7 + 1 = 8 * ((localBytes.toNat + 7) / 8) := by omega
    rw [arithmetic, Nat.mod_eq_of_lt bounded]

/-- Source-level transcription of the selected-only int32 decrement loop.
The C frontend and emit_ldx/emit_stx byte correspondence remain external. -/
def emitFrameSlots (offset : BitVec 32) : List (Register × Bool) → List Slot
  | [] => []
  | (register, selected) :: rest =>
      if selected then
        let next := offset - 8
        (register, Displacement.ofInt next.toInt) :: emitFrameSlots next rest
      else emitFrameSlots offset rest

def frameRegisters (used : Fin 4 → Bool) : List (Register × Bool) :=
  [(⟨3, by decide⟩, used 0), (⟨13, by decide⟩, used 1),
    (⟨14, by decide⟩, used 2), (⟨15, by decide⟩, used 3)]

/-- The frame emitter decrements its displacement only for selected registers.
This is its mathematical compact-slot recurrence, using the original codec. -/
def compactSlots (localBytes : Nat) : List Register → List Slot
  | [] => []
  | register :: rest =>
      (register, Displacement.ofInt (-(Int.ofNat (localBytes + 8)))) :: compactSlots (localBytes + 8) rest

theorem compact_slots_indexed (localBytes : Nat) (registers : List Register) :
    compactSlots localBytes registers = List.ofFn (fun index : Fin registers.length =>
      (registers[index.val], Displacement.ofInt (-(Int.ofNat (localBytes + 8 * (index.val + 1)))))) := by
  induction registers generalizing localBytes with
  | nil => simp only [compactSlots, List.ofFn_zero]
  | cons register rest ih =>
    rw [List.ofFn_succ]
    simp only [compactSlots, List.getElem_cons_zero, Fin.val_zero, Nat.zero_add, Nat.mul_one]
    rw [ih]
    apply congrArg (fun tail : List Slot => (register, Displacement.ofInt (-(Int.ofNat (localBytes + 8)))) :: tail)
    apply congrArg (fun values : Fin rest.length → Slot => List.ofFn values)
    funext index
    have offset : localBytes + 8 + 8 * (index.val + 1) = localBytes + 8 * (index.val + 1 + 1) := by omega
    change (rest[index.val], Displacement.ofInt (-(Int.ofNat (localBytes + 8 + 8 * (index.val + 1))))) =
      (rest[index.val], Displacement.ofInt (-(Int.ofNat (localBytes + 8 * (index.val + 1 + 1)))))
    rw [offset]

private theorem negative_offset_int (distance : Nat) (bounded : distance ≤ 2^31) :
    (-(BitVec.ofNat 32 distance)).toInt = -(distance : Int) := by
  have same : -(BitVec.ofNat 32 distance) = BitVec.ofInt 32 (-(distance : Int)) := by
    rw [BitVec.ofInt_neg]
    rfl
  rw [same]
  exact BitVec.toInt_ofInt_eq_self (by decide) (by omega) (by omega)

theorem emit_frame_slots_loop (distance : Nat) (registers : List (Register × Bool))
    (bounded : distance + 8 * (registers.filterMap (fun item => if item.2 then some item.1 else none)).length ≤ 2^31) :
    emitFrameSlots (-(BitVec.ofNat 32 distance)) registers =
      compactSlots distance (registers.filterMap (fun item => if item.2 then some item.1 else none)) := by
  induction registers generalizing distance with
  | nil => rfl
  | cons item rest ih =>
    rcases item with ⟨register, selected⟩
    cases selected with
    | false => exact ih distance bounded
    | true =>
      have next : -(BitVec.ofNat 32 distance) - 8 = -(BitVec.ofNat 32 (distance + 8)) := by
        rw [BitVec.ofNat_add, BitVec.neg_add]
        rfl
      have remaining : distance + 8 + 8 * (rest.filterMap (fun item => if item.2 then some item.1 else none)).length ≤ 2^31 := by
        simp only [List.filterMap_cons, if_true, List.length_cons] at bounded
        omega
      have first : distance + 8 ≤ 2^31 := by omega
      simp only [emitFrameSlots, if_true, next, negative_offset_int (distance + 8) first,
        List.filterMap_cons, compactSlots]
      exact congrArg (fun tail : List Slot => (register, Displacement.ofInt (-(Int.ofNat (distance + 8)))) :: tail)
        (ih (distance + 8) remaining)

theorem frame_registers_selected (used : Fin 4 → Bool) :
    (frameRegisters used).filterMap (fun item => if item.2 then some item.1 else none) = callees used := by
  cases h0 : used 0 <;> cases h1 : used 1 <;> cases h2 : used 2 <;> cases h3 : used 3 <;>
    simp [frameRegisters, callees, h0, h1, h2, h3]

def calleeDisplacements (used : Fin 4 → Bool) (localBytes : Nat) (index : Fin (callees used).length) : Displacement :=
  Displacement.ofInt (-(Int.ofNat (aligned localBytes + 8 * (index.val + 1))))

theorem callee_displacement_form (used : Fin 4 → Bool) (localBytes : Nat) (index : Fin (callees used).length) :
    calleeDisplacements used localBytes index =
      if aligned localBytes + 8 * (index.val + 1) ≤ 128 then
        .byte (BitVec.ofInt 8 (-(Int.ofNat (aligned localBytes + 8 * (index.val + 1)))))
      else .word (BitVec.ofInt 32 (-(Int.ofNat (aligned localBytes + 8 * (index.val + 1))))) := by
  have short : (-128 ≤ -(Int.ofNat (aligned localBytes + 8 * (index.val + 1))) ∧
      -(Int.ofNat (aligned localBytes + 8 * (index.val + 1))) ≤ 127) ↔
      aligned localBytes + 8 * (index.val + 1) ≤ 128 := by
    simp only [Int.ofNat_eq_coe]
    omega
  simp only [calleeDisplacements, Displacement.ofInt, short]

/-- Displacements are supplied only on the finite selected-slot domain. Their
meaning and actual emitted byte format remain explicit source/image evidence. -/
def calleeSlots (used : Fin 4 → Bool) (displacements : Fin (callees used).length → Displacement) : List Slot :=
  List.ofFn (fun index => ((callees used)[index.val], displacements index))

theorem compact_callee_slots (used : Fin 4 → Bool) (localBytes : Nat) :
    compactSlots (aligned localBytes) (callees used) = calleeSlots used (calleeDisplacements used localBytes) :=
  compact_slots_indexed (aligned localBytes) (callees used)

theorem callee_displacement_value (used : Fin 4 → Bool) (localBytes : Nat)
    (bounded : aligned localBytes + 8 * (callees used).length ≤ 2^31) (index : Fin (callees used).length) :
    (calleeDisplacements used localBytes index).value =
      -(BitVec.ofNat 64 (aligned localBytes + 8 * (index.val + 1))) := by
  have small : aligned localBytes + 8 * (index.val + 1) ≤ 2^31 := by have bound := index.isLt; omega
  have value := Displacement.ofInt_value (-(Int.ofNat (aligned localBytes + 8 * (index.val + 1))))
    (by rw [Int.ofNat_eq_coe]; omega) (by rw [Int.ofNat_eq_coe]; omega)
  simpa only [calleeDisplacements, BitVec.ofInt_neg] using value

theorem emitter_callee_slots (used : Fin 4 → Bool) (localBytes : Nat)
    (bounded : aligned localBytes + 8 * (callees used).length ≤ 2^31) :
    emitFrameSlots (-(roundUp8 (BitVec.ofNat 32 localBytes))) (frameRegisters used) =
      calleeSlots used (calleeDisplacements used localBytes) := by
  have alignedBound : aligned localBytes < 2^32 := by omega
  have localBound : localBytes < 2^32 := by have first := (aligned_bounds localBytes).1; omega
  have rounded : roundUp8 (BitVec.ofNat 32 localBytes) = BitVec.ofNat 32 (aligned localBytes) := by
    apply BitVec.eq_of_toNat_eq
    have result := round_up_eight (BitVec.ofNat 32 localBytes)
      (by simpa only [BitVec.toNat_ofNat, Nat.mod_eq_of_lt localBound] using alignedBound)
    simpa only [BitVec.toNat_ofNat, Nat.mod_eq_of_lt localBound, Nat.mod_eq_of_lt alignedBound] using result
  rw [rounded, emit_frame_slots_loop (aligned localBytes) (frameRegisters used)
    (by rw [frame_registers_selected]; exact bounded), frame_registers_selected, compact_callee_slots]

def slots (used : Fin 4 → Bool) (displacements : Fin (callees used).length → Displacement)
    (realigned : Bool) : List Slot :=
  calleeSlots used displacements ++ (if realigned then [(⟨12, by decide⟩, .byte 0xf8)] else [])

def emittedSlots (used : Fin 4 → Bool) (localBytes : Nat) (realigned : Bool) : List Slot :=
  emitFrameSlots (-(roundUp8 (BitVec.ofNat 32 (if realigned then 8 else localBytes)))) (frameRegisters used) ++
    (if realigned then [(⟨12, by decide⟩, .byte 0xf8)] else [])

theorem emitted_slots_eq (used : Fin 4 → Bool) (localBytes : Nat) (realigned : Bool)
    (bounded : aligned (if realigned then 8 else localBytes) + 8 * (callees used).length ≤ 2^31) :
    emittedSlots used localBytes realigned = slots used (calleeDisplacements used (if realigned then 8 else localBytes)) realigned := by
  unfold emittedSlots slots
  rw [emitter_callee_slots used _ bounded]

/-- Concatenation of the existing ordinary-frame fragment encodings. Actual
JIT emission, additional prologue instructions and relocation remain external. -/
def frameBytes (savedSlots : List Slot) (cells : Slot → NativeCells.Cell) (body : List X86Program.Instruction) : List Bytes.Byte :=
  X86Store.headerBytes ++ (X86Program.bytes (X86Saved.stores X86Control.rbp savedSlots cells) ++
    (X86Program.bytes body ++ (X86Program.bytes (X86Saved.loads X86Control.rbp savedSlots cells) ++ [0xc9, 0xc3])))

theorem frame_windows (base : Nat) (artifact : List Bytes.Byte) (entryPC : Word)
    (savedSlots : List Slot) (cells : Slot → NativeCells.Cell) (body : List X86Program.Instruction)
    (fits : base + artifact.length < 2^64)
    (window : Bytes.Window base artifact entryPC.toNat (frameBytes savedSlots cells body)) :
    let bodyPC := entryPC + 4 + BitVec.ofNat 64 (X86Program.bytes (X86Saved.stores X86Control.rbp savedSlots cells)).length
    let restorePC := bodyPC + BitVec.ofNat 64 (X86Program.bytes body).length
    Bytes.Window base artifact entryPC.toNat X86Store.headerBytes ∧
    Bytes.Window base artifact (entryPC + 4).toNat (X86Program.bytes (X86Saved.stores X86Control.rbp savedSlots cells)) ∧
    Bytes.Window base artifact bodyPC.toNat (X86Program.bytes body) ∧
    Bytes.Window base artifact restorePC.toNat (X86Program.bytes (X86Saved.loads X86Control.rbp savedSlots cells)) ∧
    Bytes.Window base artifact (restorePC + BitVec.ofNat 64 (X86Program.bytes (X86Saved.loads X86Control.rbp savedSlots cells)).length).toNat [0xc9, 0xc3] := by
  let savedBytes := X86Program.bytes (X86Saved.stores X86Control.rbp savedSlots cells)
  let restoredBytes := X86Program.bytes (X86Saved.loads X86Control.rbp savedSlots cells)
  obtain ⟨header, afterHeader⟩ := X86Immediate.window_split base artifact X86Store.headerBytes
    (savedBytes ++ (X86Program.bytes body ++ (restoredBytes ++ [0xc9, 0xc3]))) entryPC fits window
  change Bytes.Window base artifact (entryPC + 4).toNat _ at afterHeader
  obtain ⟨savedImage, afterSave⟩ := X86Immediate.window_split base artifact savedBytes
    (X86Program.bytes body ++ (restoredBytes ++ [0xc9, 0xc3])) (entryPC + 4) fits afterHeader
  obtain ⟨bodyImage, afterBody⟩ := X86Immediate.window_split base artifact (X86Program.bytes body)
    (restoredBytes ++ [0xc9, 0xc3]) (entryPC + 4 + BitVec.ofNat 64 savedBytes.length) fits afterSave
  obtain ⟨restoreImage, epilogue⟩ := X86Immediate.window_split base artifact restoredBytes [0xc9, 0xc3]
    (entryPC + 4 + BitVec.ofNat 64 savedBytes.length + BitVec.ofNat 64 (X86Program.bytes body).length) fits afterBody
  exact ⟨header, savedImage, bodyImage, restoreImage, epilogue⟩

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

theorem callee_source_domain (used : Fin 4 → Bool) (register : Fin 11)
    (member : ImmediateJIT.registerMap register ∈ callees used) : 6 ≤ register.val ∧ register.val < 10 := by
  have domain : ∀ r : Fin 11, (6 ≤ r.val ∧ r.val < 10) ∨
      (ImmediateJIT.registerMap r ≠ 3 ∧ ImmediateJIT.registerMap r ≠ 13 ∧
        ImmediateJIT.registerMap r ≠ 14 ∧ ImmediateJIT.registerMap r ≠ 15) := by decide
  rcases domain register with inside | outside
  · exact inside
  · cases u0 : used 0 <;> cases u1 : used 1 <;> cases u2 : used 2 <;> cases u3 : used 3 <;>
      simp [callees, u0, u1, u2, u3, outside.1, outside.2.1, outside.2.2.1, outside.2.2.2] at member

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
private theorem slots_saved_of_meaning (used : Fin 4 → Bool) (displacements : Fin (callees used).length → Displacement)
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

theorem computed_slots_saved (used : Fin 4 → Bool) (realigned : Bool) (localBytes : Nat)
    (memory : Bytes.Memory) (frame : Word) (expected : Register → Word)
    (bounded : aligned localBytes + 8 * (callees used).length ≤ 2^31)
    (saved : ∀ index : Fin (callees used).length,
      X86Control.readWord memory (frame - BitVec.ofNat 64 (aligned localBytes + 8 * (index.val + 1))) =
        expected (callees used)[index.val])
    (savedR12 : realigned = true → X86Control.readWord memory (frame - 8) = expected ⟨12, by decide⟩) :
    X86Load.Saved memory frame expected (slots used (calleeDisplacements used localBytes) realigned) :=
  slots_saved_of_meaning used (calleeDisplacements used localBytes) realigned localBytes memory frame expected
    (callee_displacement_value used localBytes bounded) saved savedR12

theorem slots_saved (used : Fin 4 → Bool) (realigned : Bool) (localBytes : Nat)
    (memory : Bytes.Memory) (frame : Word) (expected : Register → Word)
    (bounded : aligned (if realigned then 8 else localBytes) + 8 * (callees used).length ≤ 2^31)
    (saved : ∀ index : Fin (callees used).length,
      X86Control.readWord memory (frame - BitVec.ofNat 64
        (aligned (if realigned then 8 else localBytes) + 8 * (index.val + 1))) = expected (callees used)[index.val])
    (savedR12 : realigned = true → X86Control.readWord memory (frame - 8) = expected ⟨12, by decide⟩) :
    X86Load.Saved memory frame expected (emittedSlots used localBytes realigned) := by
  rw [emitted_slots_eq used localBytes realigned bounded]
  exact computed_slots_saved used realigned (if realigned then 8 else localBytes) memory frame expected bounded saved savedR12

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

/-- Source-facing form using the unsigned roundup and selected-only int32
emitter loop. Displacement meaning is derived; actual saved words, fetched
code and the C frontend/emitter correspondence remain external. -/
theorem source_frame_execution (used : Fin 4 → Bool)
    (realigned : Bool) (localBytes : Nat) (s : Machine) (expected : Register → Word) (callerFrame callerPC : Word)
    (bounded : aligned (if realigned then 8 else localBytes) + 8 * (callees used).length ≤ 2^31)
    (saved : ∀ index : Fin (callees used).length,
      X86Control.readWord s.memory (s.registers X86Control.rbp -
        BitVec.ofNat 64 (aligned (if realigned then 8 else localBytes) + 8 * (index.val + 1))) =
        expected (callees used)[index.val])
    (savedR12 : realigned = true →
      X86Control.readWord s.memory (s.registers X86Control.rbp - 8) = expected ⟨12, by decide⟩)
    (frame : X86Control.readWord s.memory (s.registers X86Control.rbp) = callerFrame)
    (returnAddress : X86Control.readWord s.memory (s.registers X86Control.rbp + 8) = callerPC)
    (loadFetched : X86Load.ProgramFetched (loads X86Control.rbp (emittedSlots used localBytes realigned)) s)
    (exitFetched : X86Control.ProgramFetched (ExitJIT.epilogue (fun _ => false) false)
      (X86Load.restore X86Control.rbp (emittedSlots used localBytes realigned) s)) :
    ∃ final, Execution X86Load.Step s [(s.registers X86Control.rax).toNat] final ∧
      final.pc = callerPC ∧ final.registers X86Control.rsp = s.registers X86Control.rbp + 16 ∧
      final.registers X86Control.rbp = callerFrame ∧ final.registers X86Control.rax = s.registers X86Control.rax ∧
      final.memory = s.memory ∧ final.flags = s.flags ∧
      ∀ target, target ∈ (emittedSlots used localBytes realigned).map Prod.fst → final.registers target = expected target := by
  have savedAll := slots_saved used realigned localBytes s.memory (s.registers X86Control.rbp) expected bounded saved savedR12
  rw [emitted_slots_eq used localBytes realigned bounded] at savedAll loadFetched exitFetched ⊢
  exact native_frame_execution used (calleeDisplacements used (if realigned then 8 else localBytes)) realigned
    s expected callerFrame callerPC savedAll frame returnAddress loadFetched exitFetched

/-- CALL and the ordinary header alter only RSP/RBP. This gives initial
callee-save bits from the actual prefix, not a post-body register oracle. -/
theorem call_frame_callee_registers (physical : NativeCells.Machine) (cpu : Nat) (caller : X86Immediate.Machine)
    (offset : BitVec 32) (saved ret : NativeCells.Cell) (register : Fin 11)
    (lower : 6 ≤ register.val) (upper : register.val < 10) :
    (X86Store.callFrame physical cpu caller offset saved ret).2.registers (ImmediateJIT.registerMap register) =
      caller.registers (ImmediateJIT.registerMap register) := by
  have domain : ∀ r : Fin 11, 6 ≤ r.val → r.val < 10 → ImmediateJIT.registerMap r ≠ X86Control.rbp := by decide
  have notFrame := domain register lower upper
  have notStack := ImmediateJIT.register_map_not_rsp register
  have header := congrArg (fun registers => registers (ImmediateJIT.registerMap register))
    (X86Store.frame_header_effects (X86Store.callIssue physical cpu caller offset ret).1 cpu
      (X86Store.callIssue physical cpu caller offset ret).2 saved).2.1
  simpa [X86Store.callFrame, put, notFrame, notStack, X86Store.callIssue, X86Store.view] using header

/-- All masks use the existing compact calleeSlots order. Actual STOREs,
arbitrary fetched field/TSO body interleavings and actual restore LOADs derive
ALL four callee-register values. Unselected registers are framed from actual
body destinations; no desired post-body four-register equality is supplied.
This is the ordinary incoming-RBP save area, without the realignment prefix. -/
theorem physical_callee_execution (used : Fin 4 → Bool)
    (displacements : Fin (callees used).length → Displacement)
    (cells : Slot → NativeCells.Cell) (cpu : Nat) (initial after : X86Program.State)
    (bodyProgram remaining : List X86Program.Instruction) {trace}
    (consistent : ∀ one ∈ calleeSlots used displacements, ∀ two ∈ calleeSlots used displacements,
      cells one = cells two → initial.2.registers one.1 = initial.2.registers two.1)
    (resolved : ∀ slot ∈ calleeSlots used displacements,
      initial.2.registers X86Control.rbp + slot.2.value = NativeCells.address (cells slot))
    (safe : NativeCells.OtherProtected (X86Saved.region (calleeSlots used displacements) cells) cpu initial.1)
    (saveImage : X86Program.Image cpu (X86Saved.stores X86Control.rbp (calleeSlots used displacements) cells) initial)
    (saveFits : X86Program.Fits (X86Saved.stores X86Control.rbp (calleeSlots used displacements) cells) initial.2.pc)
    (saveSeparate : X86Program.Separated initial.2.pc (X86Saved.stores X86Control.rbp (calleeSlots used displacements) cells))
    (bodyReady : X86Program.Ready id cpu
      (bodyProgram, X86Program.run cpu (X86Saved.stores X86Control.rbp (calleeSlots used displacements) cells) initial))
    (body : Execution (X86Program.InterleavedStep id cpu)
      (bodyProgram, X86Program.run cpu (X86Saved.stores X86Control.rbp (calleeSlots used displacements) cells) initial)
      trace (remaining, after))
    (writers : ∀ event ∈ trace, ConcurrentFields.Written
      (NativeCells.Away (X86Saved.region (calleeSlots used displacements) cells)) (some (NativeCells.logicalEvent event)))
    (frameUntouched : ∀ instruction ∈ bodyProgram, X86Saved.Unwritten X86Control.rbp instruction)
    (unusedUntouched : ∀ register : Fin 11, 6 ≤ register.val → register.val < 10 →
      ImmediateJIT.registerMap register ∉ callees used →
      ∀ instruction ∈ bodyProgram, X86Saved.Unwritten (ImmediateJIT.registerMap register) instruction)
    (restoreImage : X86Program.Image cpu (X86Saved.loads X86Control.rbp (calleeSlots used displacements) cells) after)
    (restoreFits : X86Program.Fits (X86Saved.loads X86Control.rbp (calleeSlots used displacements) cells) after.2.pc)
    (restoreSeparate : X86Program.Separated after.2.pc (X86Saved.loads X86Control.rbp (calleeSlots used displacements) cells)) :
    let saves := X86Saved.stores X86Control.rbp (calleeSlots used displacements) cells
    let restores := X86Saved.loads X86Control.rbp (calleeSlots used displacements) cells
    let final := X86Program.run cpu restores after
    Execution (X86Store.Step cpu) initial
      (X86Program.trace cpu saves initial ++ trace ++ X86Program.trace cpu restores after) final ∧
      final.1 = after.1 ∧ final.2.registers X86Control.rbp = initial.2.registers X86Control.rbp ∧
      (∀ register : Fin 11, 6 ≤ register.val → register.val < 10 →
        final.2.registers (ImmediateJIT.registerMap register) = initial.2.registers (ImmediateJIT.registerMap register)) ∧
      (∀ other, other ∉ callees used → final.2.registers other = after.2.registers other) ∧
      final.2.flags = after.2.flags ∧ final.2.pc = after.2.pc + BitVec.ofNat 64 (X86Program.bytes restores).length := by
  have notFrame : X86Control.rbp ∉ (calleeSlots used displacements).map Prod.fst := by
    rw [callee_slot_targets]
    intro member
    exact (callee_domain used X86Control.rbp member).1 rfl
  have frame := (X86Saved.interleaved_unwritten_execution id cpu body X86Control.rbp frameUntouched).2
  have savedRegisters := X86Saved.stores_registers cpu X86Control.rbp (calleeSlots used displacements) cells initial
  have frameSame : after.2.registers X86Control.rbp = initial.2.registers X86Control.rbp :=
    frame.trans (congrArg (fun registers => registers X86Control.rbp) savedRegisters)
  have actualBody := (X86Program.interleaved_execution bodyReady body).2
  have restore := X86Saved.physical_restore cpu X86Control.rbp (calleeSlots used displacements) cells initial after
    notFrame consistent resolved safe (X86Store.memory_execution actualBody) writers frameSame saveImage saveFits saveSeparate
    restoreImage restoreFits restoreSeparate
  refine ⟨(restore.1.append actualBody).append restore.2.1, restore.2.2.1, restore.2.2.2.1, ?_, ?_,
    X86Program.program_flags cpu _ after, X86Program.program_pc cpu _ after⟩
  · intro register lower upper
    by_cases selected : ImmediateJIT.registerMap register ∈ callees used
    · exact restore.2.2.2.2.1 _ (by rw [callee_slot_targets]; exact selected)
    · have unchanged := (X86Saved.interleaved_unwritten_execution id cpu body (ImmediateJIT.registerMap register)
        (unusedUntouched register lower upper selected)).2
      exact (restore.2.2.2.2.2 _ (by rw [callee_slot_targets]; exact selected)).trans
        (unchanged.trans (congrArg (fun registers => registers (ImmediateJIT.registerMap register)) savedRegisters))
  · intro other outside
    exact restore.2.2.2.2.2 other (by rw [callee_slot_targets]; exact outside)

/-- Callee saves and restores across the SAME scheduled all-CPU body, including
context migrations. The actual original issuing-CPU fence publishes the save
words; the destination follows the context trace, never the issuing FIFO.
RBP and unselected callee registers derive from initial instruction targets. -/
theorem scheduled_callee_execution {Source : Type} (lower : Source → X86Program.Instruction)
    (used : Fin 4 → Bool) (displacements : Fin (callees used).length → Displacement)
    (cells : Slot → NativeCells.Cell) (owner reader : Nat) (initial : X86Program.State)
    (background : X86Program.Global Source) (program : List Source) {middle published after trace suffix}
    (arrived : reader = X86Program.destination suffix (X86Program.destination trace owner))
    (consistent : ∀ one ∈ calleeSlots used displacements, ∀ two ∈ calleeSlots used displacements,
      cells one = cells two → initial.2.registers one.1 = initial.2.registers two.1)
    (resolved : ∀ slot ∈ calleeSlots used displacements,
      initial.2.registers X86Control.rbp + slot.2.value = NativeCells.address (cells slot))
    (safe : NativeCells.OtherProtected (X86Saved.region (calleeSlots used displacements) cells) owner initial.1)
    (saveImage : X86Program.Image owner (X86Saved.stores X86Control.rbp (calleeSlots used displacements) cells) initial)
    (saveFits : X86Program.Fits (X86Saved.stores X86Control.rbp (calleeSlots used displacements) cells) initial.2.pc)
    (saveSeparate : X86Program.Separated initial.2.pc (X86Saved.stores X86Control.rbp (calleeSlots used displacements) cells))
    (bodyReady : X86Program.GlobalReady lower (X86Program.replaceContext background owner program
      (X86Program.run owner (X86Saved.stores X86Control.rbp (calleeSlots used displacements) cells) initial)))
    (body : Execution (X86Program.ScheduledStep lower) (X86Program.replaceContext background owner program
      (X86Program.run owner (X86Saved.stores X86Control.rbp (calleeSlots used displacements) cells) initial)) trace middle)
    (fence : X86TSO.Step middle.memory (some (.fence owner)) published)
    (later : Execution (X86Program.ScheduledStep lower) {middle with memory := published} suffix after)
    (writers : ∀ event ∈ X86Program.scheduledMemoryTrace trace ++ X86Program.scheduledMemoryTrace suffix,
      ConcurrentFields.Written (NativeCells.Away (X86Saved.region (calleeSlots used displacements) cells))
        (some (NativeCells.logicalEvent event)))
    (frameUntouched : ∀ instruction ∈ program, X86Saved.Unwritten X86Control.rbp (lower instruction))
    (unusedUntouched : ∀ register : Fin 11, 6 ≤ register.val → register.val < 10 →
      ImmediateJIT.registerMap register ∉ callees used →
      ∀ instruction ∈ program, X86Saved.Unwritten (ImmediateJIT.registerMap register) (lower instruction))
    (restoreImage : X86Program.Image reader (X86Saved.loads X86Control.rbp (calleeSlots used displacements) cells)
      (after.memory, (after.contexts reader).2))
    (restoreFits : X86Program.Fits (X86Saved.loads X86Control.rbp (calleeSlots used displacements) cells) (after.contexts reader).2.pc)
    (restoreSeparate : X86Program.Separated (after.contexts reader).2.pc (X86Saved.loads X86Control.rbp (calleeSlots used displacements) cells)) :
    let saves := X86Saved.stores X86Control.rbp (calleeSlots used displacements) cells
    let restores := X86Saved.loads X86Control.rbp (calleeSlots used displacements) cells
    let final := X86Program.run reader restores (after.memory, (after.contexts reader).2)
    NativeCells.Protected (X86Saved.region (calleeSlots used displacements) cells) after.memory ∧
      Execution (X86Store.Step owner) initial (X86Program.trace owner saves initial) (X86Program.run owner saves initial) ∧
      Execution (X86Store.Step reader) (after.memory, (after.contexts reader).2)
        (X86Program.trace reader restores (after.memory, (after.contexts reader).2)) final ∧
      final.1 = after.memory ∧ final.2.registers X86Control.rbp = initial.2.registers X86Control.rbp ∧
      (∀ register : Fin 11, 6 ≤ register.val → register.val < 10 →
        final.2.registers (ImmediateJIT.registerMap register) = initial.2.registers (ImmediateJIT.registerMap register)) ∧
      (∀ other, other ∉ callees used → final.2.registers other = (after.contexts reader).2.registers other) ∧
      final.2.flags = (after.contexts reader).2.flags ∧
      final.2.pc = (after.contexts reader).2.pc + BitVec.ofNat 64 (X86Program.bytes restores).length := by
  let slots := calleeSlots used displacements
  let saves := X86Saved.stores X86Control.rbp slots cells
  let entered := X86Program.replaceContext background owner program (X86Program.run owner saves initial)
  have bodyFinalReady := (X86Program.scheduled_execution bodyReady body).1
  have fenceStep : X86Program.ScheduledStep lower middle (some (.memory (.fence owner))) {middle with memory := published} :=
    .data (.environment middle published _ fence (by trivial))
  have laterReady := (X86Program.scheduled_step bodyFinalReady fenceStep).1
  have transported (register : Register) (untouched : ∀ instruction ∈ program, X86Saved.Unwritten register (lower instruction)) :
      (after.contexts reader).2.registers register = initial.2.registers register := by
    have entryUntouched : ∀ instruction ∈ (entered.contexts owner).1, X86Saved.Unwritten register (lower instruction) := by
      simpa only [entered, X86Program.replace_context] using untouched
    have first := X86Saved.scheduled_unwritten_execution lower owner bodyReady body register entryUntouched
    have last := X86Saved.scheduled_unwritten_execution lower (X86Program.destination trace owner) laterReady later register first.1
    rw [arrived]
    exact last.2.trans (first.2.trans
      (by simpa only [entered, X86Program.replace_context] using
        congrArg (fun registers => registers register) (X86Saved.stores_registers owner X86Control.rbp slots cells initial)))
  have notFrame : X86Control.rbp ∉ slots.map Prod.fst := by
    rw [callee_slot_targets]
    intro member
    exact (callee_domain used X86Control.rbp member).1 rfl
  have restore := X86Saved.published_restore owner reader X86Control.rbp slots cells initial
    (after.memory, (after.contexts reader).2) notFrame consistent resolved safe
    (X86Program.scheduled_memory_execution bodyReady body)
    (fun event member => writers event (List.mem_append_left _ member)) fence
    (X86Program.scheduled_memory_execution laterReady later)
    (fun event member => writers event (List.mem_append_right _ member))
    (transported X86Control.rbp frameUntouched) saveImage saveFits saveSeparate restoreImage restoreFits restoreSeparate
  refine ⟨restore.1, restore.2.1, restore.2.2.1, restore.2.2.2.1, restore.2.2.2.2.1, ?_, ?_,
    X86Program.program_flags reader _ _, X86Program.program_pc reader _ _⟩
  · intro register lowerBound upperBound
    by_cases selected : ImmediateJIT.registerMap register ∈ callees used
    · exact restore.2.2.2.2.2.1 _ (by rw [callee_slot_targets]; exact selected)
    · exact (restore.2.2.2.2.2.2 _ (by rw [callee_slot_targets]; exact selected)).trans
        (transported (ImmediateJIT.registerMap register) (unusedUntouched register lowerBound upperBound selected))
  · intro other outside
    exact restore.2.2.2.2.2.2 other (by rw [callee_slot_targets]; exact outside)

end Replacement.EBPFOS.NativeFrameJIT
