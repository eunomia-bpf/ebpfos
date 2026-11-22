import Core.X86Program

namespace Replacement.X86Saved
open X86Immediate

/-- Physical address annotations for the EXISTING base/displacement slots.
Both lists run through X86Program.run and its original fetched-step proof. -/
def stores (frame : Register) (slots : List X86Load.Slot) (cells : X86Load.Slot → NativeCells.Cell) :
    List X86Program.Instruction :=
  slots.map (fun slot => .store ⟨slot.1, frame, slot.2⟩ (cells slot))

def loads (frame : Register) (slots : List X86Load.Slot) (cells : X86Load.Slot → NativeCells.Cell) :
    List X86Program.Instruction :=
  slots.map (fun slot => .load ⟨slot.1, frame, slot.2⟩ (cells slot))

def region (slots : List X86Load.Slot) (cells : X86Load.Slot → NativeCells.Cell) : NativeCells.Cell → Prop :=
  fun cell => ∃ slot ∈ slots, cells slot = cell

theorem stores_registers (cpu : Nat) (frame : Register) (slots : List X86Load.Slot)
    (cells : X86Load.Slot → NativeCells.Cell) (s : X86Program.State) :
    (X86Program.run cpu (stores frame slots cells) s).2.registers = s.2.registers := by
  induction slots generalizing s with
  | nil => rfl
  | cons slot rest ih => exact ih (X86Program.next cpu (.store ⟨slot.1, frame, slot.2⟩ (cells slot)) s)

theorem stores_view (cpu : Nat) (frame : Register) (slots : List X86Load.Slot)
    (cells : X86Load.Slot → NativeCells.Cell) (s : X86Program.State)
    (current : X86Store.view s.1 cpu s.2 = s.2) :
    X86Store.view (X86Program.run cpu (stores frame slots cells) s).1 cpu
      (X86Program.run cpu (stores frame slots cells) s).2 = (X86Program.run cpu (stores frame slots cells) s).2 := by
  induction slots generalizing s with
  | nil => exact current
  | cons slot rest ih => exact ih _ (X86Program.next_view cpu (.store ⟨slot.1, frame, slot.2⟩ (cells slot)) s)

theorem stores_resolved (cpu : Nat) (frame : Register) (slots : List X86Load.Slot)
    (cells : X86Load.Slot → NativeCells.Cell) (s : X86Program.State)
    (resolved : ∀ slot ∈ slots, s.2.registers frame + slot.2.value = NativeCells.address (cells slot)) :
    X86Program.Resolved cpu (stores frame slots cells) s := by
  induction slots generalizing s with
  | nil => trivial
  | cons slot rest ih => exact ⟨resolved slot (by simp), ih _ (fun item member => resolved item (by simp [member]))⟩

theorem stores_read_away (cpu : Nat) (frame : Register) (slots : List X86Load.Slot)
    (cells : X86Load.Slot → NativeCells.Cell) (s : X86Program.State) (target : NativeCells.Cell)
    (outside : ∀ slot ∈ slots, cells slot ≠ target) :
    X86TSO.read (X86Program.run cpu (stores frame slots cells) s).1 cpu target = X86TSO.read s.1 cpu target := by
  induction slots generalizing s with
  | nil => rfl
  | cons slot rest ih =>
    exact (ih _ (fun item member => outside item (by simp [member]))).trans
      (X86TSO.read_enqueue_away s.1 cpu cpu (cells slot, s.2.registers slot.1) target (outside slot (by simp)))

/-- Aliasing save slots are allowed when their saved values agree. This is
address/value proof evidence, not a newly installed uniqueness test. -/
theorem stores_saved (cpu : Nat) (frame : Register) (slots : List X86Load.Slot)
    (cells : X86Load.Slot → NativeCells.Cell) (s : X86Program.State)
    (consistent : ∀ one ∈ slots, ∀ two ∈ slots, cells one = cells two → s.2.registers one.1 = s.2.registers two.1) :
    ∀ slot ∈ slots, X86TSO.read (X86Program.run cpu (stores frame slots cells) s).1 cpu (cells slot) = s.2.registers slot.1 := by
  induction slots generalizing s with
  | nil => intro slot member; cases member
  | cons head rest ih =>
    let next := X86Program.next cpu (.store ⟨head.1, frame, head.2⟩ (cells head)) s
    have tail := ih next (fun one first two second equal => consistent one (by simp [first]) two (by simp [second]) equal)
    intro slot member
    rcases List.mem_cons.mp member with equal | later
    · subst slot
      by_cases alias : ∃ item ∈ rest, cells item = cells head
      · obtain ⟨item, present, same⟩ := alias
        have read := tail item present
        rw [same] at read
        exact read.trans (consistent item (by simp [present]) head (by simp) same)
      · have away : ∀ item ∈ rest, cells item ≠ cells head := by
          intro item present equal
          exact alias ⟨item, present, equal⟩
        exact (stores_read_away cpu frame rest cells next (cells head) away).trans (X86TSO.read_enqueue_same s.1 cpu (cells head) _)
    · exact tail slot later

theorem stores_other_protected (cpu : Nat) (frame : Register) (slots : List X86Load.Slot)
    (cells : X86Load.Slot → NativeCells.Cell) (s : X86Program.State) (regionCells : NativeCells.Cell → Prop)
    (safe : NativeCells.OtherProtected regionCells cpu s.1) :
    NativeCells.OtherProtected regionCells cpu (X86Program.run cpu (stores frame slots cells) s).1 := by
  induction slots generalizing s with
  | nil => exact safe
  | cons slot rest ih =>
    exact ih _ (NativeCells.other_protected_enqueue regionCells cpu cpu s.1 (cells slot, s.2.registers slot.1) safe (Or.inl rfl))

/-- This equality reuses the old snapshot LOAD interpreter only after
refreshing its memory from the SAME physical FIFO. No snapshot writer is used. -/
theorem loads_view (cpu : Nat) (frame : Register) (slots : List X86Load.Slot)
    (cells : X86Load.Slot → NativeCells.Cell) (s : X86Program.State) :
    (X86Program.run cpu (loads frame slots cells) s).1 = s.1 ∧
      X86Store.view (X86Program.run cpu (loads frame slots cells) s).1 cpu
        (X86Program.run cpu (loads frame slots cells) s).2 =
      X86Load.restore frame slots (X86Store.view s.1 cpu s.2) := by
  induction slots generalizing s with
  | nil => exact ⟨rfl, rfl⟩
  | cons slot rest ih => exact ih (X86Program.next cpu (.load ⟨slot.1, frame, slot.2⟩ (cells slot)) s)

theorem loads_saved (cpu : Nat) (frame : Register) (slots : List X86Load.Slot)
    (cells : X86Load.Slot → NativeCells.Cell) (s : X86Program.State) (expected : Register → Word)
    (resolved : ∀ slot ∈ slots, s.2.registers frame + slot.2.value = NativeCells.address (cells slot))
    (saved : ∀ slot ∈ slots, X86TSO.read s.1 cpu (cells slot) = expected slot.1) :
    X86Load.Saved (NativeCells.cpuBytes s.1 cpu) (s.2.registers frame) expected slots := by
  intro slot member
  rw [resolved slot member, NativeCells.forwarded_bytes, saved slot member]

theorem loads_resolved (cpu : Nat) (frame : Register) (slots : List X86Load.Slot)
    (cells : X86Load.Slot → NativeCells.Cell) (s : X86Program.State)
    (notFrame : frame ∉ slots.map Prod.fst)
    (resolved : ∀ slot ∈ slots, s.2.registers frame + slot.2.value = NativeCells.address (cells slot)) :
    X86Program.Resolved cpu (loads frame slots cells) s := by
  induction slots generalizing s with
  | nil => trivial
  | cons slot rest ih =>
    have different : frame ≠ slot.1 := fun equal => notFrame (by simp [equal])
    refine ⟨resolved slot (by simp), ih _ (fun member => notFrame (by simp [member])) ?_⟩
    intro item member
    change (put s.2.registers slot.1 _) frame + item.2.value = _
    simp only [put, if_neg different]
    exact resolved item (by simp [member])

theorem loads_registers (cpu : Nat) (frame : Register) (slots : List X86Load.Slot)
    (cells : X86Load.Slot → NativeCells.Cell) (s : X86Program.State) (expected : Register → Word)
    (notFrame : frame ∉ slots.map Prod.fst)
    (resolved : ∀ slot ∈ slots, s.2.registers frame + slot.2.value = NativeCells.address (cells slot))
    (saved : ∀ slot ∈ slots, X86TSO.read s.1 cpu (cells slot) = expected slot.1) :
    (X86Program.run cpu (loads frame slots cells) s).2.registers frame = s.2.registers frame ∧
      (∀ target, target ∈ slots.map Prod.fst → (X86Program.run cpu (loads frame slots cells) s).2.registers target = expected target) ∧
      (∀ other, other ∉ slots.map Prod.fst → (X86Program.run cpu (loads frame slots cells) s).2.registers other = s.2.registers other) := by
  have physical := loads_view cpu frame slots cells s
  have same := congrArg X86Immediate.Machine.registers physical.2
  rw [show (X86Store.view (X86Program.run cpu (loads frame slots cells) s).1 cpu
      (X86Program.run cpu (loads frame slots cells) s).2).registers = (X86Program.run cpu (loads frame slots cells) s).2.registers from rfl] at same
  rw [same]
  exact X86Load.restore_registers frame slots (X86Store.view s.1 cpu s.2) expected notFrame
    (loads_saved cpu frame slots cells s expected resolved saved)

/-- All initial slot values are established by actual owner stores. An
arbitrary original physical body retains them, including other CPU events
and owner flushes. Empty queues or sequential consistency are not required. -/
theorem body_saved (cpu : Nat) (frame : Register) (slots : List X86Load.Slot)
    (cells : X86Load.Slot → NativeCells.Cell) (s : X86Program.State) {after trace}
    (consistent : ∀ one ∈ slots, ∀ two ∈ slots, cells one = cells two → s.2.registers one.1 = s.2.registers two.1)
    (safe : NativeCells.OtherProtected (region slots cells) cpu s.1)
    (actual : Execution X86TSO.Step (X86Program.run cpu (stores frame slots cells) s).1 trace after)
    (writers : ∀ event ∈ trace, ConcurrentFields.Written (NativeCells.Away (region slots cells)) (some (NativeCells.logicalEvent event))) :
    NativeCells.OtherProtected (region slots cells) cpu after ∧
      ∀ slot ∈ slots, X86TSO.read after cpu (cells slot) = s.2.registers slot.1 := by
  have initial := stores_other_protected cpu frame slots cells s (region slots cells) safe
  have established := stores_saved cpu frame slots cells s consistent
  have history := NativeCells.other_protected_execution (region slots cells) cpu actual initial writers
  exact ⟨history.1, fun slot member => (history.2 _ ⟨slot, member, rfl⟩).trans (established slot member)⟩

theorem body_saved_run (cpu : Nat) (frame : Register) (slots : List X86Load.Slot)
    (cells : X86Load.Slot → NativeCells.Cell) (s : X86Program.State)
    (states : Nat → NativeCells.Machine) (labels : Nat → Option (X86TSO.Event NativeCells.Cell Word))
    (start : states 0 = (X86Program.run cpu (stores frame slots cells) s).1)
    (actual : Run (RuleTSO.WithIdle X86TSO.Step) states labels)
    (consistent : ∀ one ∈ slots, ∀ two ∈ slots, cells one = cells two → s.2.registers one.1 = s.2.registers two.1)
    (safe : NativeCells.OtherProtected (region slots cells) cpu s.1)
    (writers : ∀ turn, ConcurrentFields.Written (NativeCells.Away (region slots cells)) ((labels turn).map NativeCells.logicalEvent)) :
    ∀ turn, NativeCells.OtherProtected (region slots cells) cpu (states turn) ∧
      ∀ slot ∈ slots, X86TSO.read (states turn) cpu (cells slot) = s.2.registers slot.1 := by
  have initial := stores_other_protected cpu frame slots cells s (region slots cells) safe
  have formed : NativeCells.OtherProtected (region slots cells) cpu (states 0) := by simpa only [start] using initial
  have established := stores_saved cpu frame slots cells s consistent
  have history := NativeCells.other_protected_idle_run (region slots cells) cpu states labels actual formed writers
  intro turn
  refine ⟨(history turn).1, ?_⟩
  intro slot member
  rw [(history turn).2 _ ⟨slot, member, rfl⟩, start]
  exact established slot member

/-- This describes instruction destinations, not desired post-state bits.
STORE has no register destination; LOAD may overwrite only its real target. -/
def Unwritten (register : Register) : X86Program.Instruction → Prop
  | .store _ _ => True
  | .load instruction _ => register ≠ instruction.target

theorem next_unwritten (cpu : Nat) (instruction : X86Program.Instruction) (s : X86Program.State) (register : Register)
    (untouched : Unwritten register instruction) :
    (X86Program.next cpu instruction s).2.registers register = s.2.registers register := by
  cases instruction with
  | store => rfl
  | load native cell => exact (X86Load.execute_effects (X86Store.view s.1 cpu s.2) native _).2.2.2.2 register untouched

theorem interleaved_unwritten_step {Source : Type} (lower : Source → X86Program.Instruction) (cpu : Nat)
    {before after event} (actual : X86Program.InterleavedStep lower cpu before event after) (register : Register)
    (untouched : ∀ instruction ∈ before.1, Unwritten register (lower instruction)) :
    (∀ instruction ∈ after.1, Unwritten register (lower instruction)) ∧
      after.2.2.registers register = before.2.2.registers register := by
  cases actual with
  | instruction instruction rest s resolved =>
    exact ⟨fun item member => untouched item (by simp [member]), next_unwritten cpu _ s register (untouched instruction (by simp))⟩
  | environment => exact ⟨untouched, rfl⟩

theorem interleaved_unwritten_execution {Source : Type} (lower : Source → X86Program.Instruction) (cpu : Nat)
    {before after trace} (actual : Execution (X86Program.InterleavedStep lower cpu) before trace after) (register : Register)
    (untouched : ∀ instruction ∈ before.1, Unwritten register (lower instruction)) :
    (∀ instruction ∈ after.1, Unwritten register (lower instruction)) ∧
      after.2.2.registers register = before.2.2.registers register := by
  induction actual with
  | nil => exact ⟨untouched, rfl⟩
  | cons first rest ih =>
    have next := interleaved_unwritten_step lower cpu first register untouched
    have tail := ih next.1
    exact ⟨tail.1, tail.2.trans next.2⟩

theorem interleaved_unwritten_run {Source : Type} (lower : Source → X86Program.Instruction) (cpu : Nat)
    (states : Nat → List Source × X86Program.State) (labels : Nat → Option (X86TSO.Event NativeCells.Cell Word))
    (actual : Run (X86Program.InterleavedStep lower cpu) states labels) (register : Register)
    (untouched : ∀ instruction ∈ (states 0).1, Unwritten register (lower instruction)) :
    ∀ turn, (∀ instruction ∈ (states turn).1, Unwritten register (lower instruction)) ∧
      (states turn).2.2.registers register = (states 0).2.2.registers register := by
  intro turn
  induction turn with
  | zero => exact ⟨untouched, rfl⟩
  | succ turn ih =>
    have next := interleaved_unwritten_step lower cpu (actual turn) register ih.1
    exact ⟨next.1, next.2.trans ih.2⟩

/-- The register follows its actual control context through migrations; the
physical save-slot FIFO stays attached to its original issuing CPU. -/
theorem scheduled_unwritten_step {Source : Type} (lower : Source → X86Program.Instruction) (cpu : Nat)
    {before after event} (ready : X86Program.GlobalReady lower before)
    (actual : X86Program.ScheduledStep lower before event after) (register : Register)
    (untouched : ∀ instruction ∈ (before.contexts cpu).1, Unwritten register (lower instruction)) :
    (∀ instruction ∈ (after.contexts (X86Program.contextCPU event cpu)).1, Unwritten register (lower instruction)) ∧
      (after.contexts (X86Program.contextCPU event cpu)).2.registers register = (before.contexts cpu).2.registers register := by
  cases actual with
  | data first =>
    rename_i event
    have kept := interleaved_unwritten_step lower cpu (X86Program.global_project_step ready first cpu) register untouched
    cases event <;> exact kept
  | migration one two =>
    simp only [X86Program.contextCPU, X86Program.migrate, ThreadScheduling.swap_twice]
    exact ⟨untouched, trivial⟩

theorem scheduled_unwritten_execution {Source : Type} (lower : Source → X86Program.Instruction) (cpu : Nat)
    {before after trace} (ready : X86Program.GlobalReady lower before)
    (actual : Execution (X86Program.ScheduledStep lower) before trace after) (register : Register)
    (untouched : ∀ instruction ∈ (before.contexts cpu).1, Unwritten register (lower instruction)) :
    (∀ instruction ∈ (after.contexts (X86Program.destination trace cpu)).1, Unwritten register (lower instruction)) ∧
      (after.contexts (X86Program.destination trace cpu)).2.registers register = (before.contexts cpu).2.registers register := by
  induction actual generalizing cpu with
  | nil => exact ⟨untouched, rfl⟩
  | cons first rest ih =>
    have kept := scheduled_unwritten_step lower cpu ready first register untouched
    have tail := ih (X86Program.contextCPU _ cpu) (X86Program.scheduled_step ready first).1 kept.1
    rw [X86Program.destination_label]
    exact ⟨tail.1, tail.2.trans kept.2⟩

/-- Both instruction lists are actual fetched original physical steps. Saved
values at restore entry are DERIVED from stores/body, not a Saved-word oracle.
Images and actual aligned slot meaning remain named compiler/frame evidence. -/
theorem physical_restore (cpu : Nat) (frame : Register) (slots : List X86Load.Slot)
    (cells : X86Load.Slot → NativeCells.Cell) (s after : X86Program.State) {trace}
    (notFrame : frame ∉ slots.map Prod.fst)
    (consistent : ∀ one ∈ slots, ∀ two ∈ slots, cells one = cells two → s.2.registers one.1 = s.2.registers two.1)
    (resolved : ∀ slot ∈ slots, s.2.registers frame + slot.2.value = NativeCells.address (cells slot))
    (safe : NativeCells.OtherProtected (region slots cells) cpu s.1)
    (body : Execution X86TSO.Step (X86Program.run cpu (stores frame slots cells) s).1 trace after.1)
    (writers : ∀ event ∈ trace, ConcurrentFields.Written (NativeCells.Away (region slots cells)) (some (NativeCells.logicalEvent event)))
    (frameSame : after.2.registers frame = s.2.registers frame)
    (saveImage : X86Program.Image cpu (stores frame slots cells) s)
    (saveFits : X86Program.Fits (stores frame slots cells) s.2.pc)
    (saveSeparate : X86Program.Separated s.2.pc (stores frame slots cells))
    (restoreImage : X86Program.Image cpu (loads frame slots cells) after)
    (restoreFits : X86Program.Fits (loads frame slots cells) after.2.pc)
    (restoreSeparate : X86Program.Separated after.2.pc (loads frame slots cells)) :
    let final := X86Program.run cpu (loads frame slots cells) after
    Execution (X86Store.Step cpu) s (X86Program.trace cpu (stores frame slots cells) s)
      (X86Program.run cpu (stores frame slots cells) s) ∧
      Execution (X86Store.Step cpu) after (X86Program.trace cpu (loads frame slots cells) after) final ∧
      final.1 = after.1 ∧ final.2.registers frame = s.2.registers frame ∧
      (∀ target, target ∈ slots.map Prod.fst → final.2.registers target = s.2.registers target) ∧
      (∀ other, other ∉ slots.map Prod.fst → final.2.registers other = after.2.registers other) := by
  have held := body_saved cpu frame slots cells s consistent safe body writers
  have actualSlots : ∀ slot ∈ slots, after.2.registers frame + slot.2.value = NativeCells.address (cells slot) := by
    intro slot member
    rw [frameSame]
    exact resolved slot member
  have registers := loads_registers cpu frame slots cells after s.2.registers notFrame actualSlots held.2
  exact ⟨X86Program.program_execution cpu _ s saveImage saveFits saveSeparate (stores_resolved cpu frame slots cells s resolved),
    X86Program.program_execution cpu _ after restoreImage restoreFits restoreSeparate (loads_resolved cpu frame slots cells after notFrame actualSlots),
    (loads_view cpu frame slots cells after).1, registers.1.trans frameSame, registers.2.1, registers.2.2⟩

/-- Actual owner publication exposes every established save slot to every
reader, even after migrations in the projected physical history. The fence
is supplied as an original event, never inserted by this theorem. -/
theorem published_saved (owner : Nat) (frame : Register) (slots : List X86Load.Slot)
    (cells : X86Load.Slot → NativeCells.Cell) (s : X86Program.State) {after trace published final suffix}
    (consistent : ∀ one ∈ slots, ∀ two ∈ slots, cells one = cells two → s.2.registers one.1 = s.2.registers two.1)
    (safe : NativeCells.OtherProtected (region slots cells) owner s.1)
    (body : Execution X86TSO.Step (X86Program.run owner (stores frame slots cells) s).1 trace after)
    (writers : ∀ event ∈ trace, ConcurrentFields.Written (NativeCells.Away (region slots cells)) (some (NativeCells.logicalEvent event)))
    (fence : X86TSO.Step after (some (.fence owner)) published)
    (later : Execution X86TSO.Step published suffix final)
    (laterWriters : ∀ event ∈ suffix, ConcurrentFields.Written (NativeCells.Away (region slots cells)) (some (NativeCells.logicalEvent event))) :
    NativeCells.Protected (region slots cells) final ∧
      ∀ slot ∈ slots, ∀ reader, X86TSO.read final reader (cells slot) = s.2.registers slot.1 := by
  have held := body_saved owner frame slots cells s consistent safe body writers
  have exposed := NativeCells.other_protected_fence (region slots cells) owner held.1 fence
  have stable := NativeCells.protected_execution (region slots cells) later exposed.1 laterWriters
  refine ⟨stable.1, ?_⟩
  intro slot member reader
  have inside : region slots cells (cells slot) := ⟨slot, member, rfl⟩
  rw [NativeCells.protected_read _ final reader _ stable.1 inside, stable.2 _ inside]
  have visible := exposed.2 _ inside reader
  rw [NativeCells.protected_read _ published reader _ exposed.1 inside] at visible
  exact visible.trans (held.2 slot member)

/-- Same actual owner STORE prefix and original physical body/publication,
followed by fetched LOADs on an arbitrary destination CPU. Only initial slot
meanings, actual histories and the destination frame binding are supplied. -/
theorem published_restore (owner destination : Nat) (frame : Register) (slots : List X86Load.Slot)
    (cells : X86Load.Slot → NativeCells.Cell) (s restored : X86Program.State) {after trace published suffix}
    (notFrame : frame ∉ slots.map Prod.fst)
    (consistent : ∀ one ∈ slots, ∀ two ∈ slots, cells one = cells two → s.2.registers one.1 = s.2.registers two.1)
    (resolved : ∀ slot ∈ slots, s.2.registers frame + slot.2.value = NativeCells.address (cells slot))
    (safe : NativeCells.OtherProtected (region slots cells) owner s.1)
    (body : Execution X86TSO.Step (X86Program.run owner (stores frame slots cells) s).1 trace after)
    (writers : ∀ event ∈ trace, ConcurrentFields.Written (NativeCells.Away (region slots cells)) (some (NativeCells.logicalEvent event)))
    (fence : X86TSO.Step after (some (.fence owner)) published)
    (later : Execution X86TSO.Step published suffix restored.1)
    (laterWriters : ∀ event ∈ suffix, ConcurrentFields.Written (NativeCells.Away (region slots cells)) (some (NativeCells.logicalEvent event)))
    (frameSame : restored.2.registers frame = s.2.registers frame)
    (saveImage : X86Program.Image owner (stores frame slots cells) s)
    (saveFits : X86Program.Fits (stores frame slots cells) s.2.pc)
    (saveSeparate : X86Program.Separated s.2.pc (stores frame slots cells))
    (restoreImage : X86Program.Image destination (loads frame slots cells) restored)
    (restoreFits : X86Program.Fits (loads frame slots cells) restored.2.pc)
    (restoreSeparate : X86Program.Separated restored.2.pc (loads frame slots cells)) :
    let final := X86Program.run destination (loads frame slots cells) restored
    NativeCells.Protected (region slots cells) restored.1 ∧
      Execution (X86Store.Step owner) s (X86Program.trace owner (stores frame slots cells) s)
        (X86Program.run owner (stores frame slots cells) s) ∧
      Execution (X86Store.Step destination) restored (X86Program.trace destination (loads frame slots cells) restored) final ∧
      final.1 = restored.1 ∧ final.2.registers frame = s.2.registers frame ∧
      (∀ target, target ∈ slots.map Prod.fst → final.2.registers target = s.2.registers target) ∧
      (∀ other, other ∉ slots.map Prod.fst → final.2.registers other = restored.2.registers other) := by
  have held := published_saved owner frame slots cells s consistent safe body writers fence later laterWriters
  have actualSlots : ∀ slot ∈ slots, restored.2.registers frame + slot.2.value = NativeCells.address (cells slot) := by
    intro slot member
    rw [frameSame]
    exact resolved slot member
  have registers := loads_registers destination frame slots cells restored s.2.registers notFrame actualSlots
    (fun slot member => held.2 slot member destination)
  exact ⟨held.1, X86Program.program_execution owner _ s saveImage saveFits saveSeparate (stores_resolved owner frame slots cells s resolved),
    X86Program.program_execution destination _ restored restoreImage restoreFits restoreSeparate
      (loads_resolved destination frame slots cells restored notFrame actualSlots),
    (loads_view destination frame slots cells restored).1, registers.1.trans frameSame, registers.2.1, registers.2.2⟩

end Replacement.X86Saved
