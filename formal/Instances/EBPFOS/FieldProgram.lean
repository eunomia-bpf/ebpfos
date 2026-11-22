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

/-- The SAME source call machine represents every CPU context, not merely
one CPU with the others erased into memory-only events. -/
def AllRelated (continuations : Nat → List Replacement.InterleavedCalls.Instruction)
    (model : Replacement.InterleavedCalls.State) (physical : X86Program.Global Instruction) : Prop :=
  model.data.shared = NativeCells.logical physical.memory ∧ ∀ cpu,
    model.data.registers cpu = TypedFields.nativeRegisters (physical.contexts cpu).2 ∧
      (model.control cpu).code = code (physical.contexts cpu).1 (continuations cpu)

theorem global_step_refinement (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (components : Replacement.InterleavedCalls.Components) {before after event}
    (model : Replacement.InterleavedCalls.State) (continuations : Nat → List Replacement.InterleavedCalls.Instruction)
    (ready : X86Program.GlobalReady native before) (actual : X86Program.GlobalStep native before event after)
    (related : AllRelated continuations model before)
    (written : ConcurrentFields.Written (fun point => Replacement.TypedFields.Accepts live (NativeCells.indexedSchema schema point))
      (event.map NativeCells.logicalEvent)) :
    ∃ next, Replacement.InterleavedCalls.Step (NativeCells.indexedSchema schema) live components model (event.map label) next ∧
      AllRelated continuations next after := by
  cases actual with
  | instruction selected instruction rest head resolved writtenCode =>
    let next := Replacement.InterleavedCalls.fieldStep (NativeCells.indexedSchema schema) model selected
      (field instruction) (code rest (continuations selected))
    have chosen := ready selected
    have sourceHead : (model.control selected).code = .field (field instruction) :: code rest (continuations selected) := by
      simpa only [head, code, List.map_cons, List.cons_append] using (related.2 selected).2
    have image : X86Program.Image selected (native instruction :: rest.map native) (X86Program.cpuView before selected).2 := by
      simpa only [X86Program.cpuView, head, List.map_cons] using chosen.1
    have fits : X86Program.Fits (native instruction :: rest.map native) (X86Program.cpuView before selected).2.2.pc := by
      simpa only [X86Program.cpuView, head, List.map_cons] using chosen.2.1
    have effects := instruction_refinement schema live components selected instruction (code rest (continuations selected))
      model (X86Program.cpuView before selected).2 sourceHead ⟨related.1, (related.2 selected).1⟩
      (X86Program.head_fetched selected _ _ _ image fits) resolved
    refine ⟨next, effects.1, effects.2.1, ?_⟩
    intro cpu
    by_cases same : cpu = selected
    · subst cpu
      constructor
      · simpa only [X86Program.consume, Replacement.put, if_pos rfl, ite_true] using effects.2.2
      · simp [next, Replacement.InterleavedCalls.fieldStep, X86Program.consume, Replacement.put]
    · have acts : (some (label (X86Program.observation selected (native instruction)
          (X86Program.cpuView before selected).2))).map ThreadScheduling.actor = some selected := by
        cases instruction <;> rfl
      have frame := ThreadScheduling.program_locality effects.1 acts cpu same
      have registers := congrArg ThreadScheduling.Context.registers frame
      have control := congrArg (fun context : ThreadScheduling.Context => context.control.code) frame
      constructor
      · rw [X86Program.consume_other native before selected instruction rest cpu same]
        exact registers.trans (related.2 cpu).1
      · rw [X86Program.consume_other native before selected instruction rest cpu same]
        exact control.trans (related.2 cpu).2
  | environment memory event actual writtenCode =>
    let next : Replacement.InterleavedCalls.State := {model with data := {model.data with shared := NativeCells.logical memory}}
    have physical := NativeCells.logical_step actual
    rw [← related.1] at physical
    have action := Replacement.InterleavedCalls.Step.environment (schema := NativeCells.indexedSchema schema)
      (live := live) (components := components) model (event.map NativeCells.logicalEvent) (NativeCells.logical memory) physical written
    refine ⟨next, ?_, rfl, related.2⟩
    simpa only [label, Option.map_map] using action

theorem global_refinement (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (components : Replacement.InterleavedCalls.Components) {before after trace}
    (model : Replacement.InterleavedCalls.State) (continuations : Nat → List Replacement.InterleavedCalls.Instruction)
    (ready : X86Program.GlobalReady native before) (actual : Execution (X86Program.GlobalStep native) before trace after)
    (related : AllRelated continuations model before)
    (writers : ∀ event ∈ trace,
      ConcurrentFields.Written (fun point => Replacement.TypedFields.Accepts live (NativeCells.indexedSchema schema point))
        (some (NativeCells.logicalEvent event))) :
    ∃ final, Execution (Replacement.InterleavedCalls.Step (NativeCells.indexedSchema schema) live components) model (trace.map label) final ∧
      AllRelated continuations final after ∧ X86Program.GlobalReady native after ∧
      Execution X86TSO.Step before.memory trace after.memory := by
  induction actual generalizing model with
  | nil => exact ⟨model, .nil _, related, ready, .nil _⟩
  | @cons before middle after event trace first rest ih =>
    have written : ConcurrentFields.Written (fun point => Replacement.TypedFields.Accepts live (NativeCells.indexedSchema schema point))
        (event.map NativeCells.logicalEvent) := by
      cases event with
      | none => trivial
      | some event => exact writers event (by simp)
    obtain ⟨next, sourceStep, nextRelated⟩ := global_step_refinement schema live components model continuations ready first related written
    have nativeStep := X86Program.global_step ready first
    obtain ⟨final, history, finalRelated, finalReady, physical⟩ :=
      ih next nativeStep.1 nextRelated (fun event member => writers event (by simp [member]))
    refine ⟨final, ?_, finalRelated, finalReady, .cons nativeStep.2 physical⟩
    cases event <;> simpa using Execution.cons sourceStep history

theorem typed_global_refinement (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Replacement.TypedFields.Authority) (components : Replacement.InterleavedCalls.Components)
    {before after trace} (model : Replacement.InterleavedCalls.State)
    (continuations : Nat → List Replacement.InterleavedCalls.Instruction)
    (certified : Replacement.InterleavedCalls.Certified (NativeCells.indexedSchema schema) authority components)
    (typed : Replacement.InterleavedCalls.WellFormed (NativeCells.indexedSchema schema) live authority components model)
    (ready : X86Program.GlobalReady native before) (actual : Execution (X86Program.GlobalStep native) before trace after)
    (related : AllRelated continuations model before)
    (writers : ∀ event ∈ trace,
      ConcurrentFields.Written (fun point => Replacement.TypedFields.Accepts live (NativeCells.indexedSchema schema point))
        (some (NativeCells.logicalEvent event))) :
    ∃ final, Execution (Replacement.InterleavedCalls.Step (NativeCells.indexedSchema schema) live components) model (trace.map label) final ∧
      AllRelated continuations final after ∧ X86Program.GlobalReady native after ∧
      Execution X86TSO.Step before.memory trace after.memory ∧
      Replacement.InterleavedCalls.WellFormed (NativeCells.indexedSchema schema) live authority components final ∧
      NativeCells.Typed schema live after.memory := by
  obtain ⟨final, history, same, readyFinal, physical⟩ := global_refinement schema live components model continuations ready actual related writers
  have formed := Replacement.InterleavedCalls.execution_typed certified typed history
  have finite : NativeCells.Typed schema live after.memory := by
    apply NativeCells.typed_of_logical schema live
    rw [← same.1]
    exact formed.data.1
  exact ⟨final, history, same, readyFinal, physical, formed, finite⟩

theorem global_run_refinement (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (components : Replacement.InterleavedCalls.Components) (states : Nat → X86Program.Global Instruction)
    (labels : Nat → Option (X86TSO.Event NativeCells.Cell X86Immediate.Word))
    (model : Replacement.InterleavedCalls.State) (continuations : Nat → List Replacement.InterleavedCalls.Instruction)
    (initial : X86Program.GlobalReady native (states 0)) (actual : Run (X86Program.GlobalStep native) states labels)
    (related : AllRelated continuations model (states 0))
    (writers : ∀ turn,
      ConcurrentFields.Written (fun point => Replacement.TypedFields.Accepts live (NativeCells.indexedSchema schema point))
        ((labels turn).map NativeCells.logicalEvent)) :
    ∃ models : Nat → Replacement.InterleavedCalls.State, models 0 = model ∧
      Run (Replacement.InterleavedCalls.Step (NativeCells.indexedSchema schema) live components) models
        (fun turn => (labels turn).map label) ∧
      (∀ turn, AllRelated continuations (models turn) (states turn)) ∧
      (∀ turn, X86Program.GlobalReady native (states turn)) ∧
      Run X86TSO.Step (fun turn => (states turn).memory) labels := by
  classical
  have physical := X86Program.global_run states labels initial actual
  let Valid (turn : Nat) := { current : Replacement.InterleavedCalls.State // AllRelated continuations current (states turn) }
  have existsNext (turn : Nat) (current : Valid turn) :=
    global_step_refinement schema live components current.val continuations (physical.1 turn) (actual turn)
      current.property (writers turn)
  let successor (turn : Nat) (current : Valid turn) : Valid (turn + 1) :=
    ⟨Classical.choose (existsNext turn current), (Classical.choose_spec (existsNext turn current)).2⟩
  let lifted : (turn : Nat) → Valid turn := Nat.rec (motive := Valid) ⟨model, related⟩ successor
  have edges : Run (Replacement.InterleavedCalls.Step (NativeCells.indexedSchema schema) live components)
      (fun turn => (lifted turn).val) (fun turn => (labels turn).map label) := by
    intro turn
    dsimp only [lifted]
    exact (Classical.choose_spec (existsNext turn (lifted turn))).1
  refine ⟨(fun turn => (lifted turn).val), ?_, edges, (fun turn => (lifted turn).property), physical.1, physical.2⟩
  dsimp only [lifted]
  rfl

theorem typed_global_run (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Replacement.TypedFields.Authority) (components : Replacement.InterleavedCalls.Components)
    (states : Nat → X86Program.Global Instruction) (labels : Nat → Option (X86TSO.Event NativeCells.Cell X86Immediate.Word))
    (model : Replacement.InterleavedCalls.State) (continuations : Nat → List Replacement.InterleavedCalls.Instruction)
    (certified : Replacement.InterleavedCalls.Certified (NativeCells.indexedSchema schema) authority components)
    (typed : Replacement.InterleavedCalls.WellFormed (NativeCells.indexedSchema schema) live authority components model)
    (initial : X86Program.GlobalReady native (states 0)) (actual : Run (X86Program.GlobalStep native) states labels)
    (related : AllRelated continuations model (states 0))
    (writers : ∀ turn,
      ConcurrentFields.Written (fun point => Replacement.TypedFields.Accepts live (NativeCells.indexedSchema schema point))
        ((labels turn).map NativeCells.logicalEvent)) :
    ∃ models : Nat → Replacement.InterleavedCalls.State, models 0 = model ∧
      Run (Replacement.InterleavedCalls.Step (NativeCells.indexedSchema schema) live components) models
        (fun turn => (labels turn).map label) ∧
      (∀ turn, AllRelated continuations (models turn) (states turn)) ∧
      (∀ turn, Replacement.InterleavedCalls.WellFormed (NativeCells.indexedSchema schema) live authority components (models turn)) ∧
      (∀ turn, NativeCells.Typed schema live (states turn).memory) ∧
      Run X86TSO.Step (fun turn => (states turn).memory) labels := by
  obtain ⟨models, root, history, same, _, physical⟩ :=
    global_run_refinement schema live components states labels model continuations initial actual related writers
  have formed := Replacement.InterleavedCalls.run_typed models _ certified (root ▸ typed) history
  have finite : ∀ turn, NativeCells.Typed schema live (states turn).memory := by
    intro turn
    apply NativeCells.typed_of_logical schema live
    rw [← (same turn).1]
    exact (formed turn).data.1
  exact ⟨models, root, history, same, formed, finite, physical⟩

/-- Continuations belong to logical threads; the existing running-owner map
binds their current CPU. No new owner lookup or runtime metadata is installed. -/
def SchedulerRelated (continuations : Nat → List Replacement.InterleavedCalls.Instruction)
    (model : ThreadScheduling.State) (physical : X86Program.Global Instruction) : Prop :=
  AllRelated (fun cpu => continuations (model.running cpu)) (ThreadScheduling.view model) physical

theorem refresh_related (continuations : Nat → List Replacement.InterleavedCalls.Instruction)
    (model : ThreadScheduling.State) (physical : X86Program.Global Instruction) (cpu : Nat)
    (related : SchedulerRelated continuations model physical) :
    SchedulerRelated continuations model (X86Program.refresh physical cpu) := by
  refine ⟨related.1, ?_⟩
  intro other
  by_cases same : other = cpu <;>
    simpa [X86Program.refresh, X86Program.replaceContext, X86Program.cpuView, X86Store.view, put, same, TypedFields.nativeRegisters]
      using related.2 other

def scheduledObservation (model : ThreadScheduling.State) : X86Program.ScheduledEvent → ThreadScheduling.Observation
  | .memory event => .program (model.running (ThreadScheduling.actor (label event))) (label event)
  | .migration one two => .migrated one two (model.running one) (model.running two)

def scheduledLabel (model : ThreadScheduling.State) (event : Option X86Program.ScheduledEvent) : Option ThreadScheduling.Observation :=
  event.map (scheduledObservation model)

theorem scheduler_migration_related (continuations : Nat → List Replacement.InterleavedCalls.Instruction)
    (model : ThreadScheduling.State) (physical : X86Program.Global Instruction) (one two : Nat)
    (related : SchedulerRelated continuations model physical) :
    SchedulerRelated continuations (ThreadScheduling.migrate model one two) (X86Program.migrate physical one two) :=
  ⟨related.1, fun cpu => related.2 (ThreadScheduling.swap one two cpu)⟩

theorem scheduler_data_step (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Replacement.TypedFields.Authority) (components : Replacement.InterleavedCalls.Components)
    {before after event} (model : ThreadScheduling.State) (continuations : Nat → List Replacement.InterleavedCalls.Instruction)
    (certified : Replacement.InterleavedCalls.Certified (NativeCells.indexedSchema schema) authority components)
    (typed : ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components model)
    (ready : X86Program.GlobalReady native before) (actual : X86Program.GlobalStep native before event after)
    (related : SchedulerRelated continuations model before)
    (written : ConcurrentFields.Written (fun point => Replacement.TypedFields.Accepts live (NativeCells.indexedSchema schema point))
      (event.map NativeCells.logicalEvent)) :
    ∃ next, ThreadScheduling.Step (NativeCells.indexedSchema schema) live components model
        (scheduledLabel model (event.map X86Program.ScheduledEvent.memory)) next ∧
      SchedulerRelated continuations next after ∧
      ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components next ∧ next.running = model.running := by
  cases event with
  | none =>
    cases actual with
    | environment memory inner effect writtenCode =>
      let next : ThreadScheduling.State := {model with shared := NativeCells.logical memory}
      have physical := NativeCells.logical_step effect
      rw [← related.1] at physical
      have action : ThreadScheduling.Step (NativeCells.indexedSchema schema) live components model none next :=
        .flush model _ physical
      exact ⟨next, action, ⟨rfl, related.2⟩, ThreadScheduling.preservation certified typed action, rfl⟩
  | some event =>
    obtain ⟨source, sourceStep, same⟩ := global_step_refinement schema live components (ThreadScheduling.view model)
      (fun cpu => continuations (model.running cpu)) ready actual related written
    let next := ThreadScheduling.commit model (ThreadScheduling.actor (label event)) source
    have action : ThreadScheduling.Step (NativeCells.indexedSchema schema) live components model
        (some (.program (model.running (ThreadScheduling.actor (label event))) (label event))) next :=
      .program model (label event) source sourceStep
    have sourceTyped := Replacement.InterleavedCalls.preservation (ThreadScheduling.view_certified model certified)
      (ThreadScheduling.view_typed model typed) sourceStep
    have projection := ThreadScheduling.commit_simulation model source (label event) typed sourceTyped sourceStep
    have relatedNext : SchedulerRelated continuations next after := by
      change AllRelated (fun cpu => continuations (model.running cpu)) (ThreadScheduling.view next) after
      rw [projection]
      exact same
    exact ⟨next, action, relatedNext, ThreadScheduling.preservation certified typed action, rfl⟩

def scheduledWritten (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (event : Option X86Program.ScheduledEvent) : Prop :=
  ConcurrentFields.Written (fun point => Replacement.TypedFields.Accepts live (NativeCells.indexedSchema schema point))
    ((X86Program.memoryLabel event).map NativeCells.logicalEvent)

theorem scheduled_step_refinement (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Replacement.TypedFields.Authority) (components : Replacement.InterleavedCalls.Components)
    {before after event} (model : ThreadScheduling.State) (continuations : Nat → List Replacement.InterleavedCalls.Instruction)
    (certified : Replacement.InterleavedCalls.Certified (NativeCells.indexedSchema schema) authority components)
    (typed : ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components model)
    (ready : X86Program.GlobalReady native before) (actual : X86Program.ScheduledStep native before event after)
    (related : SchedulerRelated continuations model before) (written : scheduledWritten schema live event) :
    ∃ next, ThreadScheduling.Step (NativeCells.indexedSchema schema) live components model (scheduledLabel model event) next ∧
      SchedulerRelated continuations next after ∧
      ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components next ∧
      X86Program.GlobalReady native after ∧ NativeCells.Typed schema live after.memory := by
  have physical := X86Program.scheduled_step ready actual
  have transition : ∃ next, ThreadScheduling.Step (NativeCells.indexedSchema schema) live components model
      (scheduledLabel model event) next ∧ SchedulerRelated continuations next after ∧
      ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components next := by
    cases actual with
    | data actual =>
      rename_i inner
      have rely : ConcurrentFields.Written (fun point => Replacement.TypedFields.Accepts live (NativeCells.indexedSchema schema point))
          (inner.map NativeCells.logicalEvent) := by cases inner <;> exact written
      obtain ⟨next, action, same, formed, _⟩ :=
        scheduler_data_step schema live authority components model continuations certified typed ready actual related rely
      exact ⟨next, action, same, formed⟩
    | migration one two =>
      exact ⟨ThreadScheduling.migrate model one two, .migrate model one two,
        scheduler_migration_related continuations model _ one two related, ThreadScheduling.migrate_typed model one two typed⟩
  obtain ⟨next, action, same, formed⟩ := transition
  have finite : NativeCells.Typed schema live after.memory := by
    apply NativeCells.typed_of_logical schema live
    rw [← same.1]
    exact formed.shared
  exact ⟨next, action, same, formed, physical.1, finite⟩

/-- Match native memory/CPU-swap observations with the original scheduler's
thread-labelled observations. Thread identities themselves are fixed by the
actual scheduler Step, not guessed by this erasure relation. -/
def EventMatches : X86Program.ScheduledEvent → ThreadScheduling.Observation → Prop
  | .memory event, .program _ (.data source) => source = NativeCells.logicalEvent event
  | .migration one two, .migrated first second _ _ => one = first ∧ two = second
  | _, _ => False

theorem observation_matches (model : ThreadScheduling.State) (event : X86Program.ScheduledEvent) :
    EventMatches event (scheduledObservation model event) := by
  cases event with
  | memory => rfl
  | migration => exact ⟨rfl, rfl⟩

inductive TraceMatches : List X86Program.ScheduledEvent → List ThreadScheduling.Observation → Prop where
  | nil : TraceMatches [] []
  | cons {event source trace sourceTrace} (same : EventMatches event source) (rest : TraceMatches trace sourceTrace) :
      TraceMatches (event :: trace) (source :: sourceTrace)

theorem matches_background {event source} (same : EventMatches event source) :
    ScheduledSelection.Background (some source) := by
  cases event <;> cases source with
  | program thread event => cases event <;> simp_all [EventMatches, ScheduledSelection.Background]
  | switched | migrated => simp_all [EventMatches, ScheduledSelection.Background]

theorem trace_matches_background {trace sourceTrace} (same : TraceMatches trace sourceTrace) :
    ∀ event ∈ sourceTrace, ScheduledSelection.Background (some event) := by
  induction same with
  | nil => intro event member; cases member
  | cons matchHead tail ih =>
    intro event member
    rcases List.mem_cons.mp member with equal | member
    · subst event; exact matches_background matchHead
    · exact ih event member

theorem matched_frames_step {schema live components before after nativeEvent sourceEvent}
    (actual : ThreadScheduling.Step schema live components before (some sourceEvent) after)
    (same : EventMatches nativeEvent sourceEvent) (thread : Nat) :
    (after.threads thread).control.frames = (before.threads thread).control.frames := by
  cases nativeEvent with
  | memory event =>
    cases sourceEvent with
    | program owner label =>
      cases label with
      | data event => exact ThreadScheduling.data_frames actual thread
      | call => cases same
      | exit => cases same
    | switched => cases same
    | migrated => cases same
  | migration one two =>
    cases sourceEvent with
    | program => cases same
    | switched => cases same
    | migrated first second firstOwner secondOwner => cases actual; rfl

theorem matched_frames_execution {schema live components before after trace sourceTrace}
    (actual : Execution (ThreadScheduling.Step schema live components) before sourceTrace after)
    (same : TraceMatches trace sourceTrace) (thread : Nat) :
    (after.threads thread).control.frames = (before.threads thread).control.frames := by
  induction actual generalizing trace with
  | nil => rfl
  | @cons before middle after event sourceTrace first rest ih =>
    cases event with
    | none =>
      have unchanged : (middle.threads thread).control.frames = (before.threads thread).control.frames := by cases first; rfl
      exact (ih same).trans unchanged
    | some event =>
      cases same with
      | cons head tail => exact (ih tail).trans (matched_frames_step first head thread)

theorem matched_position_step {schema live components before after nativeEvent sourceEvent}
    (actual : ThreadScheduling.Step schema live components before (some sourceEvent) after)
    (same : EventMatches nativeEvent sourceEvent) (thread : Nat) :
    (after.threads thread).control.pc + (after.threads thread).control.code.length =
      (before.threads thread).control.pc + (before.threads thread).control.code.length := by
  cases nativeEvent with
  | memory event =>
    cases sourceEvent with
    | program owner label =>
      cases label with
      | data event => exact ThreadScheduling.data_position actual thread
      | call => cases same
      | exit => cases same
    | switched => cases same
    | migrated => cases same
  | migration one two =>
    cases sourceEvent with
    | program => cases same
    | switched => cases same
    | migrated => cases actual; rfl

theorem matched_position_execution {schema live components before after trace sourceTrace}
    (actual : Execution (ThreadScheduling.Step schema live components) before sourceTrace after)
    (same : TraceMatches trace sourceTrace) (thread : Nat) :
    (after.threads thread).control.pc + (after.threads thread).control.code.length =
      (before.threads thread).control.pc + (before.threads thread).control.code.length := by
  induction actual generalizing trace with
  | nil => rfl
  | @cons before middle after event sourceTrace first rest ih =>
    cases event with
    | none =>
      have unchanged : middle.threads = before.threads := by cases first; rfl
      simpa only [unchanged] using ih same
    | some event =>
      cases same with
      | cons head tail => exact (ih tail).trans (matched_position_step first head thread)

theorem matched_running_step {schema live components before after event sourceEvent}
    (actual : ThreadScheduling.Step schema live components before (some sourceEvent) after)
    (same : EventMatches (.memory event) sourceEvent) : after.running = before.running := by
  cases sourceEvent with
  | program owner label => exact ThreadScheduling.program_running actual
  | switched => cases same
  | migrated => cases same

theorem matched_running_execution {schema live components before after sourceTrace}
    {trace : List (X86TSO.Event NativeCells.Cell X86Immediate.Word)}
    (actual : Execution (ThreadScheduling.Step schema live components) before sourceTrace after)
    (same : TraceMatches (trace.map X86Program.ScheduledEvent.memory) sourceTrace) : after.running = before.running := by
  induction actual generalizing trace with
  | nil => rfl
  | @cons before middle after event sourceTrace first rest ih =>
    cases event with
    | none =>
      have unchanged : middle.running = before.running := by cases first; rfl
      exact (ih same).trans unchanged
    | some event =>
      cases trace with
      | nil => cases same
      | cons native tail =>
        cases same with
        | cons head remaining => exact (ih remaining).trans (matched_running_step first head)

/-- The actual migration trace transports a CPU context together with its
original logical thread. Physical CPU buffers are not part of this transport. -/
theorem matched_context_step {schema live components before after nativeEvent sourceEvent}
    (actual : ThreadScheduling.Step schema live components before (some sourceEvent) after)
    (same : EventMatches nativeEvent sourceEvent) (cpu : Nat) :
    after.running (X86Program.contextCPU (some nativeEvent) cpu) = before.running cpu := by
  cases nativeEvent with
  | memory event =>
    cases sourceEvent with
    | program owner label =>
      have kept := ThreadScheduling.program_running actual
      exact congrFun kept cpu
    | switched => cases same
    | migrated => cases same
  | migration one two =>
    cases sourceEvent with
    | program => cases same
    | switched => cases same
    | migrated first second firstOwner secondOwner =>
      rcases same with ⟨rfl, rfl⟩
      cases actual
      simp only [X86Program.contextCPU, ThreadScheduling.migrate, ThreadScheduling.swap_twice]

theorem matched_context_execution {schema live components before after trace sourceTrace}
    (actual : Execution (ThreadScheduling.Step schema live components) before sourceTrace after)
    (same : TraceMatches trace sourceTrace) (cpu : Nat) :
    after.running (X86Program.destination trace cpu) = before.running cpu := by
  induction actual generalizing trace cpu with
  | nil => cases same; rfl
  | @cons before middle after event sourceTrace first rest ih =>
    cases event with
    | none =>
      have unchanged : middle.running = before.running := by cases first; rfl
      exact (ih same cpu).trans (congrFun unchanged cpu)
    | some event =>
      cases same with
      | @cons native source nativeTrace sourceTrace head tail =>
        exact (ih tail (X86Program.contextCPU (some native) cpu)).trans (matched_context_step first head cpu)

theorem matched_destination {schema live components before after trace sourceTrace}
    (actual : Execution (ThreadScheduling.Step schema live components) before sourceTrace after)
    (same : TraceMatches trace sourceTrace) (cpu reader : Nat)
    (unique : ∀ one two, after.running one = after.running two → one = two)
    (owner : after.running reader = before.running cpu) : reader = X86Program.destination trace cpu :=
  unique reader _ (owner.trans (matched_context_execution actual same cpu).symm)

theorem scheduled_refinement (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Replacement.TypedFields.Authority) (components : Replacement.InterleavedCalls.Components)
    {before after trace} (model : ThreadScheduling.State) (continuations : Nat → List Replacement.InterleavedCalls.Instruction)
    (certified : Replacement.InterleavedCalls.Certified (NativeCells.indexedSchema schema) authority components)
    (typed : ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components model)
    (ready : X86Program.GlobalReady native before) (actual : Execution (X86Program.ScheduledStep native) before trace after)
    (related : SchedulerRelated continuations model before)
    (writers : ∀ event ∈ trace, scheduledWritten schema live (some event)) :
    ∃ final sourceTrace, Execution (ThreadScheduling.Step (NativeCells.indexedSchema schema) live components) model sourceTrace final ∧
      TraceMatches trace sourceTrace ∧ SchedulerRelated continuations final after ∧
      ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components final ∧
      X86Program.GlobalReady native after ∧ NativeCells.Typed schema live after.memory := by
  induction actual generalizing model with
  | @nil initial =>
    have finite : NativeCells.Typed schema live initial.memory := by
      apply NativeCells.typed_of_logical schema live
      rw [← related.1]
      exact typed.shared
    exact ⟨model, [], .nil _, .nil, related, typed, ready, finite⟩
  | @cons before middle after event trace first rest ih =>
    have written : scheduledWritten schema live event := by
      cases event with
      | none => trivial
      | some event => exact writers event (by simp)
    obtain ⟨next, step, nextRelated, nextTyped, nextReady, _⟩ :=
      scheduled_step_refinement schema live authority components model continuations certified typed ready first related written
    obtain ⟨final, sourceTrace, history, same, finalRelated, finalTyped, finalReady, finite⟩ :=
      ih next nextTyped nextReady nextRelated (fun event member => writers event (by simp [member]))
    refine ⟨final, (scheduledLabel model event).toList ++ sourceTrace, .cons step history, ?_, finalRelated, finalTyped, finalReady, finite⟩
    cases event with
    | none => exact same
    | some event => exact .cons (observation_matches model event) same

theorem captured_scheduled_refinement {Context : Type} (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Replacement.TypedFields.Authority) (components : Replacement.InterleavedCalls.Components)
    (address : Provider → Entry → Nat) {before after trace} (selector : ScheduledSelection.State Context)
    (continuations : Nat → List Replacement.InterleavedCalls.Instruction)
    (certified : Replacement.InterleavedCalls.Certified (NativeCells.indexedSchema schema) authority components)
    (wf : RuleSelection.WellFormed selector)
    (typed : ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components selector.resource)
    (ready : X86Program.GlobalReady native before) (actual : Execution (X86Program.ScheduledStep native) before trace after)
    (related : SchedulerRelated continuations selector.resource before)
    (writers : ∀ event ∈ trace, scheduledWritten schema live (some event)) :
    ∃ final sourceTrace,
      Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .live) selector
        (sourceTrace.map ScheduledSelection.Observation.machine) final ∧
      Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .fixed) selector
        (sourceTrace.map ScheduledSelection.Observation.machine) final ∧
      TraceMatches trace sourceTrace ∧ SchedulerRelated continuations final.resource after ∧
      RuleSelection.WellFormed final ∧ ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components final.resource ∧
      X86Program.GlobalReady native after ∧ NativeCells.Typed schema live after.memory ∧
      final.active = selector.active ∧ final.queued = selector.queued ∧
      final.origins = selector.origins ∧ final.resident = selector.resident := by
  obtain ⟨resource, sourceTrace, history, same, relatedFinal, typedFinal, readyFinal, finite⟩ :=
    scheduled_refinement schema live authority components selector.resource continuations certified typed ready actual related writers
  have ordinary := trace_matches_background same
  let final := ThreadScheduling.withResource selector resource
  have run : Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .live) selector
      (sourceTrace.map ScheduledSelection.Observation.machine) final :=
    ScheduledSelection.background_execution selector history ordinary
  have reference := ScheduledSelection.consistency wf run
  exact ⟨final, sourceTrace, run, reference.2, same, relatedFinal, reference.1, typedFinal,
    readyFinal, finite, rfl, rfl, rfl, rfl⟩

theorem scheduled_background (model : ThreadScheduling.State) (event : Option X86Program.ScheduledEvent) :
    ScheduledSelection.Background (scheduledLabel model event) := by
  cases event with
  | none => trivial
  | some event => exact matches_background (observation_matches model event)

theorem scheduled_run_refinement (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Replacement.TypedFields.Authority) (components : Replacement.InterleavedCalls.Components)
    (states : Nat → X86Program.Global Instruction) (labels : Nat → Option X86Program.ScheduledEvent)
    (model : ThreadScheduling.State) (continuations : Nat → List Replacement.InterleavedCalls.Instruction)
    (certified : Replacement.InterleavedCalls.Certified (NativeCells.indexedSchema schema) authority components)
    (typed : ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components model)
    (initial : X86Program.GlobalReady native (states 0)) (actual : Run (X86Program.ScheduledStep native) states labels)
    (related : SchedulerRelated continuations model (states 0))
    (writers : ∀ turn, scheduledWritten schema live (labels turn)) :
    ∃ models : Nat → ThreadScheduling.State, models 0 = model ∧
      Run (ThreadScheduling.Step (NativeCells.indexedSchema schema) live components) models
        (fun turn => scheduledLabel (models turn) (labels turn)) ∧
      (∀ turn, SchedulerRelated continuations (models turn) (states turn)) ∧
      (∀ turn, ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components (models turn)) ∧
      (∀ turn, X86Program.GlobalReady native (states turn)) ∧
      (∀ turn, NativeCells.Typed schema live (states turn).memory) ∧
      Run (RuleTSO.WithIdle X86TSO.Step) (fun turn => (states turn).memory) (fun turn => X86Program.memoryLabel (labels turn)) := by
  classical
  have physical := X86Program.scheduled_run states labels initial actual
  let Valid (turn : Nat) := { current : ThreadScheduling.State // SchedulerRelated continuations current (states turn) ∧
    ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components current }
  have existsNext (turn : Nat) (current : Valid turn) :=
    scheduled_step_refinement schema live authority components current.val continuations certified current.property.2
      (physical.1 turn) (actual turn) current.property.1 (writers turn)
  let successor (turn : Nat) (current : Valid turn) : Valid (turn + 1) :=
    ⟨Classical.choose (existsNext turn current), (Classical.choose_spec (existsNext turn current)).2.1,
      (Classical.choose_spec (existsNext turn current)).2.2.1⟩
  let lifted : (turn : Nat) → Valid turn := Nat.rec (motive := Valid) ⟨model, related, typed⟩ successor
  have edges : Run (ThreadScheduling.Step (NativeCells.indexedSchema schema) live components)
      (fun turn => (lifted turn).val) (fun turn => scheduledLabel (lifted turn).val (labels turn)) := by
    intro turn
    dsimp only [lifted]
    exact (Classical.choose_spec (existsNext turn (lifted turn))).1
  have finite : ∀ turn, NativeCells.Typed schema live (states turn).memory := by
    intro turn
    apply NativeCells.typed_of_logical schema live
    rw [← (lifted turn).property.1.1]
    exact (lifted turn).property.2.shared
  refine ⟨(fun turn => (lifted turn).val), ?_, edges, (fun turn => (lifted turn).property.1),
    (fun turn => (lifted turn).property.2), physical.1, finite, physical.2⟩
  dsimp only [lifted]
  rfl

theorem captured_scheduled_run {Context : Type} (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Replacement.TypedFields.Authority) (components : Replacement.InterleavedCalls.Components)
    (address : Provider → Entry → Nat) (states : Nat → X86Program.Global Instruction) (labels : Nat → Option X86Program.ScheduledEvent)
    (selector : ScheduledSelection.State Context) (continuations : Nat → List Replacement.InterleavedCalls.Instruction)
    (certified : Replacement.InterleavedCalls.Certified (NativeCells.indexedSchema schema) authority components)
    (wf : RuleSelection.WellFormed selector)
    (typed : ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components selector.resource)
    (initial : X86Program.GlobalReady native (states 0)) (actual : Run (X86Program.ScheduledStep native) states labels)
    (related : SchedulerRelated continuations selector.resource (states 0))
    (writers : ∀ turn, scheduledWritten schema live (labels turn)) :
    ∃ models : Nat → ScheduledSelection.State Context, models 0 = selector ∧
      Run (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .live) models
        (fun turn => (scheduledLabel (models turn).resource (labels turn)).map ScheduledSelection.Observation.machine) ∧
      Run (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .fixed) models
        (fun turn => (scheduledLabel (models turn).resource (labels turn)).map ScheduledSelection.Observation.machine) ∧
      (∀ turn, SchedulerRelated continuations (models turn).resource (states turn)) ∧
      (∀ turn, RuleSelection.WellFormed (models turn)) ∧
      (∀ turn, ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components (models turn).resource) ∧
      (∀ turn, X86Program.GlobalReady native (states turn)) ∧ (∀ turn, NativeCells.Typed schema live (states turn).memory) ∧
      (∀ turn, (models turn).active = selector.active ∧ (models turn).queued = selector.queued ∧
        (models turn).origins = selector.origins ∧ (models turn).resident = selector.resident) ∧
      Run (RuleTSO.WithIdle X86TSO.Step) (fun turn => (states turn).memory) (fun turn => X86Program.memoryLabel (labels turn)) := by
  obtain ⟨resources, root, history, same, formed, ready, finite, physical⟩ :=
    scheduled_run_refinement schema live authority components states labels selector.resource continuations
      certified typed initial actual related writers
  let models := fun turn => ThreadScheduling.withResource selector (resources turn)
  have source : ∀ mode, Run (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address mode) models
      (fun turn => (scheduledLabel (resources turn) (labels turn)).map ScheduledSelection.Observation.machine) := by
    intro mode turn
    exact .background (models turn) _ (resources (turn + 1)) (history turn) (scheduled_background _ _)
  refine ⟨models, ?_, source .live, source .fixed, same,
    (fun turn => ThreadScheduling.rule_resource_wellformed selector (resources turn) wf), formed, ready, finite,
    (fun _ => ⟨rfl, rfl, rfl, rfl⟩), physical⟩
  change ThreadScheduling.withResource selector (resources 0) = selector
  rw [root]
  rfl

end Replacement.EBPFOS.FieldProgram
