import Core.X86Program
import Instances.EBPFOS.InterleavedCalls

namespace Replacement.EBPFOS.FieldProgram

/-- Resolved source-field fragment. Native bytes use the established source
register map and shared codecs. This map is not a claim about executing LLVM
or the JIT's C implementation. Finite cell annotations are not emitted bytes. -/
inductive Instruction where
  | load (target base : Fin 11) (offset : X86Load.Displacement) (cell : NativeCells.Cell)
  | store (source base : Fin 11) (offset : X86Load.Displacement) (cell : NativeCells.Cell)

def native : Instruction → X86Program.Instruction
  | .load target base offset cell =>
      .load ⟨ImmediateJIT.registerMap target, ImmediateJIT.registerMap base, offset⟩ cell
  | .store source base offset cell =>
      .store ⟨ImmediateJIT.registerMap source, ImmediateJIT.registerMap base, offset⟩ cell

def field : Instruction → Replacement.TypedFields.Instruction
  | .load target _ _ cell => .load target.val cell.val
  | .store source _ _ cell => .store cell.val source.val

def code (program : List Instruction) (continuation : List Replacement.InterleavedCalls.Instruction) :
    List Replacement.InterleavedCalls.Instruction :=
  program.map (fun instruction => .field (field instruction)) ++ continuation

/-- Fold only the ORIGINAL interleaved fieldStep. The continuation, saved
call frames and all other CPUs remain part of the existing machine. -/
def run (schema : Replacement.TypedFields.Schema) (cpu : Nat) : List Instruction →
    List Replacement.InterleavedCalls.Instruction → Replacement.InterleavedCalls.State → Replacement.InterleavedCalls.State
  | [], _, s => s
  | instruction :: rest, continuation, s =>
      run schema cpu rest continuation
        (Replacement.InterleavedCalls.fieldStep (NativeCells.indexedSchema schema) s cpu
          (field instruction) (code rest continuation))

def Related (cpu : Nat) (model : Replacement.InterleavedCalls.State) (physical : X86Program.State) : Prop :=
  model.data.shared = NativeCells.logical physical.1 ∧
    model.data.registers cpu = TypedFields.nativeRegisters physical.2

def label (event : X86TSO.Event NativeCells.Cell X86Immediate.Word) : Replacement.InterleavedCalls.Observation :=
  .data (NativeCells.logicalEvent event)

theorem code_append (earlier later : List Instruction) (continuation : List Replacement.InterleavedCalls.Instruction) :
    code (earlier ++ later) continuation = code earlier (code later continuation) := by
  simp [code, List.map_append, List.append_assoc]

theorem instruction_refinement (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (components : Replacement.InterleavedCalls.Components) (cpu : Nat) (instruction : Instruction)
    (rest : List Replacement.InterleavedCalls.Instruction) (model : Replacement.InterleavedCalls.State)
    (physical : X86Program.State)
    (head : (model.control cpu).code = .field (field instruction) :: rest)
    (related : Related cpu model physical)
    (fetched : ∀ index, index < (X86Program.encode (native instruction)).length →
      X86Immediate.code (X86Store.view physical.1 cpu physical.2) index = (X86Program.encode (native instruction))[index]!)
    (resolved : X86Load.address physical.2 (X86Program.operand (native instruction)) =
      NativeCells.address (X86Program.cell (native instruction))) :
    let next := Replacement.InterleavedCalls.fieldStep (NativeCells.indexedSchema schema) model cpu (field instruction) rest
    Replacement.InterleavedCalls.Step (NativeCells.indexedSchema schema) live components model
        (some (label (X86Program.observation cpu (native instruction) physical))) next ∧
      Related cpu next (X86Program.next cpu (native instruction) physical) := by
  cases physical with
  | mk shared context =>
    cases instruction with
    | load target base offset cell =>
      have effects := InterleavedCalls.native_load_transition schema live components model cpu shared context
        target base offset cell rest head related.1 related.2 fetched resolved
      exact ⟨effects.2.1, effects.2.2.1, effects.2.2.2.1⟩
    | store source base offset cell =>
      have effects := InterleavedCalls.native_store_transition schema live components model cpu shared context
        source base offset cell rest head related.1 related.2 fetched resolved
      exact ⟨effects.2.1, effects.2.2.1, effects.2.2.2.1⟩

/-- Initial source continuation and one initial native image suffice. Each
subsequent source head, native fetch and PC offset is DERIVED by induction.
Dynamic effective-address and static code/data separation remain explicit. -/
theorem program_refinement (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (components : Replacement.InterleavedCalls.Components) (cpu : Nat) (program : List Instruction)
    (continuation : List Replacement.InterleavedCalls.Instruction)
    (model : Replacement.InterleavedCalls.State) (physical : X86Program.State)
    (head : (model.control cpu).code = code program continuation) (related : Related cpu model physical)
    (image : X86Program.Image cpu (program.map native) physical)
    (fits : X86Program.Fits (program.map native) physical.2.pc)
    (separate : X86Program.Separated physical.2.pc (program.map native))
    (resolved : X86Program.Resolved cpu (program.map native) physical) :
    Execution (Replacement.InterleavedCalls.Step (NativeCells.indexedSchema schema) live components) model
        ((X86Program.trace cpu (program.map native) physical).map label) (run schema cpu program continuation model) ∧
      Related cpu (run schema cpu program continuation model) (X86Program.run cpu (program.map native) physical) := by
  induction program generalizing model physical with
  | nil => exact ⟨.nil _, related⟩
  | cons instruction rest ih =>
    have sourceHead : (model.control cpu).code = .field (field instruction) :: code rest continuation := head
    have nativeStep := instruction_refinement schema live components cpu instruction (code rest continuation) model physical
      sourceHead related (X86Program.head_fetched cpu (native instruction) (rest.map native) physical image fits) resolved.1
    let next := Replacement.InterleavedCalls.fieldStep (NativeCells.indexedSchema schema) model cpu
      (field instruction) (code rest continuation)
    have sourceTail : (next.control cpu).code = code rest continuation := by
      simp [next, Replacement.InterleavedCalls.fieldStep, Replacement.put]
    have outside := separate (native instruction) (by simp)
    have tail := ih next (X86Program.next cpu (native instruction) physical) sourceTail nativeStep.2
      (X86Program.tail_image cpu (native instruction) (rest.map native) physical image fits outside)
      (X86Program.tail_fits cpu (native instruction) (rest.map native) physical fits)
      (X86Program.tail_separated cpu (native instruction) (rest.map native) physical fits separate) resolved.2
    exact ⟨.cons nativeStep.1 tail.1, tail.2⟩

theorem source_position (schema : Replacement.TypedFields.Schema) (cpu : Nat) (program : List Instruction)
    (continuation : List Replacement.InterleavedCalls.Instruction) (s : Replacement.InterleavedCalls.State) :
    ((run schema cpu program continuation s).control cpu).pc = (s.control cpu).pc + program.length ∧
      ((run schema cpu program continuation s).control cpu).frames = (s.control cpu).frames := by
  induction program generalizing s with
  | nil => simp [run]
  | cons instruction rest ih =>
    have tail := ih (Replacement.InterleavedCalls.fieldStep (NativeCells.indexedSchema schema) s cpu
      (field instruction) (code rest continuation))
    simpa [run, Replacement.InterleavedCalls.fieldStep, Replacement.put, Nat.add_assoc, Nat.add_comm, Nat.add_left_comm] using tail

theorem source_continuation (schema : Replacement.TypedFields.Schema) (cpu : Nat) (program : List Instruction)
    (continuation : List Replacement.InterleavedCalls.Instruction) (s : Replacement.InterleavedCalls.State)
    (head : (s.control cpu).code = code program continuation) :
    ((run schema cpu program continuation s).control cpu).code = continuation := by
  induction program generalizing s with
  | nil => exact head
  | cons instruction rest ih =>
    apply ih
    simp [Replacement.InterleavedCalls.fieldStep, Replacement.put]

theorem program_counters (schema : Replacement.TypedFields.Schema) (cpu : Nat) (program : List Instruction)
    (continuation : List Replacement.InterleavedCalls.Instruction) (model : Replacement.InterleavedCalls.State)
    (physical : X86Program.State) (fits : X86Program.Fits (program.map native) physical.2.pc) :
    ((run schema cpu program continuation model).control cpu).pc = (model.control cpu).pc + program.length ∧
      (X86Program.run cpu (program.map native) physical).2.pc.toNat =
        physical.2.pc.toNat + (X86Program.bytes (program.map native)).length :=
  ⟨(source_position schema cpu program continuation model).1,
    X86Program.program_pc_bits cpu (program.map native) physical fits⟩

theorem run_append (schema : Replacement.TypedFields.Schema) (cpu : Nat) (earlier later : List Instruction)
    (continuation : List Replacement.InterleavedCalls.Instruction) (s : Replacement.InterleavedCalls.State) :
    run schema cpu (earlier ++ later) continuation s =
      run schema cpu later continuation (run schema cpu earlier (code later continuation) s) := by
  induction earlier generalizing s with
  | nil => rfl
  | cons instruction rest ih => simp only [List.cons_append, run, code_append, ih]

/-- At EVERY source split the continuation is derived and the native offset
is the byte length of that actual earlier fragment, not its instruction count. -/
theorem prefix_counters (schema : Replacement.TypedFields.Schema) (cpu : Nat) (earlier later : List Instruction)
    (continuation : List Replacement.InterleavedCalls.Instruction) (model : Replacement.InterleavedCalls.State)
    (physical : X86Program.State) (head : (model.control cpu).code = code (earlier ++ later) continuation)
    (fits : X86Program.Fits ((earlier ++ later).map native) physical.2.pc) :
    ((run schema cpu earlier (code later continuation) model).control cpu).code = code later continuation ∧
      ((run schema cpu earlier (code later continuation) model).control cpu).pc =
        (model.control cpu).pc + earlier.length ∧
      (X86Program.run cpu (earlier.map native) physical).2.pc.toNat =
        physical.2.pc.toNat + (X86Program.bytes (earlier.map native)).length := by
  refine ⟨source_continuation schema cpu earlier (code later continuation) model (by simpa only [code_append] using head),
    (source_position schema cpu earlier (code later continuation) model).1, ?_⟩
  apply X86Program.earlier_pc cpu (earlier.map native) (later.map native) physical
  simpa only [List.map_append] using fits

theorem typed_program_refinement (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Replacement.TypedFields.Authority) (components : Replacement.InterleavedCalls.Components)
    (cpu : Nat) (program : List Instruction) (continuation : List Replacement.InterleavedCalls.Instruction)
    (model : Replacement.InterleavedCalls.State) (physical : X86Program.State)
    (certified : Replacement.InterleavedCalls.Certified (NativeCells.indexedSchema schema) authority components)
    (typed : Replacement.InterleavedCalls.WellFormed (NativeCells.indexedSchema schema) live authority components model)
    (head : (model.control cpu).code = code program continuation) (related : Related cpu model physical)
    (image : X86Program.Image cpu (program.map native) physical)
    (fits : X86Program.Fits (program.map native) physical.2.pc)
    (separate : X86Program.Separated physical.2.pc (program.map native))
    (resolved : X86Program.Resolved cpu (program.map native) physical) :
    Execution (X86Store.Step cpu) physical (X86Program.trace cpu (program.map native) physical)
        (X86Program.run cpu (program.map native) physical) ∧
      Execution (Replacement.InterleavedCalls.Step (NativeCells.indexedSchema schema) live components) model
        ((X86Program.trace cpu (program.map native) physical).map label) (run schema cpu program continuation model) ∧
      Related cpu (run schema cpu program continuation model) (X86Program.run cpu (program.map native) physical) ∧
      Replacement.InterleavedCalls.WellFormed (NativeCells.indexedSchema schema) live authority components
        (run schema cpu program continuation model) ∧
      NativeCells.Typed schema live (X86Program.run cpu (program.map native) physical).1 := by
  have simulation := program_refinement schema live components cpu program continuation model physical
    head related image fits separate resolved
  have formed := Replacement.InterleavedCalls.execution_typed certified typed simulation.1
  have finite : NativeCells.Typed schema live (X86Program.run cpu (program.map native) physical).1 := by
    apply NativeCells.typed_of_logical schema live
    rw [← simulation.2.1]
    exact formed.data.1
  exact ⟨X86Program.program_execution cpu (program.map native) physical image fits separate resolved,
    simulation.1, simulation.2, formed, finite⟩

/-- One indexed physical step yields an ORIGINAL source step. Native fetch is
derived from Ready; environment typing is the original explicit all-writer rely. -/
theorem interleaved_step_refinement (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (components : Replacement.InterleavedCalls.Components) {cpu before after event}
    (model : Replacement.InterleavedCalls.State) (continuation : List Replacement.InterleavedCalls.Instruction)
    (ready : X86Program.Ready native cpu before)
    (actual : X86Program.InterleavedStep native cpu before event after)
    (head : (model.control cpu).code = code before.1 continuation) (related : Related cpu model before.2)
    (written : ConcurrentFields.Written (fun point => Replacement.TypedFields.Accepts live (NativeCells.indexedSchema schema point))
      (event.map NativeCells.logicalEvent)) :
    ∃ next, Replacement.InterleavedCalls.Step (NativeCells.indexedSchema schema) live components model (event.map label) next ∧
      Related cpu next after.2 ∧ (next.control cpu).code = code after.1 continuation ∧
      (next.control cpu).pc + after.1.length = (model.control cpu).pc + before.1.length := by
  cases actual with
  | instruction instruction rest s resolved =>
    let next := Replacement.InterleavedCalls.fieldStep (NativeCells.indexedSchema schema) model cpu
      (field instruction) (code rest continuation)
    have effects := instruction_refinement schema live components cpu instruction (code rest continuation) model s
      head related (X86Program.head_fetched cpu _ _ s ready.1 ready.2.1) resolved
    refine ⟨next, effects.1, effects.2, ?_, ?_⟩
    · simp [next, Replacement.InterleavedCalls.fieldStep, Replacement.put]
    · simp [next, Replacement.InterleavedCalls.fieldStep, Replacement.put, Nat.add_assoc, Nat.add_comm]
  | environment program s memory event actual writtenCode =>
    let next : Replacement.InterleavedCalls.State :=
      {model with data := {model.data with shared := NativeCells.logical memory}}
    have memoryStep := NativeCells.logical_step actual
    rw [← related.1] at memoryStep
    have action := Replacement.InterleavedCalls.Step.environment (schema := NativeCells.indexedSchema schema)
      (live := live) (components := components) model (event.map NativeCells.logicalEvent)
      (NativeCells.logical memory) memoryStep written
    refine ⟨next, ?_, ⟨rfl, related.2⟩, head, rfl⟩
    simpa only [label, Option.map_map] using action

/-- Arbitrary finite original TSO environment events may occur between source
instructions. ONE initial Ready/code binding yields every fetched instruction,
the exact native/source trace, final relation and source position. -/
theorem interleaved_refinement (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (components : Replacement.InterleavedCalls.Components) {cpu before after trace}
    (model : Replacement.InterleavedCalls.State) (continuation : List Replacement.InterleavedCalls.Instruction)
    (ready : X86Program.Ready native cpu before)
    (actual : Execution (X86Program.InterleavedStep native cpu) before trace after)
    (head : (model.control cpu).code = code before.1 continuation) (related : Related cpu model before.2)
    (writers : ∀ event ∈ trace,
      ConcurrentFields.Written (fun point => Replacement.TypedFields.Accepts live (NativeCells.indexedSchema schema point))
        (some (NativeCells.logicalEvent event))) :
    ∃ final,
      Execution (Replacement.InterleavedCalls.Step (NativeCells.indexedSchema schema) live components) model (trace.map label) final ∧
      Related cpu final after.2 ∧ (final.control cpu).code = code after.1 continuation ∧
      (final.control cpu).pc + after.1.length = (model.control cpu).pc + before.1.length ∧
      X86Program.Ready native cpu after ∧ Execution (X86Store.Step cpu) before.2 trace after.2 := by
  induction actual generalizing model with
  | nil => exact ⟨model, .nil _, related, head, rfl, ready, .nil _⟩
  | @cons before middle after event trace first rest ih =>
    have written : ConcurrentFields.Written
        (fun point => Replacement.TypedFields.Accepts live (NativeCells.indexedSchema schema point))
        (event.map NativeCells.logicalEvent) := by
      cases event with
      | none => trivial
      | some event => exact writers event (by simp)
    obtain ⟨next, sourceStep, nextRelated, nextHead, position⟩ :=
      interleaved_step_refinement schema live components model continuation ready first head related written
    have nativeStep := X86Program.interleaved_step ready first
    obtain ⟨final, sourceRun, finalRelated, finalHead, finalPosition, finalReady, nativeRun⟩ :=
      ih next nativeStep.1 nextHead nextRelated (fun event member => writers event (by simp [member]))
    refine ⟨final, ?_, finalRelated, finalHead, finalPosition.trans position, finalReady, .cons nativeStep.2 nativeRun⟩
    cases event <;> simpa using Execution.cons sourceStep sourceRun

theorem typed_interleaved_refinement (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Replacement.TypedFields.Authority) (components : Replacement.InterleavedCalls.Components)
    {cpu before after trace} (model : Replacement.InterleavedCalls.State)
    (continuation : List Replacement.InterleavedCalls.Instruction)
    (certified : Replacement.InterleavedCalls.Certified (NativeCells.indexedSchema schema) authority components)
    (typed : Replacement.InterleavedCalls.WellFormed (NativeCells.indexedSchema schema) live authority components model)
    (ready : X86Program.Ready native cpu before)
    (actual : Execution (X86Program.InterleavedStep native cpu) before trace after)
    (head : (model.control cpu).code = code before.1 continuation) (related : Related cpu model before.2)
    (writers : ∀ event ∈ trace,
      ConcurrentFields.Written (fun point => Replacement.TypedFields.Accepts live (NativeCells.indexedSchema schema point))
        (some (NativeCells.logicalEvent event))) :
    ∃ final,
      Execution (Replacement.InterleavedCalls.Step (NativeCells.indexedSchema schema) live components) model (trace.map label) final ∧
      Related cpu final after.2 ∧ (final.control cpu).code = code after.1 continuation ∧
      (final.control cpu).pc + after.1.length = (model.control cpu).pc + before.1.length ∧
      X86Program.Ready native cpu after ∧ Execution (X86Store.Step cpu) before.2 trace after.2 ∧
      Replacement.InterleavedCalls.WellFormed (NativeCells.indexedSchema schema) live authority components final ∧
      NativeCells.Typed schema live after.2.1 ∧
      after.2.2.pc.toNat + (X86Program.bytes (after.1.map native)).length =
        before.2.2.pc.toNat + (X86Program.bytes (before.1.map native)).length := by
  obtain ⟨final, history, same, headFinal, position, readyFinal, nativeHistory⟩ :=
    interleaved_refinement schema live components model continuation ready actual head related writers
  have formed := Replacement.InterleavedCalls.execution_typed certified typed history
  have finite : NativeCells.Typed schema live after.2.1 := by
    apply NativeCells.typed_of_logical schema live
    rw [← same.1]
    exact formed.data.1
  exact ⟨final, history, same, headFinal, position, readyFinal, nativeHistory, formed, finite,
    X86Program.interleaved_position ready actual⟩

/-- Build a SINGLE infinite source-state stream from the actual indexed
native run. Standard logical choice selects the already proved next-state
witness; no compiler/CPU axiom or per-turn simulation premise is introduced. -/
theorem interleaved_run_refinement (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (components : Replacement.InterleavedCalls.Components) (cpu : Nat)
    (states : Nat → List Instruction × X86Program.State)
    (labels : Nat → Option (X86TSO.Event NativeCells.Cell X86Immediate.Word))
    (model : Replacement.InterleavedCalls.State) (continuation : List Replacement.InterleavedCalls.Instruction)
    (initial : X86Program.Ready native cpu (states 0))
    (actual : Run (X86Program.InterleavedStep native cpu) states labels)
    (head : (model.control cpu).code = code (states 0).1 continuation) (related : Related cpu model (states 0).2)
    (writers : ∀ turn,
      ConcurrentFields.Written (fun point => Replacement.TypedFields.Accepts live (NativeCells.indexedSchema schema point))
        ((labels turn).map NativeCells.logicalEvent)) :
    ∃ models : Nat → Replacement.InterleavedCalls.State, models 0 = model ∧
      Run (Replacement.InterleavedCalls.Step (NativeCells.indexedSchema schema) live components) models
        (fun turn => (labels turn).map label) ∧
      (∀ turn, ((models turn).control cpu).code = code (states turn).1 continuation) ∧
      (∀ turn, Related cpu (models turn) (states turn).2) ∧
      (∀ turn, ((models turn).control cpu).pc + (states turn).1.length =
        (model.control cpu).pc + (states 0).1.length) ∧
      (∀ turn, X86Program.Ready native cpu (states turn)) ∧
      Run (X86Store.Step cpu) (fun turn => (states turn).2) labels := by
  classical
  have physical := X86Program.interleaved_run cpu states labels initial actual
  let Valid (turn : Nat) := { current : Replacement.InterleavedCalls.State //
    (current.control cpu).code = code (states turn).1 continuation ∧ Related cpu current (states turn).2 }
  have existsNext (turn : Nat) (current : Valid turn) :=
    interleaved_step_refinement schema live components current.val continuation (physical.1 turn) (actual turn)
      current.property.1 current.property.2 (writers turn)
  let successor (turn : Nat) (current : Valid turn) : Valid (turn + 1) :=
    ⟨Classical.choose (existsNext turn current),
      (Classical.choose_spec (existsNext turn current)).2.2.1,
      (Classical.choose_spec (existsNext turn current)).2.1⟩
  let lifted : (turn : Nat) → Valid turn := Nat.rec (motive := Valid) ⟨model, head, related⟩ successor
  have edges : Run (Replacement.InterleavedCalls.Step (NativeCells.indexedSchema schema) live components)
      (fun turn => (lifted turn).val) (fun turn => (labels turn).map label) := by
    intro turn
    dsimp only [lifted]
    exact (Classical.choose_spec (existsNext turn (lifted turn))).1
  have positions : ∀ turn, ((lifted turn).val.control cpu).pc + (states turn).1.length =
      (model.control cpu).pc + (states 0).1.length := by
    intro turn
    induction turn with
    | zero => dsimp only [lifted]; rfl
    | succ turn ih =>
      have position := (Classical.choose_spec (existsNext turn (lifted turn))).2.2.2
      dsimp only [lifted]
      exact position.trans ih
  refine ⟨(fun turn => (lifted turn).val), ?_, edges, (fun turn => (lifted turn).property.1),
    (fun turn => (lifted turn).property.2), positions, physical.1, physical.2⟩
  dsimp only [lifted]
  rfl

theorem typed_interleaved_run (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Replacement.TypedFields.Authority) (components : Replacement.InterleavedCalls.Components)
    (cpu : Nat) (states : Nat → List Instruction × X86Program.State)
    (labels : Nat → Option (X86TSO.Event NativeCells.Cell X86Immediate.Word))
    (model : Replacement.InterleavedCalls.State) (continuation : List Replacement.InterleavedCalls.Instruction)
    (certified : Replacement.InterleavedCalls.Certified (NativeCells.indexedSchema schema) authority components)
    (typed : Replacement.InterleavedCalls.WellFormed (NativeCells.indexedSchema schema) live authority components model)
    (initial : X86Program.Ready native cpu (states 0))
    (actual : Run (X86Program.InterleavedStep native cpu) states labels)
    (head : (model.control cpu).code = code (states 0).1 continuation) (related : Related cpu model (states 0).2)
    (writers : ∀ turn,
      ConcurrentFields.Written (fun point => Replacement.TypedFields.Accepts live (NativeCells.indexedSchema schema point))
        ((labels turn).map NativeCells.logicalEvent)) :
    ∃ models : Nat → Replacement.InterleavedCalls.State, models 0 = model ∧
      Run (Replacement.InterleavedCalls.Step (NativeCells.indexedSchema schema) live components) models
        (fun turn => (labels turn).map label) ∧
      (∀ turn, Related cpu (models turn) (states turn).2) ∧
      (∀ turn, ((models turn).control cpu).pc + (states turn).1.length =
        (model.control cpu).pc + (states 0).1.length) ∧
      (∀ turn, Replacement.InterleavedCalls.WellFormed (NativeCells.indexedSchema schema) live authority components (models turn)) ∧
      (∀ turn, NativeCells.Typed schema live (states turn).2.1) ∧
      Run (X86Store.Step cpu) (fun turn => (states turn).2) labels ∧
      (∀ turn, (states turn).2.2.pc.toNat + (X86Program.bytes ((states turn).1.map native)).length =
        (states 0).2.2.pc.toNat + (X86Program.bytes ((states 0).1.map native)).length) := by
  obtain ⟨models, root, history, _, same, positions, _, physical⟩ :=
    interleaved_run_refinement schema live components cpu states labels model continuation initial actual head related writers
  have formed := Replacement.InterleavedCalls.run_typed models _ certified (root ▸ typed) history
  have finite : ∀ turn, NativeCells.Typed schema live (states turn).2.1 := by
    intro turn
    apply NativeCells.typed_of_logical schema live
    rw [← (same turn).1]
    exact (formed turn).data.1
  exact ⟨models, root, history, same, positions, formed, finite, physical,
    X86Program.interleaved_run_position cpu states labels initial actual⟩

end Replacement.EBPFOS.FieldProgram
