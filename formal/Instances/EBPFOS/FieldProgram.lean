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

end Replacement.EBPFOS.FieldProgram
