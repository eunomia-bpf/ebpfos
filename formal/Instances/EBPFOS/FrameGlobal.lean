import Instances.EBPFOS.FieldProgram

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

end Replacement.EBPFOS.FrameGlobal
