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

end Replacement.EBPFOS.InterleavedCalls
