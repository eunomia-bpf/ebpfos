import Core.InterleavedCalls
import Instances.EBPFOS.TypedCalls
import Instances.EBPFOS.BufferedStores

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

theorem fetched_call_transition (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (components : Components) (s : Replacement.InterleavedCalls.State) (cpu encoded target framePointer : Nat)
    (function : Function) (rest : List Instruction) (freshStack : Nat → Nat) (memory : Bytes.Memory) (base : Nat)
    (head : (s.control cpu).code = .call target :: rest) (found : components target = some function)
    (allocated : live framePointer function.stackTag) (width : encoded < 2^32)
    (fetched : Scalar.Fetched memory (base + 8 * (s.control cpu).pc) (TypedCalls.callInstruction encoded))
    (resolved : Int.ofNat ((s.control cpu).pc + 1) + TypedCalls.signedImmediate encoded = Int.ofNat target) :
    Replacement.InterleavedCalls.Step schema live components s (some (.call cpu target))
      (enter s cpu target function rest framePointer freshStack) ∧
    TypedCalls.callTick (Scalar.instructionAt memory (base + 8 * (s.control cpu).pc)) framePointer freshStack (native s cpu) =
      some (native (enter s cpu target function rest framePointer freshStack) cpu) := by
  have decoded := decoded_call_transition schema live components s cpu encoded target framePointer function rest freshStack
    head found allocated width resolved
  rw [Scalar.fetched_instruction memory _ (TypedCalls.callInstruction encoded)
    (by simp [Scalar.Encodable, TypedCalls.callInstruction, width]) fetched]
  exact decoded

theorem fetched_exit_transition (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (components : Components) (s : Replacement.InterleavedCalls.State) (cpu : Nat) (frame : Frame) (rest : List Frame)
    (unreachable : List Instruction) (memory : Bytes.Memory) (base : Nat)
    (head : (s.control cpu).code = .exit :: unreachable) (saved : (s.control cpu).frames = frame :: rest)
    (fetched : Scalar.Fetched memory (base + 8 * (s.control cpu).pc) Scalar.exit) :
    Replacement.InterleavedCalls.Step schema live components s (some (.exit cpu frame.native.returnPC)) (leave s cpu frame rest) ∧
    TypedCalls.exitTick (Scalar.instructionAt memory (base + 8 * (s.control cpu).pc)) (native s cpu) =
      some (native (leave s cpu frame rest) cpu) := by
  exact ⟨(decoded_exit_transition schema live components s cpu frame rest unreachable head saved).1,
    (TypedCalls.fetched_exit_executes memory _ (native s cpu) fetched).trans (leave_native s cpu frame rest saved)⟩

/-- The actual scheduler EXIT commits precisely the native BPF ABI state
computed from the fetched bytes. No supplied returned-register equality. -/
theorem fetched_thread_exit {schema live components before after owner cpu pc}
    (actual : ThreadScheduling.Step schema live components before (some (.program owner (.exit cpu pc))) after)
    (memory : Bytes.Memory) (base : Nat)
    (fetched : Scalar.Fetched memory (base + 8 * (before.threads (before.running cpu)).control.pc) Scalar.exit) :
    TypedCalls.exitTick (Scalar.instructionAt memory (base + 8 * (before.threads (before.running cpu)).control.pc))
      (native (ThreadScheduling.view before) cpu) = some (native (ThreadScheduling.view after) cpu) := by
  cases actual with
  | program label next effect =>
    simp only [ThreadScheduling.actor]
    rw [ThreadScheduling.commit_native]
    generalize observed : some (Observation.exit cpu pc) = label at effect
    cases effect with
    | exit actor frame rest unreachable head saved =>
      cases observed
      exact (fetched_exit_transition schema live components (ThreadScheduling.view before) cpu frame rest unreachable memory base head saved fetched).2
    | field actor instruction rest head => cases instruction <;> cases observed
    | call => cases observed
    | environment event next actual rely => cases event <;> cases observed

theorem native_call_registers (physical : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (offset : BitVec 32) (cell : NativeCells.Cell) :
    TypedFields.nativeRegisters (X86Store.callIssue physical cpu context offset cell).2 = TypedFields.nativeRegisters context := by
  funext register
  by_cases valid : register < 11
  · simp [TypedFields.nativeRegisters, X86Store.callIssue, X86Store.view, put, valid,
      ImmediateJIT.register_map_not_rsp]
  · simp [TypedFields.nativeRegisters, valid]

theorem native_return_registers (physical : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine) :
    TypedFields.nativeRegisters (X86Store.returnIssue physical cpu context).2 = TypedFields.nativeRegisters context := by
  funext register
  by_cases valid : register < 11
  · simp [TypedFields.nativeRegisters, X86Store.returnIssue, X86Store.view, X86Control.execute, put, valid,
      ImmediateJIT.register_map_not_rsp]
  · simp [TypedFields.nativeRegisters, valid]

/-- Pair the ORIGINAL typed source CALL/frame with actual decoded BPF bytes
and the physical native CALL push. This is a pre-prologue frame boundary:
callee RBP/stack allocation and a complete post-call heap/register relation
are NOT asserted by this statement. Native target/return-site bindings and
source stack allocation remain separately named supplied interfaces. -/
theorem native_call_frame (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Replacement.TypedFields.Authority) (components : Components)
    (s : Replacement.InterleavedCalls.State) (cpu : Nat) (physical : NativeCells.Machine)
    (context : X86Immediate.Machine) (encoded target framePointer origin : Nat) (offset : BitVec 32)
    (function : Function) (rest : List Instruction) (freshStack : Nat → Nat)
    (sourceBytes : Bytes.Memory) (codeAddress : Nat → X86Immediate.Word) (cell : NativeCells.Cell)
    (certified : Replacement.InterleavedCalls.Certified schema authority components)
    (typed : Replacement.InterleavedCalls.WellFormed schema live authority components s)
    (head : (s.control cpu).code = .call target :: rest) (found : components target = some function)
    (allocated : live framePointer function.stackTag) (width : encoded < 2^32)
    (sourceFetched : Scalar.Fetched sourceBytes (origin + 8 * (s.control cpu).pc) (TypedCalls.callInstruction encoded))
    (sourceTarget : Int.ofNat ((s.control cpu).pc + 1) + TypedCalls.signedImmediate encoded = Int.ofNat target)
    (nativeFetched : X86Control.FetchedCall (X86Store.view physical cpu context) offset)
    (stackSlot : context.registers X86Control.rsp - 8 = NativeCells.address cell)
    (registers : s.data.registers cpu = TypedFields.nativeRegisters context)
    (returnSite : codeAddress ((s.control cpu).pc + 1) = context.pc + 5)
    (targetSite : context.pc + 5 + offset.signExtend 64 = codeAddress target) :
    let entered := enter s cpu target function rest framePointer freshStack
    let called := X86Store.callIssue physical cpu context offset cell
    Replacement.InterleavedCalls.Step schema live components s (some (.call cpu target)) entered ∧
      Replacement.InterleavedCalls.WellFormed schema live authority components entered ∧
      TypedCalls.callTick (Scalar.instructionAt sourceBytes (origin + 8 * (s.control cpu).pc)) framePointer freshStack (native s cpu) =
        some (native entered cpu) ∧
      X86Store.Step cpu (physical, context) (some (.store cpu cell (context.pc + 5))) called ∧
      called.2.pc = codeAddress target ∧ TypedFields.nativeRegisters called.2 = TypedFields.nativeRegisters context ∧
      ∃ frame : Frame, (entered.control cpu).frames = frame :: (s.control cpu).frames ∧
        frame.native.returnPC = (s.control cpu).pc + 1 ∧
        frame.native.registers = TypedFields.nativeRegisters context ∧ frame.native.stack = (s.control cpu).stack ∧
        X86Control.readWord called.2.memory (NativeCells.address cell) = codeAddress frame.native.returnPC := by
  have source := decoded_call_transition schema live components s cpu encoded target framePointer function rest freshStack
    head found allocated width sourceTarget
  have fetched := TypedCalls.fetched_call_executes sourceBytes (origin + 8 * (s.control cpu).pc) encoded target framePointer
    freshStack (native s cpu) width sourceFetched sourceTarget
  have rawExec : TypedCalls.callTick (Scalar.instructionAt sourceBytes (origin + 8 * (s.control cpu).pc)) framePointer freshStack (native s cpu) =
      some (native (enter s cpu target function rest framePointer freshStack) cpu) := by
    rw [enter_native]
    exact fetched.2
  have effects := X86Store.call_effects physical cpu context offset cell
  refine ⟨source.1, Replacement.InterleavedCalls.preservation certified typed source.1, rawExec,
    .call physical context offset cell nativeFetched stackSlot, targetSite, native_call_registers physical cpu context offset cell, ?_⟩
  refine ⟨⟨⟨(s.control cpu).pc + 1, s.data.registers cpu, (s.control cpu).stack⟩,
    s.data.types cpu, rest, (s.control cpu).output⟩, ?_, rfl, registers, rfl, ?_⟩
  · simp [enter, put]
  · change X86Control.readWord (X86Store.callIssue physical cpu context offset cell).2.memory (NativeCells.address cell) =
      codeAddress ((s.control cpu).pc + 1)
    rw [returnSite]
    exact effects.2.2.2.2.2

/-- The real return word follows from the ORIGINAL physical body history and
ownership/writer relies. The saved source frame supplies its code-address
interpretation, not a desired physical read result. Full callee register/heap
representation and real epilogue/context restoration remain separate. -/
theorem protected_native_exit (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Replacement.TypedFields.Authority) (components : Components)
    (model : Replacement.InterleavedCalls.State) (cpu : Nat) (frame : Frame) (frames : List Frame)
    (unreachable : List Instruction) (sourceBytes : Bytes.Memory) (origin : Nat)
    (physical : NativeCells.Machine) (caller : X86Immediate.Machine) (offset : BitVec 32) (cell : NativeCells.Cell)
    {after trace} (codeAddress : Nat → X86Immediate.Word)
    (certified : Replacement.InterleavedCalls.Certified schema authority components)
    (typed : Replacement.InterleavedCalls.WellFormed schema live authority components model)
    (head : (model.control cpu).code = .exit :: unreachable) (saved : (model.control cpu).frames = frame :: frames)
    (sourceFetched : Scalar.Fetched sourceBytes (origin + 8 * (model.control cpu).pc) Scalar.exit)
    (callFetched : X86Control.FetchedCall (X86Store.view physical cpu caller) offset)
    (callStack : caller.registers X86Control.rsp - 8 = NativeCells.address cell)
    (safe : NativeCells.OtherProtected (fun target => target = cell) cpu physical)
    (body : Execution (X86Store.Step cpu) (X86Store.callIssue physical cpu caller offset cell) trace after)
    (writers : ∀ event ∈ trace, ConcurrentFields.Written (NativeCells.Away (fun target => target = cell)) (some (NativeCells.logicalEvent event)))
    (retFetched : X86Control.Fetched (X86Store.view after.1 cpu after.2) .ret)
    (returnStack : after.2.registers X86Control.rsp = NativeCells.address cell)
    (returnSite : codeAddress frame.native.returnPC = caller.pc + 5) :
    let returned := leave model cpu frame frames
    let nativeReturned := X86Store.returnIssue after.1 cpu after.2
    Replacement.InterleavedCalls.Step schema live components model (some (.exit cpu frame.native.returnPC)) returned ∧
      Replacement.InterleavedCalls.WellFormed schema live authority components returned ∧
      TypedCalls.exitTick (Scalar.instructionAt sourceBytes (origin + 8 * (model.control cpu).pc)) (native model cpu) =
        some (native returned cpu) ∧
      Execution (X86Store.Step cpu) (physical, caller)
        (.store cpu cell (caller.pc + 5) :: (trace ++ [.load cpu cell (caller.pc + 5)])) nativeReturned ∧
      nativeReturned.2.pc = codeAddress frame.native.returnPC := by
  have source := decoded_exit_transition schema live components model cpu frame frames unreachable head saved
  have raw := Scalar.fetched_instruction sourceBytes (origin + 8 * (model.control cpu).pc) Scalar.exit
    (by simp [Scalar.Encodable, Scalar.exit]) sourceFetched
  have physicalReturn := X86Store.call_body_return physical cpu caller offset cell callFetched callStack safe body writers retFetched returnStack
  refine ⟨source.1, Replacement.InterleavedCalls.preservation certified typed source.1,
    ?_, physicalReturn.1, physicalReturn.2.1.trans returnSite.symm⟩
  rw [raw]
  exact source.2

def withMemory (s : Replacement.InterleavedCalls.State) (physical : NativeCells.Machine) : Replacement.InterleavedCalls.State :=
  {s with data := {s.data with shared := NativeCells.logical physical}}

/-- Native metadata is an ORIGINAL source environment store, with its actual
typed-value rely. The ALL-cell source memory changes with the physical FIFO;
it is neither hidden nor incorrectly declared unchanged. -/
theorem metadata_store (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Replacement.TypedFields.Authority) (components : Components)
    (model : Replacement.InterleavedCalls.State) (physical : NativeCells.Machine) (cpu : Nat)
    (cell : NativeCells.Cell) (value : X86Immediate.Word)
    (certified : Replacement.InterleavedCalls.Certified (NativeCells.indexedSchema schema) authority components)
    (typed : Replacement.InterleavedCalls.WellFormed (NativeCells.indexedSchema schema) live authority components model)
    (shared : model.data.shared = NativeCells.logical physical)
    (accepted : Replacement.TypedFields.Accepts live (schema (NativeCells.address cell).toNat) value.toNat) :
    let next := withMemory model (X86TSO.enqueue physical cpu (cell, value))
    Replacement.InterleavedCalls.Step (NativeCells.indexedSchema schema) live components model
      (some (.data (.store cpu cell.val value.toNat))) next ∧
      Replacement.InterleavedCalls.WellFormed (NativeCells.indexedSchema schema) live authority components next := by
  have effect : X86TSO.Step model.data.shared (some (.store cpu cell.val value.toNat))
      (NativeCells.logical (X86TSO.enqueue physical cpu (cell, value))) := by
    rw [shared]
    exact NativeCells.logical_step (.store physical cpu cell value)
  have written : ConcurrentFields.Written (fun point => Replacement.TypedFields.Accepts live (NativeCells.indexedSchema schema point))
      (some (.store cpu cell.val value.toNat)) := by
    change Replacement.TypedFields.Accepts live (NativeCells.indexedSchema schema cell.val) value.toNat
    rw [NativeCells.indexed_schema_at]
    exact accepted
  have action := Replacement.InterleavedCalls.Step.environment (components := components) model _ _ effect written
  exact ⟨action, Replacement.InterleavedCalls.preservation certified typed action⟩

theorem native_call_metadata (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Replacement.TypedFields.Authority) (components : Components)
    (model : Replacement.InterleavedCalls.State) (physical : NativeCells.Machine) (cpu : Nat)
    (context : X86Immediate.Machine) (offset : BitVec 32) (cell : NativeCells.Cell)
    (certified : Replacement.InterleavedCalls.Certified (NativeCells.indexedSchema schema) authority components)
    (typed : Replacement.InterleavedCalls.WellFormed (NativeCells.indexedSchema schema) live authority components model)
    (shared : model.data.shared = NativeCells.logical physical)
    (registers : model.data.registers cpu = TypedFields.nativeRegisters context)
    (accepted : Replacement.TypedFields.Accepts live (schema (NativeCells.address cell).toNat) (context.pc + 5).toNat)
    (fetched : X86Control.FetchedCall (X86Store.view physical cpu context) offset)
    (stack : context.registers X86Control.rsp - 8 = NativeCells.address cell) :
    let called := X86Store.callIssue physical cpu context offset cell
    let next := withMemory model called.1
    X86Store.NativeStep cpu (physical, context) (some (.store cpu cell (context.pc + 5))) called ∧
      Replacement.InterleavedCalls.Step (NativeCells.indexedSchema schema) live components model
        (some (.data (.store cpu cell.val (context.pc + 5).toNat))) next ∧
      Replacement.InterleavedCalls.WellFormed (NativeCells.indexedSchema schema) live authority components next ∧
      next.data.shared = NativeCells.logical called.1 ∧ next.control = model.control ∧
      next.data.registers cpu = TypedFields.nativeRegisters called.2 := by
  have source := metadata_store schema live authority components model physical cpu cell (context.pc + 5) certified typed shared accepted
  exact ⟨.physical (.call physical context offset cell fetched stack), source.1, source.2, rfl, rfl,
    registers.trans (native_call_registers physical cpu context offset cell).symm⟩

theorem frame_header_registers (physical : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (cell : NativeCells.Cell) :
    TypedFields.nativeRegisters (X86Store.frameHeader physical cpu context cell).2 =
      put (TypedFields.nativeRegisters context) 10 (context.registers X86Control.rsp - 8).toNat := by
  have effects := (X86Store.frame_header_effects physical cpu context cell).2.1
  have frameMap : ∀ bpf : Fin 11, ImmediateJIT.registerMap bpf = X86Control.rbp ↔ bpf.val = 10 := by decide
  funext register
  by_cases valid : register < 11
  · by_cases same : register = 10
    · subst register
      simp [TypedFields.nativeRegisters, effects, put, ImmediateJIT.registerMap, X86Control.rsp, X86Control.rbp]
    · simp [TypedFields.nativeRegisters, valid, effects, put, frameMap, ImmediateJIT.register_map_not_rsp, same]
  · have different : register ≠ 10 := by omega
    simp [TypedFields.nativeRegisters, valid, put, different]

/-- c642's ordinary PUSH RBP; MOV RBP,RSP inner header establishes a real new
BPF R10 and saved native RBP. The metadata store then ORIGINAL source CALL
give a two-observation source execution with matching ALL-cell shared memory.
Entry prelude/CFI, subsequent stack allocation and local-stack representation
are explicitly outside this inner-header theorem. -/
theorem frame_header_call (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Replacement.TypedFields.Authority) (components : Components)
    (model : Replacement.InterleavedCalls.State) (physical : NativeCells.Machine) (cpu : Nat)
    (context : X86Immediate.Machine) (cell : NativeCells.Cell) (target : Nat) (function : Function)
    (rest : List Instruction) (freshStack : Nat → Nat) (codeAddress : Nat → X86Immediate.Word)
    (certified : Replacement.InterleavedCalls.Certified (NativeCells.indexedSchema schema) authority components)
    (typed : Replacement.InterleavedCalls.WellFormed (NativeCells.indexedSchema schema) live authority components model)
    (shared : model.data.shared = NativeCells.logical physical)
    (registers : model.data.registers cpu = TypedFields.nativeRegisters context)
    (head : (model.control cpu).code = .call target :: rest) (found : components target = some function)
    (accepted : Replacement.TypedFields.Accepts live (schema (NativeCells.address cell).toNat) (context.registers X86Control.rbp).toNat)
    (allocated : live (NativeCells.address cell).toNat function.stackTag)
    (image : X86Store.HeaderFetched (X86Store.view physical cpu context))
    (separate : X86Store.HeaderSeparate context cell)
    (stack : context.registers X86Control.rsp - 8 = NativeCells.address cell)
    (bodySite : context.pc + 4 = codeAddress target) :
    let header := X86Store.frameHeader physical cpu context cell
    let stored := withMemory model header.1
    let entered := enter stored cpu target function rest (NativeCells.address cell).toNat freshStack
    Execution (X86Store.NativeStep cpu) (physical, context) [.store cpu cell (context.registers X86Control.rbp)] header ∧
      Execution (Replacement.InterleavedCalls.Step (NativeCells.indexedSchema schema) live components) model
        [.data (.store cpu cell.val (context.registers X86Control.rbp).toNat), .call cpu target] entered ∧
      Replacement.InterleavedCalls.WellFormed (NativeCells.indexedSchema schema) live authority components entered ∧
      entered.data.shared = NativeCells.logical header.1 ∧ entered.data.registers cpu = TypedFields.nativeRegisters header.2 ∧
      (entered.control cpu).pc = target ∧ header.2.pc = codeAddress target ∧
      ∃ frame : Frame, (entered.control cpu).frames = frame :: (model.control cpu).frames ∧
        frame.native.registers = TypedFields.nativeRegisters context ∧ frame.native.returnPC = (model.control cpu).pc + 1 ∧
        X86Control.readWord header.2.memory (NativeCells.address cell) = context.registers X86Control.rbp := by
  let stored := withMemory model (X86TSO.enqueue physical cpu (cell, context.registers X86Control.rbp))
  have metadata := metadata_store schema live authority components model physical cpu cell (context.registers X86Control.rbp)
    certified typed shared accepted
  have action : Replacement.InterleavedCalls.Step (NativeCells.indexedSchema schema) live components stored (some (.call cpu target))
      (enter stored cpu target function rest (NativeCells.address cell).toNat freshStack) :=
    .call stored cpu target function rest (NativeCells.address cell).toNat freshStack head found allocated
  have effects := X86Store.frame_header_effects physical cpu context cell
  refine ⟨X86Store.frame_header_image_execution physical cpu context cell image separate stack,
    Execution.cons metadata.1 (Execution.cons action (Execution.nil _)),
    Replacement.InterleavedCalls.preservation certified metadata.2 action, rfl, ?_, ?_, effects.1.trans bodySite, ?_⟩
  · rw [frame_header_registers, stack]
    simpa [enter, install, Replacement.TypedCalls.enter, native, withMemory, put] using
      congrArg (fun regs => put regs 10 (NativeCells.address cell).toNat) registers
  · simp [enter, Replacement.TypedCalls.enter, put]
  · refine ⟨⟨⟨(model.control cpu).pc + 1, model.data.registers cpu, (model.control cpu).stack⟩,
      model.data.types cpu, rest, (model.control cpu).output⟩, ?_, registers, rfl, effects.2.2.2.2⟩
    simp [enter, stored, withMemory, put]

theorem scheduled_metadata_store (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Replacement.TypedFields.Authority) (components : Components)
    (model : ThreadScheduling.State) (physical : NativeCells.Machine) (cpu : Nat)
    (cell : NativeCells.Cell) (value : X86Immediate.Word)
    (certified : Certified (NativeCells.indexedSchema schema) authority components)
    (typed : ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components model)
    (shared : model.shared = NativeCells.logical physical)
    (accepted : Replacement.TypedFields.Accepts live (schema (NativeCells.address cell).toNat) value.toNat) :
    let next := {model with shared := NativeCells.logical (X86TSO.enqueue physical cpu (cell, value))}
    ThreadScheduling.Step (NativeCells.indexedSchema schema) live components model
      (some (.program (model.running cpu) (.data (.store cpu cell.val value.toNat)))) next ∧
      ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components next ∧
      next.threads = model.threads ∧ next.running = model.running := by
  have source := metadata_store schema live (fun selected => authority (model.running selected)) components
    (ThreadScheduling.view model) physical cpu cell value (ThreadScheduling.view_certified model certified)
    (ThreadScheduling.view_typed model typed) shared accepted
  have action := ThreadScheduling.Step.program model (.data (.store cpu cell.val value.toNat)) _ source.1
  simp only [ThreadScheduling.actor, ThreadScheduling.eventCPU, withMemory, ThreadScheduling.commit_memory] at action
  exact ⟨action, ThreadScheduling.preservation certified typed action, rfl, rfl⟩

/-- Both native header effects update the original physical state. Source
metadata and CALL commit to the SAME logical thread through the old scheduler;
all other saved threads and the CPU-owner map remain intact. -/
theorem scheduled_frame_header_call (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Replacement.TypedFields.Authority) (components : Components)
    (model : ThreadScheduling.State) (physical : NativeCells.Machine) (cpu : Nat)
    (context : X86Immediate.Machine) (cell : NativeCells.Cell) (target : Nat) (function : Function)
    (rest : List Instruction) (freshStack : Nat → Nat) (codeAddress : Nat → X86Immediate.Word)
    (certified : Certified (NativeCells.indexedSchema schema) authority components)
    (typed : ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components model)
    (shared : model.shared = NativeCells.logical physical)
    (registers : (model.threads (model.running cpu)).registers = TypedFields.nativeRegisters context)
    (head : ((ThreadScheduling.view model).control cpu).code = .call target :: rest)
    (found : components target = some function)
    (accepted : Replacement.TypedFields.Accepts live (schema (NativeCells.address cell).toNat) (context.registers X86Control.rbp).toNat)
    (allocated : live (NativeCells.address cell).toNat function.stackTag)
    (image : X86Store.HeaderFetched (X86Store.view physical cpu context)) (separate : X86Store.HeaderSeparate context cell)
    (stack : context.registers X86Control.rsp - 8 = NativeCells.address cell) (bodySite : context.pc + 4 = codeAddress target) :
    let header := X86Store.frameHeader physical cpu context cell
    ∃ middle next,
      Execution (X86Store.NativeStep cpu) (physical, context) [.store cpu cell (context.registers X86Control.rbp)] header ∧
      ThreadScheduling.Step (NativeCells.indexedSchema schema) live components model
        (some (.program (model.running cpu) (.data (.store cpu cell.val (context.registers X86Control.rbp).toNat)))) middle ∧
      ThreadScheduling.Step (NativeCells.indexedSchema schema) live components middle
        (some (.program (model.running cpu) (.call cpu target))) next ∧
      ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components next ∧
      next.shared = NativeCells.logical header.1 ∧
      (next.threads (model.running cpu)).registers = TypedFields.nativeRegisters header.2 ∧
      (next.threads (model.running cpu)).control.pc = target ∧
      (next.threads (model.running cpu)).control.code = function.code ∧ header.2.pc = codeAddress target ∧
      middle.threads = model.threads ∧ next.running = model.running ∧
      (∀ other, other ≠ model.running cpu → next.threads other = model.threads other) ∧
      ∃ frame : Frame, (next.threads (model.running cpu)).control.frames = frame :: (model.threads (model.running cpu)).control.frames ∧
        frame.native.registers = TypedFields.nativeRegisters context ∧ frame.native.returnPC = (model.threads (model.running cpu)).control.pc + 1 := by
  let header := X86Store.frameHeader physical cpu context cell
  let middle : ThreadScheduling.State := {model with shared := NativeCells.logical header.1}
  let source := enter (withMemory (ThreadScheduling.view model) header.1) cpu target function rest (NativeCells.address cell).toNat freshStack
  let next := ThreadScheduling.commit middle cpu source
  have original := frame_header_call schema live (fun selected => authority (model.running selected)) components
    (ThreadScheduling.view model) physical cpu context cell target function rest freshStack codeAddress
    (ThreadScheduling.view_certified model certified) (ThreadScheduling.view_typed model typed) shared registers head found
    accepted allocated image separate stack bodySite
  obtain ⟨nativeRun, _, sourceTyped, sourceShared, sourceRegisters, sourcePC, nativePC, frame, saved, savedRegisters, returnPC, _⟩ := original
  have metadata := scheduled_metadata_store schema live authority components model physical cpu cell (context.registers X86Control.rbp)
    certified typed shared accepted
  have sourceCall : Replacement.InterleavedCalls.Step (NativeCells.indexedSchema schema) live components
      (ThreadScheduling.view middle) (some (.call cpu target)) source :=
    .call _ cpu target function rest (NativeCells.address cell).toNat freshStack head found allocated
  have call := ThreadScheduling.lift_program middle source (.call cpu target) certified metadata.2.1 sourceCall
  have projection : ThreadScheduling.view next = source := call.2.1
  refine ⟨middle, next, nativeRun, metadata.1, call.1, call.2.2, sourceShared, ?_, ?_, ?_, nativePC,
    rfl, rfl, ?_, frame, ?_, savedRegisters, returnPC⟩
  · change ((ThreadScheduling.view next).data.registers cpu) = _
    rw [projection]
    exact sourceRegisters
  · change ((ThreadScheduling.view next).control cpu).pc = _
    rw [projection]
    exact sourcePC
  · change ((ThreadScheduling.view next).control cpu).code = _
    rw [projection]
    simp [source, enter, put]
  · intro other different
    simp [next, ThreadScheduling.commit, middle, put, different]
  · change ((ThreadScheduling.view next).control cpu).frames = _
    rw [projection]
    exact saved

/-- The ordinary native header enters the provider selected by the existing
captured task. Metadata is background work; CALL is an actual selector action,
with matching live/fixed histories and exact retained queue/root leases. -/
theorem captured_frame_header_call {Context : Type} (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Replacement.TypedFields.Authority) (components : Components) (address : Provider → Entry → Nat)
    (selector : ScheduledSelection.State Context) (innerContext : Context) (cpu : Nat)
    (task : RuleSelection.Task) (entry : Entry) (provider : Provider) (physical : NativeCells.Machine)
    (context : X86Immediate.Machine) (cell : NativeCells.Cell) (function : Function)
    (rest : List Instruction) (freshStack : Nat → Nat) (codeAddress : Nat → X86Immediate.Word)
    (certified : Certified (NativeCells.indexedSchema schema) authority components)
    (wf : RuleSelection.WellFormed selector)
    (typed : ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components selector.resource)
    (active : selector.active (selector.resource.running cpu) = some task)
    (selected : RuleSelection.resolve .live selector task entry = some provider)
    (shared : selector.resource.shared = NativeCells.logical physical)
    (registers : (selector.resource.threads (selector.resource.running cpu)).registers = TypedFields.nativeRegisters context)
    (head : ((ThreadScheduling.view selector.resource).control cpu).code = .call (address provider entry) :: rest)
    (found : components (address provider entry) = some function)
    (accepted : Replacement.TypedFields.Accepts live (schema (NativeCells.address cell).toNat) (context.registers X86Control.rbp).toNat)
    (allocated : live (NativeCells.address cell).toNat function.stackTag)
    (image : X86Store.HeaderFetched (X86Store.view physical cpu context)) (separate : X86Store.HeaderSeparate context cell)
    (stack : context.registers X86Control.rsp - 8 = NativeCells.address cell)
    (bodySite : context.pc + 4 = codeAddress (address provider entry)) :
    let header := X86Store.frameHeader physical cpu context cell
    ∃ next,
      Execution (X86Store.NativeStep cpu) (physical, context) [.store cpu cell (context.registers X86Control.rbp)] header ∧
      Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .live) selector
        [.machine (.program (selector.resource.running cpu) (.data (.store cpu cell.val (context.registers X86Control.rbp).toNat))),
          .selection (.action (selector.resource.running cpu) task.origin task.choice.scope entry provider
            (.program (selector.resource.running cpu) (.call cpu (address provider entry))))] next ∧
      Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .fixed) selector
        [.machine (.program (selector.resource.running cpu) (.data (.store cpu cell.val (context.registers X86Control.rbp).toNat))),
          .selection (.action (selector.resource.running cpu) task.origin task.choice.scope entry provider
            (.program (selector.resource.running cpu) (.call cpu (address provider entry))))] next ∧
      RuleSelection.WellFormed next ∧ ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components next.resource ∧
      next.resource.shared = NativeCells.logical header.1 ∧
      (next.resource.threads (selector.resource.running cpu)).registers = TypedFields.nativeRegisters header.2 ∧
      (next.resource.threads (selector.resource.running cpu)).control.pc = address provider entry ∧
      (next.resource.threads (selector.resource.running cpu)).control.code = function.code ∧
      header.2.pc = codeAddress (address provider entry) ∧
      next.queued = selector.queued ∧ next.origins = selector.origins ∧ next.resident = selector.resident ∧
      next.active = put selector.active (selector.resource.running cpu) (some {task with localState := task.localState + 1}) ∧
      next.resource.running = selector.resource.running ∧
      (∀ other, other ≠ selector.resource.running cpu → next.resource.threads other = selector.resource.threads other) ∧
      ∃ frame : Frame, (next.resource.threads (selector.resource.running cpu)).control.frames =
        frame :: (selector.resource.threads (selector.resource.running cpu)).control.frames ∧
        frame.native.registers = TypedFields.nativeRegisters context ∧ frame.native.returnPC = (selector.resource.threads (selector.resource.running cpu)).control.pc + 1 := by
  obtain ⟨middle, resource, nativeRun, metadata, call, resourceTyped, sharedAfter, savedRegisters, sourcePC, sourceCode, nativePC,
    _, running, otherThreads, frames⟩ := scheduled_frame_header_call schema live authority components selector.resource physical cpu
      context cell (address provider entry) function rest freshStack codeAddress certified typed shared registers head found
      accepted allocated image separate stack bodySite
  have captured := ScheduledSelection.background_selected_call selector innerContext cpu task entry provider
    (.store cpu cell.val (context.registers X86Control.rbp).toNat) middle resource certified wf typed active selected metadata call
  let next := {selector with
    resource := resource
    active := put selector.active (selector.resource.running cpu) (some {task with localState := task.localState + 1})}
  exact ⟨next, nativeRun, captured.1, captured.2.1, captured.2.2.1, captured.2.2.2.1, sharedAfter, savedRegisters,
    sourcePC, sourceCode, nativePC, rfl, rfl, rfl, rfl, running, otherThreads, frames⟩

/-- Native header entry after arbitrary ORIGINAL combined history uses the
provider of the immutable captured origin, including queued/resumed work and
rule/context migrations in that history. Only this header's native execution
is claimed; native correspondence for the supplied prefix remains separate. -/
theorem historical_frame_header_call {Context : Type} (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Replacement.TypedFields.Authority) (components : Components) (address : Provider → Entry → Nat)
    (initial selector : ScheduledSelection.State Context) (history : List ScheduledSelection.Observation)
    (innerContext : Context) (cpu : Nat) (task : RuleSelection.Task) (root : Nat) (origin : RuleSelection.Origin Context)
    (entry : Entry) (provider : Provider) (physical : NativeCells.Machine) (context : X86Immediate.Machine)
    (cell : NativeCells.Cell) (function : Function) (rest : List Instruction) (freshStack : Nat → Nat)
    (codeAddress : Nat → X86Immediate.Word)
    (certified : Certified (NativeCells.indexedSchema schema) authority components)
    (wf : RuleSelection.WellFormed initial)
    (typed : ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components initial.resource)
    (prior : Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .live) initial history selector)
    (recorded : initial.origins root = some origin)
    (active : selector.active (selector.resource.running cpu) = some task) (lineage : task.origin = root)
    (chosen : origin.choice.entries entry = some provider)
    (shared : selector.resource.shared = NativeCells.logical physical)
    (registers : (selector.resource.threads (selector.resource.running cpu)).registers = TypedFields.nativeRegisters context)
    (head : ((ThreadScheduling.view selector.resource).control cpu).code = .call (address provider entry) :: rest)
    (found : components (address provider entry) = some function)
    (accepted : Replacement.TypedFields.Accepts live (schema (NativeCells.address cell).toNat) (context.registers X86Control.rbp).toNat)
    (allocated : live (NativeCells.address cell).toNat function.stackTag)
    (image : X86Store.HeaderFetched (X86Store.view physical cpu context)) (separate : X86Store.HeaderSeparate context cell)
    (stack : context.registers X86Control.rsp - 8 = NativeCells.address cell)
    (bodySite : context.pc + 4 = codeAddress (address provider entry)) :
    let header := X86Store.frameHeader physical cpu context cell
    let suffix := [ScheduledSelection.Observation.machine (.program (selector.resource.running cpu)
        (.data (.store cpu cell.val (context.registers X86Control.rbp).toNat))),
      .selection (.action (selector.resource.running cpu) task.origin task.choice.scope entry provider
        (.program (selector.resource.running cpu) (.call cpu (address provider entry))))]
    ∃ next,
      Execution (X86Store.NativeStep cpu) (physical, context) [.store cpu cell (context.registers X86Control.rbp)] header ∧
      Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .live) initial (history ++ suffix) next ∧
      Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .fixed) initial (history ++ suffix) next ∧
      RuleSelection.WellFormed next ∧ ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components next.resource ∧
      task.choice = origin.choice ∧ next.origins root = some origin ∧ next.resident provider ∧
      next.queued = selector.queued ∧
      next.active (selector.resource.running cpu) = some {task with localState := task.localState + 1} ∧
      next.resource.shared = NativeCells.logical header.1 ∧
      (next.resource.threads (selector.resource.running cpu)).registers = TypedFields.nativeRegisters header.2 ∧
      (next.resource.threads (selector.resource.running cpu)).control.pc = address provider entry ∧
      (next.resource.threads (selector.resource.running cpu)).control.code = function.code ∧
      header.2.pc = codeAddress (address provider entry) ∧ next.resource.running = selector.resource.running ∧
      ∃ frame : Frame, (next.resource.threads (selector.resource.running cpu)).control.frames =
        frame :: (selector.resource.threads (selector.resource.running cpu)).control.frames ∧
        frame.native.registers = TypedFields.nativeRegisters context ∧ frame.native.returnPC = (selector.resource.threads (selector.resource.running cpu)).control.pc + 1 := by
  have original := ScheduledSelection.joint_execution certified wf typed prior
  have configuration := ScheduledSelection.active_configuration wf prior recorded active lineage
  have selected : RuleSelection.resolve .live selector task entry = some provider := by
    change task.choice.entries entry = some provider
    rw [configuration.1]
    exact chosen
  obtain ⟨next, nativeRun, liveRun, fixedRun, formed, resourceTyped, sharedAfter, savedRegisters, sourcePC, sourceCode, nativePC,
    queued, origins, resident, activeMap, running, _, frames⟩ :=
      captured_frame_header_call schema live authority components address selector innerContext cpu task entry provider physical
        context cell function rest freshStack codeAddress certified original.1 original.2.1 active selected shared registers head found
        accepted allocated image separate stack bodySite
  refine ⟨next, nativeRun, prior.append liveRun, original.2.2.1.append fixedRun, formed, resourceTyped,
    configuration.1, ?_, ?_, queued, ?_, sharedAfter, savedRegisters, sourcePC, sourceCode, nativePC, running, frames⟩
  · rw [origins]
    exact ScheduledSelection.origin_history prior recorded
  · rw [resident]
    exact configuration.2.1 entry provider chosen
  · rw [activeMap]
    simp [put]

/-- The existing interleaved call machine executes one field LOAD with the
same native register update and physical forwarded value. Control-code binding
and the entire current source-register view are explicit input facts. -/
theorem native_load_transition (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (components : Components) (s : Replacement.InterleavedCalls.State) (cpu : Nat)
    (physical : NativeCells.Machine) (context : X86Immediate.Machine) (target base : Fin 11)
    (offset : X86Load.Displacement) (cell : NativeCells.Cell) (rest : List Instruction)
    (head : (s.control cpu).code = .field (.load target.val cell.val) :: rest)
    (shared : s.data.shared = NativeCells.logical physical)
    (registers : s.data.registers cpu = TypedFields.nativeRegisters context)
    (fetched : X86Load.Fetched (X86Store.view physical cpu context)
      ⟨ImmediateJIT.registerMap target, ImmediateJIT.registerMap base, offset⟩)
    (resolved : X86Load.address context
      ⟨ImmediateJIT.registerMap target, ImmediateJIT.registerMap base, offset⟩ = NativeCells.address cell) :
    let instruction : X86Load.Instruction :=
      ⟨ImmediateJIT.registerMap target, ImmediateJIT.registerMap base, offset⟩
    let nativeNext := X86Load.execute instruction (X86Load.encode instruction).length
      (X86Store.view physical cpu context)
    let next := fieldStep (NativeCells.indexedSchema schema) s cpu (.load target.val cell.val) rest
    X86Store.Step cpu (physical, context) (some (.load cpu cell (X86TSO.read physical cpu cell)))
        (physical, nativeNext) ∧
      Replacement.InterleavedCalls.Step (NativeCells.indexedSchema schema) live components s
        (some (.data (.load cpu cell.val (X86TSO.read physical cpu cell).toNat))) next ∧
      next.data.shared = NativeCells.logical physical ∧
      next.data.registers cpu = TypedFields.nativeRegisters nativeNext ∧
      (next.control cpu).pc = (s.control cpu).pc + 1 ∧ (next.control cpu).code = rest := by
  let instruction : X86Load.Instruction :=
    ⟨ImmediateJIT.registerMap target, ImmediateJIT.registerMap base, offset⟩
  have effects := BufferedStores.load_issue_refinement schema physical cpu context target base offset cell
    s.data (fields rest) shared registers fetched resolved
  have action : Replacement.InterleavedCalls.Step (NativeCells.indexedSchema schema) live components s
      (some (.data (ConcurrentFields.observation s.data cpu (.load target.val cell.val))))
      (fieldStep (NativeCells.indexedSchema schema) s cpu (.load target.val cell.val) rest) :=
    .field s cpu (.load target.val cell.val) rest head
  simp only [ConcurrentFields.observation, shared, NativeCells.logical_read] at action
  exact ⟨(X86Store.load_step physical cpu context instruction cell fetched resolved).1, action,
    effects.1, effects.2, by simp [fieldStep, Replacement.put], by simp [fieldStep, Replacement.put]⟩

/-- Saving the actual LOAD result uses the existing scheduler's unique owner.
After migration the saved result follows that logical thread, while the SAME
physical memory and CPU FIFOs stay in place. This does not assert a hardware
context-switch implementation or forwarding from the previous CPU after moving. -/
theorem scheduled_native_load (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Replacement.TypedFields.Authority) (components : Components)
    (s : ThreadScheduling.State) (cpu : Nat) (physical : NativeCells.Machine)
    (context : X86Immediate.Machine) (target base : Fin 11) (offset : X86Load.Displacement)
    (cell : NativeCells.Cell) (rest : List Instruction)
    (certified : Certified (NativeCells.indexedSchema schema) authority components)
    (wf : ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components s)
    (head : ((ThreadScheduling.view s).control cpu).code = .field (.load target.val cell.val) :: rest)
    (shared : s.shared = NativeCells.logical physical)
    (registers : (s.threads (s.running cpu)).registers = TypedFields.nativeRegisters context)
    (fetched : X86Load.Fetched (X86Store.view physical cpu context)
      ⟨ImmediateJIT.registerMap target, ImmediateJIT.registerMap base, offset⟩)
    (resolved : X86Load.address context
      ⟨ImmediateJIT.registerMap target, ImmediateJIT.registerMap base, offset⟩ = NativeCells.address cell) :
    let instruction : X86Load.Instruction :=
      ⟨ImmediateJIT.registerMap target, ImmediateJIT.registerMap base, offset⟩
    let nativeNext := X86Load.execute instruction (X86Load.encode instruction).length
      (X86Store.view physical cpu context)
    ∃ next,
      X86Store.Step cpu (physical, context) (some (.load cpu cell (X86TSO.read physical cpu cell)))
        (physical, nativeNext) ∧
      ThreadScheduling.Step (NativeCells.indexedSchema schema) live components s
        (some (.program (s.running cpu) (.data (.load cpu cell.val (X86TSO.read physical cpu cell).toNat)))) next ∧
      next.shared = NativeCells.logical physical ∧
      (next.threads (s.running cpu)).registers = TypedFields.nativeRegisters nativeNext ∧
      ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components next ∧
      next.running = s.running ∧
      (∀ thread, thread ≠ s.running cpu → next.threads thread = s.threads thread) ∧
      ∀ destination, ∃ moved,
        ThreadScheduling.Step (NativeCells.indexedSchema schema) live components next
          (some (.migrated cpu destination (next.running cpu) (next.running destination))) moved ∧
        (ThreadScheduling.view moved).data.registers destination = TypedFields.nativeRegisters nativeNext ∧
        moved.shared = NativeCells.logical physical ∧
        ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components moved := by
  let operation : Replacement.TypedFields.Instruction := .load target.val cell.val
  let localNext := fieldStep (NativeCells.indexedSchema schema) (ThreadScheduling.view s) cpu operation rest
  let next := ThreadScheduling.commit s cpu localNext
  have effects := native_load_transition schema live components (ThreadScheduling.view s) cpu physical context
    target base offset cell rest head shared registers fetched resolved
  have action : ThreadScheduling.Step (NativeCells.indexedSchema schema) live components s
      (some (.program (s.running cpu) (.data (.load cpu cell.val (X86TSO.read physical cpu cell).toNat)))) next :=
    .program s (.data (.load cpu cell.val (X86TSO.read physical cpu cell).toNat)) localNext effects.2.1
  have formed := ThreadScheduling.preservation certified wf action
  have saved : (next.threads (s.running cpu)).registers = TypedFields.nativeRegisters
      (X86Load.execute ⟨ImmediateJIT.registerMap target, ImmediateJIT.registerMap base, offset⟩
        (X86Load.encode ⟨ImmediateJIT.registerMap target, ImmediateJIT.registerMap base, offset⟩).length
        (X86Store.view physical cpu context)) := by
    simpa only [next, ThreadScheduling.commit, Replacement.put, if_pos rfl, ThreadScheduling.take] using effects.2.2.2.1
  refine ⟨next, effects.1, action, effects.2.2.1, saved, formed, rfl, ?_, ?_⟩
  · intro thread different
    simp [next, ThreadScheduling.commit, Replacement.put, different]
  · intro destination
    let moved := ThreadScheduling.migrate next cpu destination
    refine ⟨moved, .migrate next cpu destination, ?_, effects.2.2.1,
      ThreadScheduling.migrate_typed next cpu destination formed⟩
    change (next.threads (moved.running destination)).registers = _
    rw [(ThreadScheduling.migrate_owners next cpu destination).2]
    exact saved

/-- The same native LOAD and subsequent migration are ordinary steps of the
existing combined captured-choice scheduler. Active/queued leases, root records
and residency are retained exactly; no dispatch/call bridge is assumed here. -/
theorem captured_native_load {Context : Type} (schema : Replacement.TypedFields.Schema)
    (live : Nat → Nat → Prop) (authority : Nat → Replacement.TypedFields.Authority)
    (components : Components) (address : Provider → Entry → Nat)
    (selector : ScheduledSelection.State Context) (cpu : Nat) (physical : NativeCells.Machine)
    (context : X86Immediate.Machine) (target base : Fin 11) (offset : X86Load.Displacement)
    (cell : NativeCells.Cell) (rest : List Instruction)
    (certified : Certified (NativeCells.indexedSchema schema) authority components)
    (wf : RuleSelection.WellFormed selector)
    (typed : ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components selector.resource)
    (head : ((ThreadScheduling.view selector.resource).control cpu).code = .field (.load target.val cell.val) :: rest)
    (shared : selector.resource.shared = NativeCells.logical physical)
    (registers : (selector.resource.threads (selector.resource.running cpu)).registers = TypedFields.nativeRegisters context)
    (fetched : X86Load.Fetched (X86Store.view physical cpu context)
      ⟨ImmediateJIT.registerMap target, ImmediateJIT.registerMap base, offset⟩)
    (resolved : X86Load.address context
      ⟨ImmediateJIT.registerMap target, ImmediateJIT.registerMap base, offset⟩ = NativeCells.address cell) :
    let instruction : X86Load.Instruction :=
      ⟨ImmediateJIT.registerMap target, ImmediateJIT.registerMap base, offset⟩
    let nativeNext := X86Load.execute instruction (X86Load.encode instruction).length
      (X86Store.view physical cpu context)
    ∃ next,
      X86Store.Step cpu (physical, context) (some (.load cpu cell (X86TSO.read physical cpu cell)))
        (physical, nativeNext) ∧
      ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .live selector
        (some (.machine (.program (selector.resource.running cpu)
          (.data (.load cpu cell.val (X86TSO.read physical cpu cell).toNat))))) next ∧
      ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .fixed selector
        (some (.machine (.program (selector.resource.running cpu)
          (.data (.load cpu cell.val (X86TSO.read physical cpu cell).toNat))))) next ∧
      RuleSelection.WellFormed next ∧
      ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components next.resource ∧
      next.resource.shared = NativeCells.logical physical ∧
      (next.resource.threads (selector.resource.running cpu)).registers = TypedFields.nativeRegisters nativeNext ∧
      next.active = selector.active ∧ next.queued = selector.queued ∧
      next.origins = selector.origins ∧ next.resident = selector.resident ∧
      ∀ destination, ∃ moved,
        ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .live next
          (some (.machine (.migrated cpu destination (next.resource.running cpu)
            (next.resource.running destination)))) moved ∧
        ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .fixed next
          (some (.machine (.migrated cpu destination (next.resource.running cpu)
            (next.resource.running destination)))) moved ∧
        (ThreadScheduling.view moved.resource).data.registers destination = TypedFields.nativeRegisters nativeNext ∧
        moved.resource.shared = NativeCells.logical physical ∧ RuleSelection.WellFormed moved ∧
        ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components moved.resource ∧
        moved.active = selector.active ∧ moved.queued = selector.queued ∧
        moved.origins = selector.origins ∧ moved.resident = selector.resident := by
  obtain ⟨resource, nativeStep, program, sharedNext, saved, typedNext, _, _, migrations⟩ :=
    scheduled_native_load schema live authority components selector.resource cpu physical context target base
      offset cell rest certified typed head shared registers fetched resolved
  let next := ThreadScheduling.withResource selector resource
  have action : ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .live selector
      (some (.machine (.program (selector.resource.running cpu)
        (.data (.load cpu cell.val (X86TSO.read physical cpu cell).toNat))))) next :=
    .background selector _ resource program True.intro
  have formed := ScheduledSelection.selection_preservation wf action
  refine ⟨next, nativeStep, action, ScheduledSelection.reference_step wf action, formed,
    typedNext, sharedNext, saved, rfl, rfl, rfl, rfl, ?_⟩
  intro destination
  obtain ⟨movedResource, migration, loaded, sharedMoved, typedMoved⟩ := migrations destination
  let moved := ThreadScheduling.withResource next movedResource
  have actual : ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .live next
      (some (.machine (.migrated cpu destination (next.resource.running cpu)
        (next.resource.running destination)))) moved :=
    .background next _ movedResource migration True.intro
  exact ⟨moved, actual, ScheduledSelection.reference_step formed actual, loaded, sharedMoved,
    ScheduledSelection.selection_preservation formed actual, typedMoved, rfl, rfl, rfl, rfl⟩

/-- A fetched source-mapped STORE executes the original interleaved field
instruction, retaining all source registers and the actual enqueued word. -/
theorem native_store_transition (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (components : Components) (s : Replacement.InterleavedCalls.State) (cpu : Nat)
    (physical : NativeCells.Machine) (context : X86Immediate.Machine) (source base : Fin 11)
    (offset : X86Load.Displacement) (cell : NativeCells.Cell) (rest : List Instruction)
    (head : (s.control cpu).code = .field (.store cell.val source.val) :: rest)
    (shared : s.data.shared = NativeCells.logical physical)
    (registers : s.data.registers cpu = TypedFields.nativeRegisters context)
    (fetched : X86Store.Fetched (X86Store.view physical cpu context)
      ⟨ImmediateJIT.registerMap source, ImmediateJIT.registerMap base, offset⟩)
    (resolved : X86Load.address context
      ⟨ImmediateJIT.registerMap source, ImmediateJIT.registerMap base, offset⟩ = NativeCells.address cell) :
    let instruction : X86Store.Instruction :=
      ⟨ImmediateJIT.registerMap source, ImmediateJIT.registerMap base, offset⟩
    let issued := X86Store.issue physical cpu context instruction cell
    let next := fieldStep (NativeCells.indexedSchema schema) s cpu (.store cell.val source.val) rest
    X86Store.Step cpu (physical, context)
        (some (.store cpu cell (context.registers (ImmediateJIT.registerMap source)))) issued ∧
      Replacement.InterleavedCalls.Step (NativeCells.indexedSchema schema) live components s
        (some (.data (.store cpu cell.val (context.registers (ImmediateJIT.registerMap source)).toNat))) next ∧
      next.data.shared = NativeCells.logical issued.1 ∧
      next.data.registers cpu = TypedFields.nativeRegisters issued.2 ∧
      (next.control cpu).pc = (s.control cpu).pc + 1 ∧ (next.control cpu).code = rest := by
  let instruction : X86Store.Instruction :=
    ⟨ImmediateJIT.registerMap source, ImmediateJIT.registerMap base, offset⟩
  have value : s.data.registers cpu source.val = (context.registers instruction.target).toNat := by
    simpa [TypedFields.nativeRegisters, source.isLt, instruction] using congrFun registers source.val
  have effects := BufferedStores.store_issue_refinement schema physical cpu context instruction cell
    s.data source.val (fields rest) shared value
  have action : Replacement.InterleavedCalls.Step (NativeCells.indexedSchema schema) live components s
      (some (.data (ConcurrentFields.observation s.data cpu (.store cell.val source.val))))
      (fieldStep (NativeCells.indexedSchema schema) s cpu (.store cell.val source.val) rest) :=
    .field s cpu (.store cell.val source.val) rest head
  simp only [ConcurrentFields.observation, value] at action
  exact ⟨.store physical context instruction cell fetched resolved, action, effects, registers,
    by simp [fieldStep, Replacement.put], by simp [fieldStep, Replacement.put]⟩

theorem scheduled_native_store (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Replacement.TypedFields.Authority) (components : Components)
    (s : ThreadScheduling.State) (cpu : Nat) (physical : NativeCells.Machine)
    (context : X86Immediate.Machine) (source base : Fin 11) (offset : X86Load.Displacement)
    (cell : NativeCells.Cell) (rest : List Instruction)
    (certified : Certified (NativeCells.indexedSchema schema) authority components)
    (wf : ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components s)
    (head : ((ThreadScheduling.view s).control cpu).code = .field (.store cell.val source.val) :: rest)
    (shared : s.shared = NativeCells.logical physical)
    (registers : (s.threads (s.running cpu)).registers = TypedFields.nativeRegisters context)
    (fetched : X86Store.Fetched (X86Store.view physical cpu context)
      ⟨ImmediateJIT.registerMap source, ImmediateJIT.registerMap base, offset⟩)
    (resolved : X86Load.address context
      ⟨ImmediateJIT.registerMap source, ImmediateJIT.registerMap base, offset⟩ = NativeCells.address cell) :
    let instruction : X86Store.Instruction :=
      ⟨ImmediateJIT.registerMap source, ImmediateJIT.registerMap base, offset⟩
    let issued := X86Store.issue physical cpu context instruction cell
    ∃ next,
      X86Store.Step cpu (physical, context)
        (some (.store cpu cell (context.registers (ImmediateJIT.registerMap source)))) issued ∧
      ThreadScheduling.Step (NativeCells.indexedSchema schema) live components s
        (some (.program (s.running cpu)
          (.data (.store cpu cell.val (context.registers (ImmediateJIT.registerMap source)).toNat)))) next ∧
      next.shared = NativeCells.logical issued.1 ∧
      (next.threads (s.running cpu)).registers = TypedFields.nativeRegisters issued.2 ∧
      ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components next ∧
      NativeCells.Typed schema live issued.1 ∧ next.running = s.running ∧
      (∀ thread, thread ≠ s.running cpu → next.threads thread = s.threads thread) ∧
      ∀ destination, ∃ moved,
        ThreadScheduling.Step (NativeCells.indexedSchema schema) live components next
          (some (.migrated cpu destination (next.running cpu) (next.running destination))) moved ∧
        (ThreadScheduling.view moved).data.registers destination = TypedFields.nativeRegisters issued.2 ∧
        moved.shared = NativeCells.logical issued.1 ∧
        ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components moved := by
  let operation : Replacement.TypedFields.Instruction := .store cell.val source.val
  let localNext := fieldStep (NativeCells.indexedSchema schema) (ThreadScheduling.view s) cpu operation rest
  let next := ThreadScheduling.commit s cpu localNext
  have effects := native_store_transition schema live components (ThreadScheduling.view s) cpu physical context
    source base offset cell rest head shared registers fetched resolved
  have action : ThreadScheduling.Step (NativeCells.indexedSchema schema) live components s
      (some (.program (s.running cpu)
        (.data (.store cpu cell.val (context.registers (ImmediateJIT.registerMap source)).toNat)))) next :=
    .program s (.data (.store cpu cell.val (context.registers (ImmediateJIT.registerMap source)).toNat)) localNext effects.2.1
  have formed := ThreadScheduling.preservation certified wf action
  have physicalTyped : NativeCells.Typed schema live
      (X86Store.issue physical cpu context
        ⟨ImmediateJIT.registerMap source, ImmediateJIT.registerMap base, offset⟩ cell).1 := by
    apply NativeCells.typed_of_logical schema live
    rw [← effects.2.2.1]
    exact formed.shared
  have saved : (next.threads (s.running cpu)).registers = TypedFields.nativeRegisters
      (X86Store.issue physical cpu context
        ⟨ImmediateJIT.registerMap source, ImmediateJIT.registerMap base, offset⟩ cell).2 := by
    simpa only [next, ThreadScheduling.commit, Replacement.put, if_pos rfl, ThreadScheduling.take] using effects.2.2.2.1
  refine ⟨next, effects.1, action, effects.2.2.1, saved, formed, physicalTyped, rfl, ?_, ?_⟩
  · intro thread different
    simp [next, ThreadScheduling.commit, Replacement.put, different]
  · intro destination
    let moved := ThreadScheduling.migrate next cpu destination
    refine ⟨moved, .migrate next cpu destination, ?_, effects.2.2.1,
      ThreadScheduling.migrate_typed next cpu destination formed⟩
    change (next.threads (moved.running destination)).registers = _
    rw [(ThreadScheduling.migrate_owners next cpu destination).2]
    exact saved

def metadataTrace (model : ThreadScheduling.State) (trace : List (X86TSO.Event NativeCells.Cell X86Immediate.Word)) :
    List ThreadScheduling.Observation :=
  trace.map (fun event => ThreadScheduling.environmentObservation model (NativeCells.logicalEvent event))

/-- Every actual physical metadata event is an ORIGINAL source environment
step. This covers full save prefixes, not merely one handpicked store. -/
theorem scheduled_metadata_execution (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Replacement.TypedFields.Authority) (components : Components)
    (model : ThreadScheduling.State) (before after : NativeCells.Machine) {trace}
    (certified : Certified (NativeCells.indexedSchema schema) authority components)
    (typed : ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components model)
    (shared : model.shared = NativeCells.logical before)
    (actual : Execution X86TSO.Step before trace after)
    (writers : ∀ event ∈ trace, ConcurrentFields.Written
      (fun point => Replacement.TypedFields.Accepts live (NativeCells.indexedSchema schema point))
      (some (NativeCells.logicalEvent event))) :
    let next := {model with shared := NativeCells.logical after}
    Execution (ThreadScheduling.Step (NativeCells.indexedSchema schema) live components) model (metadataTrace model trace) next ∧
      ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components next ∧
      NativeCells.Typed schema live after := by
  have history := ThreadScheduling.environment_execution (components := components) model (NativeCells.logical_execution actual)
    (by intro event member; obtain ⟨original, present, rfl⟩ := List.mem_map.mp member; exact writers original present)
  have initial : {model with shared := NativeCells.logical before} = model := by rw [← shared]
  rw [initial] at history
  have run : Execution (ThreadScheduling.Step (NativeCells.indexedSchema schema) live components) model (metadataTrace model trace)
      {model with shared := NativeCells.logical after} := by
    simpa only [metadataTrace, List.map_map, Function.comp_def] using history
  have formed := ThreadScheduling.execution_typed certified typed run
  exact ⟨run, formed, NativeCells.typed_of_logical schema live after formed.shared⟩

theorem captured_metadata_execution {Context : Type} (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Replacement.TypedFields.Authority) (components : Components) (address : Provider → Entry → Nat)
    (selector : ScheduledSelection.State Context) (before after : NativeCells.Machine) {trace}
    (certified : Certified (NativeCells.indexedSchema schema) authority components)
    (wf : RuleSelection.WellFormed selector)
    (typed : ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components selector.resource)
    (shared : selector.resource.shared = NativeCells.logical before)
    (actual : Execution X86TSO.Step before trace after)
    (writers : ∀ event ∈ trace, ConcurrentFields.Written
      (fun point => Replacement.TypedFields.Accepts live (NativeCells.indexedSchema schema point))
      (some (NativeCells.logicalEvent event))) :
    let next := ThreadScheduling.withResource selector {selector.resource with shared := NativeCells.logical after}
    Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .live) selector
      ((metadataTrace selector.resource trace).map ScheduledSelection.Observation.machine) next ∧
      Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .fixed) selector
      ((metadataTrace selector.resource trace).map ScheduledSelection.Observation.machine) next ∧
      RuleSelection.WellFormed next ∧ ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components next.resource ∧
      NativeCells.Typed schema live after ∧ next.active = selector.active ∧ next.queued = selector.queued ∧
      next.origins = selector.origins ∧ next.resident = selector.resident := by
  have physical := scheduled_metadata_execution schema live authority components selector.resource before after certified typed shared actual writers
  have ordinary : ∀ event ∈ metadataTrace selector.resource trace, ScheduledSelection.Background (some event) := by
    intro event member
    obtain ⟨native, present, rfl⟩ := List.mem_map.mp member
    trivial
  have run := ScheduledSelection.background_execution (address := address) (mode := .live) selector physical.1 ordinary
  have reference := ScheduledSelection.consistency wf run
  exact ⟨run, reference.2, reference.1, physical.2.1, physical.2.2, rfl, rfl, rfl, rfl⟩

/-- Lift an ACTUAL finite physical flush execution, preserving all saved
contexts/running owners. No final logical heap or queue is guessed. -/
theorem scheduled_physical_flushes (schema : Replacement.TypedFields.Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Replacement.TypedFields.Authority) (components : Components)
    (s : ThreadScheduling.State) (before after : NativeCells.Machine)
    (certified : Certified (NativeCells.indexedSchema schema) authority components)
    (wf : ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components s)
    (shared : s.shared = NativeCells.logical before)
    (actual : Execution X86TSO.Step before [] after) :
    ∃ next, Execution (ThreadScheduling.Step (NativeCells.indexedSchema schema) live components) s [] next ∧
      next.shared = NativeCells.logical after ∧ next.threads = s.threads ∧ next.running = s.running ∧
      ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components next ∧
      NativeCells.Typed schema live after := by
  let next : ThreadScheduling.State := {s with shared := NativeCells.logical after}
  have logical : Execution X86TSO.Step (NativeCells.logical before) [] (NativeCells.logical after) :=
    NativeCells.logical_execution actual
  have unchanged : {s with shared := NativeCells.logical before} = s := by rw [← shared]
  have lifted : Execution (ThreadScheduling.Step (NativeCells.indexedSchema schema) live components) s [] next := by
    have run := ThreadScheduling.flush_execution (schema := NativeCells.indexedSchema schema)
      (live := live) (components := components) s logical rfl
    rw [unchanged] at run
    exact run
  have formed := ThreadScheduling.execution_typed certified wf lifted
  exact ⟨next, lifted, rfl, rfl, rfl, formed, NativeCells.typed_of_logical schema live after formed.shared⟩

theorem captured_physical_flushes {Context : Type} (schema : Replacement.TypedFields.Schema)
    (live : Nat → Nat → Prop) (authority : Nat → Replacement.TypedFields.Authority)
    (components : Components) (address : Provider → Entry → Nat)
    (selector : ScheduledSelection.State Context) (before after : NativeCells.Machine)
    (certified : Certified (NativeCells.indexedSchema schema) authority components)
    (wf : RuleSelection.WellFormed selector)
    (typed : ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components selector.resource)
    (shared : selector.resource.shared = NativeCells.logical before)
    (actual : Execution X86TSO.Step before [] after) :
    ∃ next,
      Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .live) selector [] next ∧
      Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .fixed) selector [] next ∧
      next.resource.shared = NativeCells.logical after ∧
      next.resource.threads = selector.resource.threads ∧ next.resource.running = selector.resource.running ∧
      RuleSelection.WellFormed next ∧
      ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components next.resource ∧
      NativeCells.Typed schema live after ∧ next.active = selector.active ∧ next.queued = selector.queued ∧
      next.origins = selector.origins ∧ next.resident = selector.resident := by
  obtain ⟨resource, run, sharedNext, threads, running, typedNext, physicalTyped⟩ :=
    scheduled_physical_flushes schema live authority components selector.resource before after certified typed shared actual
  let next := ThreadScheduling.withResource selector resource
  have lifted : Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .live)
      selector [] next := by
    have history := ScheduledSelection.background_execution (address := address) (mode := .live) selector run
      (by intro event member; cases member)
    exact history
  have reference := ScheduledSelection.consistency wf lifted
  exact ⟨next, lifted, reference.2, sharedNext, threads, running, reference.1, typedNext, physicalTyped,
    rfl, rfl, rfl, rfl⟩

/-- One fetched STORE, a migration, and an actual old-CPU FIFO flush execution
compose in the existing captured scheduler. Any old finite queue is allowed;
its writes flush before the newly issued word. This constructs a schedule and
does not assert that arbitrary interfering runs eventually drain. -/
theorem captured_store_migration_flush {Context : Type} (schema : Replacement.TypedFields.Schema)
    (live : Nat → Nat → Prop) (authority : Nat → Replacement.TypedFields.Authority)
    (components : Components) (address : Provider → Entry → Nat)
    (selector : ScheduledSelection.State Context) (cpu destination : Nat) (physical : NativeCells.Machine)
    (context : X86Immediate.Machine) (source base : Fin 11) (offset : X86Load.Displacement)
    (cell : NativeCells.Cell) (rest : List Instruction)
    (certified : Certified (NativeCells.indexedSchema schema) authority components)
    (wf : RuleSelection.WellFormed selector)
    (typed : ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components selector.resource)
    (head : ((ThreadScheduling.view selector.resource).control cpu).code = .field (.store cell.val source.val) :: rest)
    (shared : selector.resource.shared = NativeCells.logical physical)
    (registers : (selector.resource.threads (selector.resource.running cpu)).registers = TypedFields.nativeRegisters context)
    (fetched : X86Store.Fetched (X86Store.view physical cpu context)
      ⟨ImmediateJIT.registerMap source, ImmediateJIT.registerMap base, offset⟩)
    (resolved : X86Load.address context
      ⟨ImmediateJIT.registerMap source, ImmediateJIT.registerMap base, offset⟩ = NativeCells.address cell) :
    let instruction : X86Store.Instruction :=
      ⟨ImmediateJIT.registerMap source, ImmediateJIT.registerMap base, offset⟩
    let issued := X86Store.issue physical cpu context instruction cell
    let value := context.registers (ImmediateJIT.registerMap source)
    let finalPhysical : NativeCells.Machine :=
      ⟨Replacement.put (X86TSO.applyWrites (physical.buffers cpu) physical.memory) cell value,
        Replacement.put physical.buffers cpu []⟩
    let trace : List ThreadScheduling.Observation :=
      [.program (selector.resource.running cpu) (.data (.store cpu cell.val value.toNat)),
        .migrated cpu destination (selector.resource.running cpu) (selector.resource.running destination)]
    ∃ final,
      X86Store.Step cpu (physical, context) (some (.store cpu cell value)) issued ∧
      Execution X86TSO.Step issued.1 [] finalPhysical ∧
      Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .live)
        selector (trace.map ScheduledSelection.Observation.machine) final ∧
      Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .fixed)
        selector (trace.map ScheduledSelection.Observation.machine) final ∧
      final.resource.shared = NativeCells.logical finalPhysical ∧
      X86Control.readWord (NativeCells.pack finalPhysical.memory) (NativeCells.address cell) = value ∧
      finalPhysical.buffers cpu = [] ∧
      (∀ other, other ≠ cpu → finalPhysical.buffers other = physical.buffers other) ∧
      (ThreadScheduling.view final.resource).data.registers destination = TypedFields.nativeRegisters issued.2 ∧
      RuleSelection.WellFormed final ∧
      ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components final.resource ∧
      NativeCells.Typed schema live finalPhysical ∧
      final.active = selector.active ∧ final.queued = selector.queued ∧
      final.origins = selector.origins ∧ final.resident = selector.resident := by
  let instruction : X86Store.Instruction :=
    ⟨ImmediateJIT.registerMap source, ImmediateJIT.registerMap base, offset⟩
  let issued := X86Store.issue physical cpu context instruction cell
  let value := context.registers (ImmediateJIT.registerMap source)
  let finalPhysical : NativeCells.Machine :=
    ⟨Replacement.put (X86TSO.applyWrites (physical.buffers cpu) physical.memory) cell value,
      Replacement.put physical.buffers cpu []⟩
  let trace : List ThreadScheduling.Observation :=
    [.program (selector.resource.running cpu) (.data (.store cpu cell.val value.toNat)),
      .migrated cpu destination (selector.resource.running cpu) (selector.resource.running destination)]
  obtain ⟨stored, nativeStep, program, _, _, _, _, running, _, migrations⟩ :=
    scheduled_native_store schema live authority components selector.resource cpu physical context source base
      offset cell rest certified typed head shared registers fetched resolved
  obtain ⟨moved, migration, movedRegisters, movedShared, movedTyped⟩ := migrations destination
  rw [running] at migration
  have flushing := NativeCells.flush_enqueued_word physical cpu cell value
  obtain ⟨resource, flushes, sharedFinal, threadsFinal, runningFinal, typedFinal, physicalTyped⟩ :=
    scheduled_physical_flushes schema live authority components moved issued.1 finalPhysical
      certified movedTyped movedShared flushing.1
  have scheduler : Execution (ThreadScheduling.Step (NativeCells.indexedSchema schema) live components)
      selector.resource trace resource := .cons program (.cons migration flushes)
  let final := ThreadScheduling.withResource selector resource
  have actual : Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .live)
      selector (trace.map ScheduledSelection.Observation.machine) final := by
    apply ScheduledSelection.background_execution selector scheduler
    intro event member
    simp [trace] at member
    rcases member with same | same <;> subst event <;> trivial
  have reference := ScheduledSelection.consistency wf actual
  have saved : (ThreadScheduling.view resource).data.registers destination = TypedFields.nativeRegisters issued.2 := by
    change (resource.threads (resource.running destination)).registers = _
    rw [threadsFinal, runningFinal]
    exact movedRegisters
  exact ⟨final, nativeStep, flushing.1, actual, reference.2, sharedFinal, flushing.2.1,
    flushing.2.2.1, flushing.2.2.2, saved, reference.1, typedFinal, physicalTyped, rfl, rfl, rfl, rfl⟩

end Replacement.EBPFOS.InterleavedCalls
