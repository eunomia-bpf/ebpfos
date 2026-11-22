import Instances.EBPFOS.FieldProgram
import Instances.EBPFOS.NativeFrameJIT

namespace Replacement.EBPFOS.FrameGlobal
open Replacement.TypedFields

abbrev Global := X86Program.Global FieldProgram.Instruction

def headerState (s : Global) (cpu : Nat) (program : List FieldProgram.Instruction) (cell : NativeCells.Cell) : Global :=
  X86Program.replaceContext s cpu program (X86Store.frameHeader s.memory cpu (s.contexts cpu).2 cell)

def dispatchTrace {Context} (address : Provider → Entry → Nat) (selector : ScheduledSelection.State Context) (cpu : Nat) (task : RuleSelection.Task)
    (entry : Entry) (provider : Provider) (context : X86Immediate.Machine) (cell : NativeCells.Cell) : List ScheduledSelection.Observation :=
  [.machine (.program (selector.resource.running cpu) (.data (.store cpu cell.val (context.registers X86Control.rbp).toNat))),
    .selection (.action (selector.resource.running cpu) task.origin task.choice.scope entry provider
      (.program (selector.resource.running cpu) (.call cpu (address provider entry))))]

/-- The code relation itself derives an empty field segment at a CALL boundary.
Its saved logical continuation carries CALL; no CALL is smuggled into the old
field-only native instruction list. -/
theorem boundary_empty (continuations : Nat → List Replacement.InterleavedCalls.Instruction)
    (model : ThreadScheduling.State) (physical : Global) (cpu target : Nat) (rest : List Replacement.InterleavedCalls.Instruction)
    (related : FieldProgram.SchedulerRelated continuations model physical)
    (head : ((ThreadScheduling.view model).control cpu).code = .call target :: rest) :
    (physical.contexts cpu).1 = [] := by
  cases program : (physical.contexts cpu).1 with
  | nil => rfl
  | cons instruction tail =>
    have code := (related.2 cpu).2
    rw [head, program] at code
    simp only [FieldProgram.code, List.map_cons, List.cons_append] at code
    cases code

theorem entry_related (continuations : Nat → List Replacement.InterleavedCalls.Instruction)
    (calleeContinuation : List Replacement.InterleavedCalls.Instruction) (model next : ThreadScheduling.State)
    (physical : Global) (cpu : Nat) (program : List FieldProgram.Instruction) (actual : X86Program.State)
    (related : FieldProgram.SchedulerRelated continuations model physical)
    (unique : ∀ one two, model.running one = model.running two → one = two)
    (running : next.running = model.running)
    (otherThreads : ∀ other, other ≠ model.running cpu → next.threads other = model.threads other)
    (shared : next.shared = NativeCells.logical actual.1)
    (registers : (next.threads (model.running cpu)).registers = TypedFields.nativeRegisters actual.2)
    (code : (next.threads (model.running cpu)).control.code = FieldProgram.code program calleeContinuation) :
    FieldProgram.SchedulerRelated (put continuations (model.running cpu) calleeContinuation) next
      (X86Program.replaceContext physical cpu program actual) := by
  refine ⟨shared, ?_⟩
  intro other
  change (next.threads (next.running other)).registers = _ ∧ (next.threads (next.running other)).control.code = _
  rw [running]
  by_cases same : other = cpu
  · subst other
    simp only [X86Program.replace_context, put, if_pos rfl]
    exact ⟨registers, code⟩
  · have different : model.running other ≠ model.running cpu := fun equal => same (unique other cpu equal)
    rw [X86Program.replace_other physical cpu other program actual same, otherThreads _ different]
    simp only [put, if_neg different]
    exact related.2 other

/-- Install ONLY the actual header endpoint in the ORIGINAL Global. Every
Ready/image fact is derived from PRE-header images and fixed code protection.
The fixed region may also cover dormant caller/return windows. -/
theorem captured_header {Context : Type} (schema : Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Authority) (components : Replacement.InterleavedCalls.Components) (address : Provider → Entry → Nat)
    (selector : ScheduledSelection.State Context) (innerContext : Context) (physical : Global) (cpu : Nat)
    (task : RuleSelection.Task) (entry : Entry) (provider : Provider) (cell : NativeCells.Cell)
    (function : Replacement.InterleavedCalls.Function) (rest : List Replacement.InterleavedCalls.Instruction)
    (freshStack : Nat → Nat) (codeAddress : Nat → X86Immediate.Word)
    (program : List FieldProgram.Instruction) (continuations : Nat → List Replacement.InterleavedCalls.Instruction)
    (calleeContinuation : List Replacement.InterleavedCalls.Instruction) (regionCells : NativeCells.Cell → Prop)
    (certified : Replacement.InterleavedCalls.Certified (NativeCells.indexedSchema schema) authority components)
    (wf : RuleSelection.WellFormed selector)
    (typed : ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components selector.resource)
    (active : selector.active (selector.resource.running cpu) = some task)
    (selected : RuleSelection.resolve .live selector task entry = some provider)
    (related : FieldProgram.SchedulerRelated continuations selector.resource physical)
    (ready : X86Program.GlobalReady FieldProgram.native physical)
    (head : ((ThreadScheduling.view selector.resource).control cpu).code = .call (address provider entry) :: rest)
    (found : components (address provider entry) = some function)
    (compiled : function.code = FieldProgram.code program calleeContinuation)
    (accepted : Accepts live (schema (NativeCells.address cell).toNat) ((physical.contexts cpu).2.registers X86Control.rbp).toNat)
    (allocated : live (NativeCells.address cell).toNat function.stackTag)
    (image : X86Store.HeaderFetched (X86Store.view physical.memory cpu (physical.contexts cpu).2))
    (separate : X86Store.HeaderSeparate (physical.contexts cpu).2 cell)
    (stack : (physical.contexts cpu).2.registers X86Control.rsp - 8 = NativeCells.address cell)
    (bodySite : (physical.contexts cpu).2.pc + 4 = codeAddress (address provider entry))
    (safe : NativeCells.Protected regionCells physical.memory) (outside : ¬regionCells cell)
    (oldCode : ∀ point, X86Program.globalCode FieldProgram.native physical point → regionCells point)
    (newCode : ∀ point, X86Program.codeCells ((physical.contexts cpu).2.pc + 4) (program.map FieldProgram.native) point → regionCells point)
    (bodyImage : X86Program.Image cpu (program.map FieldProgram.native)
      (physical.memory, {(physical.contexts cpu).2 with pc := (physical.contexts cpu).2.pc + 4}))
    (bodyFits : X86Program.Fits (program.map FieldProgram.native) ((physical.contexts cpu).2.pc + 4))
    (bodySeparate : X86Program.Separated ((physical.contexts cpu).2.pc + 4) (program.map FieldProgram.native)) :
    let installed := headerState physical cpu program cell
    ∃ next,
      Execution (X86Store.NativeStep cpu) (physical.memory, (physical.contexts cpu).2)
        [.store cpu cell ((physical.contexts cpu).2.registers X86Control.rbp)]
        (X86Store.frameHeader physical.memory cpu (physical.contexts cpu).2 cell) ∧
      Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .live) selector
        (dispatchTrace address selector cpu task entry provider (physical.contexts cpu).2 cell) next ∧
      Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .fixed) selector
        (dispatchTrace address selector cpu task entry provider (physical.contexts cpu).2 cell) next ∧
      RuleSelection.WellFormed next ∧ ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components next.resource ∧
      X86Program.GlobalReady FieldProgram.native installed ∧ NativeCells.Protected regionCells installed.memory ∧
      FieldProgram.SchedulerRelated (put continuations (selector.resource.running cpu) calleeContinuation) next.resource installed ∧
      next.active = put selector.active (selector.resource.running cpu) (some {task with localState := task.localState + 1}) ∧
      next.queued = selector.queued ∧ next.origins = selector.origins ∧ next.resident = selector.resident := by
  obtain ⟨next, nativeRun, liveRun, fixedRun, formed, nextTyped, shared, registers, pc, code, nativePC,
    queued, origins, resident, activeMap, running, otherThreads, frames⟩ :=
      InterleavedCalls.captured_frame_header_call schema live authority components address selector innerContext cpu task entry provider
        physical.memory (physical.contexts cpu).2 cell function rest freshStack codeAddress certified wf typed active selected related.1
        (related.2 cpu).1 head found accepted allocated image separate stack bodySite
  have nativeReady := X86Program.frame_header_ready FieldProgram.native physical cpu program cell regionCells ready safe outside
    oldCode newCode bodyImage bodyFits bodySeparate
  have nextRelated := entry_related continuations calleeContinuation selector.resource next.resource physical cpu program
    (X86Store.frameHeader physical.memory cpu (physical.contexts cpu).2 cell) related typed.unique running otherThreads shared registers
    (code.trans compiled)
  exact ⟨next, nativeRun, liveRun, fixedRun, formed, nextTyped, nativeReady.1, nativeReady.2, nextRelated,
    activeMap, queued, origins, resident⟩

/-- Concrete captured header followed by ANY old all-CPU field/TSO/migration
execution. Readiness/whole-machine relatedness at the join are DERIVED from
initial contracts by captured_header; they are not supplied postconditions. -/
theorem captured_body {Context : Type} (schema : Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Authority) (components : Replacement.InterleavedCalls.Components) (address : Provider → Entry → Nat)
    (selector : ScheduledSelection.State Context) (innerContext : Context) (physical : Global) (cpu : Nat)
    (task : RuleSelection.Task) (entry : Entry) (provider : Provider) (cell : NativeCells.Cell)
    (function : Replacement.InterleavedCalls.Function) (rest : List Replacement.InterleavedCalls.Instruction)
    (freshStack : Nat → Nat) (codeAddress : Nat → X86Immediate.Word)
    (program : List FieldProgram.Instruction) (continuations : Nat → List Replacement.InterleavedCalls.Instruction)
    (calleeContinuation : List Replacement.InterleavedCalls.Instruction) (regionCells : NativeCells.Cell → Prop)
    (certified : Replacement.InterleavedCalls.Certified (NativeCells.indexedSchema schema) authority components)
    (wf : RuleSelection.WellFormed selector)
    (typed : ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components selector.resource)
    (active : selector.active (selector.resource.running cpu) = some task)
    (selected : RuleSelection.resolve .live selector task entry = some provider)
    (related : FieldProgram.SchedulerRelated continuations selector.resource physical)
    (ready : X86Program.GlobalReady FieldProgram.native physical)
    (head : ((ThreadScheduling.view selector.resource).control cpu).code = .call (address provider entry) :: rest)
    (found : components (address provider entry) = some function)
    (compiled : function.code = FieldProgram.code program calleeContinuation)
    (accepted : Accepts live (schema (NativeCells.address cell).toNat) ((physical.contexts cpu).2.registers X86Control.rbp).toNat)
    (allocated : live (NativeCells.address cell).toNat function.stackTag)
    (image : X86Store.HeaderFetched (X86Store.view physical.memory cpu (physical.contexts cpu).2))
    (separate : X86Store.HeaderSeparate (physical.contexts cpu).2 cell)
    (stack : (physical.contexts cpu).2.registers X86Control.rsp - 8 = NativeCells.address cell)
    (bodySite : (physical.contexts cpu).2.pc + 4 = codeAddress (address provider entry))
    (safe : NativeCells.Protected regionCells physical.memory) (outside : ¬regionCells cell)
    (oldCode : ∀ point, X86Program.globalCode FieldProgram.native physical point → regionCells point)
    (newCode : ∀ point, X86Program.codeCells ((physical.contexts cpu).2.pc + 4) (program.map FieldProgram.native) point → regionCells point)
    (bodyImage : X86Program.Image cpu (program.map FieldProgram.native)
      (physical.memory, {(physical.contexts cpu).2 with pc := (physical.contexts cpu).2.pc + 4}))
    (bodyFits : X86Program.Fits (program.map FieldProgram.native) ((physical.contexts cpu).2.pc + 4))
    (bodySeparate : X86Program.Separated ((physical.contexts cpu).2.pc + 4) (program.map FieldProgram.native))
    {after trace} (actual : Execution (X86Program.ScheduledStep FieldProgram.native) (headerState physical cpu program cell) trace after)
    (writers : ∀ event ∈ trace, FieldProgram.scheduledWritten schema live (some event))
    (codeWriters : ∀ event ∈ trace, ConcurrentFields.Written (NativeCells.Away regionCells)
      ((X86Program.memoryLabel (some event)).map NativeCells.logicalEvent)) :
    ∃ final sourceTrace,
      Execution (X86Store.NativeStep cpu) (physical.memory, (physical.contexts cpu).2)
        [.store cpu cell ((physical.contexts cpu).2.registers X86Control.rbp)]
        (X86Store.frameHeader physical.memory cpu (physical.contexts cpu).2 cell) ∧
      Execution X86TSO.Step physical.memory
        (.store cpu cell ((physical.contexts cpu).2.registers X86Control.rbp) :: X86Program.scheduledMemoryTrace trace) after.memory ∧
      Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .live) selector
        (dispatchTrace address selector cpu task entry provider (physical.contexts cpu).2 cell ++
          sourceTrace.map ScheduledSelection.Observation.machine) final ∧
      Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .fixed) selector
        (dispatchTrace address selector cpu task entry provider (physical.contexts cpu).2 cell ++
          sourceTrace.map ScheduledSelection.Observation.machine) final ∧
      FieldProgram.TraceMatches trace sourceTrace ∧
      FieldProgram.SchedulerRelated (put continuations (selector.resource.running cpu) calleeContinuation) final.resource after ∧
      RuleSelection.WellFormed final ∧ ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components final.resource ∧
      X86Program.GlobalReady FieldProgram.native after ∧ NativeCells.Typed schema live after.memory ∧
      NativeCells.Protected regionCells after.memory ∧
      (∀ point, regionCells point → after.memory.memory point = physical.memory.memory point) ∧
      final.active = put selector.active (selector.resource.running cpu) (some {task with localState := task.localState + 1}) ∧
      final.queued = selector.queued ∧ final.origins = selector.origins ∧ final.resident = selector.resident := by
  obtain ⟨entered, nativeRun, liveEntry, fixedEntry, formed, entryTyped, entryReady, entrySafe, entryRelated,
    entryActive, entryQueued, entryOrigins, entryResident⟩ := captured_header schema live authority components address selector innerContext
      physical cpu task entry provider cell function rest freshStack codeAddress program continuations calleeContinuation regionCells
      certified wf typed active selected related ready head found compiled accepted allocated image separate stack bodySite safe outside
      oldCode newCode bodyImage bodyFits bodySeparate
  obtain ⟨final, sourceTrace, liveBody, fixedBody, traceMatch, finalRelated, finalFormed, finalTyped, finalReady, nativeTyped,
    activeAfter, queuedAfter, originsAfter, residentAfter⟩ :=
      FieldProgram.captured_scheduled_refinement schema live authority components address entered
        (put continuations (selector.resource.running cpu) calleeContinuation) certified formed entryTyped entryReady actual entryRelated writers
  have fixedCode := X86Program.scheduled_protected_execution regionCells entryReady entrySafe actual codeWriters
  have memoryBody := X86Program.scheduled_memory_execution entryReady actual
  have memoryHeader := X86Store.native_memory_execution nativeRun
  refine ⟨final, sourceTrace, nativeRun, ?_, liveEntry.append liveBody, fixedEntry.append fixedBody, traceMatch, finalRelated,
    finalFormed, finalTyped, finalReady, nativeTyped, fixedCode.2.1, ?_, activeAfter.trans entryActive,
    queuedAfter.trans entryQueued, originsAfter.trans entryOrigins, residentAfter.trans entryResident⟩
  · exact memoryHeader.append memoryBody
  · intro point inside
    exact fixedCode.2.2 point inside

theorem captured_body_run {Context : Type} (schema : Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Authority) (components : Replacement.InterleavedCalls.Components) (address : Provider → Entry → Nat)
    (selector : ScheduledSelection.State Context) (innerContext : Context) (physical : Global) (cpu : Nat)
    (task : RuleSelection.Task) (entry : Entry) (provider : Provider) (cell : NativeCells.Cell)
    (function : Replacement.InterleavedCalls.Function) (rest : List Replacement.InterleavedCalls.Instruction)
    (freshStack : Nat → Nat) (codeAddress : Nat → X86Immediate.Word)
    (program : List FieldProgram.Instruction) (continuations : Nat → List Replacement.InterleavedCalls.Instruction)
    (calleeContinuation : List Replacement.InterleavedCalls.Instruction) (regionCells : NativeCells.Cell → Prop)
    (certified : Replacement.InterleavedCalls.Certified (NativeCells.indexedSchema schema) authority components)
    (wf : RuleSelection.WellFormed selector)
    (typed : ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components selector.resource)
    (active : selector.active (selector.resource.running cpu) = some task)
    (selected : RuleSelection.resolve .live selector task entry = some provider)
    (related : FieldProgram.SchedulerRelated continuations selector.resource physical)
    (ready : X86Program.GlobalReady FieldProgram.native physical)
    (head : ((ThreadScheduling.view selector.resource).control cpu).code = .call (address provider entry) :: rest)
    (found : components (address provider entry) = some function)
    (compiled : function.code = FieldProgram.code program calleeContinuation)
    (accepted : Accepts live (schema (NativeCells.address cell).toNat) ((physical.contexts cpu).2.registers X86Control.rbp).toNat)
    (allocated : live (NativeCells.address cell).toNat function.stackTag)
    (image : X86Store.HeaderFetched (X86Store.view physical.memory cpu (physical.contexts cpu).2))
    (separate : X86Store.HeaderSeparate (physical.contexts cpu).2 cell)
    (stack : (physical.contexts cpu).2.registers X86Control.rsp - 8 = NativeCells.address cell)
    (bodySite : (physical.contexts cpu).2.pc + 4 = codeAddress (address provider entry))
    (safe : NativeCells.Protected regionCells physical.memory) (outside : ¬regionCells cell)
    (oldCode : ∀ point, X86Program.globalCode FieldProgram.native physical point → regionCells point)
    (newCode : ∀ point, X86Program.codeCells ((physical.contexts cpu).2.pc + 4) (program.map FieldProgram.native) point → regionCells point)
    (bodyImage : X86Program.Image cpu (program.map FieldProgram.native)
      (physical.memory, {(physical.contexts cpu).2 with pc := (physical.contexts cpu).2.pc + 4}))
    (bodyFits : X86Program.Fits (program.map FieldProgram.native) ((physical.contexts cpu).2.pc + 4))
    (bodySeparate : X86Program.Separated ((physical.contexts cpu).2.pc + 4) (program.map FieldProgram.native))
    (states : Nat → Global) (labels : Nat → Option X86Program.ScheduledEvent)
    (start : states 0 = headerState physical cpu program cell)
    (actual : Run (X86Program.ScheduledStep FieldProgram.native) states labels)
    (writers : ∀ turn, FieldProgram.scheduledWritten schema live (labels turn))
    (codeWriters : ∀ turn, ConcurrentFields.Written (NativeCells.Away regionCells)
      ((X86Program.memoryLabel (labels turn)).map NativeCells.logicalEvent)) :
    ∃ entered, ∃ models : Nat → ScheduledSelection.State Context,
      Execution (X86Store.NativeStep cpu) (physical.memory, (physical.contexts cpu).2)
        [.store cpu cell ((physical.contexts cpu).2.registers X86Control.rbp)]
        (X86Store.frameHeader physical.memory cpu (physical.contexts cpu).2 cell) ∧
      Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .live) selector
        (dispatchTrace address selector cpu task entry provider (physical.contexts cpu).2 cell) entered ∧
      Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .fixed) selector
        (dispatchTrace address selector cpu task entry provider (physical.contexts cpu).2 cell) entered ∧
      models 0 = entered ∧
      Run (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .live) models
        (fun turn => (FieldProgram.scheduledLabel (models turn).resource (labels turn)).map ScheduledSelection.Observation.machine) ∧
      Run (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .fixed) models
        (fun turn => (FieldProgram.scheduledLabel (models turn).resource (labels turn)).map ScheduledSelection.Observation.machine) ∧
      (∀ turn, FieldProgram.SchedulerRelated (put continuations (selector.resource.running cpu) calleeContinuation) (models turn).resource (states turn) ∧
        RuleSelection.WellFormed (models turn) ∧
        ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components (models turn).resource ∧
        X86Program.GlobalReady FieldProgram.native (states turn) ∧ NativeCells.Typed schema live (states turn).memory ∧
        NativeCells.Protected regionCells (states turn).memory ∧
        (∀ point, regionCells point → (states turn).memory.memory point = physical.memory.memory point) ∧
        (models turn).active = put selector.active (selector.resource.running cpu) (some {task with localState := task.localState + 1}) ∧
        (models turn).queued = selector.queued ∧ (models turn).origins = selector.origins ∧ (models turn).resident = selector.resident) ∧
      Run (RuleTSO.WithIdle X86TSO.Step) (fun turn => (states turn).memory) (fun turn => X86Program.memoryLabel (labels turn)) := by
  obtain ⟨entered, nativeRun, liveEntry, fixedEntry, formed, entryTyped, entryReady, entrySafe, entryRelated,
    entryActive, entryQueued, entryOrigins, entryResident⟩ := captured_header schema live authority components address selector innerContext
      physical cpu task entry provider cell function rest freshStack codeAddress program continuations calleeContinuation regionCells
      certified wf typed active selected related ready head found compiled accepted allocated image separate stack bodySite safe outside
      oldCode newCode bodyImage bodyFits bodySeparate
  have firstReady : X86Program.GlobalReady FieldProgram.native (states 0) := by rw [start]; exact entryReady
  have firstSafe : NativeCells.Protected regionCells (states 0).memory := by rw [start]; exact entrySafe
  have firstRelated : FieldProgram.SchedulerRelated (put continuations (selector.resource.running cpu) calleeContinuation) entered.resource (states 0) := by
    rw [start]; exact entryRelated
  obtain ⟨models, initial, liveRun, fixedRun, allRelated, allFormed, allTyped, allReady, nativeTyped, metadata, physicalRun⟩ :=
    FieldProgram.captured_scheduled_run schema live authority components address states labels entered
      (put continuations (selector.resource.running cpu) calleeContinuation) certified formed entryTyped firstReady actual firstRelated writers
  have codeRun := X86Program.scheduled_protected_run regionCells states labels firstReady firstSafe actual codeWriters
  have memory : (states 0).memory.memory = physical.memory.memory := by rw [start]; rfl
  refine ⟨entered, models, nativeRun, liveEntry, fixedEntry, initial, liveRun, fixedRun, ?_, physicalRun⟩
  intro turn
  refine ⟨allRelated turn, allFormed turn, allTyped turn, allReady turn, nativeTyped turn, (codeRun turn).2.1,
    ?_, (metadata turn).1.trans entryActive, (metadata turn).2.1.trans entryQueued,
    (metadata turn).2.2.1.trans entryOrigins, (metadata turn).2.2.2.trans entryResident⟩
  intro point inside
  rw [(codeRun turn).2.2 point inside, memory]

def returnState (s : Global) (cpu : Nat) (program : List FieldProgram.Instruction) : Global :=
  X86Program.replaceContext s cpu program (X86Store.frameReturn s.memory cpu (s.contexts cpu).2)

theorem exit_boundary_empty (continuations : Nat → List Replacement.InterleavedCalls.Instruction)
    (model : ThreadScheduling.State) (physical : Global) (cpu : Nat) (unreachable : List Replacement.InterleavedCalls.Instruction)
    (related : FieldProgram.SchedulerRelated continuations model physical)
    (head : ((ThreadScheduling.view model).control cpu).code = .exit :: unreachable) :
    (physical.contexts cpu).1 = [] := by
  cases program : (physical.contexts cpu).1 with
  | nil => rfl
  | cons instruction tail =>
    have code := (related.2 cpu).2
    rw [head, program] at code
    simp only [FieldProgram.code, List.map_cons, List.cons_append] at code
    cases code

/-- Only R6..R9 remain a separate ABI premise here. R10 is derived from the
actual saved-RBP read; all caller-clobbered registers retain actual body bits.
The four-register premise is not a proof of real callee save/restore code. -/
theorem native_return_registers (physical : NativeCells.Machine) (cpu : Nat) (context caller : X86Immediate.Machine)
    (saved ret : NativeCells.Cell)
    (frame : context.registers X86Control.rbp = NativeCells.address saved)
    (adjacent : NativeCells.address saved + 8 = NativeCells.address ret)
    (savedWord : X86TSO.read physical cpu saved = caller.registers X86Control.rbp)
    (calleeFour : ∀ register : Fin 11, 6 ≤ register.val → register.val < 10 →
      context.registers (ImmediateJIT.registerMap register) = caller.registers (ImmediateJIT.registerMap register)) :
    TypedFields.nativeRegisters (X86Store.frameReturn physical cpu context).2 =
      Replacement.TypedCalls.returnRegisters (TypedFields.nativeRegisters caller) (TypedFields.nativeRegisters context) := by
  have effects := X86Store.frame_return_effects physical cpu context saved ret frame adjacent
  funext register
  by_cases valid : register < 11
  · by_cases ten : register = 10
    · subst register
      simpa [TypedFields.nativeRegisters, Replacement.TypedCalls.returnRegisters, Replacement.TypedCalls.CalleeSaved,
        ImmediateJIT.registerMap, X86Control.rbp] using congrArg BitVec.toNat (effects.2.2.1.trans savedWord)
    · have notFrame : ImmediateJIT.registerMap ⟨register, valid⟩ ≠ X86Control.rbp := by
        have domain : ∀ r : Fin 11, r.val ≠ 10 → ImmediateJIT.registerMap r ≠ X86Control.rbp := by decide
        exact domain _ ten
      have bits := congrArg BitVec.toNat (effects.2.2.2.2.2.2 _ notFrame (ImmediateJIT.register_map_not_rsp _))
      by_cases preserved : 6 ≤ register ∧ register ≤ 10
      · have four := congrArg BitVec.toNat (calleeFour ⟨register, valid⟩ preserved.1 (by dsimp only; omega))
        simpa [TypedFields.nativeRegisters, Replacement.TypedCalls.returnRegisters, Replacement.TypedCalls.CalleeSaved,
          valid, show register ≠ 0 by omega, preserved] using bits.trans four
      · by_cases zero : register = 0
        · subst register
          simpa [TypedFields.nativeRegisters, Replacement.TypedCalls.returnRegisters] using bits
        · simpa [TypedFields.nativeRegisters, Replacement.TypedCalls.returnRegisters, Replacement.TypedCalls.CalleeSaved,
            valid, preserved, zero] using bits
  · have outside : ¬Replacement.TypedCalls.CalleeSaved register := by unfold Replacement.TypedCalls.CalleeSaved; omega
    simp [TypedFields.nativeRegisters, Replacement.TypedCalls.returnRegisters, valid, outside, show register ≠ 0 by omega]

/-- Source EXIT ignores intermediate changes of callee-saved registers. The
real body R0..R5 bits, including its returned R0, must instead be retained. -/
theorem return_registers_callers (saved before after : X86Immediate.Machine)
    (callers : ∀ register : Fin 11, register.val < 6 →
      after.registers (ImmediateJIT.registerMap register) = before.registers (ImmediateJIT.registerMap register)) :
    Replacement.TypedCalls.returnRegisters (TypedFields.nativeRegisters saved) (TypedFields.nativeRegisters after) =
      Replacement.TypedCalls.returnRegisters (TypedFields.nativeRegisters saved) (TypedFields.nativeRegisters before) := by
  funext register
  by_cases valid : register < 11
  · by_cases callee : Replacement.TypedCalls.CalleeSaved register
    · have nonzero : register ≠ 0 := by unfold Replacement.TypedCalls.CalleeSaved at callee; omega
      simp [Replacement.TypedCalls.returnRegisters, nonzero, callee]
    · have small : register < 6 := by unfold Replacement.TypedCalls.CalleeSaved at callee; omega
      have same := congrArg BitVec.toNat (callers ⟨register, valid⟩ small)
      by_cases zero : register = 0
      · subst register
        simpa [Replacement.TypedCalls.returnRegisters, TypedFields.nativeRegisters] using same
      · simpa [Replacement.TypedCalls.returnRegisters, TypedFields.nativeRegisters, valid, callee, zero] using same
  · have outside : ¬Replacement.TypedCalls.CalleeSaved register := by unfold Replacement.TypedCalls.CalleeSaved; omega
    simp [Replacement.TypedCalls.returnRegisters, TypedFields.nativeRegisters, valid, outside, show register ≠ 0 by omega]

/-- A reconstruction lemma for an actually calculated return endpoint. The
concrete save/body/restore theorem below discharges the register/memory/PC
equalities; no post-return whole-machine relatedness or Ready is assumed. -/
theorem return_endpoint (schema : Schema) (live : Nat → Nat → Prop) (authority : Nat → Authority)
    (components : Replacement.InterleavedCalls.Components) (model : ThreadScheduling.State)
    (physical : Global) (cpu : Nat) (caller : X86Immediate.Machine) (actual : X86Program.State)
    (sourceFrame : Replacement.InterleavedCalls.Frame) (frames : List Replacement.InterleavedCalls.Frame)
    (unreachable : List Replacement.InterleavedCalls.Instruction) (codeAddress : Nat → X86Immediate.Word)
    (program : List FieldProgram.Instruction) (continuations : Nat → List Replacement.InterleavedCalls.Instruction)
    (callerContinuation : List Replacement.InterleavedCalls.Instruction) (regionCells : NativeCells.Cell → Prop)
    (certified : Replacement.InterleavedCalls.Certified (NativeCells.indexedSchema schema) authority components)
    (typed : ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components model)
    (related : FieldProgram.SchedulerRelated continuations model physical)
    (ready : X86Program.GlobalReady FieldProgram.native physical)
    (head : ((ThreadScheduling.view model).control cpu).code = .exit :: unreachable)
    (stackFrames : ((ThreadScheduling.view model).control cpu).frames = sourceFrame :: frames)
    (savedRegisters : sourceFrame.native.registers = TypedFields.nativeRegisters caller)
    (compiled : sourceFrame.code = FieldProgram.code program callerContinuation)
    (returnSite : codeAddress sourceFrame.native.returnPC = caller.pc + 5)
    (registers : TypedFields.nativeRegisters actual.2 = Replacement.TypedCalls.returnRegisters
      (TypedFields.nativeRegisters caller) (TypedFields.nativeRegisters (physical.contexts cpu).2))
    (memory : actual.1 = physical.memory) (pc : actual.2.pc = caller.pc + 5)
    (safe : NativeCells.Protected regionCells physical.memory)
    (oldCode : ∀ cell, X86Program.globalCode FieldProgram.native physical cell → regionCells cell)
    (newCode : ∀ cell, X86Program.codeCells (caller.pc + 5) (program.map FieldProgram.native) cell → regionCells cell)
    (image : X86Program.Image cpu (program.map FieldProgram.native) (physical.memory, {(physical.contexts cpu).2 with pc := caller.pc + 5}))
    (fits : X86Program.Fits (program.map FieldProgram.native) (caller.pc + 5))
    (separate : X86Program.Separated (caller.pc + 5) (program.map FieldProgram.native)) :
    ∃ next,
      ThreadScheduling.Step (NativeCells.indexedSchema schema) live components model
        (some (.program (model.running cpu) (.exit cpu sourceFrame.native.returnPC))) next ∧
      ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components next ∧
      FieldProgram.SchedulerRelated (put continuations (model.running cpu) callerContinuation) next
        (X86Program.replaceContext physical cpu program actual) ∧
      X86Program.GlobalReady FieldProgram.native (X86Program.replaceContext physical cpu program actual) ∧
      ((X86Program.replaceContext physical cpu program actual).contexts cpu).2.pc = codeAddress sourceFrame.native.returnPC ∧
      (next.threads (model.running cpu)).control.frames = frames ∧
      (next.threads (model.running cpu)).control.code = sourceFrame.code ∧
      (next.threads (model.running cpu)).control.pc = sourceFrame.native.returnPC := by
  let source := Replacement.InterleavedCalls.leave (ThreadScheduling.view model) cpu sourceFrame frames
  let next := ThreadScheduling.commit model cpu source
  have step : Replacement.InterleavedCalls.Step (NativeCells.indexedSchema schema) live components
      (ThreadScheduling.view model) (some (.exit cpu sourceFrame.native.returnPC)) source :=
    .exit _ cpu sourceFrame frames unreachable head stackFrames
  have lifted := ThreadScheduling.lift_program model source (.exit cpu sourceFrame.native.returnPC) certified typed step
  have otherThreads : ∀ other, other ≠ model.running cpu → next.threads other = model.threads other := by
    intro other different
    simp [next, ThreadScheduling.commit, put, different]
  have shared : next.shared = NativeCells.logical actual.1 := by rw [memory]; exact related.1
  have mapped : (next.threads (model.running cpu)).registers = TypedFields.nativeRegisters actual.2 := by
    change (put model.threads (model.running cpu) (ThreadScheduling.take source cpu) (model.running cpu)).registers = _
    simp only [put, if_pos rfl, ThreadScheduling.take, source, Replacement.InterleavedCalls.leave, Replacement.InterleavedCalls.install]
    rw [savedRegisters, (related.2 cpu).1]
    exact registers.symm
  have sourceCode : (next.threads (model.running cpu)).control.code = sourceFrame.code := by
    simp [next, ThreadScheduling.commit, ThreadScheduling.take, source, Replacement.InterleavedCalls.leave, put]
  have restored := entry_related continuations callerContinuation model next physical cpu program actual related typed.unique
    rfl otherThreads shared mapped (sourceCode.trans compiled)
  have actualImage : X86Program.Image cpu (program.map FieldProgram.native) (physical.memory, actual.2) := by
    intro index small
    change NativeCells.cpuBytes physical.memory cpu (actual.2.pc.toNat + index) = _
    rw [pc]
    exact image index small
  have finalReady := X86Program.replace_ready FieldProgram.native physical cpu program actual regionCells ready safe
    (by rw [memory]; exact safe) (by intro cell inside; rw [memory]) oldCode (by rw [pc]; exact newCode)
    actualImage (by rw [pc]; exact fits) (by rw [pc]; exact separate)
  refine ⟨next, lifted.1, lifted.2.2, restored, finalReady, ?_, ?_, sourceCode, ?_⟩
  · rw [X86Program.replace_context]
    exact pc.trans returnSite.symm
  · simp [next, ThreadScheduling.commit, ThreadScheduling.take, source, Replacement.InterleavedCalls.leave, put]
  · simp [next, ThreadScheduling.commit, ThreadScheduling.take, source, Replacement.InterleavedCalls.leave, put]

/-- Reconstruct the original ALL-CPU relation and caller readiness at the
actual epilogue endpoint. Saved source frame code chooses the caller segment;
only the issuing logical thread's continuation changes. R6..R9, images and
initial memory-word facts remain named interfaces, discharged separately. -/
theorem scheduled_return (schema : Schema) (live : Nat → Nat → Prop) (authority : Nat → Authority)
    (components : Replacement.InterleavedCalls.Components) (model : ThreadScheduling.State)
    (physical : Global) (cpu : Nat) (caller : X86Immediate.Machine) (saved ret : NativeCells.Cell)
    (sourceFrame : Replacement.InterleavedCalls.Frame) (frames : List Replacement.InterleavedCalls.Frame)
    (unreachable : List Replacement.InterleavedCalls.Instruction) (codeAddress : Nat → X86Immediate.Word)
    (program : List FieldProgram.Instruction) (continuations : Nat → List Replacement.InterleavedCalls.Instruction)
    (callerContinuation : List Replacement.InterleavedCalls.Instruction) (regionCells : NativeCells.Cell → Prop)
    (certified : Replacement.InterleavedCalls.Certified (NativeCells.indexedSchema schema) authority components)
    (typed : ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components model)
    (related : FieldProgram.SchedulerRelated continuations model physical)
    (ready : X86Program.GlobalReady FieldProgram.native physical)
    (head : ((ThreadScheduling.view model).control cpu).code = .exit :: unreachable)
    (stackFrames : ((ThreadScheduling.view model).control cpu).frames = sourceFrame :: frames)
    (savedRegisters : sourceFrame.native.registers = TypedFields.nativeRegisters caller)
    (compiled : sourceFrame.code = FieldProgram.code program callerContinuation)
    (returnSite : codeAddress sourceFrame.native.returnPC = caller.pc + 5)
    (frame : (physical.contexts cpu).2.registers X86Control.rbp = NativeCells.address saved)
    (adjacent : NativeCells.address saved + 8 = NativeCells.address ret)
    (savedWord : X86TSO.read physical.memory cpu saved = caller.registers X86Control.rbp)
    (returnWord : X86TSO.read physical.memory cpu ret = caller.pc + 5)
    (calleeFour : ∀ register : Fin 11, 6 ≤ register.val → register.val < 10 →
      (physical.contexts cpu).2.registers (ImmediateJIT.registerMap register) = caller.registers (ImmediateJIT.registerMap register))
    (epilogue : X86Store.ReturnFetched (X86Store.view physical.memory cpu (physical.contexts cpu).2))
    (safe : NativeCells.Protected regionCells physical.memory)
    (oldCode : ∀ cell, X86Program.globalCode FieldProgram.native physical cell → regionCells cell)
    (newCode : ∀ cell, X86Program.codeCells (caller.pc + 5) (program.map FieldProgram.native) cell → regionCells cell)
    (image : X86Program.Image cpu (program.map FieldProgram.native) (physical.memory, {(physical.contexts cpu).2 with pc := caller.pc + 5}))
    (fits : X86Program.Fits (program.map FieldProgram.native) (caller.pc + 5))
    (separate : X86Program.Separated (caller.pc + 5) (program.map FieldProgram.native)) :
    let returned := returnState physical cpu program
    ∃ next,
      Execution (X86Store.NativeStep cpu) (physical.memory, (physical.contexts cpu).2)
        [.load cpu saved (caller.registers X86Control.rbp), .load cpu ret (caller.pc + 5)]
        (X86Store.frameReturn physical.memory cpu (physical.contexts cpu).2) ∧
      ThreadScheduling.Step (NativeCells.indexedSchema schema) live components model
        (some (.program (model.running cpu) (.exit cpu sourceFrame.native.returnPC))) next ∧
      ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components next ∧
      FieldProgram.SchedulerRelated (put continuations (model.running cpu) callerContinuation) next returned ∧
      X86Program.GlobalReady FieldProgram.native returned ∧
      (returned.contexts cpu).2.pc = codeAddress sourceFrame.native.returnPC ∧
      (next.threads (model.running cpu)).control.pc = sourceFrame.native.returnPC ∧
      (next.threads (model.running cpu)).control.frames = frames ∧
      (next.threads (model.running cpu)).control.code = sourceFrame.code ∧
      next.running = model.running ∧
      (∀ other, other ≠ model.running cpu → next.threads other = model.threads other) := by
  let source := Replacement.InterleavedCalls.leave (ThreadScheduling.view model) cpu sourceFrame frames
  let next := ThreadScheduling.commit model cpu source
  have exitStep : Replacement.InterleavedCalls.Step (NativeCells.indexedSchema schema) live components
      (ThreadScheduling.view model) (some (.exit cpu sourceFrame.native.returnPC)) source :=
    .exit _ cpu sourceFrame frames unreachable head stackFrames
  have lifted := ThreadScheduling.lift_program model source (.exit cpu sourceFrame.native.returnPC) certified typed exitStep
  have otherThreads : ∀ other, other ≠ model.running cpu → next.threads other = model.threads other := by
    intro other different
    simp [next, ThreadScheduling.commit, put, different]
  have shared : next.shared = NativeCells.logical physical.memory := related.1
  have registers : (next.threads (model.running cpu)).registers =
      TypedFields.nativeRegisters (X86Store.frameReturn physical.memory cpu (physical.contexts cpu).2).2 := by
    have mapped := native_return_registers physical.memory cpu (physical.contexts cpu).2 caller saved ret frame adjacent savedWord calleeFour
    change (put model.threads (model.running cpu) (ThreadScheduling.take source cpu) (model.running cpu)).registers = _
    simp only [put, if_pos rfl, ThreadScheduling.take, source, Replacement.InterleavedCalls.leave,
      Replacement.InterleavedCalls.install]
    rw [savedRegisters, (related.2 cpu).1]
    exact mapped.symm
  have sourceCode : (next.threads (model.running cpu)).control.code = sourceFrame.code := by
    simp [next, ThreadScheduling.commit, ThreadScheduling.take, source, Replacement.InterleavedCalls.leave, put]
  have restored := entry_related continuations callerContinuation model next physical cpu program
    (X86Store.frameReturn physical.memory cpu (physical.contexts cpu).2) related typed.unique rfl otherThreads shared registers
    (sourceCode.trans compiled)
  have globalReady := X86Program.frame_return_ready FieldProgram.native physical cpu program saved ret (caller.pc + 5) regionCells
    ready safe frame adjacent returnWord oldCode newCode image fits separate
  have execution := X86Store.frame_return_execution physical.memory cpu (physical.contexts cpu).2 saved ret epilogue frame adjacent
  rw [savedWord, returnWord] at execution
  refine ⟨next, execution, lifted.1, lifted.2.2, restored, globalReady, ?_, ?_, ?_, sourceCode, rfl, otherThreads⟩
  · unfold returnState
    rw [X86Program.replace_context]
    exact ((X86Store.frame_return_effects physical.memory cpu (physical.contexts cpu).2 saved ret frame adjacent).2.1.trans returnWord).trans returnSite.symm
  · simp [next, ThreadScheduling.commit, ThreadScheduling.take, source, Replacement.InterleavedCalls.leave, put]
  · simp [next, ThreadScheduling.commit, ThreadScheduling.take, source, Replacement.InterleavedCalls.leave, put]

/-- Connect an actual physical body to the captured return boundary. The
caller and epilogue images live in INITIAL memory, and both saved words follow
from actual CALL/header stores plus the original protected body history.
That history can be the old all-CPU scheduled_memory_execution projection;
the returned source model is supplied by the preceding body refinement.
The four callee-register bits remain an explicit, undischarged ABI interface. -/
theorem captured_memory_return {Context : Type} (schema : Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Authority) (components : Replacement.InterleavedCalls.Components) (address : Provider → Entry → Nat)
    (selector : ScheduledSelection.State Context) (physical : Global) (cpu : Nat)
    (before : NativeCells.Machine) (caller : X86Immediate.Machine) (offset : BitVec 32) (saved ret : NativeCells.Cell)
    (sourceFrame : Replacement.InterleavedCalls.Frame) (frames : List Replacement.InterleavedCalls.Frame)
    (unreachable : List Replacement.InterleavedCalls.Instruction) (codeAddress : Nat → X86Immediate.Word)
    (program : List FieldProgram.Instruction) (continuations : Nat → List Replacement.InterleavedCalls.Instruction)
    (callerContinuation : List Replacement.InterleavedCalls.Instruction) (regionCells : NativeCells.Cell → Prop) {trace}
    (certified : Replacement.InterleavedCalls.Certified (NativeCells.indexedSchema schema) authority components)
    (wf : RuleSelection.WellFormed selector)
    (typed : ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components selector.resource)
    (related : FieldProgram.SchedulerRelated continuations selector.resource physical)
    (ready : X86Program.GlobalReady FieldProgram.native physical)
    (head : ((ThreadScheduling.view selector.resource).control cpu).code = .exit :: unreachable)
    (stackFrames : ((ThreadScheduling.view selector.resource).control cpu).frames = sourceFrame :: frames)
    (savedRegisters : sourceFrame.native.registers = TypedFields.nativeRegisters caller)
    (compiled : sourceFrame.code = FieldProgram.code program callerContinuation)
    (returnSite : codeAddress sourceFrame.native.returnPC = caller.pc + 5)
    (callFetched : X86Control.FetchedCall (X86Store.view before cpu caller) offset)
    (callStack : caller.registers X86Control.rsp - 8 = NativeCells.address ret)
    (headerStack : caller.registers X86Control.rsp - 8 - 8 = NativeCells.address saved)
    (headerImage : X86Store.HeaderFetched (X86Store.view (X86Store.callIssue before cpu caller offset ret).1 cpu
      (X86Store.callIssue before cpu caller offset ret).2))
    (headerSeparate : X86Store.HeaderSeparate (X86Store.callIssue before cpu caller offset ret).2 saved)
    (slotSafe : NativeCells.OtherProtected (X86Store.frameCells saved ret) cpu before)
    (body : Execution X86TSO.Step (X86Store.callFrame before cpu caller offset saved ret).1 trace physical.memory)
    (slotWriters : ∀ event ∈ trace, ConcurrentFields.Written (NativeCells.Away (X86Store.frameCells saved ret))
      (some (NativeCells.logicalEvent event)))
    (frame : (physical.contexts cpu).2.registers X86Control.rbp = NativeCells.address saved)
    (calleeFour : ∀ register : Fin 11, 6 ≤ register.val → register.val < 10 →
      (physical.contexts cpu).2.registers (ImmediateJIT.registerMap register) = caller.registers (ImmediateJIT.registerMap register))
    (initialCode : NativeCells.Protected regionCells before) (savedOutside : ¬regionCells saved) (retOutside : ¬regionCells ret)
    (codeWriters : ∀ event ∈ trace, ConcurrentFields.Written (NativeCells.Away regionCells)
      (some (NativeCells.logicalEvent event)))
    (oldCode : ∀ cell, X86Program.globalCode FieldProgram.native physical cell → regionCells cell)
    (newCode : ∀ cell, X86Program.codeCells (caller.pc + 5) (program.map FieldProgram.native) cell → regionCells cell)
    (callerImage : X86Program.Image cpu (program.map FieldProgram.native) (before, {caller with pc := caller.pc + 5}))
    (fits : X86Program.Fits (program.map FieldProgram.native) (caller.pc + 5))
    (separate : X86Program.Separated (caller.pc + 5) (program.map FieldProgram.native))
    (initialEpilogue : X86Store.ReturnFetched (X86Store.view before cpu (physical.contexts cpu).2))
    (epilogueCovered : ∀ index, index < 2 →
      regionCells ⟨((physical.contexts cpu).2.pc + BitVec.ofNat 64 index).toNat / 8,
        by have bound := ((physical.contexts cpu).2.pc + BitVec.ofNat 64 index).isLt; omega⟩) :
    let returned := returnState physical cpu program
    ∃ next,
      Execution (X86Store.NativeStep cpu) (before, caller)
        [.store cpu ret (caller.pc + 5), .store cpu saved (caller.registers X86Control.rbp)]
        (X86Store.callFrame before cpu caller offset saved ret) ∧
      Execution X86TSO.Step before
        ([.store cpu ret (caller.pc + 5), .store cpu saved (caller.registers X86Control.rbp)] ++
          trace ++ [.load cpu saved (caller.registers X86Control.rbp), .load cpu ret (caller.pc + 5)]) physical.memory ∧
      Execution (X86Store.NativeStep cpu) (physical.memory, (physical.contexts cpu).2)
        [.load cpu saved (caller.registers X86Control.rbp), .load cpu ret (caller.pc + 5)]
        (X86Store.frameReturn physical.memory cpu (physical.contexts cpu).2) ∧
      ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .live selector
        (some (.machine (.program (selector.resource.running cpu) (.exit cpu sourceFrame.native.returnPC)))) next ∧
      ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .fixed selector
        (some (.machine (.program (selector.resource.running cpu) (.exit cpu sourceFrame.native.returnPC)))) next ∧
      RuleSelection.WellFormed next ∧ ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components next.resource ∧
      FieldProgram.SchedulerRelated (put continuations (selector.resource.running cpu) callerContinuation) next.resource returned ∧
      X86Program.GlobalReady FieldProgram.native returned ∧ NativeCells.Protected regionCells returned.memory ∧
      (returned.contexts cpu).2.pc = codeAddress sourceFrame.native.returnPC ∧
      (returned.contexts cpu).2.registers X86Control.rbp = caller.registers X86Control.rbp ∧
      (returned.contexts cpu).2.registers X86Control.rsp = caller.registers X86Control.rsp ∧
      (next.resource.threads (selector.resource.running cpu)).control.frames = frames ∧
      (next.resource.threads (selector.resource.running cpu)).control.code = sourceFrame.code ∧
      next.active = selector.active ∧ next.queued = selector.queued ∧ next.origins = selector.origins ∧ next.resident = selector.resident := by
  have slots := X86Store.call_frame_slots caller saved ret callStack headerStack
  have held := X86Store.call_frame_memory_slots before cpu caller offset saved ret slots.2.1 slotSafe body slotWriters
  have prefixCode := X86Store.call_frame_code before cpu caller offset saved ret regionCells initialCode savedOutside retOutside
  have finalCode := NativeCells.protected_execution regionCells body prefixCode.1 codeWriters
  have unchanged : ∀ cell, regionCells cell → physical.memory.memory cell = before.memory cell := by
    intro cell inside
    rw [finalCode.2 cell inside, prefixCode.2]
  have moved := X86Program.protected_image regionCells before physical.memory cpu cpu (program.map FieldProgram.native)
    {caller with pc := caller.pc + 5} callerImage fits newCode initialCode finalCode.1 unchanged
  have image : X86Program.Image cpu (program.map FieldProgram.native)
      (physical.memory, {(physical.contexts cpu).2 with pc := caller.pc + 5}) := by
    intro index small
    exact moved index small
  have epilogue := X86Store.protected_return_image regionCells before physical.memory cpu (physical.contexts cpu).2
    initialEpilogue epilogueCovered initialCode finalCode.1 unchanged
  obtain ⟨resource, nativeExit, action, nextTyped, nextRelated, nextReady, pc, _, popped, code, _, _⟩ :=
    scheduled_return schema live authority components selector.resource physical cpu caller saved ret sourceFrame frames unreachable
      codeAddress program continuations callerContinuation regionCells certified typed related ready head stackFrames savedRegisters
      compiled returnSite frame slots.1 held.2.1 held.2.2 calleeFour epilogue finalCode.1 oldCode newCode image fits separate
  let next := ThreadScheduling.withResource selector resource
  have liveAction : ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .live selector
      (some (.machine (.program (selector.resource.running cpu) (.exit cpu sourceFrame.native.returnPC)))) next :=
    .background selector _ resource action True.intro
  have fixedAction : ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .fixed selector
      (some (.machine (.program (selector.resource.running cpu) (.exit cpu sourceFrame.native.returnPC)))) next :=
    .background selector _ resource action True.intro
  have entryExec := X86Store.call_frame_execution before cpu caller offset saved ret callFetched callStack headerStack headerImage headerSeparate
  have fullMemory := ((X86Store.native_memory_execution entryExec).append body).append (X86Store.native_memory_execution nativeExit)
  have effects := X86Store.frame_return_effects physical.memory cpu (physical.contexts cpu).2 saved ret frame slots.1
  refine ⟨next, entryExec, fullMemory, nativeExit, liveAction, fixedAction, ThreadScheduling.rule_resource_wellformed selector resource wf,
    nextTyped, nextRelated, nextReady, finalCode.1, pc, ?_, ?_, popped, code, rfl, rfl, rfl, rfl⟩
  · unfold returnState
    rw [X86Program.replace_context]
    exact effects.2.2.1.trans held.2.1
  · unfold returnState
    rw [X86Program.replace_context]
    exact effects.2.2.2.1.trans slots.2.2

def restoreNative (physical : Global) (cpu : Nat) (used : Fin 4 → Bool)
    (displacements : Fin (NativeFrameJIT.callees used).length → X86Load.Displacement)
    (cells : X86Load.Slot → NativeCells.Cell) : X86Program.State :=
  X86Program.run cpu (X86Saved.loads X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells)
    (physical.memory, (physical.contexts cpu).2)

def restoredReturnState (physical : Global) (cpu : Nat) (program : List FieldProgram.Instruction) (used : Fin 4 → Bool)
    (displacements : Fin (NativeFrameJIT.callees used).length → X86Load.Displacement)
    (cells : X86Load.Slot → NativeCells.Cell) : Global :=
  let restored := restoreNative physical cpu used displacements cells
  X86Program.replaceContext physical cpu program (X86Store.frameReturn restored.1 cpu restored.2)

/-- Ordinary actual CALL/header/save/body/restore/LEAVE/RET joined to ONE
original source EXIT from the PRE-restore body relation. All R6..R9 bits and
both header words are derived from actual stores and physical histories.
No four-register post-body premise or post-LOAD source relation is supplied.
Images, slot meaning, unused destinations and original writer relies remain
named compiler/frame contracts; the full realignment prefix is outside scope. -/
theorem captured_saved_return {Context : Type} (schema : Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Authority) (components : Replacement.InterleavedCalls.Components) (address : Provider → Entry → Nat)
    (selector : ScheduledSelection.State Context) (physical : Global) (cpu : Nat)
    (before : NativeCells.Machine) (caller : X86Immediate.Machine) (offset : BitVec 32) (saved ret : NativeCells.Cell)
    (sourceFrame : Replacement.InterleavedCalls.Frame) (frames : List Replacement.InterleavedCalls.Frame)
    (unreachable : List Replacement.InterleavedCalls.Instruction) (codeAddress : Nat → X86Immediate.Word)
    (program : List FieldProgram.Instruction) (continuations : Nat → List Replacement.InterleavedCalls.Instruction)
    (callerContinuation : List Replacement.InterleavedCalls.Instruction) (regionCells : NativeCells.Cell → Prop)
    (used : Fin 4 → Bool) (displacements : Fin (NativeFrameJIT.callees used).length → X86Load.Displacement)
    (cells : X86Load.Slot → NativeCells.Cell) (bodyProgram remaining : List X86Program.Instruction) {trace}
    (certified : Replacement.InterleavedCalls.Certified (NativeCells.indexedSchema schema) authority components)
    (wf : RuleSelection.WellFormed selector)
    (typed : ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components selector.resource)
    (related : FieldProgram.SchedulerRelated continuations selector.resource physical)
    (ready : X86Program.GlobalReady FieldProgram.native physical)
    (head : ((ThreadScheduling.view selector.resource).control cpu).code = .exit :: unreachable)
    (stackFrames : ((ThreadScheduling.view selector.resource).control cpu).frames = sourceFrame :: frames)
    (savedRegisters : sourceFrame.native.registers = TypedFields.nativeRegisters caller)
    (compiled : sourceFrame.code = FieldProgram.code program callerContinuation)
    (returnSite : codeAddress sourceFrame.native.returnPC = caller.pc + 5)
    (callFetched : X86Control.FetchedCall (X86Store.view before cpu caller) offset)
    (callStack : caller.registers X86Control.rsp - 8 = NativeCells.address ret)
    (headerStack : caller.registers X86Control.rsp - 8 - 8 = NativeCells.address saved)
    (headerImage : X86Store.HeaderFetched (X86Store.view (X86Store.callIssue before cpu caller offset ret).1 cpu
      (X86Store.callIssue before cpu caller offset ret).2))
    (headerSeparate : X86Store.HeaderSeparate (X86Store.callIssue before cpu caller offset ret).2 saved)
    (slotSafe : NativeCells.OtherProtected (X86Store.frameCells saved ret) cpu before)
    (consistent : ∀ one ∈ NativeFrameJIT.calleeSlots used displacements, ∀ two ∈ NativeFrameJIT.calleeSlots used displacements,
      cells one = cells two → (X86Store.callFrame before cpu caller offset saved ret).2.registers one.1 =
        (X86Store.callFrame before cpu caller offset saved ret).2.registers two.1)
    (resolved : ∀ slot ∈ NativeFrameJIT.calleeSlots used displacements,
      (X86Store.callFrame before cpu caller offset saved ret).2.registers X86Control.rbp + slot.2.value = NativeCells.address (cells slot))
    (calleeSafe : NativeCells.OtherProtected (X86Saved.region (NativeFrameJIT.calleeSlots used displacements) cells) cpu
      (X86Store.callFrame before cpu caller offset saved ret).1)
    (saveImage : X86Program.Image cpu (X86Saved.stores X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells)
      (X86Store.callFrame before cpu caller offset saved ret))
    (saveFits : X86Program.Fits (X86Saved.stores X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells)
      (X86Store.callFrame before cpu caller offset saved ret).2.pc)
    (saveSeparate : X86Program.Separated (X86Store.callFrame before cpu caller offset saved ret).2.pc
      (X86Saved.stores X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells))
    (bodyReady : X86Program.Ready id cpu (bodyProgram,
      X86Program.run cpu (X86Saved.stores X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells)
        (X86Store.callFrame before cpu caller offset saved ret)))
    (body : Execution (X86Program.InterleavedStep id cpu) (bodyProgram,
      X86Program.run cpu (X86Saved.stores X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells)
        (X86Store.callFrame before cpu caller offset saved ret)) trace (remaining, (physical.memory, (physical.contexts cpu).2)))
    (calleeWriters : ∀ event ∈ trace, ConcurrentFields.Written
      (NativeCells.Away (X86Saved.region (NativeFrameJIT.calleeSlots used displacements) cells)) (some (NativeCells.logicalEvent event)))
    (frameUntouched : ∀ instruction ∈ bodyProgram, X86Saved.Unwritten X86Control.rbp instruction)
    (unusedUntouched : ∀ register : Fin 11, 6 ≤ register.val → register.val < 10 →
      ImmediateJIT.registerMap register ∉ NativeFrameJIT.callees used →
      ∀ instruction ∈ bodyProgram, X86Saved.Unwritten (ImmediateJIT.registerMap register) instruction)
    (restoreImage : X86Program.Image cpu (X86Saved.loads X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells)
      (physical.memory, (physical.contexts cpu).2))
    (restoreFits : X86Program.Fits (X86Saved.loads X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells) (physical.contexts cpu).2.pc)
    (restoreSeparate : X86Program.Separated (physical.contexts cpu).2.pc
      (X86Saved.loads X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells))
    (slotWriters : ∀ event ∈
      (X86Program.trace cpu (X86Saved.stores X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells)
        (X86Store.callFrame before cpu caller offset saved ret) ++ trace ++
        X86Program.trace cpu (X86Saved.loads X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells)
          (physical.memory, (physical.contexts cpu).2)),
      ConcurrentFields.Written (NativeCells.Away (X86Store.frameCells saved ret)) (some (NativeCells.logicalEvent event)))
    (epilogueImage : X86Store.ReturnFetched (X86Store.view physical.memory cpu
      {(physical.contexts cpu).2 with pc := ((physical.contexts cpu).2.pc + BitVec.ofNat 64
        (X86Program.bytes (X86Saved.loads X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells)).length)}))
    (codeSafe : NativeCells.Protected regionCells physical.memory)
    (oldCode : ∀ cell, X86Program.globalCode FieldProgram.native physical cell → regionCells cell)
    (newCode : ∀ cell, X86Program.codeCells (caller.pc + 5) (program.map FieldProgram.native) cell → regionCells cell)
    (callerImage : X86Program.Image cpu (program.map FieldProgram.native) (physical.memory, {(physical.contexts cpu).2 with pc := caller.pc + 5}))
    (callerFits : X86Program.Fits (program.map FieldProgram.native) (caller.pc + 5))
    (callerSeparate : X86Program.Separated (caller.pc + 5) (program.map FieldProgram.native)) :
    let initial := X86Store.callFrame before cpu caller offset saved ret
    let saves := X86Saved.stores X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells
    let restores := X86Saved.loads X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells
    let calleeTrace := X86Program.trace cpu saves initial ++ trace ++ X86Program.trace cpu restores (physical.memory, (physical.contexts cpu).2)
    let restored := restoreNative physical cpu used displacements cells
    let actual := X86Store.frameReturn restored.1 cpu restored.2
    let returned := restoredReturnState physical cpu program used displacements cells
    ∃ next,
      Execution (X86Store.NativeStep cpu) (before, caller)
        ([.store cpu ret (caller.pc + 5), .store cpu saved (caller.registers X86Control.rbp)] ++ calleeTrace ++
          [.load cpu saved (caller.registers X86Control.rbp), .load cpu ret (caller.pc + 5)]) actual ∧
      Execution (X86Store.NativeStep cpu) (physical.memory, (physical.contexts cpu).2)
        (X86Program.trace cpu restores (physical.memory, (physical.contexts cpu).2) ++
          [.load cpu saved (caller.registers X86Control.rbp), .load cpu ret (caller.pc + 5)]) actual ∧
      ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .live selector
        (some (.machine (.program (selector.resource.running cpu) (.exit cpu sourceFrame.native.returnPC)))) next ∧
      ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .fixed selector
        (some (.machine (.program (selector.resource.running cpu) (.exit cpu sourceFrame.native.returnPC)))) next ∧
      RuleSelection.WellFormed next ∧ ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components next.resource ∧
      FieldProgram.SchedulerRelated (put continuations (selector.resource.running cpu) callerContinuation) next.resource returned ∧
      X86Program.GlobalReady FieldProgram.native returned ∧ NativeCells.Protected regionCells returned.memory ∧
      (returned.contexts cpu).2.pc = codeAddress sourceFrame.native.returnPC ∧
      (returned.contexts cpu).2.registers X86Control.rbp = caller.registers X86Control.rbp ∧
      (returned.contexts cpu).2.registers X86Control.rsp = caller.registers X86Control.rsp ∧
      (next.resource.threads (selector.resource.running cpu)).control.frames = frames ∧
      (next.resource.threads (selector.resource.running cpu)).control.code = sourceFrame.code ∧
      next.active = selector.active ∧ next.queued = selector.queued ∧ next.origins = selector.origins ∧ next.resident = selector.resident ∧
      (next.resource.threads (selector.resource.running cpu)).control.pc = sourceFrame.native.returnPC ∧
      next.resource.running = selector.resource.running := by
  let initial := X86Store.callFrame before cpu caller offset saved ret
  let restores := X86Saved.loads X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells
  let restored := restoreNative physical cpu used displacements cells
  have callee := NativeFrameJIT.physical_callee_execution used displacements cells cpu initial
    (physical.memory, (physical.contexts cpu).2) bodyProgram remaining consistent resolved calleeSafe saveImage saveFits saveSeparate
    bodyReady body calleeWriters frameUntouched unusedUntouched restoreImage restoreFits restoreSeparate
  have memory : restored.1 = physical.memory := callee.2.1
  have physicalBody := X86Store.memory_execution callee.1
  change Execution X86TSO.Step initial.1 _ restored.1 at physicalBody
  rw [memory] at physicalBody
  have slots := X86Store.call_frame_slots caller saved ret callStack headerStack
  have held := X86Store.call_frame_memory_slots before cpu caller offset saved ret slots.2.1 slotSafe physicalBody slotWriters
  have initialPointer : initial.2.registers X86Control.rbp = NativeCells.address saved := by
    simpa [initial, X86Store.callFrame, X86Store.frameHeader, X86Store.callIssue, X86Store.pushIssue, X86Store.copyNext,
      X86Store.view, X86Control.execute, put, X86Control.rbp, X86Control.rsp] using headerStack
  have pointer : restored.2.registers X86Control.rbp = NativeCells.address saved := callee.2.2.1.trans initialPointer
  have four : ∀ register : Fin 11, 6 ≤ register.val → register.val < 10 →
      restored.2.registers (ImmediateJIT.registerMap register) = caller.registers (ImmediateJIT.registerMap register) := by
    intro register lower upper
    exact (callee.2.2.2.1 register lower upper).trans
      (NativeFrameJIT.call_frame_callee_registers before cpu caller offset saved ret register lower upper)
  have callers : ∀ register : Fin 11, register.val < 6 →
      restored.2.registers (ImmediateJIT.registerMap register) = (physical.contexts cpu).2.registers (ImmediateJIT.registerMap register) := by
    intro register small
    exact callee.2.2.2.2.1 _ (fun member => by have domain := NativeFrameJIT.callee_source_domain used register member; omega)
  have savedRead : X86TSO.read restored.1 cpu saved = caller.registers X86Control.rbp := by rw [memory]; exact held.2.1
  have retRead : X86TSO.read restored.1 cpu ret = caller.pc + 5 := by rw [memory]; exact held.2.2
  have registers := (native_return_registers restored.1 cpu restored.2 caller saved ret pointer slots.1 savedRead four).trans
    (return_registers_callers caller (physical.contexts cpu).2 restored.2 callers)
  have advance : restored.2.pc = (physical.contexts cpu).2.pc + BitVec.ofNat 64 (X86Program.bytes restores).length := callee.2.2.2.2.2.2
  have fetched : X86Store.ReturnFetched (X86Store.view restored.1 cpu restored.2) := by
    intro index small
    change NativeCells.cpuBytes restored.1 cpu (restored.2.pc + BitVec.ofNat 64 index).toNat = _
    rw [memory, advance]
    exact epilogueImage index small
  have nativeExit := X86Store.frame_return_execution restored.1 cpu restored.2 saved ret fetched pointer slots.1
  rw [savedRead, retRead] at nativeExit
  have effects := X86Store.frame_return_effects restored.1 cpu restored.2 saved ret pointer slots.1
  have finalPC := effects.2.1.trans retRead
  obtain ⟨resource, action, nextTyped, nextRelated, nextReady, pc, popped, code, sourcePC⟩ :=
    return_endpoint schema live authority components selector.resource physical cpu caller (X86Store.frameReturn restored.1 cpu restored.2)
      sourceFrame frames unreachable codeAddress program continuations callerContinuation regionCells certified typed related ready head
      stackFrames savedRegisters compiled returnSite registers memory finalPC codeSafe oldCode newCode callerImage callerFits callerSeparate
  let next := ThreadScheduling.withResource selector resource
  have prefixExec := X86Store.call_frame_execution before cpu caller offset saved ret callFetched callStack headerStack headerImage headerSeparate
  have frameSame := (X86Saved.interleaved_unwritten_execution id cpu body X86Control.rbp frameUntouched).2.trans
    (congrArg (fun registers => registers X86Control.rbp) (X86Saved.stores_registers cpu X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells initial))
  have notFrame : X86Control.rbp ∉ (NativeFrameJIT.calleeSlots used displacements).map Prod.fst := by
    rw [NativeFrameJIT.callee_slot_targets]
    exact fun member => (NativeFrameJIT.callee_domain used X86Control.rbp member).1 rfl
  have restoreResolved := X86Saved.loads_resolved cpu X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells
    (physical.memory, (physical.contexts cpu).2) notFrame (by intro slot member; rw [frameSame]; exact resolved slot member)
  have restoreExec := X86Store.physical_execution
    (X86Program.program_execution cpu restores (physical.memory, (physical.contexts cpu).2) restoreImage restoreFits restoreSeparate restoreResolved)
  refine ⟨next, (prefixExec.append (X86Store.physical_execution callee.1)).append nativeExit, restoreExec.append nativeExit,
    .background selector _ resource action True.intro, .background selector _ resource action True.intro,
    ThreadScheduling.rule_resource_wellformed selector resource wf, nextTyped, nextRelated, nextReady, ?_, pc, ?_, ?_, popped, code,
    rfl, rfl, rfl, rfl, sourcePC, ThreadScheduling.program_running action⟩
  · change NativeCells.Protected regionCells restored.1
    rw [memory]
    exact codeSafe
  · unfold restoredReturnState
    rw [X86Program.replace_context]
    exact effects.2.2.1.trans savedRead
  · unfold restoredReturnState
    rw [X86Program.replace_context]
    exact effects.2.2.2.1.trans slots.2.2

def prologueNative (physical : Global) (cpu : Nat) (offset : BitVec 32) (saved ret : NativeCells.Cell)
    (slots : List X86Load.Slot) (cells : X86Load.Slot → NativeCells.Cell) : X86Program.State :=
  X86Program.run cpu (X86Saved.stores X86Control.rbp slots cells)
    (X86Store.callFrame physical.memory cpu (physical.contexts cpu).2 offset saved ret)

theorem prologue_pc (physical : Global) (cpu : Nat) (offset : BitVec 32) (saved ret : NativeCells.Cell)
    (slots : List X86Load.Slot) (cells : X86Load.Slot → NativeCells.Cell) (entryPC : X86Immediate.Word)
    (callSite : (physical.contexts cpu).2.pc + 5 + offset.signExtend 64 = entryPC) :
    (prologueNative physical cpu offset saved ret slots cells).2.pc =
      entryPC + 4 + BitVec.ofNat 64 (X86Program.bytes (X86Saved.stores X86Control.rbp slots cells)).length := by
  rw [prologueNative, X86Program.program_pc]
  have header := (X86Store.frame_header_effects
    (X86Store.callIssue physical.memory cpu (physical.contexts cpu).2 offset ret).1 cpu
    (X86Store.callIssue physical.memory cpu (physical.contexts cpu).2 offset ret).2 saved).1
  change (X86Store.callFrame physical.memory cpu (physical.contexts cpu).2 offset saved ret).2.pc = _ at header
  rw [header]
  change ((physical.contexts cpu).2.pc + 5 + offset.signExtend 64) + 4 + _ = _
  rw [callSite]

def prologueTrace (physical : Global) (cpu : Nat) (offset : BitVec 32) (saved ret : NativeCells.Cell)
    (slots : List X86Load.Slot) (cells : X86Load.Slot → NativeCells.Cell) : List (X86TSO.Event NativeCells.Cell X86Immediate.Word) :=
  [.store cpu ret ((physical.contexts cpu).2.pc + 5), .store cpu saved ((physical.contexts cpu).2.registers X86Control.rbp)] ++
    X86Program.trace cpu (X86Saved.stores X86Control.rbp slots cells)
      (X86Store.callFrame physical.memory cpu (physical.contexts cpu).2 offset saved ret)

/-- Initial header/save images suffice for the fetched prologue. The two
actual CALL/PUSH stores already occur in the prefix writer rely; protection
and committed-memory equality are derived without assuming their fetches. -/
theorem prologue_initial_images (before : Global) (cpu : Nat) (offset : BitVec 32) (saved ret : NativeCells.Cell)
    (slots : List X86Load.Slot) (cells : X86Load.Slot → NativeCells.Cell)
    (entryPC : X86Immediate.Word) (regionCells : NativeCells.Cell → Prop)
    (callSite : (before.contexts cpu).2.pc + 5 + offset.signExtend 64 = entryPC)
    (safe : NativeCells.Protected regionCells before.memory)
    (writers : ∀ event ∈ prologueTrace before cpu offset saved ret slots cells,
      ConcurrentFields.Written (NativeCells.Away regionCells) (some (NativeCells.logicalEvent event)))
    (headerImage : X86Store.HeaderFetched (X86Store.view before.memory cpu {(before.contexts cpu).2 with pc := entryPC}))
    (headerCode : ∀ index, index < 4 →
      regionCells ⟨(entryPC + BitVec.ofNat 64 index).toNat / 8, by have bound := (entryPC + BitVec.ofNat 64 index).isLt; omega⟩)
    (saveImage : X86Program.Image cpu (X86Saved.stores X86Control.rbp slots cells)
      (before.memory, {(before.contexts cpu).2 with pc := entryPC + 4}))
    (saveFits : X86Program.Fits (X86Saved.stores X86Control.rbp slots cells) (entryPC + 4))
    (saveCode : ∀ cell, X86Program.codeCells (entryPC + 4) (X86Saved.stores X86Control.rbp slots cells) cell → regionCells cell) :
    X86Store.HeaderFetched (X86Store.view (X86Store.callIssue before.memory cpu (before.contexts cpu).2 offset ret).1 cpu
      (X86Store.callIssue before.memory cpu (before.contexts cpu).2 offset ret).2) ∧
    X86Store.HeaderSeparate (X86Store.callIssue before.memory cpu (before.contexts cpu).2 offset ret).2 saved ∧
    X86Program.Image cpu (X86Saved.stores X86Control.rbp slots cells)
      (X86Store.callFrame before.memory cpu (before.contexts cpu).2 offset saved ret) ∧
    X86Program.Fits (X86Saved.stores X86Control.rbp slots cells)
      (X86Store.callFrame before.memory cpu (before.contexts cpu).2 offset saved ret).2.pc ∧
    X86Program.Separated (X86Store.callFrame before.memory cpu (before.contexts cpu).2 offset saved ret).2.pc
      (X86Saved.stores X86Control.rbp slots cells) := by
  let called := X86Store.callIssue before.memory cpu (before.contexts cpu).2 offset ret
  let framed := X86Store.callFrame before.memory cpu (before.contexts cpu).2 offset saved ret
  have callPC : called.2.pc = entryPC := callSite
  have framePC : framed.2.pc = entryPC + 4 :=
    (X86Store.frame_header_effects called.1 cpu called.2 saved).1.trans (congrArg (· + 4) callPC)
  have retWritten := writers (.store cpu ret ((before.contexts cpu).2.pc + 5)) (by simp [prologueTrace])
  have savedWritten := writers (.store cpu saved ((before.contexts cpu).2.registers X86Control.rbp)) (by simp [prologueTrace])
  have retOutside : ¬regionCells ret := fun inside => retWritten ret inside rfl
  have savedOutside : ¬regionCells saved := fun inside => savedWritten saved inside rfl
  have saveSeparate := X86Program.separated_of_code_region (entryPC + 4)
    (X86Saved.stores X86Control.rbp slots cells) regionCells saveCode (by
      intro native address member
      obtain ⟨value, present⟩ := X86Program.trace_store_event cpu _ framed native address member
      have written := writers (.store cpu address value) (List.mem_append_right _ present)
      exact fun inside => written address inside rfl)
  have calledSafe := (NativeCells.protected_step regionCells safe
    (.store before.memory cpu ret ((before.contexts cpu).2.pc + 5)) retWritten).1
  have framedCode := X86Store.call_frame_code before.memory cpu (before.contexts cpu).2 offset saved ret regionCells safe savedOutside retOutside
  have headerStart : X86Store.HeaderFetched (X86Store.view before.memory cpu called.2) := by
    intro index small
    change NativeCells.cpuBytes before.memory cpu (called.2.pc + BitVec.ofNat 64 index).toNat = _
    rw [callPC]
    exact headerImage index small
  have headerCovered : ∀ index, index < 4 →
      regionCells ⟨(called.2.pc + BitVec.ofNat 64 index).toNat / 8, by have bound := (called.2.pc + BitVec.ofNat 64 index).isLt; omega⟩ := by
    intro index small
    simpa only [callPC] using headerCode index small
  have savedStart : X86Program.Image cpu (X86Saved.stores X86Control.rbp slots cells) (before.memory, framed.2) := by
    intro index small
    change NativeCells.cpuBytes before.memory cpu (framed.2.pc.toNat + index) = _
    rw [framePC]
    exact saveImage index small
  have fits : X86Program.Fits (X86Saved.stores X86Control.rbp slots cells) framed.2.pc := by
    rw [framePC]
    exact saveFits
  refine ⟨X86Store.protected_header_image regionCells before.memory called.1 cpu called.2 headerStart headerCovered safe calledSafe
    (fun _ _ => rfl), X86Store.header_separate_of_code_region called.2 saved regionCells headerCovered savedOutside, ?_, fits, ?_⟩
  · exact X86Program.protected_image regionCells before.memory framed.1 cpu cpu _ framed.2 savedStart fits
      (by simpa only [framePC] using saveCode) safe framedCode.1 (fun cell _ => congrFun framedCode.2 cell)
  · rw [framePC]
    exact saveSeparate

def prologueGlobal (physical : Global) (cpu : Nat) (offset : BitVec 32) (saved ret : NativeCells.Cell)
    (slots : List X86Load.Slot) (cells : X86Load.Slot → NativeCells.Cell) (program : List FieldProgram.Instruction) : Global :=
  X86Program.replaceContext physical cpu program (prologueNative physical cpu offset saved ret slots cells)

def prologueDispatchTrace {Context} (address : Provider → Entry → Nat) (selector : ScheduledSelection.State Context)
    (cpu : Nat) (task : RuleSelection.Task) (entry : Entry) (provider : Provider)
    (trace : List (X86TSO.Event NativeCells.Cell X86Immediate.Word)) : List ScheduledSelection.Observation :=
  (InterleavedCalls.metadataTrace selector.resource trace).map ScheduledSelection.Observation.machine ++
    [.selection (.action (selector.resource.running cpu) task.origin task.choice.scope entry provider
      (.program (selector.resource.running cpu) (.call cpu (address provider entry))))]

/-- Construct the source history from BEFORE native CALL. All physical
CALL/header/save stores are original typed environment steps, then the actual
captured source CALL enters the field body. Native CALL ENTRY and field-body
addresses are separate interfaces; prologue bytes need not have zero length. -/
theorem captured_prologue {Context : Type} (schema : Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Authority) (components : Replacement.InterleavedCalls.Components) (address : Provider → Entry → Nat)
    (selector : ScheduledSelection.State Context) (innerContext : Context) (physical : Global) (cpu : Nat)
    (task : RuleSelection.Task) (entry : Entry) (provider : Provider) (offset : BitVec 32) (saved ret : NativeCells.Cell)
    (slots : List X86Load.Slot) (cells : X86Load.Slot → NativeCells.Cell)
    (function : Replacement.InterleavedCalls.Function) (rest : List Replacement.InterleavedCalls.Instruction)
    (freshStack : Nat → Nat) (entryAddress bodyAddress : Nat → X86Immediate.Word)
    (program : List FieldProgram.Instruction) (continuations : Nat → List Replacement.InterleavedCalls.Instruction)
    (calleeContinuation : List Replacement.InterleavedCalls.Instruction) (regionCells : NativeCells.Cell → Prop)
    (certified : Replacement.InterleavedCalls.Certified (NativeCells.indexedSchema schema) authority components)
    (wf : RuleSelection.WellFormed selector)
    (typed : ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components selector.resource)
    (active : selector.active (selector.resource.running cpu) = some task)
    (selected : RuleSelection.resolve .live selector task entry = some provider)
    (related : FieldProgram.SchedulerRelated continuations selector.resource physical)
    (ready : X86Program.GlobalReady FieldProgram.native physical)
    (head : ((ThreadScheduling.view selector.resource).control cpu).code = .call (address provider entry) :: rest)
    (found : components (address provider entry) = some function)
    (compiled : function.code = FieldProgram.code program calleeContinuation)
    (allocated : live (NativeCells.address saved).toNat function.stackTag)
    (callFetched : X86Control.FetchedCall (X86Store.view physical.memory cpu (physical.contexts cpu).2) offset)
    (callStack : (physical.contexts cpu).2.registers X86Control.rsp - 8 = NativeCells.address ret)
    (headerStack : (physical.contexts cpu).2.registers X86Control.rsp - 8 - 8 = NativeCells.address saved)
    (headerImage : X86Store.HeaderFetched (X86Store.view (X86Store.callIssue physical.memory cpu (physical.contexts cpu).2 offset ret).1 cpu
      (X86Store.callIssue physical.memory cpu (physical.contexts cpu).2 offset ret).2))
    (headerSeparate : X86Store.HeaderSeparate (X86Store.callIssue physical.memory cpu (physical.contexts cpu).2 offset ret).2 saved)
    (saveResolved : ∀ slot ∈ slots, (X86Store.callFrame physical.memory cpu (physical.contexts cpu).2 offset saved ret).2.registers X86Control.rbp +
      slot.2.value = NativeCells.address (cells slot))
    (saveImage : X86Program.Image cpu (X86Saved.stores X86Control.rbp slots cells)
      (X86Store.callFrame physical.memory cpu (physical.contexts cpu).2 offset saved ret))
    (saveFits : X86Program.Fits (X86Saved.stores X86Control.rbp slots cells)
      (X86Store.callFrame physical.memory cpu (physical.contexts cpu).2 offset saved ret).2.pc)
    (saveSeparate : X86Program.Separated (X86Store.callFrame physical.memory cpu (physical.contexts cpu).2 offset saved ret).2.pc
      (X86Saved.stores X86Control.rbp slots cells))
    (writers : ∀ event ∈ prologueTrace physical cpu offset saved ret slots cells,
      ConcurrentFields.Written (fun point => Accepts live (NativeCells.indexedSchema schema point)) (some (NativeCells.logicalEvent event)))
    (callSite : (physical.contexts cpu).2.pc + 5 + offset.signExtend 64 = entryAddress (address provider entry))
    (bodySite : (prologueNative physical cpu offset saved ret slots cells).2.pc = bodyAddress (address provider entry))
    (safe : NativeCells.Protected regionCells physical.memory)
    (codeWriters : ∀ event ∈ prologueTrace physical cpu offset saved ret slots cells,
      ConcurrentFields.Written (NativeCells.Away regionCells) (some (NativeCells.logicalEvent event)))
    (oldCode : ∀ cell, X86Program.globalCode FieldProgram.native physical cell → regionCells cell)
    (newCode : ∀ cell, X86Program.codeCells (bodyAddress (address provider entry)) (program.map FieldProgram.native) cell → regionCells cell)
    (bodyImage : X86Program.Image cpu (program.map FieldProgram.native)
      (physical.memory, {(physical.contexts cpu).2 with pc := bodyAddress (address provider entry)}))
    (bodyFits : X86Program.Fits (program.map FieldProgram.native) (bodyAddress (address provider entry)))
    (bodySeparate : X86Program.Separated (bodyAddress (address provider entry)) (program.map FieldProgram.native)) :
    let actual := prologueNative physical cpu offset saved ret slots cells
    let installed := prologueGlobal physical cpu offset saved ret slots cells program
    ∃ next,
      Execution (X86Store.NativeStep cpu) (physical.memory, (physical.contexts cpu).2)
        (prologueTrace physical cpu offset saved ret slots cells) actual ∧
      Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .live) selector
        (prologueDispatchTrace address selector cpu task entry provider (prologueTrace physical cpu offset saved ret slots cells)) next ∧
      Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .fixed) selector
        (prologueDispatchTrace address selector cpu task entry provider (prologueTrace physical cpu offset saved ret slots cells)) next ∧
      RuleSelection.WellFormed next ∧ ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components next.resource ∧
      FieldProgram.SchedulerRelated (put continuations (selector.resource.running cpu) calleeContinuation) next.resource installed ∧
      X86Program.GlobalReady FieldProgram.native installed ∧ NativeCells.Protected regionCells installed.memory ∧
      (X86Store.callIssue physical.memory cpu (physical.contexts cpu).2 offset ret).2.pc = entryAddress (address provider entry) ∧
      actual.2.pc = bodyAddress (address provider entry) ∧
      next.resource.running = selector.resource.running ∧
      next.active = put selector.active (selector.resource.running cpu) (some {task with localState := task.localState + 1}) ∧
      next.queued = selector.queued ∧ next.origins = selector.origins ∧ next.resident = selector.resident ∧
      ∃ frame : Replacement.InterleavedCalls.Frame,
        (next.resource.threads (selector.resource.running cpu)).control.frames = frame :: (selector.resource.threads (selector.resource.running cpu)).control.frames ∧
        frame.native.registers = TypedFields.nativeRegisters (physical.contexts cpu).2 ∧
        frame.code = rest ∧ frame.native.returnPC = (selector.resource.threads (selector.resource.running cpu)).control.pc + 1 ∧
        (∀ (sourceMemory : Bytes.Memory) (sourceBase encoded : Nat), encoded < 2^32 →
          Scalar.Fetched sourceMemory (sourceBase + 8 * (selector.resource.threads (selector.resource.running cpu)).control.pc)
            (TypedCalls.callInstruction encoded) →
          Int.ofNat ((selector.resource.threads (selector.resource.running cpu)).control.pc + 1) +
            TypedCalls.signedImmediate encoded = Int.ofNat (address provider entry) →
          TypedCalls.callTick (Scalar.instructionAt sourceMemory
              (sourceBase + 8 * (selector.resource.threads (selector.resource.running cpu)).control.pc))
            (NativeCells.address saved).toNat freshStack
            (Replacement.InterleavedCalls.native (ThreadScheduling.view
              {selector.resource with shared := NativeCells.logical actual.1}) cpu) =
            some (Replacement.InterleavedCalls.native (ThreadScheduling.view next.resource) cpu)) ∧
        (∀ other, (next.resource.threads (next.resource.running other)).control.pc =
          if other = cpu then address provider entry else (selector.resource.threads (selector.resource.running other)).control.pc) ∧
        ∀ (after : Global) (trace : List X86Program.ScheduledEvent),
          Execution (X86Program.ScheduledStep FieldProgram.native) installed trace after →
          (∀ event ∈ trace, FieldProgram.scheduledWritten schema live (some event)) →
          (∀ event ∈ trace, ConcurrentFields.Written (NativeCells.Away regionCells)
            ((X86Program.memoryLabel (some event)).map NativeCells.logicalEvent)) →
          ∃ final sourceTrace,
            Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .live) selector
              (prologueDispatchTrace address selector cpu task entry provider (prologueTrace physical cpu offset saved ret slots cells) ++
                sourceTrace.map ScheduledSelection.Observation.machine) final ∧
            Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .fixed) selector
              (prologueDispatchTrace address selector cpu task entry provider (prologueTrace physical cpu offset saved ret slots cells) ++
                sourceTrace.map ScheduledSelection.Observation.machine) final ∧
            Execution X86TSO.Step physical.memory
              (prologueTrace physical cpu offset saved ret slots cells ++ X86Program.scheduledMemoryTrace trace) after.memory ∧
            FieldProgram.TraceMatches trace sourceTrace ∧
            FieldProgram.SchedulerRelated (put continuations (selector.resource.running cpu) calleeContinuation) final.resource after ∧
            RuleSelection.WellFormed final ∧ ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components final.resource ∧
            X86Program.GlobalReady FieldProgram.native after ∧ NativeCells.Typed schema live after.memory ∧
            NativeCells.Protected regionCells after.memory ∧
            (∀ cell, regionCells cell → after.memory.memory cell = physical.memory.memory cell) ∧
            (final.resource.threads (selector.resource.running cpu)).control.frames =
              frame :: (selector.resource.threads (selector.resource.running cpu)).control.frames ∧
            final.active = put selector.active (selector.resource.running cpu) (some {task with localState := task.localState + 1}) ∧
            final.queued = selector.queued ∧ final.origins = selector.origins ∧ final.resident = selector.resident ∧
            (∀ destination, final.resource.running destination = selector.resource.running cpu → (after.contexts destination).1 = [] →
              (final.resource.threads (selector.resource.running cpu)).control.code = calleeContinuation) ∧
            (∀ memoryTrace : List (X86TSO.Event NativeCells.Cell X86Immediate.Word),
              trace = memoryTrace.map X86Program.ScheduledEvent.memory → final.resource.running = selector.resource.running) ∧
            final.resource.running (X86Program.destination trace cpu) = selector.resource.running cpu ∧
            (∀ destination, final.resource.running destination = selector.resource.running cpu →
              destination = X86Program.destination trace cpu) ∧
            Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .live) next
              (sourceTrace.map ScheduledSelection.Observation.machine) final ∧
            Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .fixed) next
              (sourceTrace.map ScheduledSelection.Observation.machine) final ∧
            (final.resource.threads (selector.resource.running cpu)).control.pc +
              (final.resource.threads (selector.resource.running cpu)).control.code.length =
              address provider entry + (FieldProgram.code program calleeContinuation).length := by
  let actual := prologueNative physical cpu offset saved ret slots cells
  let header := X86Store.callFrame physical.memory cpu (physical.contexts cpu).2 offset saved ret
  have prefixExec := X86Store.call_frame_execution physical.memory cpu (physical.contexts cpu).2 offset saved ret callFetched callStack headerStack headerImage headerSeparate
  have saves := X86Program.program_execution cpu (X86Saved.stores X86Control.rbp slots cells) header saveImage saveFits saveSeparate
    (X86Saved.stores_resolved cpu X86Control.rbp slots cells header saveResolved)
  have native : Execution (X86Store.NativeStep cpu) (physical.memory, (physical.contexts cpu).2)
      (prologueTrace physical cpu offset saved ret slots cells) actual := prefixExec.append (X86Store.physical_execution saves)
  have memory := X86Store.native_memory_execution native
  have metadata := InterleavedCalls.captured_metadata_execution schema live authority components address selector physical.memory actual.1
    certified wf typed related.1 memory writers
  let middle := ThreadScheduling.withResource selector {selector.resource with shared := NativeCells.logical actual.1}
  let source := Replacement.InterleavedCalls.enter (ThreadScheduling.view middle.resource) cpu (address provider entry) function rest
    (NativeCells.address saved).toNat freshStack
  let resource := ThreadScheduling.commit middle.resource cpu source
  have sourceCall : Replacement.InterleavedCalls.Step (NativeCells.indexedSchema schema) live components (ThreadScheduling.view middle.resource)
      (some (.call cpu (address provider entry))) source := .call _ cpu _ function rest _ freshStack head found allocated
  have lifted := ThreadScheduling.lift_program middle.resource source (.call cpu (address provider entry)) certified metadata.2.2.2.1 sourceCall
  have call := ScheduledSelection.selected_call_step (schema := NativeCells.indexedSchema schema) (live := live) (components := components)
    (address := address) (mode := .live) middle innerContext cpu task entry provider resource active selected lifted.1
  let next := {middle with
    resource := resource
    active := put middle.active (middle.resource.running cpu) (some {task with localState := task.localState + 1})}
  have history : Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .live) selector
      (prologueDispatchTrace address selector cpu task entry provider (prologueTrace physical cpu offset saved ret slots cells)) next :=
    metadata.1.append (Execution.cons call (Execution.nil _))
  have reference := ScheduledSelection.consistency wf history
  have stored := X86Saved.stores_registers cpu X86Control.rbp slots cells header
  have sameRegisters : TypedFields.nativeRegisters actual.2 = TypedFields.nativeRegisters header.2 := by
    change TypedFields.nativeRegisters (X86Program.run cpu (X86Saved.stores X86Control.rbp slots cells) header).2 = _
    funext register
    simp only [TypedFields.nativeRegisters, stored]
  have headerSlot : (X86Store.callIssue physical.memory cpu (physical.contexts cpu).2 offset ret).2.registers X86Control.rsp - 8 = NativeCells.address saved := by
    simpa [X86Store.callIssue, X86Store.view, put] using headerStack
  have headerRegisters := InterleavedCalls.frame_header_registers (X86Store.callIssue physical.memory cpu (physical.contexts cpu).2 offset ret).1 cpu
    (X86Store.callIssue physical.memory cpu (physical.contexts cpu).2 offset ret).2 saved
  rw [headerSlot, InterleavedCalls.native_call_registers] at headerRegisters
  have mapped : (resource.threads (selector.resource.running cpu)).registers = TypedFields.nativeRegisters actual.2 := by
    simp only [resource, ThreadScheduling.commit, middle, ThreadScheduling.withResource, put, if_pos rfl, ite_true, ThreadScheduling.take]
    simp only [source, Replacement.InterleavedCalls.enter, Replacement.InterleavedCalls.install, put, if_pos rfl, ite_true]
    change put (selector.resource.threads (selector.resource.running cpu)).registers 10 (NativeCells.address saved).toNat = _
    have original : (selector.resource.threads (selector.resource.running cpu)).registers = TypedFields.nativeRegisters (physical.contexts cpu).2 := (related.2 cpu).1
    rw [original]
    exact (sameRegisters.trans headerRegisters).symm
  have otherThreads : ∀ other, other ≠ selector.resource.running cpu → resource.threads other = selector.resource.threads other := by
    intro other different
    simp [resource, ThreadScheduling.commit, middle, ThreadScheduling.withResource, put, different]
  have code : (resource.threads (selector.resource.running cpu)).control.code = FieldProgram.code program calleeContinuation := by
    simp [resource, ThreadScheduling.commit, ThreadScheduling.take, source, Replacement.InterleavedCalls.enter, put, compiled,
      middle, ThreadScheduling.withResource, ThreadScheduling.view]
  have relatedNext := entry_related continuations calleeContinuation selector.resource resource physical cpu program actual related typed.unique
    rfl otherThreads rfl mapped code
  have codeProtection := NativeCells.protected_execution regionCells memory safe codeWriters
  have image : X86Program.Image cpu (program.map FieldProgram.native) (physical.memory, actual.2) := by
    intro index small
    change NativeCells.cpuBytes physical.memory cpu (actual.2.pc.toNat + index) = _
    rw [bodySite]
    exact bodyImage index small
  have nativeReady := X86Program.replace_ready FieldProgram.native physical cpu program actual regionCells ready safe codeProtection.1 codeProtection.2
    oldCode (by rw [bodySite]; exact newCode) image (by rw [bodySite]; exact bodyFits) (by rw [bodySite]; exact bodySeparate)
  refine ⟨next, native, history, reference.2, reference.1, lifted.2.2, relatedNext, nativeReady, codeProtection.1,
    callSite, bodySite, rfl, rfl, rfl, rfl, rfl, ?_⟩
  refine ⟨⟨⟨(selector.resource.threads (selector.resource.running cpu)).control.pc + 1,
    (selector.resource.threads (selector.resource.running cpu)).registers, (selector.resource.threads (selector.resource.running cpu)).control.stack⟩,
    (selector.resource.threads (selector.resource.running cpu)).types, rest, (selector.resource.threads (selector.resource.running cpu)).control.output⟩,
    ?_, (related.2 cpu).1, rfl, rfl, ?_, ?_, ?_⟩
  · simp [next, resource, ThreadScheduling.commit, ThreadScheduling.take, source, Replacement.InterleavedCalls.enter, put,
      middle, ThreadScheduling.withResource, ThreadScheduling.view]
  · intro sourceMemory sourceBase encoded width fetched resolved
    have actualNext : Replacement.InterleavedCalls.native (ThreadScheduling.view next.resource) cpu =
        Replacement.InterleavedCalls.native source cpu := ThreadScheduling.commit_native middle.resource cpu source
    rw [actualNext]
    exact (InterleavedCalls.fetched_call_transition (NativeCells.indexedSchema schema) live components
      (ThreadScheduling.view middle.resource) cpu encoded (address provider entry) (NativeCells.address saved).toNat
      function rest freshStack sourceMemory sourceBase head found allocated width fetched resolved).2
  · intro other
    change (resource.threads (selector.resource.running other)).control.pc = _
    by_cases same : other = cpu
    · subst other
      simp [resource, ThreadScheduling.commit, ThreadScheduling.take, source, Replacement.InterleavedCalls.enter,
        Replacement.TypedCalls.enter, middle, ThreadScheduling.withResource, put]
    · have different : selector.resource.running other ≠ selector.resource.running cpu := fun equal => same (typed.unique other cpu equal)
      rw [otherThreads _ different, if_neg same]
  · intro after trace actualBody bodyWriters bodyCodeWriters
    obtain ⟨final, sourceTrace, bodyLive, bodyFixed, traceMatch, finalRelated, finalFormed, finalTyped, finalReady, nativeTyped,
      finalActive, finalQueued, finalOrigins, finalResident⟩ :=
      FieldProgram.captured_scheduled_refinement schema live authority components address next
        (put continuations (selector.resource.running cpu) calleeContinuation) certified reference.1 lifted.2.2 nativeReady actualBody relatedNext bodyWriters
    have scheduler := ScheduledSelection.scheduler_execution bodyLive
    rw [ScheduledSelection.scheduler_machine_trace] at scheduler
    have frames := FieldProgram.matched_frames_execution scheduler traceMatch (selector.resource.running cpu)
    have kept := X86Program.scheduled_protected_execution regionCells nativeReady codeProtection.1 actualBody bodyCodeWriters
    refine ⟨final, sourceTrace, history.append bodyLive, reference.2.append bodyFixed,
      memory.append (X86Program.scheduled_memory_execution nativeReady actualBody), traceMatch, finalRelated,
      finalFormed, finalTyped, finalReady, nativeTyped, kept.2.1, ?_, ?_, finalActive, finalQueued, finalOrigins, finalResident,
      ?_, ?_, ?_, ?_, bodyLive, bodyFixed, ?_⟩
    · intro cell inside
      exact (kept.2.2 cell inside).trans (codeProtection.2 cell inside)
    · exact frames.trans (by
        simp [next, resource, ThreadScheduling.commit, ThreadScheduling.take, source, Replacement.InterleavedCalls.enter, put,
          middle, ThreadScheduling.withResource, ThreadScheduling.view])
    · intro destination owner done
      have code := (finalRelated.2 destination).2
      change (final.resource.threads (final.resource.running destination)).control.code = _ at code
      rw [owner, done] at code
      simpa only [FieldProgram.code, List.map_nil, List.nil_append, put, owner, if_pos rfl] using code
    · intro memoryTrace onlyMemory
      have sameOwners := FieldProgram.matched_running_execution scheduler (by rw [← onlyMemory]; exact traceMatch)
      exact sameOwners
    · exact FieldProgram.matched_context_execution scheduler traceMatch cpu
    · intro destination owner
      exact FieldProgram.matched_destination scheduler traceMatch cpu destination finalTyped.unique owner
    · have position := FieldProgram.matched_position_execution scheduler traceMatch (selector.resource.running cpu)
      simpa only [next, resource, ThreadScheduling.commit, ThreadScheduling.take, source, Replacement.InterleavedCalls.enter,
        Replacement.TypedCalls.enter, compiled, middle, ThreadScheduling.withResource, ThreadScheduling.view, put, if_pos rfl, ite_true] using position

/-- Join the actual migrating body and original owner publication to captured
source EXIT from BEFORE native restoration. The original owner executes the
CALL/header/save prefix; the transported CPU executes LOAD/LEAVE/RET. Both
header words and all callee registers derive from that same history/fence.
Actual native context-switch implementation and emitted images stay named
external interfaces; no single fixed-CPU execution is invented. -/
theorem captured_migrating_return {Context : Type} (schema : Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Authority) (components : Replacement.InterleavedCalls.Components) (address : Provider → Entry → Nat)
    (selector : ScheduledSelection.State Context) (physical background : Global) (owner reader : Nat)
    (before : NativeCells.Machine) (caller : X86Immediate.Machine) (offset : BitVec 32) (saved ret : NativeCells.Cell)
    (sourceFrame : Replacement.InterleavedCalls.Frame) (frames : List Replacement.InterleavedCalls.Frame)
    (unreachable : List Replacement.InterleavedCalls.Instruction) (codeAddress : Nat → X86Immediate.Word)
    (program bodyProgram : List FieldProgram.Instruction) (continuations : Nat → List Replacement.InterleavedCalls.Instruction)
    (callerContinuation : List Replacement.InterleavedCalls.Instruction) (regionCells : NativeCells.Cell → Prop)
    (used : Fin 4 → Bool) (displacements : Fin (NativeFrameJIT.callees used).length → X86Load.Displacement)
    (cells : X86Load.Slot → NativeCells.Cell) {middle published trace suffix}
    (certified : Replacement.InterleavedCalls.Certified (NativeCells.indexedSchema schema) authority components)
    (wf : RuleSelection.WellFormed selector)
    (typed : ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components selector.resource)
    (related : FieldProgram.SchedulerRelated continuations selector.resource physical)
    (ready : X86Program.GlobalReady FieldProgram.native physical)
    (head : ((ThreadScheduling.view selector.resource).control reader).code = .exit :: unreachable)
    (stackFrames : ((ThreadScheduling.view selector.resource).control reader).frames = sourceFrame :: frames)
    (savedRegisters : sourceFrame.native.registers = TypedFields.nativeRegisters caller)
    (compiled : sourceFrame.code = FieldProgram.code program callerContinuation)
    (returnSite : codeAddress sourceFrame.native.returnPC = caller.pc + 5)
    (callFetched : X86Control.FetchedCall (X86Store.view before owner caller) offset)
    (callStack : caller.registers X86Control.rsp - 8 = NativeCells.address ret)
    (headerStack : caller.registers X86Control.rsp - 8 - 8 = NativeCells.address saved)
    (headerImage : X86Store.HeaderFetched (X86Store.view (X86Store.callIssue before owner caller offset ret).1 owner
      (X86Store.callIssue before owner caller offset ret).2))
    (headerSeparate : X86Store.HeaderSeparate (X86Store.callIssue before owner caller offset ret).2 saved)
    (slotSafe : NativeCells.OtherProtected (X86Store.frameCells saved ret) owner before)
    (consistent : ∀ one ∈ NativeFrameJIT.calleeSlots used displacements, ∀ two ∈ NativeFrameJIT.calleeSlots used displacements,
      cells one = cells two → (X86Store.callFrame before owner caller offset saved ret).2.registers one.1 =
        (X86Store.callFrame before owner caller offset saved ret).2.registers two.1)
    (resolved : ∀ slot ∈ NativeFrameJIT.calleeSlots used displacements,
      (X86Store.callFrame before owner caller offset saved ret).2.registers X86Control.rbp + slot.2.value = NativeCells.address (cells slot))
    (calleeSafe : NativeCells.OtherProtected (X86Saved.region (NativeFrameJIT.calleeSlots used displacements) cells) owner
      (X86Store.callFrame before owner caller offset saved ret).1)
    (saveImage : X86Program.Image owner (X86Saved.stores X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells)
      (X86Store.callFrame before owner caller offset saved ret))
    (saveFits : X86Program.Fits (X86Saved.stores X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells)
      (X86Store.callFrame before owner caller offset saved ret).2.pc)
    (saveSeparate : X86Program.Separated (X86Store.callFrame before owner caller offset saved ret).2.pc
      (X86Saved.stores X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells))
    (bodyReady : X86Program.GlobalReady FieldProgram.native (X86Program.replaceContext background owner bodyProgram
      (X86Program.run owner (X86Saved.stores X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells)
        (X86Store.callFrame before owner caller offset saved ret))))
    (body : Execution (X86Program.ScheduledStep FieldProgram.native) (X86Program.replaceContext background owner bodyProgram
      (X86Program.run owner (X86Saved.stores X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells)
        (X86Store.callFrame before owner caller offset saved ret))) trace middle)
    (fence : X86TSO.Step middle.memory (some (.fence owner)) published)
    (later : Execution (X86Program.ScheduledStep FieldProgram.native) {middle with memory := published} suffix physical)
    (arrived : reader = X86Program.destination suffix (X86Program.destination trace owner))
    (calleeWriters : ∀ event ∈ X86Program.scheduledMemoryTrace trace ++ X86Program.scheduledMemoryTrace suffix,
      ConcurrentFields.Written (NativeCells.Away (X86Saved.region (NativeFrameJIT.calleeSlots used displacements) cells))
        (some (NativeCells.logicalEvent event)))
    (slotWriters : ∀ event ∈ X86Program.trace owner
      (X86Saved.stores X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells)
      (X86Store.callFrame before owner caller offset saved ret) ++ X86Program.scheduledMemoryTrace trace ++
        X86Program.scheduledMemoryTrace suffix,
      ConcurrentFields.Written (NativeCells.Away (X86Store.frameCells saved ret)) (some (NativeCells.logicalEvent event)))
    (frameUntouched : ∀ instruction ∈ bodyProgram, X86Saved.Unwritten X86Control.rbp (FieldProgram.native instruction))
    (unusedUntouched : ∀ register : Fin 11, 6 ≤ register.val → register.val < 10 →
      ImmediateJIT.registerMap register ∉ NativeFrameJIT.callees used →
      ∀ instruction ∈ bodyProgram, X86Saved.Unwritten (ImmediateJIT.registerMap register) (FieldProgram.native instruction))
    (restoreImage : X86Program.Image reader (X86Saved.loads X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells)
      (physical.memory, (physical.contexts reader).2))
    (restoreFits : X86Program.Fits (X86Saved.loads X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells) (physical.contexts reader).2.pc)
    (restoreSeparate : X86Program.Separated (physical.contexts reader).2.pc
      (X86Saved.loads X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells))
    (epilogueImage : X86Store.ReturnFetched (X86Store.view physical.memory reader
      {(physical.contexts reader).2 with pc := ((physical.contexts reader).2.pc + BitVec.ofNat 64
        (X86Program.bytes (X86Saved.loads X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells)).length)}))
    (codeSafe : NativeCells.Protected regionCells physical.memory)
    (oldCode : ∀ cell, X86Program.globalCode FieldProgram.native physical cell → regionCells cell)
    (newCode : ∀ cell, X86Program.codeCells (caller.pc + 5) (program.map FieldProgram.native) cell → regionCells cell)
    (callerImage : X86Program.Image reader (program.map FieldProgram.native) (physical.memory, {(physical.contexts reader).2 with pc := caller.pc + 5}))
    (callerFits : X86Program.Fits (program.map FieldProgram.native) (caller.pc + 5))
    (callerSeparate : X86Program.Separated (caller.pc + 5) (program.map FieldProgram.native)) :
    let initial := X86Store.callFrame before owner caller offset saved ret
    let saves := X86Saved.stores X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells
    let restores := X86Saved.loads X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells
    let prefixTrace := [.store owner ret (caller.pc + 5), .store owner saved (caller.registers X86Control.rbp)] ++
      X86Program.trace owner saves initial
    let suffixTrace := X86Program.trace reader restores (physical.memory, (physical.contexts reader).2) ++
      [.load reader saved (caller.registers X86Control.rbp), .load reader ret (caller.pc + 5)]
    let restored := restoreNative physical reader used displacements cells
    let actual := X86Store.frameReturn restored.1 reader restored.2
    let returned := restoredReturnState physical reader program used displacements cells
    ∃ next,
      Execution (X86Store.NativeStep owner) (before, caller) prefixTrace (X86Program.run owner saves initial) ∧
      Execution X86TSO.Step before
        (prefixTrace ++ X86Program.scheduledMemoryTrace trace ++ [.fence owner] ++
          X86Program.scheduledMemoryTrace suffix ++ suffixTrace) returned.memory ∧
      Execution (X86Store.NativeStep reader) (physical.memory, (physical.contexts reader).2) suffixTrace actual ∧
      ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .live selector
        (some (.machine (.program (selector.resource.running reader) (.exit reader sourceFrame.native.returnPC)))) next ∧
      ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .fixed selector
        (some (.machine (.program (selector.resource.running reader) (.exit reader sourceFrame.native.returnPC)))) next ∧
      RuleSelection.WellFormed next ∧ ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components next.resource ∧
      FieldProgram.SchedulerRelated (put continuations (selector.resource.running reader) callerContinuation) next.resource returned ∧
      X86Program.GlobalReady FieldProgram.native returned ∧ NativeCells.Protected regionCells returned.memory ∧
      (returned.contexts reader).2.pc = codeAddress sourceFrame.native.returnPC ∧
      (returned.contexts reader).2.registers X86Control.rbp = caller.registers X86Control.rbp ∧
      (returned.contexts reader).2.registers X86Control.rsp = caller.registers X86Control.rsp ∧
      (next.resource.threads (selector.resource.running reader)).control.frames = frames ∧
      (next.resource.threads (selector.resource.running reader)).control.code = sourceFrame.code ∧
      next.active = selector.active ∧ next.queued = selector.queued ∧ next.origins = selector.origins ∧ next.resident = selector.resident ∧
      (next.resource.threads (selector.resource.running reader)).control.pc = sourceFrame.native.returnPC ∧
      next.resource.running = selector.resource.running := by
  let initial := X86Store.callFrame before owner caller offset saved ret
  let slots := NativeFrameJIT.calleeSlots used displacements
  let saves := X86Saved.stores X86Control.rbp slots cells
  let restored := restoreNative physical reader used displacements cells
  obtain ⟨_, saveExec, restoreExec, memory, frameSame, fourSaved, others, _, advance⟩ :=
    NativeFrameJIT.scheduled_callee_execution FieldProgram.native used displacements cells owner reader initial background bodyProgram
      arrived consistent resolved calleeSafe saveImage saveFits saveSeparate bodyReady body fence later calleeWriters
      frameUntouched unusedUntouched restoreImage restoreFits restoreSeparate
  change restored.1 = physical.memory at memory
  change restored.2.pc = (physical.contexts reader).2.pc + BitVec.ofNat 64
    (X86Program.bytes (X86Saved.loads X86Control.rbp slots cells)).length at advance
  have prefixExec := X86Store.call_frame_execution before owner caller offset saved ret callFetched callStack headerStack headerImage headerSeparate
  have nativePrefix := prefixExec.append (X86Store.physical_execution saveExec)
  have middleReady := (X86Program.scheduled_execution bodyReady body).1
  have fenceStep : X86Program.ScheduledStep FieldProgram.native middle (some (.memory (.fence owner))) {middle with memory := published} :=
    .data (.environment middle published _ fence (by trivial))
  have laterReady := (X86Program.scheduled_step middleReady fenceStep).1
  have beforeFence := (X86Store.memory_execution saveExec).append (X86Program.scheduled_memory_execution bodyReady body)
  have afterFence := X86Program.scheduled_memory_execution laterReady later
  have slotsShape := X86Store.call_frame_slots caller saved ret callStack headerStack
  have words := X86Store.call_frame_memory_published_slots before owner caller offset saved ret slotsShape.2.1 slotSafe beforeFence
    (fun event member => slotWriters event (List.mem_append_left _ member)) fence afterFence
    (fun event member => slotWriters event (List.mem_append_right _ member))
  have initialPointer : initial.2.registers X86Control.rbp = NativeCells.address saved := by
    simpa [initial, X86Store.callFrame, X86Store.frameHeader, X86Store.callIssue, X86Store.pushIssue, X86Store.copyNext,
      X86Store.view, X86Control.execute, put, X86Control.rbp, X86Control.rsp] using headerStack
  have pointer : restored.2.registers X86Control.rbp = NativeCells.address saved := frameSame.trans initialPointer
  have four : ∀ register : Fin 11, 6 ≤ register.val → register.val < 10 →
      restored.2.registers (ImmediateJIT.registerMap register) = caller.registers (ImmediateJIT.registerMap register) := by
    intro register lower upper
    exact (fourSaved register lower upper).trans
      (NativeFrameJIT.call_frame_callee_registers before owner caller offset saved ret register lower upper)
  have callers : ∀ register : Fin 11, register.val < 6 →
      restored.2.registers (ImmediateJIT.registerMap register) = (physical.contexts reader).2.registers (ImmediateJIT.registerMap register) := by
    intro register small
    exact others _ (fun member => by have domain := NativeFrameJIT.callee_source_domain used register member; omega)
  have savedRead : X86TSO.read restored.1 reader saved = caller.registers X86Control.rbp := by rw [memory]; exact (words.2 reader).1
  have retRead : X86TSO.read restored.1 reader ret = caller.pc + 5 := by rw [memory]; exact (words.2 reader).2
  have registers := (native_return_registers restored.1 reader restored.2 caller saved ret pointer slotsShape.1 savedRead four).trans
    (return_registers_callers caller (physical.contexts reader).2 restored.2 callers)
  have fetched : X86Store.ReturnFetched (X86Store.view restored.1 reader restored.2) := by
    intro index small
    change NativeCells.cpuBytes restored.1 reader (restored.2.pc + BitVec.ofNat 64 index).toNat = _
    rw [memory, advance]
    exact epilogueImage index small
  have nativeExit := X86Store.frame_return_execution restored.1 reader restored.2 saved ret fetched pointer slotsShape.1
  rw [savedRead, retRead] at nativeExit
  have effects := X86Store.frame_return_effects restored.1 reader restored.2 saved ret pointer slotsShape.1
  have finalPC := effects.2.1.trans retRead
  obtain ⟨resource, action, nextTyped, nextRelated, nextReady, pc, popped, code, sourcePC⟩ :=
    return_endpoint schema live authority components selector.resource physical reader caller (X86Store.frameReturn restored.1 reader restored.2)
      sourceFrame frames unreachable codeAddress program continuations callerContinuation regionCells certified typed related ready head
      stackFrames savedRegisters compiled returnSite registers memory finalPC codeSafe oldCode newCode callerImage callerFits callerSeparate
  let next := ThreadScheduling.withResource selector resource
  have nativeSuffix := (X86Store.physical_execution restoreExec).append nativeExit
  have physicalRun := (X86Store.native_memory_execution nativePrefix).append
    ((X86Program.scheduled_memory_execution bodyReady body).append
      (Execution.cons fence (afterFence.append (X86Store.native_memory_execution nativeSuffix))))
  refine ⟨next, nativePrefix, ?_, nativeSuffix,
    .background selector _ resource action True.intro, .background selector _ resource action True.intro,
    ThreadScheduling.rule_resource_wellformed selector resource wf, nextTyped, nextRelated, nextReady, ?_, pc, ?_, ?_, popped, code,
    rfl, rfl, rfl, rfl, sourcePC, ThreadScheduling.program_running action⟩
  · simpa only [restoredReturnState, X86Program.replaceContext, List.append_assoc] using physicalRun
  · change NativeCells.Protected regionCells restored.1
    rw [memory]
    exact codeSafe
  · unfold restoredReturnState
    rw [X86Program.replace_context]
    exact effects.2.2.1.trans savedRead
  · unfold restoredReturnState
    rw [X86Program.replace_context]
    exact effects.2.2.2.1.trans slotsShape.2.2

end Replacement.EBPFOS.FrameGlobal
